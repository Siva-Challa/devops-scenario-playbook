# Managing Dev, Staging and Prod with Terraform

> **Level:** Intermediate · **Topic:** Terraform structure

---

## 🧩 Scenario

> Today you have one Terraform folder, and people change a variable to switch between dev and prod. Last month someone applied **dev settings to production** by mistake. How should you structure Terraform for several environments?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Module** | Reusable Terraform code (e.g., "a VPC", "an EKS cluster") used by many environments. |
| **Root module** | The folder where you run `terraform plan/apply`. Each has its own state. |
| **Workspace** | Several states from the **same** code (`terraform workspace select prod`). |
| **Terragrunt** | A wrapper tool that keeps backend and provider settings DRY across many root modules. |
| **Blast radius** | How much can break if one apply goes wrong. |

---

## 🧭 The common options

### Option 1 — Directory per environment ✅ (most common)

```
infra/
├── modules/
│   ├── network/
│   ├── eks-cluster/
│   └── rds/
└── envs/
    ├── dev/
    │   ├── main.tf          # calls the modules with dev values
    │   ├── backend.tf       # state: dev bucket/key
    │   └── terraform.tfvars
    ├── staging/
    └── prod/
        ├── main.tf
        ├── backend.tf       # state: prod bucket/key (ideally a prod account)
        └── terraform.tfvars
```

**`envs/prod/main.tf`:**

```hcl
module "network" {
  source   = "../../modules/network"
  cidr     = "10.30.0.0/16"
  az_count = 3
}

module "database" {
  source            = "git::https://github.com/acme/tf-modules.git//rds?ref=v1.8.0"
  instance_class    = "db.r6g.large"
  multi_az          = true
  deletion_protection = true
}
```

| ✅ Pros | ❌ Cons |
|---|---|
| Very clear: you're **in** the prod folder | Some repeated boilerplate (backend, providers) |
| Separate state and backend per environment | |
| Different module **versions** per environment (test v1.9 in dev first) | |
| Easy to give prod stricter permissions | |

### Option 2 — Workspaces

```bash
terraform workspace select prod
terraform apply -var-file=prod.tfvars
```

| ✅ Pros | ❌ Cons |
|---|---|
| No duplicated code | Easy to apply to the **wrong workspace** (the classic mistake!) |
| Quick for identical, short-lived copies (feature environments) | All environments share the same backend and credentials |
| | Hard to make environments structurally different |

**Good use:** temporary copies (e.g., one per pull request). **Risky** for long-lived prod/non-prod separation.

### Option 3 — Terragrunt

Keeps the directory-per-environment layout but removes the boilerplate:

```hcl
# envs/prod/database/terragrunt.hcl
include "root" { path = find_in_parent_folders() }

terraform {
  source = "git::https://github.com/acme/tf-modules.git//rds?ref=v1.8.0"
}

inputs = {
  instance_class = "db.r6g.large"
  multi_az       = true
}
```

---

## 🛡️ Safety practices for any structure

| Practice | Why |
|---|---|
| **Separate cloud accounts/subscriptions** per environment | A dev credential physically can't change prod |
| **Separate state backends** (or at least keys) per environment | Smaller blast radius |
| **Pin module versions** (`?ref=v1.8.0`) | Prod only changes when you promote a module version |
| **Apply only from CI/CD**, prod with approval | No laptop applies to the wrong place |
| **Split each environment by component** (network, data, apps) | Smaller, faster plans; less to break |
| **Show the environment in the plan** | e.g., tag resources with `environment = "prod"` and check it in reviews |

---

### 🔗 Related
- [Several engineers keep overwriting each other's changes](01-team-state-locking.md)
- [Running Terraform securely in CI/CD](16-terraform-securely-in-cicd.md)
