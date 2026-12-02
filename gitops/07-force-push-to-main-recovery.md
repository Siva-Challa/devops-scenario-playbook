# Someone force-pushed over the main branch

> **Level:** Beginner → Intermediate · **Topic:** Git

---

## 🧩 Scenario

> A developer ran `git push --force` to `main` from an old local copy. A day's worth of other people's commits **disappeared** from the branch. How do you get them back, and how do you stop it happening again?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Force push** | Overwrites the remote branch with your local version, **discarding** remote commits you don't have. |
| **reflog** | Git's local diary of where branches and `HEAD` pointed recently. Lets you find "lost" commits. |
| **Commit SHA** | The unique ID of a commit (e.g., `3f9a2c1`). If you know it, you can usually get the commit back. |
| **Branch protection** | Server-side rules that block force pushes and require PRs. |

> 💡 Commits are rarely truly lost right away. Git keeps unreferenced commits for a while (usually weeks) before cleaning them up.

---

## 🛠️ Step-by-step recovery

### Step 1 — Stop more damage

Tell the team: *"Don't push to `main` or pull from it until we've fixed it."* Anyone who pulls now gets the broken history.

### Step 2 — Find the last good commit SHA

**Option A — Someone has an up-to-date local copy** (fastest)

Anyone who pulled `main` **before** the force push still has the good history:

```bash
git log origin/main --oneline -5      # on their machine, BEFORE fetching again
# a8c4e21 Merge PR #482: add refund API     ← the latest good commit
```

**Option B — The reflog on the machine that did the force push**

```bash
git reflog show origin/main
# 1b2c3d4 refs/remotes/origin/main@{0}: update by push (forced)
# a8c4e21 refs/remotes/origin/main@{1}: fetch: fast-forward     ← before the force push
```

**Option C — The Git hosting platform**
- **GitHub:** the repository **Activity** view (*Insights / Activity*, or the branch's activity log) shows force pushes with the **before** and **after** SHAs. The API (`/repos/{owner}/{repo}/activity`, or the events API) shows them too.
- **GitLab:** the project's **Activity** page and push events show the previous SHA.
- **CI history:** the last pipeline that ran on `main` shows the commit SHA it built.
- **Open PRs:** merged PRs reference their merge commits.

### Step 3 — Check the good commit contains everything

```bash
git fetch origin a8c4e21           # works on most platforms if the SHA is known
git log a8c4e21 --oneline -20
```

### Step 4 — Restore the branch

If the force push only **removed** commits (nothing new to keep):

```bash
git push origin a8c4e21:refs/heads/main --force-with-lease
```

If the force push **also** contained new work you want to keep, restore first, then cherry-pick the new commits on top:

```bash
git checkout -b restore-main a8c4e21
git cherry-pick 1b2c3d4            # the new commit(s) from the force push
git push origin restore-main:main --force-with-lease
```

(You'll need branch protection temporarily relaxed for an admin, or do it through a PR if possible.)

### Step 5 — Tell everyone to resync

```bash
git fetch origin
git checkout main
git reset --hard origin/main       # only if they have no local unpushed work on main
```

---

## 🛡️ Prevention

| Control | Where |
|---|---|
| **Block force pushes** on `main` and release branches | GitHub rulesets/branch protection, GitLab protected branches, Azure Repos policies |
| **Require pull requests** for `main` | Same place |
| **Apply rules to admins too** | No exceptions without a deliberate change |
| Use `--force-with-lease` instead of `--force` on your own branches | It refuses to overwrite commits you haven't seen |
| Regular **mirror/backup** of important repos | A separate copy if the worst happens |

---

### 🔗 Related
- [Choosing a branching strategy](09-branching-strategy.md)
- [Shipping a hotfix while develop has unreleased features](08-hotfix-with-unreleased-features.md)
