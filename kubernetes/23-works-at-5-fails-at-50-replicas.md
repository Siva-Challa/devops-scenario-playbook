# The app works with 5 replicas but fails at 50

> **Level:** Advanced · **Topic:** Kubernetes scaling

---

## 🧩 Scenario

> To handle more traffic, you scale a service from **5** to **50** replicas. Instead of getting faster, things get **worse**: errors like `too many connections`, timeouts and `429 Too Many Requests` appear. Why does adding pods break it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Bottleneck** | The part of the system that limits everything else. Scaling one layer **moves** the bottleneck to the next one. |
| **Connection pool** | Each pod keeps a number of open connections to the database. More pods = many more connections. |
| **Rate limit** | A maximum number of requests a service (or third-party API) accepts per second. |
| **Thundering herd** | Many clients doing the same expensive thing at the same moment (e.g., all pods reloading a cache together). |

> 💡 Scaling the stateless app tier is easy. Everything it **talks to** must also handle 10× the load.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Find the new error

```bash
kubectl logs deploy/orders-api --since=10m | grep -i -E "error|timeout|refused|429" | sort | uniq -c | sort -rn | head
```

### Step 2 — Do the maths for shared resources

| Resource | At 5 pods | At 50 pods |
|---|---|---|
| DB connections (pool size 20 per pod) | 100 | **1,000** (most DBs allow a few hundred) |
| Calls to a third-party API (rate limit 500 req/s) | 300 req/s | **3,000 req/s** → `429` |
| Cache warm-up on start | 5 reloads | **50 reloads at once** → DB overload |
| Background jobs (cron inside each pod) | Runs 5× | Runs **50×** (duplicate work!) |
| Log volume | OK | Log pipeline overloaded |

### Step 3 — Look at the dependencies' metrics

- **Database:** connections, CPU, lock waits.
- **Cache (Redis):** connected clients, CPU, evictions.
- **Third-party APIs:** 429/5xx responses.
- **Node level:** per-node limits (IPs, conntrack table, file descriptors).

---

## ✅ Fixes by bottleneck

| Bottleneck | Fix |
|---|---|
| **DB connections** | Smaller pool per pod; **connection pooler** (PgBouncer, RDS Proxy); read replicas for reads |
| **Third-party rate limits** | Client-side rate limiting, queue requests, cache responses, ask for a higher quota |
| **Cache stampede** | Stagger warm-ups, request coalescing, random TTL jitter, a shared cache instead of per-pod caches |
| **Duplicate background jobs** | Move them to a Kubernetes **CronJob** or use **leader election**, so only one instance runs them |
| **Locks / hot rows** in the DB | Redesign the hot path (queues, sharding counters, optimistic locking) |
| **Node limits** (IPs, conntrack) | Bigger nodes, prefix delegation, tune `nf_conntrack_max` |

**Connection maths rule of thumb:**

```
pods × pool_size_per_pod  <  database max_connections × ~0.8
```

---

## 🛡️ Prevention

- **Load test at the target scale** (not just a few pods) before relying on it.
- Set `maxReplicas` on the HPA to what your **dependencies** can handle, not just the cluster.
- Document each service's **dependency limits** (DB connections, API quotas).
- Alert on connection usage and 429 responses.

---

### 🔗 Related
- [RDS database at 95% CPU and "too many connections"](../aws/07-rds-high-cpu-connections.md)
- [Many services start timing out at once](../sre/04-cascading-timeouts.md)
