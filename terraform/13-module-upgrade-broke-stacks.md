# A shared module upgrade broke 12 Terraform stacks

> **Level:** Intermediate → Advanced · **Topic:** Terraform modules

---

## 🧩 Scenario

> The platform team released a new version of the shared `vpc` module. It **renamed an output** (`private_subnets` → `private_subnet_ids`) and changed some resources inside. Twelve stacks that use the module now fail to plan, and two plans want to **recreate subnets**. How do you recover, and how should modules be versioned and released?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Module output** | A value a module returns (e.g., subnet IDs). Other code depends on it, so it's part of the module's **public interface**. |
| **Breaking change** | A change that forces callers to change their code, or that changes real infrastructure unexpectedly. |
| **Semantic versioning** | `MAJOR.MINOR.PATCH`. Major = breaking, minor = new features (compatible), patch = fixes. |
| **Module source ref** | Which version a stack uses: `?ref=v2.3.0` (Git) or `version = "2.3.0"` (registry). |

---

## 🛠️ Step-by-step recovery

### Step 1 — Unblock the stacks: pin the previous version

Stacks broke because they used a **floating** reference (`?ref=main`) or a loose version (`>= 2.0`). Pin them back:

```hcl
module "vpc" {
  source = "git::https://github.com/acme/tf-modules.git//vpc?ref=v2.3.0"   # last good version
}
```

or, from a registry:

```hcl
module "vpc" {
  source  = "app.terraform.io/acme/vpc/aws"
  version = "~> 2.3.0"
}
```

```bash
terraform init -upgrade
terraform plan     # should be clean again
```

### Step 2 — Look at what the new version changed

| Change | Effect on callers |
|---|---|
| Renamed output | `Unsupported attribute` errors in callers |
| Renamed or restructured resources inside | Plan wants to **destroy/recreate** them, unless the module includes `moved` blocks |
| New required variable | `Missing required argument` |
| Changed defaults | Silent infrastructure changes |

### Step 3 — Fix the module the right way

**Keep the old output for a while (deprecation):**

```hcl
output "private_subnet_ids" {
  value = [for s in aws_subnet.private : s.id]
}

output "private_subnets" {
  description = "DEPRECATED: use private_subnet_ids. Will be removed in v4.0."
  value       = [for s in aws_subnet.private : s.id]
}
```

**Ship `moved` blocks inside the module** when you rename internal resources, so callers don't get replacements:

```hcl
moved {
  from = aws_subnet.private_subnet
  to   = aws_subnet.private
}
```

**Release it correctly:**
- Compatible changes (with deprecations) → **minor** version `v2.4.0`.
- Removing the old output later → **major** version `v3.0.0`, with an **upgrade guide** in the changelog.

### Step 4 — Upgrade stacks gradually

```
v2.4.0 released
  → dev stacks upgraded (PR per stack, plan reviewed)
  → staging
  → prod
```

Renovate/Dependabot can open these PRs automatically, so each stack shows its own plan.

---

## ✅ Module release checklist

- [ ] Changelog entry (what changed, how to upgrade)
- [ ] Version bump follows semantic versioning
- [ ] `moved` blocks for any renamed resources
- [ ] Deprecated outputs/variables kept for at least one minor version
- [ ] **Automated tests**: `terraform test` or Terratest create a real (temporary) environment and check it
- [ ] Example stacks in CI that plan against the new version

**`terraform test` example (Terraform 1.6+):**

```hcl
# tests/vpc.tftest.hcl
run "creates_three_private_subnets" {
  command = plan
  variables {
    cidr     = "10.50.0.0/16"
    az_count = 3
  }
  assert {
    condition     = length(output.private_subnet_ids) == 3
    error_message = "Expected 3 private subnets"
  }
}
```

---

## 🛡️ Good habits

- **Never** reference modules by `main` or `latest` in production stacks.
- Treat module outputs and variables as a **public API**.
- Keep a list of which stacks use which module versions, so old versions can be retired.

---

### 🔗 Related
- [Refactoring Terraform code without recreating resources](06-refactor-without-recreate.md)
- [A shared pipeline library change broke 30 pipelines](../cicd/12-shared-library-broke-pipelines.md)
