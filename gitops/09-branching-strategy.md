# Choosing a branching strategy: GitFlow vs trunk-based

> **Level:** Beginner → Intermediate · **Topic:** Git / delivery

---

## 🧩 Scenario

> Your team uses **GitFlow** (`develop`, `feature/*`, `release/*`, `hotfix/*`). Merges are painful, branches live for weeks, and releases happen once a month. Management wants to **deploy daily**. Which branching strategy should the team use?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **GitFlow** | A model with long-lived `develop` and `main`, plus feature, release and hotfix branches. |
| **Trunk-based development** | Everyone merges small changes into **one main branch** ("trunk") at least daily. |
| **GitHub Flow** | A simple trunk-based variant: short feature branch → PR → merge to `main` → deploy. |
| **Merge conflict** | Two branches changed the same lines; Git can't combine them automatically. |
| **Feature flag** | Turn unfinished code off in production, so it can be merged early. |

---

## 🧭 The models

### GitFlow

```
main     ──●────────────────●──────────●   (releases)
develop  ──●──●──●──●──●──●──●──●──●──●
feature/x     └──●──●──●──●──┘   (lives for weeks)
release/2.5               └──●──┘
```

| ✅ Pros | ❌ Cons |
|---|---|
| Clear structure for **scheduled, versioned** releases | Long-lived branches → big, painful merges |
| Supports several versions in parallel | Slow feedback; integration problems found late |
| | Doesn't fit continuous delivery |

### Trunk-based development (incl. GitHub Flow)

```
main  ──●──●──●──●──●──●──●──●──●──●   (always releasable, deploys often)
         └●┘ └●┘  └●●┘ └●┘            (short branches: hours to 1–2 days)
```

| ✅ Pros | ❌ Cons |
|---|---|
| Small changes, few conflicts | Needs **good automated tests** and CI |
| Fast feedback, easy to deploy daily | Unfinished work must be hidden (**feature flags**) |
| Simple: one main branch | Requires discipline: small PRs, quick reviews |

---

## 🛠️ Moving from GitFlow to trunk-based

### Step 1 — Make CI trustworthy first

Fast pipelines (under ~10 minutes) and reliable tests. Trunk-based development **depends** on them.

### Step 2 — Keep branches short

Rule of thumb: **merge within 1–2 days**. Break big features into small, safe steps.

### Step 3 — Introduce feature flags

Merge unfinished features **switched off**:

```javascript
if (flags.isEnabled('new-search', user)) {
  return newSearch(query);
}
return oldSearch(query);
```

Tools: LaunchDarkly, Unleash, Flagsmith, OpenFeature, or simple config flags to start with. Remove old flags once features are fully released.

### Step 4 — Protect `main`

- Required PR review + passing checks.
- **Merge queue** (GitHub / GitLab merge trains) so `main` stays green when many PRs merge.

### Step 5 — Deploy from `main` automatically

`main` → build → deploy to staging → automated tests → production (with canary / approval as needed).

### Step 6 — Handle releases and hotfixes

- Tag every release from `main`.
- Need to patch an old version? Create a short **release branch from the tag** only when needed (see [Hotfix with unreleased features](08-hotfix-with-unreleased-features.md)).

---

## 🧭 Which one should you choose?

| Situation | Recommended |
|---|---|
| Web/SaaS product, wants frequent deploys | **Trunk-based / GitHub Flow** + feature flags |
| Mobile apps, on-prem software, several supported versions | **Release branches** (a lighter GitFlow) |
| Regulated environment with scheduled releases | Trunk-based development + release tags + approvals is still possible and simpler than full GitFlow |

For the team in our scenario (wants daily deploys): **trunk-based development**, introduced step by step.

---

### 🔗 Related
- [Shipping a hotfix while unreleased features are on main](08-hotfix-with-unreleased-features.md)
- [Choosing a deployment strategy](../cicd/07-deployment-strategies.md)
