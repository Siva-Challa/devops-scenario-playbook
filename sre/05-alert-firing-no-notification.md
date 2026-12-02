# Prometheus shows the alert firing, but nobody was notified

> **Level:** Intermediate · **Topic:** Monitoring / alerting

---

## 🧩 Scenario

> During an outage, you open Prometheus and see the alert `HighErrorRate` has been **firing for 40 minutes**. But the on-call engineer **never got a page**, and nothing arrived in Slack. Where did the alert get lost?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Prometheus** | Collects metrics and **evaluates alert rules**. When a rule is true, it sends the alert to Alertmanager. |
| **Alertmanager** | Receives alerts and decides **who gets notified and how** (routing, grouping, silencing). |
| **Receiver** | A destination: PagerDuty, Opsgenie, Slack, email, webhook. |
| **Route** | Rules that match alert **labels** (e.g., `severity=critical`) to a receiver. |
| **Silence** | A temporary mute for alerts matching certain labels (e.g., during maintenance). |
| **Inhibition** | A rule that hides some alerts while another, bigger alert is firing. |

---

## 🧭 The path an alert takes

```
Prometheus rule fires → Prometheus sends to Alertmanager → route matching →
grouping / waiting → (silenced? inhibited?) → receiver → PagerDuty/Slack → phone
```

Check each hop **in order** until you find where it stopped.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Is Prometheus sending to Alertmanager?

Prometheus UI → **Status → Runtime & Build Information** → *Alertmanagers*: is your Alertmanager listed?

Check the error metrics:

```promql
rate(prometheus_notifications_errors_total[5m])
prometheus_notifications_alertmanagers_discovered
```

If no Alertmanager is discovered, or there are errors, fix the `alerting:` section in `prometheus.yml` (wrong address, network policy, TLS).

### Step 2 — Does Alertmanager have the alert?

Alertmanager UI (`:9093`) or:

```bash
amtool alert query --alertmanager.url=http://alertmanager:9093
```

- **Alert present** → continue to Step 3.
- **Not present** → go back to Step 1.

### Step 3 — Is it silenced or inhibited?

```bash
amtool silence query --alertmanager.url=http://alertmanager:9093
```

A **silence** created for last weekend's maintenance and never removed is a very common cause. In the UI, the alert shows as *suppressed*.

Also check **inhibit rules**: a broad rule like *"if ClusterDown fires, hide all other alerts"* can hide alerts you need.

### Step 4 — Did it route to the right receiver?

Routes are matched **from top to bottom**, and the first match wins (unless `continue: true`):

```yaml
route:
  receiver: slack-general            # default
  routes:
    - matchers: [ team="payments" ]
      receiver: slack-payments       # ← matched first, stops here
    - matchers: [ severity="critical" ]
      receiver: pagerduty-oncall     # never reached for team=payments alerts!
```

Test which receiver an alert would go to:

```bash
amtool config routes test --config.file=alertmanager.yml severity=critical team=payments
# slack-payments
```

✅ Fix the order, or add `continue: true`, or match on both labels.

Also check the alert **labels** in the rule itself. A typo (`severity: Critical` vs `critical`) means the route never matches.

### Step 5 — Is it still waiting (grouping/timing)?

`group_wait`, `group_interval` and `repeat_interval` control timing. With very long values (e.g., `group_interval: 1h`), notifications can be delayed a lot.

### Step 6 — Did the receiver fail?

```bash
kubectl logs -n monitoring statefulset/alertmanager-main | grep -i -E "error|notify"
```

```
level=error component=dispatcher msg="Notify for alerts failed" integration=pagerduty
err="unexpected status code 400: Invalid Routing Key"
```

Common receiver problems: an **expired or wrong integration key**, a **rotated Slack webhook**, a proxy blocking outbound traffic, rate limiting.

Check this metric too:

```promql
rate(alertmanager_notifications_failed_total[5m])
```

---

## 🛡️ Prevention

### 1. A "dead man's switch" (watchdog alert)

An alert that is **always firing** on purpose:

```yaml
- alert: Watchdog
  expr: vector(1)
  labels:
    severity: none
```

Route it to a service like **Dead Man's Snitch**, **healthchecks.io**, or PagerDuty heartbeats. If the watchdog **stops** arriving, the alerting pipeline itself is broken, and **you get paged**.

### 2. Test the config in CI

```bash
amtool check-config alertmanager.yml
promtool check rules alerts/*.yml
amtool config routes test --config.file=alertmanager.yml severity=critical team=payments
```

### 3. Alert on the alerting system

Alerts on `alertmanager_notifications_failed_total` and `prometheus_notifications_errors_total`.

### 4. Expiring silences

Always set an **end time** on silences, with a comment explaining why.

### 5. Regular fire drills

Trigger a test alert monthly and check it reaches the on-call phone.

---

### 🔗 Related
- [Define SLOs and fix alert fatigue](06-slo-and-alert-fatigue.md)
- [3 a.m. page: high latency and 5xx errors](01-high-latency-5xx-incident.md)
