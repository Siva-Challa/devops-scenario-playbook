# A Terraform-managed resource was deleted manually in the console

> **Level:** Beginner → Intermediate · **Topic:** Terraform drift

---

## 🧩 Scenario

> Someone deleted an SQS queue (or a security group, or an IAM role) **in the AWS console**. It was created by Terraform. What will Terraform do on the next run, and how should you handle it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Refresh** | Before planning, Terraform checks every resource in its state against the real cloud. |
| **"Object has been deleted"** | Terraform notices the resource is gone and drops it from its view of reality. |
| **Dependent resources** | Things that reference the deleted resource (e.g., a Lambda trigger pointing at the queue). |

---

## 🧠 What Terraform does

```
State says:    aws_sqs_queue.orders exists (id = .../orders-queue)
Refresh:       AWS says "not found"
Plan:          + aws_sqs_queue.orders will be CREATED again
```

```
Note: Objects have changed outside of Terraform

  # aws_sqs_queue.orders has been deleted
  - resource "aws_sqs_queue" "orders" { ... }

Terraform will perform the following actions:

  # aws_sqs_queue.orders will be created
  + resource "aws_sqs_queue" "orders" {
      + name = "orders-queue"
      ...
    }

Plan: 1 to add, 1 to change, 0 to destroy.
```

The `1 to change` is often a **dependent** resource that needs updating to point at the new queue's ID/ARN.

---

## 🛠️ Step-by-step

### Step 1 — Find out who deleted it and why

**CloudTrail** (event `DeleteQueue`), **Azure Activity Log**, or **GCP Audit Logs**. Ask the person:

| Answer | What to do |
|---|---|
| "Mistake" | Recreate it with `terraform apply` (but see Step 2) |
| "We don't need it any more" | Remove it from the **code**, so Terraform stops recreating it |
| "We replaced it with something else" | Update the code to describe the new setup |

### Step 2 — Before recreating, think about data and identity

A recreated resource is **new**: new ID/ARN, and **empty**.

| Resource | Consequence of recreating |
|---|---|
| Queue / bucket / database | **Data is gone.** Restore from backup if needed |
| IAM role | Same name, but trust relationships elsewhere that referenced the old role's unique ID may break |
| Security group | New ID, so anything referencing the old ID outside Terraform breaks |
| KMS key | Data encrypted with the old key can't be decrypted. (KMS keys are scheduled for deletion, not deleted immediately, so **cancel the deletion** if still possible!) |

### Step 3 — Apply (if it should exist)

```bash
terraform plan
terraform apply
```

Then restore data if needed, and check the dependent services work.

### Step 4 — If it should NOT exist any more

Remove it from the code. If Terraform still has it in state:

```hcl
removed {
  from = aws_sqs_queue.orders
  lifecycle {
    destroy = false      # nothing to destroy, it's already gone
  }
}
```

(or `terraform state rm aws_sqs_queue.orders` on older versions)

---

## 🛡️ Prevention

| Control | How |
|---|---|
| **No delete permissions for humans** in production | Read-only console roles; changes through Terraform pipelines |
| **Deletion protection** on critical resources | RDS `deletion_protection`, S3 Object Lock / versioning, EC2 termination protection |
| **`prevent_destroy`** in Terraform | Stops Terraform itself from destroying critical resources |
| **Drift detection** | Nightly `terraform plan -detailed-exitcode` in CI with alerts |
| **Tag resources** `managed_by = terraform` | Makes it obvious in the console not to touch them; SCPs can even deny changes to those tags' resources for non-pipeline roles |

---

### 🔗 Related
- [Someone changed infrastructure manually (drift)](03-drift-manual-changes.md)
- [The Terraform state file was deleted or corrupted](10-state-file-deleted-or-corrupted.md)
