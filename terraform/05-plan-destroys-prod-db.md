# terraform plan wants to destroy the production database

> **Level:** Intermediate · **Topic:** Terraform safety

---

## 🧩 Scenario

> You made what you thought was a small change. The plan says:
> `-/+ resource "aws_db_instance" "main" ... # forces replacement`
> That means Terraform will **delete and recreate the production database**. What do you do?

---

## 📖 Key terms

| Symbol in plan | Meaning |
|---|---|
| `+` | Create |
| `-` | Destroy |
| `~` | Update **in place** (safe, the resource stays) |
| `-/+` | **Destroy, then create** a new one (replacement) |
| `+/-` | Create the new one first, then destroy the old one (`create_before_destroy`) |
| `# forces replacement` | The attribute that **can't be changed in place** and causes the replacement |

---

## 🛠️ Step-by-step

### Step 1 — STOP. Do not apply.

The first and most important step. Nothing has happened yet; a plan is only a preview.

### Step 2 — Find the attribute that forces replacement

```
  # aws_db_instance.main must be replaced
-/+ resource "aws_db_instance" "main" {
      ~ identifier        = "prod-db" -> "prod-database"   # forces replacement
        engine            = "postgres"
      ~ storage_encrypted = false -> true                   # forces replacement
        # (25 unchanged attributes hidden)
    }
```

Here two changes force a replacement: renaming the `identifier` and turning on encryption.

### Step 3 — Understand why that attribute changed

| Common cause | Example |
|---|---|
| You changed an **immutable** attribute | DB identifier, engine, availability zone, encryption, subnet group |
| **Renamed** the resource in code | `aws_db_instance.db` → `aws_db_instance.main` (Terraform thinks one was removed and a new one added) |
| Moved it **into a module** | `aws_db_instance.main` → `module.database.aws_db_instance.this` |
| `count` index shifted | You removed item 2 from a list, so items 3, 4, 5… all moved index |
| **Provider upgrade** changed a default | A new provider version sets a value differently |
| **Drift**: someone changed it in the console | The code's value no longer matches reality |

### Step 4 — Fix it based on the cause

**🔹 Renamed or moved into a module →** tell Terraform it's the same resource:

```hcl
moved {
  from = aws_db_instance.db
  to   = module.database.aws_db_instance.this
}
```

Plan again; it should now show **no changes**.

**🔹 Changed an immutable attribute by accident →** revert it in the code.

**🔹 You really need that change** (e.g., enable encryption) **→** plan a **migration** instead of a replacement: create an encrypted snapshot copy, restore it to a new instance, switch the application over during a maintenance window, then retire the old one.

**🔹 An attribute keeps changing outside Terraform →** ignore it:

```hcl
lifecycle {
  ignore_changes = [engine_version]   # e.g., managed by auto minor-version upgrades
}
```

---

## 🛡️ Prevention: safety nets for critical resources

### 1. `prevent_destroy` in Terraform

```hcl
resource "aws_db_instance" "main" {
  # ...
  deletion_protection = true            # AWS itself refuses to delete it
  skip_final_snapshot = false
  final_snapshot_identifier = "prod-db-final"

  lifecycle {
    prevent_destroy = true              # Terraform errors out instead of destroying it
  }
}
```

### 2. Pipeline checks that block dangerous plans

Turn the plan into JSON and fail the pipeline if it **deletes** something important:

```bash
terraform plan -out=tfplan
terraform show -json tfplan > plan.json
jq -r '.resource_changes[] | select(.change.actions | index("delete")) | .address' plan.json
```

If that list includes a database, bucket, or anything tagged `critical`, **block** the pipeline and require a senior review. Tools like **OPA/Conftest**, **Sentinel** or **Checkov** can do this as policy.

### 3. Always review plans

- Show the plan output in the **pull request**.
- Require a reviewer to approve production changes.
- Read the summary line: `Plan: 0 to add, 1 to change, 1 to destroy` → any **destroy** deserves attention.

### 4. Backups

Automated backups and snapshots. If the worst happens, you can restore.

---

### 🔗 Related
- [Refactor Terraform code without recreating resources](06-refactor-without-recreate.md)
- [Someone changed infrastructure manually](03-drift-manual-changes.md)
