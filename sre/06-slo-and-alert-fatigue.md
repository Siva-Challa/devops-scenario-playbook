# Too many alerts: define SLOs and fix alert fatigue

> **Level:** Intermediate · **Topic:** SRE / reliability

---

## 🧩 Scenario

> The on-call team gets **200 alerts a week**. Most need no action, so people start ignoring them, and last week a real outage was missed. How do you fix the alerting, and how do SLOs help?

---

## 📖 Key terms

| Term | In simple words | Example |
|---|---|---|
| **SLI** (Service Level Indicator) | A measurement of user experience | % of requests that succeed; % of requests faster than 300ms |
| **SLO** (Service Level Objective) | The target for an SLI | 99.9% of requests succeed over 28 days |
| **SLA** (Service Level Agreement) | A **contract** with customers, with penalties | "99.5% uptime or you get credits" (usually looser than the SLO) |
| **Error budget** | How much failure the SLO allows | 99.9% → 0.1% of requests can fail ≈ **40 minutes** of full downtime per month |
| **Burn rate** | How fast you're using up the error budget | Burn rate 1 = budget used up exactly at the end of the period |
| **Alert fatigue** | So many alerts that people stop paying attention |

---

## 🧠 Why there are so many useless alerts

Most noisy alerts watch **causes**, not **symptoms**:

| ❌ Cause-based (noisy) | ✅ Symptom-based (meaningful) |
|---|---|
| CPU > 80% | Users are getting errors |
| One pod restarted | Requests are slow for users |
| Disk 70% full | Checkout success rate dropped |

CPU at 85% with users perfectly happy is **not** an emergency. Users failing to pay **is**, even if CPU is at 20%.

---

## 🛠️ Step-by-step

### Step 1 — Audit the current alerts

Export last month's alerts and, for each one, ask:

| Question | If "no" |
|---|---|
| Did someone have to **act** on it? | Delete it, or turn it into a dashboard/ticket |
| Did it need action **right now** (night-time)? | Make it a **ticket** or a daytime notification, not a page |
| Was it **unique**? | Group/deduplicate it |
| Is there a **runbook**? | Write one, or remove the alert |

Teams often remove **50–80%** of alerts in this step.

### Step 2 — Define SLIs and SLOs for each important service

Pick what users care about:

```
Service: checkout-api

SLI 1 (availability): successful requests / valid requests
SLO 1: 99.9% over 28 days

SLI 2 (latency): requests faster than 400ms / all requests
SLO 2: 99% over 28 days
```

**Prometheus example (availability SLI):**

```promql
sum(rate(http_requests_total{job="checkout",code!~"5.."}[5m]))
/
sum(rate(http_requests_total{job="checkout"}[5m]))
```

### Step 3 — Alert on error-budget burn rate

Instead of *"error rate > 1%"*, alert when you're burning the budget **too fast**:

| Alert | Condition | Meaning | Action |
|---|---|---|---|
| 🔴 **Fast burn** | Burn rate > 14.4 over 1h (and over 5m) | Would use **2% of the month's budget in 1 hour** | **Page** on-call |
| 🟠 **Slow burn** | Burn rate > 1 over 3 days (and over 6h) | Steady leak that will use up the budget | **Ticket**, fix this week |

**Example rule (fast burn, 99.9% SLO):**

```yaml
- alert: CheckoutErrorBudgetFastBurn
  expr: |
    (
      sum(rate(http_requests_total{job="checkout",code=~"5.."}[1h]))
      / sum(rate(http_requests_total{job="checkout"}[1h]))
    ) > (14.4 * 0.001)
    and
    (
      sum(rate(http_requests_total{job="checkout",code=~"5.."}[5m]))
      / sum(rate(http_requests_total{job="checkout"}[5m]))
    ) > (14.4 * 0.001)
  for: 2m
  labels:
    severity: page
  annotations:
    summary: "Checkout is burning its error budget fast"
    runbook_url: "https://wiki.example.com/runbooks/checkout-errors"
```

> The short window (5m) makes the alert **stop** quickly once the problem is fixed. Tools like **Sloth** or **Pyrra** generate these rules for you.

### Step 4 — Keep cause-based alerts only where they predict real trouble

Some cause alerts are still useful as **tickets**, because they warn **before** users are affected:
- Disk will be full in **4 hours** (based on trend: `predict_linear`).
- Certificate expires in **14 days**.
- Backups failed.

### Step 5 — Reduce noise in Alertmanager

- **Group** related alerts (`group_by: [alertname, service]`), so one incident = one notification.
- Use **inhibition**: hide "service down" alerts while "cluster unreachable" fires.
- Add `for: 5m` so short blips don't page.

### Step 6 — Use the error budget to make decisions

- **Budget left** → the team can ship features and take reasonable risks.
- **Budget used up** → focus on reliability work before new features.

This turns "reliability vs speed" arguments into a **data-driven** agreement.

---

## 📊 Track the health of on-call

- Pages per week (goal: a few, all actionable).
- % of alerts that led to action.
- Night-time pages.

Review these monthly and keep tuning.

---

### 🔗 Related
- [Prometheus shows the alert firing, but nobody was notified](05-alert-firing-no-notification.md)
- [All dashboards are green, but users complain](02-dashboards-green-users-complain.md)
