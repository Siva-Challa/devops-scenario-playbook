# Several engineers keep overwriting each other's Terraform changes

> **Level:** Beginner → Intermediate · **Topic:** Terraform state

---

## 🧩 Scenario

> Three engineers manage the same infrastructure with Terraform. Each runs `terraform apply` from their own laptop. Changes keep disappearing, and once two people ran `apply` at the same time and the state file got corrupted. How do you set this up properly?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **State file** (`terraform.tfstate`) | Terraform's memory: a record of **what it created** and how real resources map to your code. |
| **Local state** | The state file lives on one person's laptop. Others can't see it. |
| **Remote backend** | The state file lives in shared storage (S3, Azure Storage, GCS, HCP Terraform) that the whole team uses. |
| **State locking** | While one person runs `plan`/`apply`, the state is **locked** so nobody else can change it at the same time. |

---

## 🧠 What's going wrong

```
Alice's laptop: terraform.tfstate (knows about her changes)
Bob's laptop:   terraform.tfstate (knows about his changes)
                     ↓
Each apply thinks the other person's resources "shouldn't exist"
or overwrites them → lost changes, duplicated or deleted resources
```

Two applies running **at the same time** against the same state can corrupt it.

---

## 🛠️ Step-by-step fix

### Step 1 — Move the state to a remote backend with locking

**AWS (S3):**

```hcl
terraform {
  backend "s3" {
    bucket       = "acme-terraform-state"
    key          = "prod/network/terraform.tfstate"
    region       = "ap-southeast-2"
    encrypt      = true
    use_lockfile = true   # native S3 locking (Terraform 1.10+)
    # Older versions use a DynamoDB table instead:
    # dynamodb_table = "terraform-locks"
  }
}
```

**Azure (Storage Account):** uses blob leases for locking automatically.

```hcl
terraform {
  backend "azurerm" {
    resource_group_name  = "rg-tfstate"
    storage_account_name = "acmetfstate"
    container_name       = "tfstate"
    key                  = "prod/network.tfstate"
  }
}
```

Then move the existing state into it:

```bash
terraform init -migrate-state
```

### Step 2 — Protect the state storage

The state file is **critical** and may contain **sensitive values**:
- Turn on **versioning** on the bucket/container (so you can recover old versions).
- Turn on **encryption**.
- **Block public access**, and restrict who can read it.
- Consider a **deny-delete** policy on the bucket.

### Step 3 — See locking in action

When Alice runs `apply`, Bob gets:

```
Error: Error acquiring the state lock
Lock Info:
  ID:        6f1c9e2a-...
  Path:      acme-terraform-state/prod/network/terraform.tfstate
  Operation: OperationTypeApply
  Who:       alice@laptop
  Created:   2026-12-03 09:14:02
```

Bob simply waits until Alice finishes. No corruption.

### Step 4 — Stop applying from laptops: use a pipeline

```
Engineer → branch → Pull Request
              ↓
     CI runs: terraform fmt -check, validate, plan
              ↓
     Plan output posted as a PR comment → teammate reviews it
              ↓
     Merge to main → pipeline runs terraform apply (with approval for prod)
```

Popular tools: GitHub Actions / GitLab CI / Azure DevOps pipelines, **Atlantis**, **HCP Terraform (Terraform Cloud)**, Spacelift, env0.

Benefits:
- Everyone sees **exactly what will change** before it happens.
- One controlled place runs `apply`, with an audit trail.
- People don't need powerful cloud permissions on their laptops.

### Step 5 — Split state into smaller pieces

One giant state for everything means more lock waiting and a bigger blast radius. Split by **environment** and **component**:

```
envs/
├── prod/
│   ├── network/     → its own state
│   ├── database/    → its own state
│   └── apps/        → its own state
└── dev/
    └── ...
```

---

## 🛡️ Good habits

- **Never commit** `terraform.tfstate` to Git (add it to `.gitignore`).
- Pin the Terraform and provider versions, so everyone uses the same ones.
- Give humans **read-only** access to production cloud accounts; let the pipeline apply.

---

### 🔗 Related
- [State lock is stuck](02-state-lock-stuck.md)
- [Secrets visible in the state file](08-secrets-in-state.md)
