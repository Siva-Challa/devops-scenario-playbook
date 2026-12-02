# Running Terraform securely in a CI/CD pipeline

> **Level:** Intermediate · **Topic:** Terraform automation

---

## 🧩 Scenario

> Today engineers run `terraform apply` from their laptops with admin credentials. You're asked to move Terraform into a pipeline that's **safe, reviewed and auditable**. Design it.

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Plan file** | `terraform plan -out=tfplan` saves the exact changes. `terraform apply tfplan` applies **exactly** those, nothing else. |
| **Plan/apply split** | One job creates and shows the plan; a later job (after approval) applies it. |
| **OIDC** | The pipeline gets short-lived cloud credentials without storing keys. |
| **Least privilege** | The plan job only needs **read** access; only the apply job needs write access. |

---

## 🧭 The pipeline design

```
Pull request
  └─► fmt check → validate → tflint → security scan (Checkov/Trivy)
      └─► terraform plan (READ-ONLY role) → plan posted as a PR comment
              ↓ review + approve PR
Merge to main
  └─► terraform plan -out=tfplan (same commit)
      └─► ⏸ manual approval (prod environment)
          └─► terraform apply tfplan (WRITE role)
```

---

## 🛠️ Example: GitHub Actions

```yaml
name: terraform-prod
on:
  pull_request:
    paths: ['infra/envs/prod/**']
  push:
    branches: [main]
    paths: ['infra/envs/prod/**']

permissions:
  id-token: write
  contents: read
  pull-requests: write

concurrency:
  group: terraform-prod          # one run at a time for this state
  cancel-in-progress: false

defaults:
  run:
    working-directory: infra/envs/prod

jobs:
  plan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: hashicorp/setup-terraform@v3
        with: { terraform_version: 1.9.5 }
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::111111111111:role/tf-prod-plan   # read-only
          aws-region: ap-southeast-2
      - run: terraform fmt -check -recursive
      - run: terraform init -input=false
      - run: terraform validate
      - run: terraform plan -input=false -out=tfplan -no-color | tee plan.txt
      - uses: actions/upload-artifact@v4
        with:
          name: tfplan
          path: |
            infra/envs/prod/tfplan
            infra/envs/prod/plan.txt

  apply:
    needs: plan
    if: github.ref == 'refs/heads/main' && github.event_name == 'push'
    runs-on: ubuntu-latest
    environment: production          # requires approval
    steps:
      - uses: actions/checkout@v4
      - uses: hashicorp/setup-terraform@v3
        with: { terraform_version: 1.9.5 }
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::111111111111:role/tf-prod-apply  # write
          aws-region: ap-southeast-2
      - uses: actions/download-artifact@v4
        with: { name: tfplan, path: infra/envs/prod }
      - run: terraform init -input=false
      - run: terraform apply -input=false tfplan
```

---

## 🔐 Security checklist

| Control | Why |
|---|---|
| **OIDC roles**, no stored keys | Nothing to leak |
| **Separate plan (read-only) and apply roles** | PR code (which could be malicious) never runs with write access |
| **Apply only from `main`**, after approval | No unreviewed changes |
| **Apply the saved plan file** | What was approved is exactly what's applied |
| **Plan files are sensitive** | They can contain secret values; restrict artifact access and keep retention short |
| **Pinned Terraform, providers and modules** | Same versions every run |
| **Locked-down state bucket** | Only the pipeline roles can read/write it |
| **Concurrency control** | Two applies never run against the same state at once |
| **Don't run `plan` with secrets on PRs from forks** | Untrusted code could read credentials |

---

## 🧰 Tools that do much of this for you

| Tool | What it adds |
|---|---|
| **Atlantis** | Runs plan/apply from PR comments (`atlantis apply`), with locking per directory |
| **HCP Terraform / Terraform Enterprise** | Remote runs, state, policy (Sentinel/OPA), cost estimates, approvals |
| **Spacelift, env0, Scalr** | Similar commercial platforms, with drift detection and policies |
| **Infracost** | Shows the **cost change** of each PR |

---

### 🔗 Related
- [Giving a pipeline cloud access without secret keys](../cicd/05-cloud-credentials-oidc.md)
- [Enforcing standards with policy as code](12-enforce-standards-policy-as-code.md)
