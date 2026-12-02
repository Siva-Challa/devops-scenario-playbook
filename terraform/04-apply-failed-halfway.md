# terraform apply failed halfway through

> **Level:** Intermediate · **Topic:** Terraform operations

---

## 🧩 Scenario

> You ran `terraform apply` to create 10 resources. After 6 were created, it failed with an error. Now you're worried: is the infrastructure half-built? Is the state broken? How do you recover safely?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Not transactional** | Terraform doesn't undo the resources it already created when a later one fails. There's no automatic "rollback". |
| **Tainted** | A resource Terraform marks as *"created, but maybe broken"*. It gets **replaced** on the next apply. |
| **Dependency graph** | Terraform works out the order (e.g., VPC before subnet before instance). Resources that don't depend on the failed one may still have been created. |

> 💡 **Good news:** everything that *was* created successfully is **recorded in the state**. Terraform knows about it. You usually just fix the error and run `apply` again.

---

## 🛠️ Step-by-step recovery

### Step 1 — Don't panic, and don't delete the state

Don't run `terraform destroy` "to start clean". Don't delete or edit the state file. Read the error first.

### Step 2 — Read the error

```
aws_db_instance.main: Creating...
╷
│ Error: creating RDS DB Instance (prod-db): InvalidParameterCombination:
│ RDS does not support creating a DB instance with the following combination:
│ DBInstanceClass=db.t2.micro, Engine=postgres, EngineVersion=16.3
╵
```

Common error types:

| Error type | Example | Fix |
|---|---|---|
| **Invalid value** | Wrong instance type/version combination | Fix the value in code |
| **Permissions** | `AccessDenied`, `UnauthorizedOperation` | Add the missing IAM permission |
| **Quota / limit** | `LimitExceeded`, `VcpuLimitExceeded` | Request a quota increase |
| **Name already exists** | `BucketAlreadyExists`, `already exists` | Choose a unique name, or **import** the existing resource |
| **Timing / dependency** | IAM role not ready yet, DNS not propagated | Re-run apply; add `depends_on` if a hidden dependency is missing |
| **Capacity** | `InsufficientInstanceCapacity` in one AZ | Use another AZ or instance type |

### Step 3 — Check what Terraform thinks exists now

```bash
terraform state list
```

```
aws_vpc.main
aws_subnet.private[0]
aws_subnet.private[1]
aws_security_group.db
aws_db_subnet_group.main
aws_iam_role.app
```

Six resources were created and are tracked. 👍

### Step 4 — Fix the cause and plan again

```hcl
resource "aws_db_instance" "main" {
  instance_class = "db.t4g.micro"   # fixed: supported class for Postgres 16
  # ...
}
```

```bash
terraform plan
```

```
Plan: 4 to add, 0 to change, 0 to destroy.
```

Terraform only plans the **4 missing** resources. It won't recreate the 6 that already exist.

> If a resource shows as **tainted** (`-/+ ... is tainted, so must be replaced`), it was created but failed partway (e.g., a provisioner failed). Replacing it is usually correct, but check it's not something with important data.

### Step 5 — Apply

```bash
terraform apply
```

---

## 🧩 Special case: "resource already exists"

Sometimes the run dies **after** the cloud created a resource but **before** Terraform saved it in the state. The next apply fails with *"already exists"*.

✅ Import it so Terraform starts tracking it:

```hcl
import {
  to = aws_s3_bucket.logs
  id = "acme-prod-logs"
}
```

```bash
terraform plan    # should show "1 to import"
terraform apply
```

---

## 🛡️ Prevention

- Run `terraform plan` in CI and **review it** before apply; many errors (wrong names, values) are caught there.
- Use **`terraform validate`** and linters (`tflint`) to catch invalid values early.
- Test changes in a **dev environment** with the same modules first.
- Keep states **small** (split by component), so a failure affects less.
- Enable **versioning** on the state bucket, so you can always see or restore the previous state.

---

### 🔗 Related
- [State lock is stuck](02-state-lock-stuck.md)
- [Import existing resources](07-import-existing-resources.md)
