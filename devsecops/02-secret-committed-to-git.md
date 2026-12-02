# A developer committed a secret to Git

> **Level:** Beginner → Intermediate · **Topic:** DevSecOps / secrets management

---

## 🧩 Scenario

> A developer pushed a commit containing a **database password and an API key** in a config file. They noticed an hour later and deleted the file in a new commit. Is the problem solved? If not, what should you do?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Git history** | Git keeps **every version of every file** ever committed. Deleting a file in a new commit doesn't remove it from older commits. |
| **Rotation** | Replacing a secret with a new one and disabling the old one. |
| **Rewriting history** | Changing past commits so a file disappears from history (`git filter-repo`, BFG). |
| **Secret manager** | A safe place for secrets: Vault, AWS Secrets Manager, Azure Key Vault, GCP Secret Manager. |

> ❗ **No, the problem isn't solved.** The secret is still in the Git history, and anyone who cloned or forked the repo (or any CI system that checked it out) has a copy.

---

## 🛠️ Step-by-step response

### Step 1 — Rotate the secrets first

This is the **most important step**. Even if you clean the history perfectly, you can't know who already copied it.

| Secret | Action |
|---|---|
| Database password | Change the password; update the apps (ideally via a secret manager) |
| API key (Stripe, SendGrid, GitHub…) | Revoke it in the provider's dashboard; create a new one |
| Cloud access key | Deactivate and delete it (see [Leaked AWS access key](../aws/05-leaked-access-key.md)) |

### Step 2 — Check whether it was misused

Look at the provider's logs (database logins, API usage, cloud audit logs) since the time of the commit.

### Step 3 — Remove it from the Git history (optional but recommended)

Once the secret is rotated, it's harmless. Cleaning history removes clutter and stops scanners alerting again.

```bash
# Use a fresh mirror clone
git clone --mirror git@github.com:acme/shop.git
cd shop.git

# Remove the file from ALL history
git filter-repo --path config/prod.env --invert-paths

# Or replace specific strings everywhere
echo 'Pr0d-P@ssw0rd!==>***REMOVED***' > replacements.txt
git filter-repo --replace-text replacements.txt

git push --force --mirror
```

⚠️ Rewriting history changes commit IDs. **Coordinate with the team**: everyone must re-clone or reset their local copies. Open PRs may need to be recreated. On GitHub, you may also need to contact support to clear cached views of old commits.

### Step 4 — Move the secret to the right place

Code should **reference** secrets, not **contain** them:

```yaml
# Kubernetes: the app reads the secret from the environment
env:
  - name: DB_PASSWORD
    valueFrom:
      secretKeyRef:
        name: shop-db
        key: password
```

The Kubernetes Secret itself is created from a secret manager (e.g., **External Secrets Operator**), not stored in Git.

For local development, use a `.env` file that's in **`.gitignore`**, plus a committed `.env.example` with placeholder values:

```
# .env.example
DB_HOST=localhost
DB_PASSWORD=changeme
```

---

## 🛡️ Prevention: catch it before it reaches Git

### 1. Pre-commit hook (on the developer's laptop)

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.21.2
    hooks:
      - id: gitleaks
```

```bash
pip install pre-commit
pre-commit install
```

Now a commit with a secret is **stopped** before it's created.

### 2. Server-side protection

- **GitHub push protection** / GitLab secret push protection: blocks pushes containing known secret formats.
- Secret scanning in the **CI pipeline** (gitleaks/trufflehog) as a second net.

### 3. Good repo hygiene

```
# .gitignore
.env
*.pem
*.key
*.tfvars
credentials*
```

### 4. Prefer secrets that don't exist

The best secret is **no secret**: IAM roles, managed identities and OIDC federation mean there's no password to leak.

---

### 🔗 Related
- [A secret was found inside a Docker image](../docker/04-secret-baked-into-image.md)
- [An AWS access key was leaked publicly](../aws/05-leaked-access-key.md)
