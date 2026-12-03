# Running a good postmortem after an incident

> **Level:** Beginner → Intermediate · **Topic:** SRE / incident management

---

## 🧩 Scenario

> Yesterday's 2-hour outage is over. Your manager asks you to **run the postmortem**. Previous postmortems turned into blame sessions, and their action items were never done. How do you run one that actually improves things?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Postmortem / incident review** | A written analysis of an incident: what happened, why, and what to change. |
| **Blameless** | Focus on **systems and processes**, not on punishing people. People make mistakes; good systems make them hard to make and easy to recover from. |
| **Root cause / contributing factors** | Usually there's no single cause, but several conditions that together allowed the incident. |
| **Action item** | A concrete improvement with an **owner** and a **due date**. |
| **5 Whys** | Asking "why?" repeatedly to get past the obvious first answer. |

---

## 🛠️ Step-by-step

### Step 1 — Collect facts quickly (within 1–3 days)

Gather from chat channels, dashboards, alerts, deployment history and logs. Build a **timeline** in UTC:

| Time (UTC) | Event |
|---|---|
| 09:42 | Deployment v2.8.0 of `orders-api` started |
| 09:47 | Error rate rises to 12% |
| 10:05 | First alert fires (18 minutes after impact started ⚠️) |
| 10:12 | On-call acknowledges, opens incident channel |
| 10:40 | Rollback attempted; fails (DB migration not backward compatible) |
| 11:35 | Forward fix deployed; error rate back to normal |
| 11:50 | Incident closed |

### Step 2 — Describe the impact

- Duration, % of users affected, failed orders, revenue impact, SLO error budget used.
- Customer-facing communication sent?

### Step 3 — Analyse: why did it happen, and why wasn't it caught earlier?

Use **"5 Whys"** or a contributing-factors list:

```
Why did orders fail?        → The new code queried a column that the migration renamed.
Why did rollback fail?      → The migration was not backward compatible.
Why wasn't it caught?       → Staging data didn't include the affected order type.
Why was detection slow?     → The alert used a 15-minute window on average error rate.
Why did the fix take 90 min?→ No runbook for failed migrations; the DB expert was offline.
```

Look at **four areas**: the trigger, **detection**, **response**, and **recovery**.

### Step 4 — Write action items that matter

| ❌ Weak | ✅ Strong |
|---|---|
| "Be more careful with migrations" | "Add a CI check that rejects column renames/drops without an expand-contract plan. Owner: A. Due: 15 Jan" |
| "Improve monitoring" | "Add an SLO burn-rate alert for checkout (fast burn 1h/5m). Owner: B. Due: 20 Dec" |
| "Document things" | "Write a runbook for failed DB migrations, tested in a game day. Owner: C. Due: 31 Jan" |

Prioritise a **few high-impact** items over a long wish list. Track them in your normal ticket system.

### Step 5 — Hold the review meeting (45–60 minutes)

- Invite the responders plus owners of affected systems.
- The facilitator keeps it **blameless**: ask *"what made this possible?"*, not *"who did this?"*
- Agree on action items, owners and dates.

### Step 6 — Share and follow up

- Publish the postmortem widely (others learn from it).
- Review action item progress in a weekly ops meeting until they're done.
- Look across postmortems for **patterns** every quarter.

---

## 📄 A simple template

```markdown
# Incident: <title>   (Severity: SEV-2)
## Summary            (3–4 sentences)
## Impact             (who, how long, how much)
## Timeline           (UTC)
## Root cause and contributing factors
## What went well
## What didn't go well
## Where we got lucky
## Action items       (owner, due date, ticket link)
```

---

### 🔗 Related
- [3 a.m. page: high latency and 5xx errors](01-high-latency-5xx-incident.md)
- [Behavioural: you caused a production outage](17-you-caused-an-outage.md)
