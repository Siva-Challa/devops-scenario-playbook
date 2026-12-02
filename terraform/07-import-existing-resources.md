# Bringing manually created resources under Terraform

> **Level:** Intermediate · **Topic:** Terraform import

---

## 🧩 Scenario

> Your company created its AWS resources by hand in the console years ago: VPCs, S3 buckets, an RDS database. Now they want everything managed with Terraform, **without recreating anything** and with no downtime. How do you do it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Import** | Tell Terraform *"this resource already exists; start tracking it in the state"*. Nothing in the cloud changes. |
| **`import` block** | The modern way (Terraform 1.5+) to import, written in code so it's reviewed in a PR. |
| **Config generation** | Terraform can **write the resource code for you** based on the real resource (`-generate-config-out`). |
| **Resource ID** | What Terraform needs to find the real resource: a bucket name, `vpc-0abc123`, a database identifier, etc. |

> 💡 Import only adds the resource to the **state**. You still need matching **code**. The goal is a plan that shows **no changes**.

---

## 🛠️ Step-by-step (Terraform 1.5+)

### Step 1 — List what exists

Make an inventory: resource types, names/IDs, which environment they belong to.

```bash
aws ec2 describe-vpcs --query 'Vpcs[].{ID:VpcId,Name:Tags[?Key==`Name`]|[0].Value}' --output table
aws s3 ls
aws rds describe-db-instances --query 'DBInstances[].DBInstanceIdentifier'
```

### Step 2 — Write `import` blocks

```hcl
# imports.tf
import {
  to = aws_s3_bucket.logs
  id = "acme-prod-logs"
}

import {
  to = aws_vpc.main
  id = "vpc-0a1b2c3d4e5f67890"
}

import {
  to = aws_db_instance.main
  id = "prod-db"
}
```

> Each resource type's documentation (Terraform Registry → resource → **Import** section) tells you which ID format to use.

### Step 3 — Let Terraform generate the code

```bash
terraform plan -generate-config-out=generated.tf
```

Terraform reads each real resource and writes a matching `resource` block into `generated.tf`:

```hcl
resource "aws_s3_bucket" "logs" {
  bucket        = "acme-prod-logs"
  force_destroy = false
  tags = {
    Environment = "prod"
  }
}
```

### Step 4 — Clean up the generated code

The generated code is a **starting point**, not finished code:
- Remove attributes that are just defaults or read-only.
- Replace hard-coded IDs with **references** (`vpc_id = aws_vpc.main.id`).
- Move things into **modules** and variables where it makes sense.
- Move the blocks into well-named files (`network.tf`, `storage.tf`).

### Step 5 — Plan until there are no changes

```bash
terraform plan
```

```
Plan: 3 to import, 0 to add, 0 to change, 0 to destroy.   ✅
```

If it shows `~ update` or `-/+ replace`, adjust the code until it matches reality. **Never apply** an import plan that also wants to replace something important.

### Step 6 — Apply

```bash
terraform apply
```

Only the **state** is updated. Then you can remove the `import` blocks (or keep them as a record).

---

## 🛠️ Older Terraform versions (before 1.5)

Write the resource block by hand, then run:

```bash
terraform import aws_s3_bucket.logs acme-prod-logs
terraform plan   # then adjust the code until there are no changes
```

---

## 🧰 Importing a lot of resources

For dozens or hundreds of resources, tools can help with the first draft:
- **Terraformer** (generates code + state for many cloud services)
- **Former2** (AWS, generates Terraform/CloudFormation from existing resources)
- **aztfexport** (Azure, official Microsoft tool)

Always review and clean up what they generate.

---

## ✅ Tips

- Import **one area at a time** (networking first, then data stores, then compute).
- Turn on `prevent_destroy` / deletion protection on critical resources **before** importing.
- After everything is imported, **lock down console access**, so new drift isn't created.

---

### 🔗 Related
- [Someone changed infrastructure manually (drift)](03-drift-manual-changes.md)
- [terraform apply failed halfway](04-apply-failed-halfway.md)
