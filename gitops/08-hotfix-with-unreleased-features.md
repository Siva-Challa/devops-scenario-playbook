# Shipping an urgent hotfix while unreleased features are on the main branch

> **Level:** Beginner → Intermediate · **Topic:** Git / release management

---

## 🧩 Scenario

> Version **2.4.0** is in production. Since then, three new features have been merged into the development branch, but they're **not ready** to release. Now a critical bug is found in production. How do you ship **only the fix**, without the unfinished features?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Release tag** | A Git tag marking exactly what was released, e.g., `v2.4.0`. |
| **Hotfix branch** | A branch created from the **released** code, for an urgent fix. |
| **Cherry-pick** | Copy one specific commit onto another branch. |
| **Feature flag** | Code that's merged but **turned off** until it's ready, so unfinished features don't block releases. |

---

## 🛠️ Option 1 — Hotfix branch from the release tag

```
main/develop:  ──●──●──●──●  (features A, B, C, not ready)
                ↑
           v2.4.0 (in production)
                └──● hotfix/2.4.1 ──► release v2.4.1
```

### Step 1 — Branch from the production version

```bash
git fetch --tags
git checkout -b hotfix/2.4.1 v2.4.0
```

### Step 2 — Fix, test and tag

```bash
# make the fix + add a test for the bug
git commit -am "fix: prevent duplicate charge on retry (#913)"
git push -u origin hotfix/2.4.1
```

Open a PR into the hotfix branch (or release branch), run the full pipeline, get a review, then tag:

```bash
git tag -a v2.4.1 -m "Hotfix: duplicate charge on retry"
git push origin v2.4.1
```

Deploy **v2.4.1** through the normal pipeline (same artifact promotion, faster approval).

### Step 3 — Bring the fix back to the main branch

Otherwise the bug **comes back** in the next release:

```bash
git checkout main
git cherry-pick <fix-commit-sha>
git push   # (via a PR)
```

> ⚠️ Forgetting this step is the most common hotfix mistake. Add it to the hotfix checklist.

---

## 🛠️ Option 2 — Trunk-based development with feature flags

If unfinished features are merged **behind feature flags** (switched off), `main` is **always releasable**:

```
main: ──●(A, flag off)──●(B, flag off)──●(fix)──► release v2.5.0
```

Fix on `main` and release normally. The unfinished features ship **switched off**, so users don't see them.

```python
if flags.is_enabled("new-checkout", user):
    return new_checkout(cart)
return old_checkout(cart)
```

This is the approach used by teams that deploy many times a day, because there's no special hotfix path.

---

## ⚖️ Which approach?

| Situation | Approach |
|---|---|
| Scheduled releases, release branches, mobile/on-prem software | **Hotfix branch from the tag**, then cherry-pick back |
| Continuous delivery, small frequent releases | **Fix on main** + feature flags |
| Unsure | Make sure every release is **tagged**: it makes Option 1 always possible |

---

## 🛡️ Good habits

- **Tag every release** with exactly what was deployed.
- Keep a written **hotfix checklist**: branch from the tag → fix + test → review → release → merge back.
- Deploy hotfixes through the **same pipeline** (fast-tracked approval, not skipped).

---

### 🔗 Related
- [Choosing a branching strategy](09-branching-strategy.md)
- [A bad release reached production](../cicd/01-bad-release-rollback.md)
