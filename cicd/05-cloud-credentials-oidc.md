# Giving a pipeline cloud access without storing secret keys (OIDC)

> **Level:** Intermediate · **Topic:** CI/CD security

---

## 🧩 Scenario

> Your GitHub Actions (or GitLab / Azure DevOps) pipeline deploys to AWS. Today it uses an `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` stored as pipeline secrets. Security wants to remove all long-lived keys. How do you do it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Long-lived credentials** | Keys that work until someone deletes them, sometimes for years. If leaked, they're dangerous. |
| **OIDC (OpenID Connect)** | A standard way for one system to **prove its identity** to another using a signed token. |
| **Identity provider (IdP)** | Here, the CI system (GitHub, GitLab) that issues the signed token for each pipeline run. |
| **Federation / trust** | The cloud is configured to **trust** tokens from that CI system, with conditions. |
| **Short-lived credentials** | Temporary keys that expire automatically (e.g., after 1 hour). |

---

## 🧠 How it works

```
1. Pipeline job starts
2. GitHub issues a signed OIDC token for THIS run:
     "I am repo my-org/shop, branch main, environment production"
3. Pipeline sends the token to AWS STS
4. AWS checks: signature valid? Repo/branch match the role's trust policy?
5. AWS returns temporary credentials (valid ~1 hour)
6. Pipeline deploys. Credentials expire on their own.
```

**No secret is ever stored** in the pipeline. Nothing to leak, nothing to rotate.

---

## 🛠️ Step-by-step (GitHub Actions → AWS)

### Step 1 — Tell AWS to trust GitHub's OIDC provider

```bash
aws iam create-open-id-connect-provider \
  --url https://token.actions.githubusercontent.com \
  --client-id-list sts.amazonaws.com
```

(Or with Terraform: `aws_iam_openid_connect_provider`.)

### Step 2 — Create an IAM role with a strict trust policy

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {
      "Federated": "arn:aws:iam::123456789012:oidc-provider/token.actions.githubusercontent.com"
    },
    "Action": "sts:AssumeRoleWithWebIdentity",
    "Condition": {
      "StringEquals": {
        "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
        "token.actions.githubusercontent.com:sub": "repo:my-org/shop:environment:production"
      }
    }
  }]
}
```

> ⚠️ The `sub` condition is critical. Without it, **any GitHub repository in the world** could assume your role. Limit it to your repo, and ideally to a specific **branch** or **environment**.

Attach only the permissions the deployment needs (least privilege).

### Step 3 — Use it in the workflow

```yaml
permissions:
  id-token: write      # allow the job to request an OIDC token
  contents: read

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    steps:
      - uses: actions/checkout@v4
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::123456789012:role/gha-shop-prod-deploy
          aws-region: ap-southeast-2
      - run: aws sts get-caller-identity   # proves it worked
      - run: ./deploy.sh
```

### Step 4 — Delete the old keys

Once the new setup works, **delete** the old access keys from the pipeline secrets **and** from IAM.

---

## ☁️ The same idea on other clouds

| Cloud | Feature name |
|---|---|
| **Azure** | Workload identity federation (federated credentials on an app registration / managed identity). Azure DevOps service connections support it too. |
| **GCP** | Workload Identity Federation with a workload identity pool and provider |
| **GitLab CI** | `id_tokens:` in `.gitlab-ci.yml`, with the same trust-policy idea |

---

## 🔍 Troubleshooting

| Error | Likely cause |
|---|---|
| `Not authorized to perform sts:AssumeRoleWithWebIdentity` | The `sub`/`aud` condition doesn't match (wrong repo, branch or environment name) |
| `Credentials could not be loaded` | Missing `permissions: id-token: write` |
| Works on `main`, fails on PRs | The trust policy only allows `main`. That's often **intended** |

---

## 🛡️ Good habits

- **One role per repo + environment** (separate dev and prod roles).
- Prod deploys only from **protected branches/environments** with required approvals.
- Read-only role for `plan`/validation jobs; write role only for deploy jobs.
- Review CloudTrail for `AssumeRoleWithWebIdentity` events.

---

### 🔗 Related
- [Pipeline was green yesterday, red today](03-green-yesterday-red-today.md)
- [Design a secure CI/CD pipeline](../devsecops/01-secure-pipeline-design.md)
