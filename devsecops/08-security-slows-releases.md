# Security checks are slowing releases, and developers are unhappy

> **Level:** Intermediate · **Topic:** DevSecOps culture and process

---

## 🧩 Scenario

> After adding security scans and a manual security review to the release process, lead time went from **2 days to 2 weeks**. Developers complain, try to work around the checks, and the security team feels ignored. How do you make security effective **without** killing delivery speed?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Gate** | A step that **blocks** progress until something passes or is approved. |
| **Guardrail** | An automated control that keeps people on a safe path **without** stopping them for manual approval. |
| **Shift left** | Finding problems **earlier** (in the IDE or PR) when they're cheaper and faster to fix. |
| **Paved road / golden path** | A secure, ready-made way of doing things that's also the **easiest** way. |
| **Security champion** | A developer in each team who has extra security knowledge and is the first contact for security questions. |

---

## 🛠️ Step-by-step

### Step 1 — Measure where the time actually goes

Break the release process down:

| Step | Time |
|---|---|
| Code review | 1 day |
| Security scans in CI | 25 min ⚠️ |
| Waiting for **manual security review** | **8 days** ⚠️ |
| Fixing findings | 2 days |
| Deployment | 1 hour |

In this example, most of the delay is **waiting for a person**, not the scans.

### Step 2 — Replace manual reviews with automation where possible

| Manual today | Automated alternative |
|---|---|
| Security reviews every release | Automated SAST/SCA/IaC/image scans on **every PR**; manual review only for **high-risk changes** |
| Checking configs by hand | **Policy as code** (OPA, Kyverno, Azure Policy, SCPs) |
| Approving dependencies one by one | SCA + licence policy + auto-update PRs |
| Penetration test before every release | Regular pen tests (e.g., quarterly) + **DAST** in staging pipelines |

### Step 3 — Risk-based gates (not "block on everything")

| Finding | Action |
|---|---|
| Secret in code | **Block** |
| Critical/High, exploitable, fix available, in new code | **Block** |
| Critical/High, no fix available | **Warn** + ticket with an SLA |
| Medium/Low | Report; fix in normal work |
| False positive | Easy, documented suppression (reviewed periodically) |

### Step 4 — Make fixes easy

- **Auto-fix PRs** for dependencies (Dependabot/Renovate).
- **Secure base images** and **pipeline templates** maintained by the platform/security team. Teams get fixes by bumping one version.
- Scanner results **in the PR**, with clear "how to fix" guidance, not in a separate portal nobody opens.
- IDE plugins (e.g., Snyk, SonarLint, Semgrep) so developers see issues **while coding**.

### Step 5 — Define when a human review IS needed

Write it down, so it's predictable. For example:
- New **authentication/authorisation** flows
- Handling **payment or personal data** in new ways
- New **internet-facing** services
- Changes to **encryption**, IAM or network boundaries

Everything else flows through automated checks.

### Step 6 — Build relationships

- **Security champions** in each team.
- Security engineers join **design reviews early**, not at the end.
- Celebrate fixes, not just report findings.

---

## 📊 Measure both speed and security

| Metric | Goal |
|---|---|
| Lead time for changes | Back to days, not weeks |
| Time to fix critical vulnerabilities | Within the SLA (e.g., < 7 days) |
| % of releases needing a manual review | Small, and only high-risk |
| Open critical findings | Trending down |

When both speed **and** security metrics improve, the approach is working.

---

### 🔗 Related
- [Design a secure CI/CD pipeline](01-secure-pipeline-design.md)
- [Hundreds of vulnerabilities and nobody fixes them](03-too-many-vulnerabilities.md)
