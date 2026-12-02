# The scanner reports hundreds of vulnerabilities and nobody fixes them

> **Level:** Intermediate · **Topic:** DevSecOps / vulnerability management

---

## 🧩 Scenario

> You added image and dependency scanning to the pipelines. The first report shows **400+ vulnerabilities** across your services. Developers ignore the reports because there are too many. How do you turn this into something useful?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **CVE** | A public ID for a known vulnerability, e.g., `CVE-2021-44228` (Log4Shell). |
| **CVSS** | A severity score from 0 to 10 (Critical ≥ 9). It says how **bad** a vulnerability *could* be, not whether it matters **for you**. |
| **EPSS** | A score estimating the **probability** a vulnerability will be exploited in the next 30 days. |
| **CISA KEV** | A list of vulnerabilities **known to be actively exploited** by attackers right now. |
| **Reachability** | Whether your code actually **uses** the vulnerable part of a library. |
| **Base image** | The `FROM` image your container is built on. It often brings most of the vulnerabilities. |

---

## 🧠 Why "400 vulnerabilities" isn't the real picture

Most findings usually come from:
- **Old base images** full of OS packages you don't use.
- Vulnerabilities with **no fix available yet**.
- Libraries that are present but **never loaded or reachable**.
- **Duplicates**: the same CVE counted in 20 images.

Your job is to find the **few that really matter** and fix those quickly.

---

## 🛠️ Step-by-step

### Step 1 — Fix the base images first (biggest win)

One base image update often removes **most** findings at once.

```bash
trivy image myrepo/shop:1.4 --severity HIGH,CRITICAL
```

```
Total: 212 (HIGH: 180, CRITICAL: 32)
  debian 11 packages: 195     ← from the base image
  app libraries:       17
```

Switch from an old/full base to a current **slim** or **distroless** image:

```dockerfile
FROM node:20-bookworm-slim     # instead of node:16 (full, end of life)
```

Re-scan: often **200 → 20**.

### Step 2 — Prioritise by real risk, not just CVSS

Rank findings using several signals:

| Priority | Criteria |
|---|---|
| 🔴 **Fix now (days)** | In **CISA KEV** (actively exploited) **or** high EPSS, **and** the service is **internet-facing** |
| 🟠 **Fix soon (weeks)** | Critical/High with a **fix available** |
| 🟡 **Plan** | Medium, or internal-only services |
| ⚪ **Accept / monitor** | No fix available, not reachable, or not exploitable in your setup. **Document why.** |

Useful flags:

```bash
trivy image --ignore-unfixed --severity CRITICAL,HIGH myrepo/shop:1.4   # only things you CAN fix
```

### Step 3 — Remove duplicates and assign owners

Feed all scanner results into one place, such as **DefectDojo**, **Dependency-Track**, GitHub Advanced Security or AWS Inspector, which:
- merges duplicates across images and repos,
- tracks each finding's status,
- assigns it to the **owning team** (based on repo or tags).

### Step 4 — Set fix-time targets (SLAs)

| Severity (after prioritising) | Fix within |
|---|---|
| Critical + exploited | 2–7 days |
| Critical | 15–30 days |
| High | 30–60 days |
| Medium/Low | Normal backlog |

Track the **time to fix**, not just the count.

### Step 5 — Block only new, fixable, serious issues

In the pipeline, fail the build **only** for new Critical/High findings **with a fix available**. Existing findings are handled through the backlog and SLAs. This stops things getting worse without blocking all work.

### Step 6 — Automate the fixing

- **Dependabot / Renovate** open PRs automatically with updated versions.
- Rebuild images **regularly** (e.g., weekly), even without code changes, to pick up OS patches.
- Use a **golden base image** maintained by the platform team, so every service benefits from one update.

### Step 7 — Record accepted risks properly

If you decide not to fix something, record **why** (not reachable, no fix, compensating control), **who** approved it, and a **review date**. For Trivy, use a `.trivyignore` file with comments.

---

## 📊 What success looks like

| Before | After |
|---|---|
| 400 findings, nobody owns them | 25 prioritised findings with owners and due dates |
| Same CVE reported 20 times | One finding, linked to all affected images |
| Builds blocked by old, unfixable issues | Only new, fixable criticals block |
| "Security slows us down" | Auto-fix PRs + golden images do most of the work |

---

### 🔗 Related
- [A critical zero-day is announced](04-critical-cve-zero-day.md)
- [Design a secure CI/CD pipeline](01-secure-pipeline-design.md)
