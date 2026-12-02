# Controlling who can deploy to production

> **Level:** Intermediate · **Topic:** CI/CD governance

---

## 🧩 Scenario

> An auditor asks: *"How do you stop a developer from pushing untested code directly to production? Who approved last Tuesday's release?"* Today, anyone with repo access can trigger the production deploy job. How do you put proper controls in place without slowing everyone down?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Branch protection** | Rules on important branches (e.g., `main`): no direct pushes, PR reviews required, checks must pass. |
| **Protected environment** | A deploy target (e.g., `production`) that needs **approval** and/or only allows certain branches. |
| **Separation of duties** | The person who writes the change isn't the only one who approves it. |
| **Audit trail** | A record of who changed what, who approved it, and when. |

---

## 🛠️ Step-by-step controls

### 1️⃣ Protect the main branch

On GitHub (*Settings → Branches/Rulesets*), GitLab (*Protected branches*), Azure Repos (*Branch policies*):

- ✅ Require a pull request before merging
- ✅ Require at least **1–2 approvals** (and **CODEOWNERS** review for sensitive paths)
- ✅ Require status checks to pass (build, tests, security scans)
- ✅ Block force pushes and branch deletion
- ✅ Apply rules to admins too

**CODEOWNERS example:**

```
# .github/CODEOWNERS
/infra/          @acme/platform-team
/.github/workflows/  @acme/platform-team
/payments/       @acme/payments-leads
```

Now changes to the pipeline itself or to infrastructure need the platform team's review.

### 2️⃣ Make production a protected environment

**GitHub Actions:**

```yaml
jobs:
  deploy-prod:
    runs-on: ubuntu-latest
    environment: production        # approval rules attached to this environment
    if: github.ref == 'refs/heads/main'
    steps:
      - run: ./deploy.sh prod
```

In *Settings → Environments → production*:
- **Required reviewers** (e.g., release managers)
- **Deployment branches:** only `main`
- **Prevent self-review** (the person who triggered it can't approve it)
- **Environment secrets**: production credentials are only available to jobs that passed approval

GitLab: *Protected environments* with approval rules. Azure DevOps: *Environments → Approvals and checks*.

### 3️⃣ Only the pipeline can change production

- Production cloud credentials belong **only** to the pipeline's identity (OIDC role limited to `environment:production`).
- Humans get **read-only** access to production, plus an audited **break-glass** role for emergencies.

### 4️⃣ Keep the audit trail

| Question | Where the answer lives |
|---|---|
| Who wrote the change? | Git commit + PR |
| Who reviewed it? | PR approvals |
| Who approved the deployment? | Environment approval log |
| What exactly was deployed? | Pipeline run → image digest / commit SHA |
| What changed in the cloud? | CloudTrail / Activity Log / audit logs |

Retain pipeline logs and deployment history according to your compliance requirements (e.g., 1 year).

---

## ⚖️ Keep it fast

Controls shouldn't turn every release into a meeting:

| Risk | Control level |
|---|---|
| Low-risk change (docs, small fix, behind a feature flag) | PR review + automated checks + **auto-deploy** |
| Normal change | PR review + checks + one-click approval |
| High-risk change (database, auth, payments) | Extra reviewers, change ticket, deploy window |

**Automated checks give the most protection for the least effort.** Approvals should confirm *timing and business readiness*, not re-review code.

---

## 🛡️ Good habits

- Review who has **admin** rights on repositories and CI regularly.
- Pin and review changes to **pipeline files** themselves (they're as powerful as production access).
- Alert on deployments that **bypass** the pipeline (e.g., cloud changes made by humans in production).

---

### 🔗 Related
- [Giving a pipeline cloud access without secret keys](05-cloud-credentials-oidc.md)
- [Design a secure CI/CD pipeline](../devsecops/01-secure-pipeline-design.md)
