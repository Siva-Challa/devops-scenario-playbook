# All dashboards are green, but users say the app is slow or broken

> **Level:** Intermediate · **Topic:** SRE / observability

---

## 🧩 Scenario

> Support is flooded with complaints: payments fail and pages are slow. But every dashboard is **green**: CPU is low, all pods are healthy, no alerts are firing. What's going on, and how do you investigate?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Infrastructure metrics** | CPU, memory, disk, pod health. They show whether **machines** are OK. |
| **User-facing metrics / SLIs** | Request success rate, response time, checkout success. They show whether **users** are OK. |
| **Synthetic monitoring** | Robots that regularly perform real actions (log in, add to cart, pay) from outside, like a user would. |
| **RUM** (Real User Monitoring) | Measures the experience inside real users' browsers/apps. |
| **Averages hide problems** | An average of 200ms can hide 5% of users waiting 10 seconds. |

> 💡 **"Green dashboards + unhappy users" means you're measuring the wrong things.** Trust the users, then find evidence.

---

## 🛠️ Step-by-step investigation

### Step 1 — Get specific examples from the complaints

Ask support for: **which page/action**, **when**, **which users** (region, device, browser, account type), and **error messages** or screenshots. Patterns appear quickly:
- *"Only users in Europe"* → CDN edge, region, DNS
- *"Only on the mobile app"* → app version, API version
- *"Only large orders"* → a specific code path or timeout

### Step 2 — Reproduce it yourself

Try the same action from **outside** your network (not over the company VPN). Use the browser's **developer tools → Network** tab to see which request is slow or failing.

### Step 3 — Look at percentiles and error rates per endpoint

Averages and whole-service totals hide problems. Break them down:

```promql
# p99 latency per endpoint
histogram_quantile(0.99, sum by (le, route) (rate(http_request_duration_seconds_bucket[5m])))

# error ratio per endpoint
sum by (route) (rate(http_requests_total{status=~"5.."}[5m]))
/ sum by (route) (rate(http_requests_total[5m]))
```

You might find `/api/checkout/pay` failing at 12% while the overall error rate is only 0.5%.

### Step 4 — Check what your health checks *don't* cover

| Blind spot | Example |
|---|---|
| **Third-party dependency** | The payment provider returns errors, and your app turns them into "please try again" (logged as 200 OK!) |
| **Errors returned as HTTP 200** | The API returns `{"status":"error"}` with status 200, so it's not counted as an error |
| **Client-side problems** | A JavaScript error or a CDN serving an old, broken file |
| **One region / one AZ / one pod** | Average looks fine; one bad instance fails 1 in 10 requests |
| **DNS / TLS / CDN** | Certificate issues or DNS problems for some ISPs |
| **Queues / background jobs** | Orders accepted but never processed (consumer lag growing) |

### Step 5 — Use traces and logs for a failing request

Find one failing request (from the support ticket or the logs), take its **trace ID**, and follow it through all services. The trace shows exactly **where** it slowed down or failed.

### Step 6 — Fix, then close the monitoring gap

Fix the actual cause (e.g., retry/timeout settings for the payment provider, the bad pod, the CDN cache). Then make sure this **can't happen silently again**.

---

## 🛡️ Prevention: monitor what users feel

| Add | Example |
|---|---|
| **SLIs on key user journeys** | *"99.5% of payment attempts succeed"*, *"95% of searches under 500ms"* |
| **Business metrics** | Orders per minute, payment success rate. A sudden drop is often the first sign of trouble |
| **Synthetic checks** | A robot completes login → search → checkout every minute, from several regions |
| **RUM** | Page load times and JS errors from real browsers |
| **Dependency dashboards** | Error rate and latency for each external API you call |
| **Correct HTTP status codes** | Errors return 4xx/5xx, never 200 |

Alert on these **symptoms**, not only on CPU and memory.

---

### 🔗 Related
- [Define SLOs and fix alert fatigue](06-slo-and-alert-fatigue.md)
- [3 a.m. page: high latency and 5xx errors](01-high-latency-5xx-incident.md)
