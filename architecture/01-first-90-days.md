# Your first 90 days as a senior DevOps engineer in a low-maturity team

> **Level:** Advanced · **Topic:** DevOps leadership

---

## 🧩 Scenario

> You join a company as **Senior DevOps Engineer**. Deployments are manual and often fail, environments are all different, monitoring is patchy, cloud costs keep growing, and teams blame each other during incidents. Your manager asks: *"What's your plan for the first 90 days?"*

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **DORA metrics** | Four research-backed measures of delivery performance: **deployment frequency**, **lead time for changes**, **change failure rate**, **time to restore service**. |
| **Quick win** | A small improvement that delivers visible value fast and builds trust. |
| **Value stream** | Every step from "idea/code" to "running in production", including waiting time. |
| **Paved road** | The standard, easy, safe way to build and deploy. |

---

## 🧭 The plan in three phases

```
Days 1–30    LISTEN & MEASURE     → understand, build trust, baseline
Days 31–60   STANDARDISE          → fix the biggest bottleneck, first paved road
Days 61–90   SCALE & PROVE        → roll out, measure improvement, plan next steps
```

---

## 🛠️ Days 1–30: Listen and measure

**Learn the landscape:**
- Talk to developers, ops, security, product and support. Ask: *"What slows you down? What breaks? What scares you?"*
- **Shadow** a deployment and an on-call shift.
- Map the **value stream** for one important service: commit → build → test → approve → deploy → monitor. Note where work **waits**.

**Create a baseline (even rough numbers):**

| Metric | Today (example) |
|---|---|
| Deployment frequency | 2 per month |
| Lead time (commit → prod) | 3 weeks |
| Change failure rate | 30% |
| Time to restore | 6 hours |
| Monthly cloud cost | $85k, growing 8%/month |
| Top incident causes | Manual config errors, no rollback |

**Deliver 1–2 quick wins**, for example:
- Fix the flakiest pipeline or the most painful manual step.
- Add basic alerting for the service that has the most incidents.
- Turn off obviously idle cloud resources.

## 🛠️ Days 31–60: Standardise

Pick the **biggest bottleneck** (from the baseline) and attack it with a **pilot team**:

| Problem | First step |
|---|---|
| Manual, risky deployments | A standard **CI/CD pipeline template** (build once, promote, automated rollback) |
| Environments all different | **Infrastructure as Code** for new environments; same config structure for dev/staging/prod |
| Poor visibility | Standard **dashboards and alerts** (golden signals, SLOs for 1–2 key services) |
| Secrets everywhere | A **secrets manager** for the pilot service |
| Incidents with blame | A simple **incident process** + blameless postmortems |

Document it as a **paved road**: *"Here's how a service gets built, deployed and monitored."*

## 🛠️ Days 61–90: Scale and prove

- Roll the paved road out to **2–3 more teams**, improving it with their feedback.
- **Measure again** and show the change against the baseline:

| Metric | Day 1 | Day 90 |
|---|---|---|
| Deployment frequency (pilot teams) | 2/month | 3/week |
| Change failure rate | 30% | 12% |
| Time to restore | 6 h | 45 min |

- Present a **6–12 month roadmap**: more teams onboarded, platform improvements, cost governance, security automation.

---

## 🧭 Principles that make it work

| Principle | Why |
|---|---|
| **Listen before changing** | You'll miss important context otherwise, and lose trust |
| **Measure, then improve** | You can show real impact, not opinions |
| **Start with a willing pilot team** | Success stories spread better than mandates |
| **Automate the paved road, don't police it** | Teams adopt what's easier |
| **Fix culture alongside tools** | Blameless reviews, shared on-call, shared goals between dev and ops |

---

### 🔗 Related
- [Teams adopted DevOps tools, but delivery didn't improve](02-tools-adopted-no-improvement.md)
- [Building a paved road for many teams](03-platform-paved-road.md)
