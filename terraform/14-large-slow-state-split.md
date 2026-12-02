# The Terraform state is huge and `plan` takes 15 minutes

> **Level:** Advanced · **Topic:** Terraform structure and performance

---

## 🧩 Scenario

> One Terraform root module manages your **whole production environment**: network, databases, clusters, IAM, DNS. 2,000+ resources, a 300 MB state file. Every `plan` takes 15 minutes, people wait for each other's locks, and a small change carries a big risk. How do you split it up safely?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Monolithic state** | One state file for everything. |
| **Refresh** | During `plan`, Terraform calls the cloud API to read **every** resource. More resources = slower plans and API throttling. |
| **Blast radius** | How much can break in one apply. |
| **`removed` block** | Terraform 1.7+: stop managing a resource **without destroying it**. |

---

## 🧠 How to split

Split by **lifecycle and ownership**: things that change at different speeds, or are owned by different teams.

```
prod/
├── 01-network/        # VPC, subnets, NAT, Transit Gateway  (changes rarely)
├── 02-security/       # IAM roles, KMS keys
├── 03-data/           # RDS, ElastiCache, S3                 (high-risk, rarely changes)
├── 04-platform/       # EKS cluster, node groups, add-ons
└── 05-apps/           # per-app resources: queues, buckets, DNS (changes often)
```

Each folder = its own root module, its own state, its own pipeline.

---

## 🛠️ Step-by-step migration

### Step 0 — Prepare

- Freeze changes to the monolith during the migration.
- **Back up** the state (`terraform state pull > backup.tfstate`), with versioning on the bucket.
- Make sure the monolith plan is **clean** (no pending changes).

### Step 1 — Create the new root module

Copy the network code into `01-network/` with its own backend:

```hcl
terraform {
  backend "s3" {
    bucket = "acme-terraform-state"
    key    = "prod/01-network/terraform.tfstate"
    region = "ap-southeast-2"
    use_lockfile = true
  }
}
```

### Step 2 — Import the resources into the NEW state

```hcl
# 01-network/imports.tf
import {
  to = aws_vpc.main
  id = "vpc-0a1b2c3d4e5f67890"
}
import {
  to = aws_subnet.private["a"]
  id = "subnet-0123456789abcdef0"
}
# ...
```

```bash
cd 01-network
terraform init
terraform plan     # must show ONLY imports: 0 to add, 0 to change, 0 to destroy
terraform apply
```

### Step 3 — Remove them from the OLD state, without destroying them

```hcl
# monolith/removed.tf
removed {
  from = aws_vpc.main
  lifecycle {
    destroy = false
  }
}
removed {
  from = aws_subnet.private
  lifecycle {
    destroy = false
  }
}
```

Delete the original resource blocks from the monolith code, then:

```bash
cd monolith
terraform plan     # must show resources being REMOVED FROM STATE, not destroyed
terraform apply
```

> Older Terraform: `terraform state rm` in the monolith + `terraform import` in the new stack. The `import`/`removed` blocks are safer because they're reviewed in a PR and shown in the plan.

### Step 4 — Connect the stacks

The apps stack needs the VPC and subnet IDs. Options:

**Data sources (look them up by tag):**

```hcl
data "aws_vpc" "main" {
  tags = { Name = "prod-main" }
}
```

**SSM parameters (published by the network stack):**

```hcl
# in 01-network
resource "aws_ssm_parameter" "private_subnets" {
  name  = "/prod/network/private_subnet_ids"
  type  = "StringList"
  value = join(",", [for s in aws_subnet.private : s.id])
}

# in 05-apps
data "aws_ssm_parameter" "private_subnets" {
  name = "/prod/network/private_subnet_ids"
}
```

`terraform_remote_state` also works, but gives the reader access to the **whole** state of the other stack.

### Step 5 — Repeat, one component at a time

Network → security → data → platform → apps. Run both plans after each step.

---

## ⚡ Quick wins while you migrate

| Trick | Effect |
|---|---|
| `terraform plan -refresh=false` | Skips reading every resource; much faster. **Only** for quick checks, never for the final plan before apply |
| `-parallelism=20` | More API calls in parallel (watch for throttling) |
| `-target=module.x` | Emergency use only. Terraform warns about it for a reason |

---

## 🛡️ Good habits

- Aim for root modules with **tens to a few hundred** resources, not thousands.
- Give each stack its own pipeline, permissions and owners.
- Write down the **dependency order** between stacks (network before data before apps).

---

### 🔗 Related
- [Managing Dev, Staging and Prod with Terraform](09-managing-multiple-environments.md)
- [Refactoring Terraform code without recreating resources](06-refactor-without-recreate.md)
