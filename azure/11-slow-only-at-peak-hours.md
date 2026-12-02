# The application is slow only during peak hours (Azure)

> **Level:** Intermediate · **Topic:** Azure performance troubleshooting

---

## 🧩 Scenario

> An app on Azure (App Service or AKS, with Azure SQL and Redis) is fast at night but becomes slow every weekday between 9 and 11 a.m. Users complain about 5–10 second page loads. How do you find the bottleneck with Azure's tools?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Application Insights** | Azure's APM tool: requests, dependencies, exceptions, traces and live metrics for your app. |
| **Dependency** | Anything the app calls: SQL, Redis, HTTP APIs, Storage. |
| **DTU / vCore** | Units of performance for Azure SQL Database. |
| **Autoscale** | Adding instances automatically based on metrics or schedules. |
| **Percentiles (P95/P99)** | The experience of the slowest 5% / 1% of requests. Averages hide problems. |

---

## 🛠️ Step-by-step investigation

### Step 1 — Is the time spent in the app or in dependencies?

**Application Insights → Performance**: pick the slow operation (e.g., `GET /orders`), look at the **end-to-end transaction** for a slow sample.

```
GET /orders                    7.8 s
 ├─ SQL: SELECT ... orders     6.9 s   ← most of the time
 ├─ Redis GET                  0.02 s
 └─ HTTP pricing-api           0.4 s
```

Or with KQL:

```kusto
dependencies
| where timestamp between (datetime(2026-12-02 09:00) .. datetime(2026-12-02 11:00))
| summarize p95 = percentile(duration, 95), calls = count() by type, target
| order by p95 desc
```

### Step 2 — Check the app's own resources

**App Service plan → Metrics:** CPU %, memory %, HTTP queue length.
**AKS:** pod CPU throttling, memory, HPA status.

| Finding | Meaning |
|---|---|
| CPU near 100% at peak | Not enough compute: scale out/up |
| HTTP queue length growing | Requests waiting for a free worker |
| Memory high + frequent GC | Memory pressure inside the app |

### Step 3 — Check the database

**Azure SQL → Metrics:** DTU/CPU %, Data IO %, Log IO %, workers %, sessions.
**Query Performance Insight / Intelligent Insights** show the top queries by CPU and duration.

| Finding | Fix |
|---|---|
| CPU/DTU at 100% at peak | Fix the top queries (indexes); **scale up** the tier; read replicas for reporting |
| **Blocking / deadlocks** | Shorter transactions; better indexes; read committed snapshot isolation |
| **Workers %** high | Too many concurrent requests; connection pool sizes |
| Missing index recommendations | Apply them (or use automatic tuning) after review |

### Step 4 — Check Redis and other dependencies

**Azure Cache for Redis:** server load, CPU, connected clients, evictions. If the server load is high, scale the tier or fix "hot keys". Check **outbound API** calls too (rate limits, slow responses).

### Step 5 — Check that autoscale actually happened

App Service → **Scale out** → **Run history**. Typical problems:
- The rule reacts on **average CPU over 10 minutes**, too slowly for a morning spike.
- The **maximum** instance count is too low.
- The scale-in rule fights the scale-out rule (flapping).

✅ For predictable peaks, add a **schedule-based** profile (e.g., 6 instances from 8:30–11:30 on weekdays) **plus** metric-based rules.

### Step 6 — Look for scheduled jobs at the same time

Backups, index maintenance, ETL jobs, report generation or batch imports **scheduled in business hours** often compete with users. Move them to off-peak times or to a read replica.

---

## 🔍 Summary of fixes

| Bottleneck | Fix |
|---|---|
| Slow SQL queries | Indexes, query tuning, caching results in Redis |
| DB tier too small | Scale up (or Hyperscale/elastic pools) |
| App compute too small | Scale out earlier (schedules), bigger plan |
| Background jobs at peak | Reschedule or move to a replica |
| Chatty code (many small DB calls) | Batch queries; fix N+1 patterns |

---

## 🛡️ Prevention

- Alerts on **P95 response time** and dependency duration, not only on CPU.
- **Load test** with **Azure Load Testing** before busy periods.
- Weekly review of the top slow queries.

---

### 🔗 Related
- [Azure App Service is slow right after every deployment](05-app-service-slow-after-deploy.md)
- [All dashboards are green, but users complain](../sre/02-dashboards-green-users-complain.md)
