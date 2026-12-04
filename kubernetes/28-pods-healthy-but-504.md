# Pods are healthy, but users get 504 Gateway Timeout

> **Level:** Intermediate → Advanced · **Topic:** Kubernetes networking and timeouts

---

## 🧩 Scenario

> `kubectl get pods` shows everything `Running` and `1/1 Ready`. No restarts. But users report **504 Gateway Timeout** errors, some of the time. Walk through your troubleshooting flow.

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **504 Gateway Timeout** | A proxy (load balancer, Ingress) waited for the backend to answer, gave up, and returned 504. The backend was **reachable but too slow**. |
| **503 vs 504** | 503 = "nowhere to send it". 504 = "I sent it, but no answer came back in time". |
| **Proxy timeout** | How long each hop waits: ALB idle timeout (default 60s), NGINX `proxy-read-timeout` (default 60s), mesh/route timeouts. |
| **Readiness probe** | Only checks a light endpoint like `/health`. It can pass while real requests are slow. |
| **Connection pool** | A fixed number of connections the app keeps to a database or another service. When all are busy, requests wait. |

> 💡 **Healthy pods + 504 = something is slow, not dead.** Your job is to find **which hop** times out and **what the backend is waiting on**.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Find who returns the 504

Each hop formats its errors differently. Check the response:

```bash
curl -sv https://shop.example.com/api/orders -o /dev/null 2>&1 | grep -iE "< HTTP|< server|x-amzn"
```

| You see | The 504 came from |
|---|---|
| `server: awselb/2.0` | AWS ALB |
| `server: nginx` + NGINX error page | NGINX Ingress controller |
| `server: istio-envoy`, `x-envoy-*` headers | Service mesh sidecar |
| Your app's own JSON error | The app (it timed out calling something else) |

### Step 2 — Look at the proxy logs for timing

NGINX Ingress logs show how long the upstream took:

```bash
kubectl logs -n ingress-nginx deploy/ingress-nginx-controller --since=15m | grep " 504 "
```

```
... "GET /api/orders HTTP/1.1" 504 ... upstream_response_time=60.001 upstream_addr=10.0.3.17:8080
```

- `60.001` = the request hit the 60-second timeout exactly.
- `upstream_addr` = the pod that was slow. Is it **always the same pod**? Then that pod or its node is the problem.

For ALB, turn on access logs and look at `target_processing_time` and `elb_status_code=504`.

### Step 3 — Is it all endpoints or only some?

```bash
kubectl logs -n ingress-nginx deploy/ingress-nginx-controller --since=15m \
  | grep " 504 " | grep -oE "/api/[a-z]+" | sort | uniq -c | sort -rn
```

```
  142 /api/orders
    3 /api/cart
```

One endpoint stands out. Health checks pass because `/health` is fast, but `/api/orders` is slow.

### Step 4 — Find what the backend is waiting on

Usual suspects, in order:

1. **Database**: slow queries, locks, or an exhausted connection pool.
   ```bash
   kubectl logs deploy/shop --since=15m | grep -iE "timeout|pool|waiting for connection"
   ```
   ```
   HikariPool-1 - Connection is not available, request timed out after 30000ms
   ```
2. **A downstream service or third-party API** that got slow. Traces (Jaeger, Tempo, X-Ray) show this best.
3. **CPU throttling**: the pod is under its CPU limit and gets paused.
   ```bash
   kubectl top pod -l app=shop
   ```
   Check `container_cpu_cfs_throttled_seconds_total` in Prometheus.
4. **Not enough pods** for the traffic: every pod is busy, so requests queue.

### Step 5 — Check timeouts line up across hops

Timeouts should **get shorter as you go deeper**, so the inner hop fails first with a clear error:

```
ALB idle timeout 60s  >  Ingress proxy-read-timeout 50s  >  app → DB timeout 5s
```

A common mistake is an app timeout (e.g., 120s) **longer** than the proxy timeout (60s). The proxy gives up first and the user sees a vague 504. Check the Ingress annotations:

```bash
kubectl get ingress shop -o yaml | grep -i timeout
```

### Step 6 — Rule out the network path

- **Keep-alive mismatch**: if the app closes idle connections **sooner** than the load balancer does, the LB reuses a dead connection and gets random errors. Set the app's keep-alive timeout **higher** than the LB's idle timeout.
- **NetworkPolicy or security group** dropping packets silently looks like a timeout, not a refusal.
- **DNS lookups** inside the app taking seconds. See [Intermittent DNS failures](13-dns-intermittent-failures.md).

---

## 🔍 Common causes and fixes

| Cause | Fix |
|---|---|
| Slow DB query or lock | Find it in slow-query logs; add an index or fix the query |
| Connection pool exhausted | Tune pool size; check for leaked connections; scale the DB |
| Slow downstream service | Add a shorter timeout and a circuit breaker; cache where possible |
| CPU throttling | Raise CPU limits or remove them; scale out |
| App timeout longer than proxy timeout | Make timeouts shorter at each deeper hop |
| Keep-alive mismatch with the LB | App keep-alive > LB idle timeout |
| Long-running work in a web request | Move it to a background job/queue and return 202 |

---

## 🛡️ Prevention

- Monitor **p95/p99 latency and 5xx per endpoint**, not just pod health.
- Write a **timeout budget** for each service and set it at every hop.
- Use **traces** so a slow request shows exactly which call took the time.
- Alert on connection-pool saturation and CPU throttling.

---

### 🔗 Related
- [Pods are Running, but users get 503 errors](05-pods-running-but-503.md)
- [ALB returns 502, 503 or 504](../aws/03-alb-502-503-504.md)
- [Cascading timeouts between services](../sre/04-cascading-timeouts.md)
