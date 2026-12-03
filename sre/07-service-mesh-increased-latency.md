# Enabling a service mesh increased latency

> **Level:** Advanced · **Topic:** SRE / service mesh

---

## 🧩 Scenario

> Your team rolled out **Istio** (or Linkerd) with mutual TLS for all services. Security is happy, but **p95 latency** of the checkout flow went from 180 ms to 450 ms, and some requests time out. What could cause it, and how do you fix it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Service mesh** | A layer that handles service-to-service traffic: encryption (mTLS), retries, timeouts, metrics. |
| **Sidecar proxy** | A small proxy (Envoy in Istio) running **next to each app container**; all traffic goes through it. |
| **mTLS** | Mutual TLS: both sides prove their identity and the traffic is encrypted. |
| **Ambient mode / sidecar-less** | Newer mesh designs that avoid one proxy per pod, reducing overhead. |
| **Hop** | Each step a request passes through. Sidecars add **two hops per call** (outbound + inbound proxy). |

---

## 🧠 Where extra latency comes from

```
Without mesh:   checkout ───────────────► payments

With sidecars:  checkout → [envoy] ──mTLS──► [envoy] → payments
```

A well-tuned mesh usually adds **~1–3 ms per hop**. A big jump (hundreds of ms) means something is **misconfigured**.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Find where the time is spent

Use the mesh's own telemetry and tracing:

```promql
# Istio: p95 latency per destination service, measured by the proxies
histogram_quantile(0.95,
  sum by (le, destination_service) (rate(istio_request_duration_milliseconds_bucket[5m])))
```

Compare **app-reported** latency with **proxy-reported** latency. A big difference means time is spent **in the proxies**.

### Step 2 — Check the usual causes

| Cause | How to spot it | Fix |
|---|---|---|
| **Sidecar CPU throttling** | Sidecar CPU limit too low (`container_cpu_cfs_throttled_periods_total` high for `istio-proxy`) | Raise sidecar CPU requests/limits (or remove the CPU limit) via annotations or mesh config |
| **Retries added twice** (app + mesh) | Retry counts in proxy metrics; slow failures multiply | Retries in **one** place only; set a retry budget |
| **Timeouts misaligned** | Mesh default timeout shorter than the app's, or vice versa | Set explicit timeouts per route (VirtualService) |
| **No connection reuse** | New TLS handshake for every request (HTTP/1.0, `Connection: close`) | Keep-alive / HTTP/2 between proxies; connection pool settings in DestinationRule |
| **Protocol detection** | Port not named, so the proxy sniffs traffic | Name ports (`http-`, `grpc-`) or set `appProtocol` |
| **Large config pushed to every sidecar** | Huge sidecar memory/CPU in big meshes | Use the `Sidecar` resource to limit which services each proxy knows about |
| **Sidecar startup order** | First requests fail before the proxy is ready | `holdApplicationUntilProxyStarts: true` |

### Step 3 — Example fixes

**More resources for the sidecar of a busy service:**

```yaml
metadata:
  annotations:
    sidecar.istio.io/proxyCPU: "500m"
    sidecar.istio.io/proxyMemory: "256Mi"
    sidecar.istio.io/proxyCPULimit: "2"
```

**Explicit timeout and single retry policy:**

```yaml
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata:
  name: payments
spec:
  hosts: ["payments"]
  http:
    - timeout: 2s
      retries:
        attempts: 2
        perTryTimeout: 800ms
        retryOn: 5xx,reset,connect-failure
      route:
        - destination:
            host: payments
```

**Connection pooling:**

```yaml
apiVersion: networking.istio.io/v1
kind: DestinationRule
metadata:
  name: payments
spec:
  host: payments
  trafficPolicy:
    connectionPool:
      http:
        http2MaxRequests: 1000
        maxRequestsPerConnection: 0    # unlimited reuse
```

### Step 4 — Consider a lighter data plane

If the overhead is still too high for latency-critical paths: **Istio ambient mode** (node-level ztunnel + optional waypoint proxies) or **Linkerd** (lightweight Rust proxy). Or **exclude** specific high-throughput traffic from the mesh, if your security policy allows it.

---

## 🛡️ Good habits

- Roll out the mesh **namespace by namespace**, with before/after latency comparison.
- Load test **with** the mesh before production.
- Dashboards showing app latency vs proxy latency side by side.

---

### 🔗 Related
- [Many services start timing out at once](04-cascading-timeouts.md)
- [Using logs, metrics and traces together](09-logs-metrics-traces-together.md)
