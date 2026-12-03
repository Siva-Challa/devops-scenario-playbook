# Teams adopted DevOps tools, but delivery didn't improve

> **Level:** Advanced · **Topic:** DevOps transformation

---

## 🧩 Scenario

> Over the last year your company bought and rolled out **Kubernetes, Terraform, Jenkins, Argo CD and Datadog**. Yet releases are still monthly, incidents are just as frequent, and teams are frustrated. Leadership asks: *"We spent all this money on DevOps. Why isn't it working?"*

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **DevOps** | A way of working where development and operations share responsibility for delivering and running software, supported by automation. Not a set of tools. |
| **Bottleneck / constraint** | The slowest step in a process. Improving anything else won't speed things up. |
| **Hand-off** | Work passed from one team to another, usually with waiting time. |
| **"You build it, you run it"** | The team that builds a service also operates it (with platform support). |

> 💡 Tools **enable** better ways of working, but they don't **create** them. A monthly release process on Kubernetes is still a monthly release process.

---

## 🛠️ Step-by-step diagnosis

### Step 1 — Measure the flow, not the tools

Pick a few recent changes and trace them from idea to production:

```
Code done ── 2 days ──► PR review ── 5 days waiting ──► Merge
   ── 9 days waiting for the release train ──► QA team tests ── 4 days ──►
   CAB approval ── 3 days waiting ──► Ops team deploys ──► Production
Total: ~23 days. Actual work: ~3 days.
```

Most time is **waiting**, which tools don't fix.

### Step 2 — Look for the usual non-tool problems

| Problem | Symptom |
|---|---|
| **Big batches / release trains** | Many changes released together → risky, slow, hard to debug |
| **Hand-offs between silos** | Dev → QA → Ops → Security, each with its own queue |
| **Manual approvals for everything** | Change advisory board for every small change |
| **Low trust in automation** | Pipelines exist, but people still test and deploy manually "to be safe" |
| **Tests are slow/flaky** | Teams can't rely on CI, so they don't deploy often |
| **No ownership of production** | Developers don't see production issues; ops can't change code |
| **Conflicting incentives** | Dev rewarded for features, ops for stability |
| **Tools introduced without training/standards** | Every team uses them differently; nobody's an expert |

### Step 3 — Use data to find the real constraint

Measure the **DORA metrics** per team and ask teams directly (short surveys, retrospectives). The constraint is often:
- the **approval process**,
- **testing** (manual, slow, flaky),
- **environment availability**,
- or **architecture** (a tightly coupled monolith forcing coordinated releases).

---

## 🛠️ What to change

| Constraint | Change |
|---|---|
| Release trains | Smaller, independent releases; **trunk-based development** + feature flags |
| Manual QA hand-off | Automated tests in the pipeline; QA engineers help teams write them |
| CAB for every change | **Risk-based** change process: standard changes are pre-approved when the pipeline passes; CAB only for high-risk changes |
| Ops deploys for devs | Self-service deployments through the pipeline; **teams own their services** with a platform team supporting them |
| No production feedback | Teams get their own dashboards, alerts and on-call |
| Inconsistent tool use | A **paved road**: standard templates, docs, training, internal champions |
| Coupled architecture | Gradually decouple (APIs, contracts, strangler pattern) so teams can release independently |

---

## 📊 Show progress

| Metric | Before | 6 months later (goal) |
|---|---|---|
| Deployment frequency | Monthly | Weekly → daily |
| Lead time | 3–4 weeks | < 1 week |
| Change failure rate | 25% | < 15% |
| Time to restore | Hours | < 1 hour |

Share these regularly with leadership, linked to **business outcomes** (features reaching customers faster, fewer outages).

---

## 🧭 Key message for leadership

> *"The tools are a good foundation. The bottleneck is now in our process and team structure: waiting for approvals, hand-offs and big releases. If we change how we work (smaller releases, automated quality checks, teams owning their services), we'll get the return on the tool investment."*

---

### 🔗 Related
- [Your first 90 days as a senior DevOps engineer](01-first-90-days.md)
- [Security checks are slowing releases](../devsecops/08-security-slows-releases.md)
