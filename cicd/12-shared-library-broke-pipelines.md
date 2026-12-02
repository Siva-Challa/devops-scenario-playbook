# A shared pipeline library change broke 30 pipelines

> **Level:** Intermediate · **Topic:** CI/CD platform engineering

---

## 🧩 Scenario

> The platform team updated the **Jenkins Shared Library** (or a shared GitHub Actions reusable workflow / GitLab CI template) that all teams use. Within an hour, **30 pipelines across 10 teams** are failing. How do you recover quickly, and how do you make shared pipeline code safe to change?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Jenkins Shared Library** | Common Groovy code (steps like `buildDockerImage()`, `deployToK8s()`) that many Jenkinsfiles load. |
| **Reusable workflow / CI template** | The GitHub Actions / GitLab CI equivalent: a shared pipeline definition. |
| **Floating reference** | Using `@main` or `latest`, so every pipeline instantly gets **every** change. |
| **Pinned version** | Using a fixed version (`@v2.3.1`), so pipelines only change when **you** decide. |
| **Semantic versioning** | `MAJOR.MINOR.PATCH`: a major bump means breaking changes. |

---

## 🛠️ Step-by-step recovery

### Step 1 — Roll back the library

```bash
git revert <bad-commit-sha>
git push origin main
```

Because every pipeline uses `@main`, the revert fixes them all at once. Re-run the failed pipelines.

### Step 2 — Tell the teams

A short message in the engineering channel: what broke, that it's fixed, and that failed builds should be re-run.

### Step 3 — Understand what broke

Typical breaking changes:
- A function **renamed** or its **parameters changed** (`deploy(env)` → `deploy(env, region)`).
- A new **required** setting with no default.
- A different **tool version** (e.g., the library now uses a newer Helm with different flags).
- A step that only works for **some** project types (Maven vs Gradle).

---

## ✅ Making shared pipeline code safe

### 1. Version the library and let teams pin it

**Jenkins:**

```groovy
@Library('acme-pipeline-lib@v2.3.1') _
```

**GitHub Actions:**

```yaml
jobs:
  build:
    uses: acme/pipeline-templates/.github/workflows/build.yml@v2.3.1
```

**GitLab:**

```yaml
include:
  - project: acme/ci-templates
    ref: v2.3.1
    file: /templates/build.yml
```

Release with **semantic versioning** and a **changelog**:
- `v2.3.1 → v2.3.2`: bug fix, safe.
- `v2.3 → v2.4`: new optional features, safe.
- `v2 → v3`: **breaking**: teams upgrade deliberately, following a migration note.

### 2. Keep backward compatibility

```groovy
// vars/deploy.groovy: add new parameters with defaults, don't break old callers
def call(Map args = [:]) {
  def env    = args.env    ?: error("env is required")
  def region = args.region ?: 'ap-southeast-2'     // new, optional
  // ...
}
```

Deprecate old things with a **warning** for a few releases before removing them.

### 3. Test the library itself

- **Unit tests** for Groovy steps (JenkinsPipelineUnit) or for scripts used by workflows.
- A set of **sample projects** (Java, Node, Python…) that run the library on every PR to it.

### 4. Roll out gradually (canary)

```
New version v2.4.0
  → used by the platform team's own pipelines (1 day)
  → a few volunteer teams (2–3 days)
  → everyone (Renovate/Dependabot opens PRs to bump the version)
```

**Renovate** can open PRs in every repo when a new version is released, so upgrades are visible, tested and easy to merge.

---

## 🛡️ Good habits

- Treat pipeline code like **product code**: reviews, tests, releases, changelog.
- Have an **owner** (usually a platform team) and a support channel.
- Track which teams are on which version, so old versions can be retired.

---

### 🔗 Related
- [Jenkins jobs stuck or failing on one agent](11-jenkins-jobs-stuck-or-one-agent-fails.md)
- [Pipeline was green yesterday, red today](03-green-yesterday-red-today.md)
