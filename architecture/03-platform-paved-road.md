# Building a paved road (internal platform) for many teams

> **Level:** Advanced · **Topic:** Platform engineering

---

## 🧩 Scenario

> Twenty product teams each built their own pipelines, Terraform, Dockerfiles and monitoring. Everything is different, security fixes take months to roll out, and new engineers take weeks to deploy their first change. You're asked to create **enterprise-wide standards**, without becoming a bottleneck that blocks teams. How?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Platform engineering** | A team that builds **internal products** (pipelines, infrastructure modules, runtime platforms) that other teams use. |
| **Paved road / golden path** | The recommended, supported way to build, deploy and run a service. Easy and safe by default. |
| **Self-service** | Teams can get what they need (a new service, database, environment) **without** opening a ticket and waiting. |
| **Internal developer portal (IDP)** | A website where developers find services, docs, templates and ownership (e.g., **Backstage**, Port). |
| **Platform as a product** | Treat the platform like a product: users (developers), feedback, roadmap, documentation. |

---

## 🧭 What a paved road usually contains

| Layer | Standard component |
|---|---|
| **Service templates** | "Create a new service" with repo, Dockerfile, CI/CD, Helm chart/manifests, dashboards, alerts |
| **CI/CD** | Reusable pipeline templates: build, test, scan, sign, deploy, rollback |
| **Infrastructure** | Versioned Terraform modules (network, databases, queues, buckets) with secure defaults |
| **Runtime** | A shared Kubernetes platform (or ECS/Cloud Run) with ingress, certificates, secrets, autoscaling |
| **Observability** | Logging, metrics, tracing set up automatically; standard dashboards and SLO templates |
| **Security** | Built-in scanning, policies, secrets management, identity |
| **Docs & support** | Getting-started guides, examples, a support channel, office hours |

---

## 🛠️ Step-by-step

### Step 1 — Talk to the users (developers)

Find the biggest pains: *"What takes you longest? Where do you get stuck? What do you copy from other teams?"* Measure **time to first deploy** for a new service and **time to onboard** a new engineer.

### Step 2 — Start with the most valuable, thinnest slice

Example first version:
1. A **service template** (one language the most teams use).
2. A **reusable CI/CD pipeline**.
3. Deployment to a **standard runtime** with logging and basic alerts.

Build it **with** 1–2 pilot teams, not in isolation.

### Step 3 — Make it self-service

```
Developer opens the portal → "Create new service" → fills name/team/language
→ repo created from template, pipeline ready, namespace + permissions + dashboards created
→ first deploy to dev within minutes
```

Tools: **Backstage** software templates, Cookiecutter/Copier, GitHub repository templates, Terraform modules + Atlantis, Crossplane.

### Step 4 — Make it optional but attractive ("paved road, not a mandate")

- The paved road should be **easier** than building your own.
- Teams **can** step off it for good reasons, but then they own the extra work (security, support).
- A few things are **non-negotiable guardrails** (enforced by policy): security scanning, no public buckets, required tags, logging.

### Step 5 — Version and evolve it like a product

- **Versioned** templates and modules with changelogs.
- Automated update PRs to teams (Renovate) when the platform improves.
- **Roadmap** based on user feedback; regular demos.

### Step 6 — Measure adoption and impact

| Metric | Example goal |
|---|---|
| % of services on the paved road | 80% in 12 months |
| Time to first production deploy for a new service | From 3 weeks → 1 day |
| Time to roll out a security fix to all services | From months → days |
| Developer satisfaction (survey) | Improving each quarter |

---

## ⚠️ Common mistakes

| Mistake | Better |
|---|---|
| Building a huge platform before anyone uses it | Thin slice + pilot teams |
| Forcing adoption with mandates | Make it the easiest option |
| Ticket-based "platform" (teams wait for the platform team) | Self-service |
| No documentation or support | Treat docs and support as part of the product |
| One rigid template for every case | Sensible defaults + documented extension points |

---

### 🔗 Related
- [Designing GitOps for 20+ teams](../gitops/05-gitops-for-many-teams.md)
- [A shared pipeline library change broke 30 pipelines](../cicd/12-shared-library-broke-pipelines.md)
