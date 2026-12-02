# 3 a.m. page: high latency and 5xx errors in production

> **Level:** Intermediate · **Topic:** SRE / incident response

---

## 🧩 Scenario

> You're on call. At 3 a.m. you get paged: *"p99 latency above 2s and 5xx error rate at 8% on the checkout service."* The runbook is out of date. What do you do, step by step?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **p99 latency** | 99% of requests are faster than this value. It shows what the slowest users experience. |
| **5xx errors** | Server-side errors (500, 502, 503, 504). |
| **Golden signals** | The four basic health metrics: **Latency, Traffic, Errors, Saturation**. |
| **Mitigate** | Stop the user impact (even temporarily) before finding the root cause. |
| **Incident commander (IC)** | The person coordinating the response. On a small incident, that may be you. |

---

## 🛠️ Step-by-step

### Step 1 — Acknowledge and assess the impact (first 5 minutes)

- **Acknowledge** the page so others know someone's on it.
- How bad is it? Which services, which regions, what % of users? Are customers actually affected (payment failures, complaints)?
- Decide the **severity**, and open an incident channel if it's serious. Pull in help early; don't be a hero at 3 a.m.

### Step 2 — Ask "what changed?"

Most incidents are caused by a **change**. Check the last few hours:

| Change type | Where to look |
|---|---|
| Deployments | CI/CD history, Argo CD, `kubectl rollout history` |
| Config / feature flags | Flag tool audit log, ConfigMap changes |
| Infrastructure | Terraform runs, cloud console activity |
| Traffic | Marketing campaign? A bot? A traffic spike? |
| Dependencies | Status pages of cloud providers and third parties |

If a deployment happened just before the errors started, **roll back first** and ask questions later.

### Step 3 — Look at the golden signals, layer by layer

```
Users → CDN → Load balancer → checkout service → payments / DB / cache
```

For each layer, check:

| Signal | Question |
|---|---|
| **Traffic** | Is there more traffic than usual? (spike → capacity problem) |
| **Errors** | Where do the errors **start**? The first layer that shows errors is usually closest to the cause |
| **Latency** | Which hop got slow? |
| **Saturation** | CPU, memory, DB connections, thread pools, queue depth: is anything **full**? |

**Distributed tracing** (Jaeger, Tempo, X-Ray, Datadog APM) is the fastest way to see which downstream call is slow:

```
checkout  ████████████████████████ 2.3s
 ├─ auth             ██ 40ms
 ├─ inventory        ███ 60ms
 └─ payments-api     ███████████████████ 2.1s   ← the slow part
```

### Step 4 — Mitigate

Pick the quickest safe action:

| Situation | Mitigation |
|---|---|
| Bad deployment | **Roll back** |
| Overloaded | **Scale out**, rate-limit abusive clients |
| One bad instance/pod/AZ | Remove it from the load balancer, drain it |
| Slow dependency | Turn off the non-critical feature that uses it (feature flag); serve cached data |
| Database overloaded | Kill runaway queries; fail over; stop heavy batch jobs |
| Regional problem | Fail over to another region if you have one |

### Step 5 — Verify and communicate

- Watch the dashboards: are errors and latency **back to normal** for at least 10–15 minutes?
- Post regular updates (e.g., every 30 minutes) in the incident channel and on the status page:

> *"03:42: Checkout errors caused by slow responses from payments-api after the 02:55 deploy. Rolled back at 03:38. Error rate back to 0.1%. Monitoring."*

### Step 6 — After the incident

- Write a **blameless postmortem**: timeline, impact, root cause, what went well, what didn't.
- **Update the runbook** with what you learned tonight.
- Create action items with owners: better alerts, automated rollback, a missing test.

---

## 🧰 Useful first commands (Kubernetes example)

```bash
kubectl get pods -n checkout                     # crashing? restarting?
kubectl top pods -n checkout                     # CPU / memory pressure
kubectl rollout history deployment/checkout -n checkout
kubectl logs deploy/checkout -n checkout --since=15m | grep -i error | tail -50
kubectl get events -n checkout --sort-by=.lastTimestamp | tail -20
```

---

## 🛡️ Prevention

- **Automated canary analysis** with rollback, so bad deploys never reach everyone.
- Alerts based on **SLOs** (user impact), with a runbook link in every alert.
- Regular **game days** to practise incident response.

---

### 🔗 Related
- [A rollback didn't fix the errors](03-rollback-didnt-fix.md)
- [Many services start timing out at once](04-cascading-timeouts.md)
