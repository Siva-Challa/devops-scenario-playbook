# Terraform state lock is stuck

> **Level:** Beginner → Intermediate · **Topic:** Terraform state

---

## 🧩 Scenario

> Every `terraform plan` now fails with *"Error acquiring the state lock"*. Nobody seems to be running Terraform. A pipeline was cancelled halfway through an `apply` about an hour ago. What do you do?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **State lock** | A "do not disturb" sign Terraform puts on the state while it works. |
| **Stale lock** | A lock left behind because the run that created it **crashed or was killed** before it could remove the lock. |
| **force-unlock** | A command to manually remove a lock. Use it carefully. |

---

## 🛠️ Step-by-step

### Step 1 — Read the lock information

```
Error: Error acquiring the state lock

Lock Info:
  ID:        3b8e1f2c-7a4d-4b9e-a1c3-9f0e2d6b8a71
  Path:      acme-terraform-state/prod/apps/terraform.tfstate
  Operation: OperationTypeApply
  Who:       runner@gha-runner-12
  Version:   1.9.5
  Created:   2026-12-03 08:02:11 UTC
```

This tells you **who** holds the lock, **what** they were doing, and **when** it started.

### Step 2 — Make sure nobody is really running Terraform

This is the most important step. Removing a lock while an apply **is still running** can corrupt the state.

Check:
- The CI/CD system: is a job still running (or stuck)?
- Ask the team in chat.
- If `Who` is a person, message them.

In our scenario, the pipeline was **cancelled**, so nothing is running and the lock is stale.

### Step 3 — Remove the stale lock

```bash
terraform force-unlock 3b8e1f2c-7a4d-4b9e-a1c3-9f0e2d6b8a71
```

```
Do you really want to force-unlock?
  Terraform will remove the lock on the remote state.
  Only 'yes' will be accepted to confirm.

  Enter a value: yes

Terraform state has been successfully unlocked!
```

### Step 4 — Check the state after an interrupted apply

The apply was killed halfway, so some resources may have been created and others not.

```bash
terraform plan
```

Read the plan carefully:
- Resources that were created and saved in the state → no changes for them.
- Resources that were half-created may be marked **tainted** → Terraform plans to replace them.
- If a resource was created in the cloud but **not** saved to the state (the run died at exactly the wrong moment), Terraform will try to create it **again** and may get an "already exists" error. Fix this by **importing** it (see [Import existing resources](07-import-existing-resources.md)).

### Step 5 — Re-run through the pipeline

Once the plan looks right, apply it the normal way.

---

## ⚠️ What NOT to do

| Don't | Why |
|---|---|
| Use `-lock=false` as a habit | Disables protection, so two applies can corrupt the state |
| Delete the lock entry directly in DynamoDB/S3 without checking | Same risk as force-unlock, with less visibility |
| Force-unlock while someone's apply is running | Two writers → corrupted or lost state |

---

## 🔍 Why stale locks happen

| Cause | Prevention |
|---|---|
| Pipeline cancelled or timed out mid-apply | Don't cancel applies; set realistic timeouts |
| CI runner crashed / was terminated | Use reliable runners; avoid spot instances for apply jobs |
| Laptop closed or network lost during a local apply | Apply only from the pipeline |
| Ctrl+C pressed twice | Press once and let Terraform stop gracefully |

---

## 🛡️ Good habits

- Make the pipeline use a **concurrency group**, so only one apply per state runs at a time:

```yaml
concurrency:
  group: terraform-prod-apps
  cancel-in-progress: false   # never cancel a running apply
```

- Keep **versioning** on the state bucket, so you can restore a previous state if something goes wrong.

---

### 🔗 Related
- [Several engineers overwrite each other's changes](01-team-state-locking.md)
- [terraform apply failed halfway](04-apply-failed-halfway.md)
