# CI/CD deploying to GCP without service account keys

> **Level:** Intermediate · **Topic:** GCP / CI/CD security

---

## 🧩 Scenario

> Your GitHub Actions (or GitLab) pipeline deploys to Google Cloud using a **service account JSON key** saved as a CI secret. The key is 3 years old and has Editor rights on the whole project. Replace it with a secure, keyless setup.

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Workload Identity Federation (WIF)** | Lets external identities (GitHub, GitLab, AWS, Azure) get short-lived Google credentials **without keys**. |
| **Workload identity pool** | A container for external identities that Google Cloud trusts. |
| **Provider** | The configuration for one external identity source (e.g., GitHub's OIDC issuer). |
| **Attribute mapping / condition** | Which claims from the token are used, and **which repos/branches are allowed**. |
| **Service account impersonation** | The external identity temporarily acts as a Google service account. |

---

## 🛠️ Step-by-step (GitHub Actions → GCP)

### Step 1 — Create a workload identity pool and a GitHub provider

```bash
gcloud iam workload-identity-pools create github-pool \
  --location=global --display-name="GitHub Actions"

gcloud iam workload-identity-pools providers create-oidc github-provider \
  --location=global \
  --workload-identity-pool=github-pool \
  --issuer-uri="https://token.actions.githubusercontent.com" \
  --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository,attribute.ref=assertion.ref" \
  --attribute-condition="assertion.repository_owner == 'acme'"
```

> ⚠️ The **attribute condition** is essential. Without it, tokens from **any** GitHub repository could be accepted.

### Step 2 — Create a deploy service account with minimal permissions

```bash
gcloud iam service-accounts create gha-deployer

gcloud projects add-iam-policy-binding acme-prod \
  --member="serviceAccount:gha-deployer@acme-prod.iam.gserviceaccount.com" \
  --role="roles/run.developer"        # only what the deployment needs

gcloud iam service-accounts add-iam-policy-binding \
  gha-deployer@acme-prod.iam.gserviceaccount.com \
  --role="roles/iam.serviceAccountUser" \
  --member="serviceAccount:gha-deployer@acme-prod.iam.gserviceaccount.com"
```

### Step 3 — Allow only ONE repository (and branch) to impersonate it

```bash
PROJECT_NUMBER=$(gcloud projects describe acme-prod --format='value(projectNumber)')

gcloud iam service-accounts add-iam-policy-binding \
  gha-deployer@acme-prod.iam.gserviceaccount.com \
  --role="roles/iam.workloadIdentityUser" \
  --member="principalSet://iam.googleapis.com/projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/github-pool/attribute.repository/acme/reports-service"
```

To limit it to the `main` branch, add `assertion.ref == 'refs/heads/main'` to the provider's attribute condition (or use a separate provider for prod).

### Step 4 — Use it in the workflow

```yaml
permissions:
  contents: read
  id-token: write

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    steps:
      - uses: actions/checkout@v4
      - uses: google-github-actions/auth@v2
        with:
          workload_identity_provider: projects/123456789/locations/global/workloadIdentityPools/github-pool/providers/github-provider
          service_account: gha-deployer@acme-prod.iam.gserviceaccount.com
      - uses: google-github-actions/setup-gcloud@v2
      - run: gcloud run deploy reports --image=australia-southeast1-docker.pkg.dev/acme-prod/apps/reports:${{ github.sha }} --region=australia-southeast1
```

### Step 5 — Delete the old key

Remove the CI secret, then delete the key in IAM. Check **audit logs** for any use of the old key afterwards.

---

## 🔍 Troubleshooting

| Error | Check |
|---|---|
| `Permission 'iam.serviceAccounts.getAccessToken' denied` | Missing `workloadIdentityUser` binding for that repo |
| `The given credential is rejected by the attribute condition` | Repo/owner/branch doesn't match the condition |
| `Unable to get OIDC token` | Workflow lacks `id-token: write` |

**GitLab CI** works the same way: use `id_tokens:` in `.gitlab-ci.yml` and a provider with GitLab's issuer URL.

---

## 🛡️ Good habits

- Organisation policy to **block service account key creation**.
- Separate service accounts for **plan/read** and **deploy/write**, and for each environment.
- Review IAM recommender suggestions to remove unused permissions.

---

### 🔗 Related
- [GKE: giving pods access to Google Cloud without keys](01-gke-workload-identity.md)
- [Giving a pipeline cloud access without secret keys (AWS)](../cicd/05-cloud-credentials-oidc.md)
