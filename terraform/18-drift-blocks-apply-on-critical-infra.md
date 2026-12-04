# Terraform apply fails because of drift, and the infrastructure is live and critical

> **Level:** Advanced · **Topic:** Terraform drift and safe changes

---

## 🧩 Scenario

> You need to ship an urgent change, but `terraform apply` on the production stack fails. Someone changed resources by hand during an incident, and now the plan either errors out or wants to **replace** a resource that's serving live traffic. How do you fix the drift **without causing downtime**?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Drift** | The real infrastructure no longer matches the Terraform code and state. |
| **`-refresh-only`** | A plan/apply mode that **only updates the state** to match reality. It never changes real resources. |
| **`terraform import` / `import` block** | Tells Terraform "this existing resource is yours now" without creating it again. |
| **`-/+` (replace)** | Terraform will **destroy and recreate** the resource. On a live database or load balancer, that means downtime. |
| **`lifecycle` rules** | `prevent_destroy`, `ignore_changes` and `create_before_destroy` control how Terraform treats a resource. |

> 💡 **Golden rule:** on critical infrastructure, **bring the code to match reality first**, then make changes on purpose in a planned window. Never let Terraform "fix" drift by force on live systems.

---

## 🛠️ Step-by-step

### Step 1 — Stop, back up, and freeze

```bash
terraform state pull > state-backup-$(date +%Y%m%d-%H%M).tfstate
```

- Tell the team: **no manual changes and no other applies** on this stack until you're done.
- Make sure state locking is on, so nobody runs an apply at the same time.

### Step 2 — See exactly what drifted

```bash
terraform plan -refresh-only
```

```
Note: Objects have changed outside of Terraform

  # aws_db_instance.orders has changed
  ~ instance_class = "db.r6g.large" -> "db.r6g.2xlarge"

  # aws_security_group_rule.app_8443 has been deleted
```

Then run a normal plan and read it **line by line**, searching for replacements:

```bash
terraform plan -out=tf.plan
terraform show -no-color tf.plan | grep -E "must be replaced|forces replacement|-/\+"
```

Any `-/+` on a database, load balancer or cluster is a **stop sign**.

### Step 3 — Understand the apply error

| Error | What it means |
|---|---|
| `already exists` / `EntityAlreadyExists` | Someone created it by hand; Terraform tries to create it again |
| `InvalidPermission.Duplicate` | A security group rule was added manually |
| `NotFound` on update | Someone deleted a resource by hand |
| Plan wants `-/+` | A field that can't be changed in place was edited outside Terraform |

### Step 4 — Decide, for each drifted item: adopt or revert?

Ask the person who made the change, and check the incident notes.

**Adopt (most common during/after an incident)**: the manual change was right, so make the **code match reality**:

```hcl
resource "aws_db_instance" "orders" {
  instance_class = "db.r6g.2xlarge"   # was db.r6g.large; resized during incident INC-482
  # ...
}
```

Run `terraform plan` again until it shows **no changes** for that resource.

**Resource created by hand** → import it instead of creating it again:

```hcl
import {
  to = aws_security_group_rule.app_8443
  id = "sg-0abc123_ingress_tcp_8443_8443_10.0.0.0/16"
}
```

**Revert**: the manual change was wrong. Plan to undo it **in a change window**, using the safe options in Step 5.

### Step 5 — If a replacement can't be avoided, do it without downtime

- **`create_before_destroy`** builds the new resource first, then removes the old one:
  ```hcl
  lifecycle { create_before_destroy = true }
  ```
- For databases, **don't replace**. Use the provider's in-place options (e.g., `apply_immediately = false` to change in the maintenance window), or use a blue-green/replica approach.
- For fields that are changed on purpose outside Terraform (autoscaling desired count, tags added by other tools), use `ignore_changes`:
  ```hcl
  lifecycle { ignore_changes = [desired_count] }
  ```
- Add **`prevent_destroy = true`** to critical resources, so a bad plan fails instead of deleting them.

### Step 6 — Ship the urgent change separately

Once the plan shows **only** your intended change (no drift, no replacements), apply it:

```bash
terraform plan -out=tf.plan
terraform apply tf.plan
```

Avoid `-target` as a habit. It's fine as a **one-off** in an emergency, but follow it with a full plan to make sure everything else is clean.

---

## 🔍 Common causes and fixes

| Cause | Fix |
|---|---|
| Manual resize/edit during an incident | Update code to match, with a comment linking the incident |
| Resource created by hand | `import` block, then manage it in code |
| Resource deleted by hand | Recreate through Terraform in a planned window, or remove it from code and state |
| Another tool changes a field on purpose | `lifecycle { ignore_changes = [...] }` |
| Field change forces replacement | `create_before_destroy`, or a blue-green migration plan |

---

## 🛡️ Prevention

- Run a **scheduled drift check** (`terraform plan -detailed-exitcode` in CI daily) and alert when it finds drift.
- Make **read-only console access** the default in production; manual changes need break-glass access.
- After every incident, add a task: **"bring Terraform back in line"**.
- Use `prevent_destroy` on databases, state buckets and other critical resources.
- Require a human review of any plan that contains `-/+` in production.

---

### 🔗 Related
- [Someone changed infrastructure by hand (drift)](03-drift-manual-changes.md)
- [Terraform plan wants to destroy the production database](05-plan-destroys-prod-db.md)
- [Importing existing resources](07-import-existing-resources.md)
