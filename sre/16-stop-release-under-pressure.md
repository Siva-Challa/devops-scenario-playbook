# Would you stop a production release under business pressure?

> **Level:** Intermediate → Advanced · **Topic:** SRE / release decisions

---

## 🧩 Scenario

> It's 3 p.m. A big release is planned for 6 p.m., and marketing has already announced the new feature. While checking the staging environment, you find a **configuration issue** that could cause payment failures in production. The product manager says *"we have to ship today"*. What do you do?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Risk** | Probability something goes wrong × how bad it would be. |
| **Go / no-go decision** | The final decision to release or not, made by the people accountable for it. |
| **Mitigation** | An action that makes the risk smaller (e.g., a feature flag, a canary). |
| **Error budget** | How much unreliability the service is allowed (from its SLO). Useful in risk discussions. |

---

## 🧠 Your role

You're usually **not** the one who decides alone. Your job is to make the risk **clear, quantified and visible**, offer **options**, and make sure the right person makes an **informed** decision, which is then written down.

> Neither *"No, absolutely not!"* nor *"OK, you're the boss"* is a good answer.

---

## 🛠️ Step-by-step

### Step 1 — Understand and size the risk quickly

| Question | Example answer |
|---|---|
| What exactly is wrong? | Payment provider timeout is set to 60s in the new config; it was 5s |
| What could happen? | If the provider slows down, checkout threads pile up → site-wide slowness |
| How likely is it? | The provider had slow periods 3 times last month |
| How bad would it be? | Lost orders during peak promo traffic, which could be significant revenue |
| Can we detect it fast? | Yes, latency alerts within ~5 minutes |
| Can we undo it fast? | Config change: ~10 minutes via the pipeline |

### Step 2 — Look for options between "ship" and "don't ship"

| Option | Risk | Business impact |
|---|---|---|
| **Fix now** (it's a one-line config change), re-test, ship on time | Low, if the fix is simple and tested | ✅ On time |
| **Ship behind a feature flag**, turn on gradually | Low; easy to switch off | ✅ On time, controlled |
| **Canary release** (5% of users first), watch payment metrics | Medium-low | ✅ Mostly on time |
| **Ship without the risky part** | Low | ⚠️ Partial feature |
| **Delay** (e.g., 1 day) | Lowest technical risk | ❌ Marketing impact |
| **Ship as-is** | Highest | ✅ On time, ❌ potential incident |

### Step 3 — Escalate with facts, not feelings

A short message to the decision-makers (product owner, engineering manager, release manager):

> *"Found a config issue in release 2.9: the payment timeout went from 5s to 60s. If the provider slows down (3× last month), checkout could fail site-wide during the promo. Options: (1) fix + retest by 5:30 p.m. and ship on time, my recommendation; (2) ship with the feature flag off and enable it gradually; (3) delay to tomorrow. Need a decision by 4:30 p.m."*

### Step 4 — Whatever is decided, make it safe and recorded

- Record the decision and who made it (ticket/release notes).
- If it ships: **rollback plan ready**, dashboards open, people on standby, alerts checked.
- If it's delayed: help communicate a new time, and fix properly.

### Step 5 — Learn from it

Why was this found **3 hours before release**? Add a check (config validation in CI, a staging test for timeouts) so it's caught earlier next time.

---

## 🧭 When should you push back hard?

Some risks aren't a business trade-off at all:
- **Data loss or corruption**
- **Security vulnerabilities** that expose customer data
- **Legal/compliance** violations

In these cases, escalate firmly to the appropriate leaders, and document your concerns clearly.

---

### 🔗 Related
- [Making a risky change in the middle of an incident](12-risky-change-during-incident.md)
- [Choosing a deployment strategy](../cicd/07-deployment-strategies.md)
