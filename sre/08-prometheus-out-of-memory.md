# Prometheus keeps running out of memory

> **Level:** Intermediate → Advanced · **Topic:** Monitoring / Prometheus

---

## 🧩 Scenario

> Your Prometheus server is **OOMKilled** every few hours, even after doubling its memory to 32 GB. While it restarts, you have no monitoring and no alerts. Why is it using so much memory, and how do you fix it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Time series** | One metric name **+ one unique combination of labels**, e.g., `http_requests_total{method="GET", path="/cart", status="200"}`. |
| **Label** | A key/value attached to a metric (`method`, `status`, `pod`). |
| **Cardinality** | How many **different time series** exist. Each unique label value creates a new series. |
| **Head block** | Recent data Prometheus keeps **in memory**. More active series = more memory. |
| **Recording rule** | Pre-calculates a query into a new, smaller metric. |

> 💡 Prometheus memory grows mostly with the **number of active time series**, not with the amount of traffic.

---

## 🧠 How cardinality explodes

```
http_requests_total{method, status}               →  5 × 10           = 50 series ✅
+ path label with real URLs (/orders/12345 ...)   →  × 100,000 paths  = 5,000,000 series 💥
+ user_id label                                   →  × 1,000,000 users = 🔥
```

Labels with **unbounded values** (user IDs, order IDs, full URLs, request IDs, email addresses, timestamps) are the classic cause.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — How many series are there?

```promql
prometheus_tsdb_head_series
```

Also check **Status → TSDB Status** in the Prometheus UI: it shows the **metrics and labels with the highest cardinality**.

### Step 2 — Find the worst metrics

```promql
topk(10, count by (__name__)({__name__=~".+"}))
```

```
http_server_requests_seconds_bucket   3,850,000   ⚠️
kube_pod_labels                         120,000
...
```

Then find which **label** is the problem:

```promql
count by (uri) (http_server_requests_seconds_bucket)   # how many different uri values?
```

### Step 3 — Fix it

**Option A — Fix it in the application (best).** Use **route templates**, not real URLs:

```
❌ uri="/orders/12345"
✅ uri="/orders/{id}"
```

Never put user IDs, request IDs or emails in labels. Those belong in **logs or traces**.

**Option B — Drop or rewrite labels at scrape time:**

```yaml
scrape_configs:
  - job_name: orders-api
    metric_relabel_configs:
      # drop a whole high-cardinality metric
      - source_labels: [__name__]
        regex: "http_server_requests_seconds_bucket"
        action: drop
      # remove a label from all series
      - regex: "user_id"
        action: labeldrop
```

(With the Prometheus Operator, use `metricRelabelings` in the ServiceMonitor.)

**Option C — Fewer histogram buckets.** Every bucket is a separate series. 30 buckets × many labels adds up fast.

**Option D — Limits as a safety net:**

```yaml
scrape_configs:
  - job_name: orders-api
    sample_limit: 50000        # scrape fails if a target exposes too many series
    label_limit: 30
```

### Step 4 — Plan for growth

| Situation | Solution |
|---|---|
| Lots of dashboards running heavy queries | **Recording rules** for common queries |
| Too much data for one server | **Shard** by job/namespace, or use **Thanos / Grafana Mimir / Cortex / VictoriaMetrics** |
| Long retention needed | Short local retention + long-term remote storage |
| Expensive queries crashing it | Query limits (`--query.max-samples`), timeouts |

---

## 🛡️ Prevention

- Alert on **series growth**: `delta(prometheus_tsdb_head_series[1h]) > 100000`.
- Review new metrics in code review: "**what labels, how many values?**"
- Monitor Prometheus itself (memory, scrape duration, WAL size), ideally from a **second** Prometheus.
- Run Prometheus with **2 replicas** (HA), so one restart doesn't blind you.

---

### 🔗 Related
- [Prometheus shows the alert firing, but nobody was notified](05-alert-firing-no-notification.md)
- [Using logs, metrics and traces together](09-logs-metrics-traces-together.md)
