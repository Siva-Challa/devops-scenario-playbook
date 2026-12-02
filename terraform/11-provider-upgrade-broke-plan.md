# A provider upgrade broke the Terraform plan

> **Level:** Intermediate · **Topic:** Terraform versions

---

## 🧩 Scenario

> Nobody changed the Terraform code, but today's pipeline shows errors like `Unsupported argument`, or a plan that suddenly wants to **change or replace** dozens of resources. You discover the AWS provider jumped from **v5.x to v6.0** on the build agent. What happened, and how do you manage provider versions safely?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Provider** | The plugin that talks to a platform's API (AWS, Azure, Kubernetes, GitHub). It has its own version, separate from Terraform's. |
| **Version constraint** | Rules about which versions are allowed, e.g., `~> 5.60` = any 5.x **from 5.60 up**, but not 6.0. |
| **Lock file** (`.terraform.lock.hcl`) | Records the **exact** provider versions (and checksums) used, so everyone gets the same ones. |
| **Major version** | `5.x → 6.0` usually includes **breaking changes**. |

---

## 🛠️ Step-by-step

### Step 1 — Confirm which versions are being used

```bash
terraform version
```

```
Terraform v1.9.5
+ provider registry.terraform.io/hashicorp/aws v6.0.0
```

Compare with the last successful run's logs. Check whether the repo has a `.terraform.lock.hcl` file **committed**.

### Step 2 — Understand why it upgraded

| Cause | Result |
|---|---|
| No `required_providers` constraint | `terraform init` downloads the **latest** version |
| Loose constraint like `>= 5.0` | Allows 6.0 |
| Lock file **not committed** (or in `.gitignore`) | Every fresh CI run picks a new version |
| Pipeline runs `terraform init -upgrade` | Ignores the lock file on purpose |

### Step 3 — Pin back to the working version (unblock the pipeline)

```hcl
terraform {
  required_version = "~> 1.9"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.80"     # any 5.x from 5.80, never 6.0
    }
  }
}
```

```bash
terraform init -upgrade     # once, to resolve the versions within the new constraint
git add .terraform.lock.hcl versions.tf
git commit -m "Pin AWS provider to 5.x"
```

Re-run the plan; it should be clean again.

> If your team uses several operating systems (Windows laptops, Linux CI, Mac), record checksums for all of them:
> `terraform providers lock -platform=linux_amd64 -platform=darwin_arm64 -platform=windows_amd64`

### Step 4 — Upgrade on purpose, later

1. Read the provider's **upgrade guide / changelog** for the new major version.
2. Create a branch, change the constraint (`~> 6.0`), run `terraform init -upgrade`.
3. Fix deprecated or removed arguments.
4. Run `terraform plan` in **every environment**. Expect **no changes** (or only understood ones).
5. Roll out dev → staging → prod.

---

## 🔍 Reading a "surprise" plan after an upgrade

| Plan shows | Usually means |
|---|---|
| `~ update in-place` of many resources with only default values | New defaults or normalised values. Often harmless, but verify |
| `-/+ replace` | A **changed schema forces replacement**. Stop and read the upgrade guide |
| `Unsupported argument` / `Unsupported block type` | Argument removed or renamed in the new version |

---

## 🛡️ Prevention

- **Always** set `required_version` and `required_providers` constraints.
- **Commit** `.terraform.lock.hcl`.
- Let **Renovate/Dependabot** open PRs for provider updates, so each one is reviewed and planned in CI.
- Pin the **Terraform CLI version** in CI too (e.g., `hashicorp/setup-terraform` with a fixed version).

---

### 🔗 Related
- [A module upgrade broke 12 stacks](13-module-upgrade-broke-stacks.md)
- [terraform plan wants to destroy the production database](05-plan-destroys-prod-db.md)
