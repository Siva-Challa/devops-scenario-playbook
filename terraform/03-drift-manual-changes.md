# Someone changed infrastructure manually in the console (drift)

> **Level:** Intermediate · **Topic:** Terraform drift

---

## 🧩 Scenario

> During an incident, an engineer opened port 8080 on a production security group **directly in the AWS console**. Now `terraform plan` wants to remove that rule. Should you let it? How do you handle drift properly?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Drift** | The real infrastructure no longer matches what the Terraform code and state say. |
| **Desired state** | What your code says should exist. |
| **Actual state** | What really exists in the cloud right now. |
| **Refresh** | Terraform reads the real resources to update its view of them. |
| **ClickOps** | Making changes by clicking in the console instead of through code. |

> 💡 Terraform always tries to make reality match the **code**. If the code doesn't include the manual change, the next `apply` will **undo** it.

---

## 🛠️ Step-by-step

### Step 1 — Detect the drift

```bash
terraform plan -refresh-only
```

```
Note: Objects have changed outside of Terraform

  # aws_security_group.app has changed
  ~ resource "aws_security_group" "app" {
      ~ ingress = [
          + {
              + from_port   = 8080
              + to_port     = 8080
              + protocol    = "tcp"
              + cidr_blocks = ["0.0.0.0/0"]
            },
        ]
    }
```

`-refresh-only` **only shows** what changed outside Terraform. It doesn't plan to change anything.

### Step 2 — Find out who changed it and why

- **AWS CloudTrail** (event `AuthorizeSecurityGroupIngress`), **Azure Activity Log**, or **GCP Audit Logs** show who did it and when.
- Ask that person: was it an emergency fix? Is it still needed?

### Step 3 — Decide: keep it or remove it?

| Is the manual change correct and still needed? | Action |
|---|---|
| ✅ **Yes**, keep it | **Add it to the code** so it becomes the desired state |
| ❌ **No**, it was temporary or a mistake | Run `terraform apply` to **revert** to the code |
| 🤔 Not sure (e.g., `0.0.0.0/0` looks risky) | Ask the owner/security team **before** applying anything |

**Option A — Make it permanent in code:**

```hcl
resource "aws_vpc_security_group_ingress_rule" "app_8080" {
  security_group_id = aws_security_group.app.id
  from_port         = 8080
  to_port           = 8080
  ip_protocol       = "tcp"
  cidr_ipv4         = "10.0.0.0/16"   # tighter than 0.0.0.0/0 if possible
}
```

Run `terraform plan` again. It should now show **no changes** for that rule.

**Option B — Accept the real state into Terraform's state** (when the code already matches and only the state is behind):

```bash
terraform apply -refresh-only
```

**Option C — Revert:** just run the normal `terraform apply`.

### Step 4 — Attributes that change on purpose outside Terraform

Some values are **supposed** to change outside Terraform, e.g., an Auto Scaling Group's `desired_capacity` (changed by autoscaling) or tags added by another tool. Tell Terraform to ignore them:

```hcl
resource "aws_autoscaling_group" "web" {
  # ...
  lifecycle {
    ignore_changes = [desired_capacity]
  }
}
```

---

## 🛡️ Prevention

| Practice | How it helps |
|---|---|
| **Read-only console access** for humans in production | People can look but not change |
| **Break-glass access** for emergencies (logged and reviewed) | Emergency fixes are possible, and visible |
| **Scheduled drift detection** (a nightly `plan -detailed-exitcode` in CI, or HCP Terraform drift detection) | Drift is found within a day, not months later |
| Rule: **every emergency console change gets a follow-up PR** | Code and reality get back in sync |

**Nightly drift check example:**

```bash
terraform plan -detailed-exitcode
# exit code 0 = no changes, 1 = error, 2 = drift/changes found → send an alert
```

---

### 🔗 Related
- [Plan wants to destroy the production database](05-plan-destroys-prod-db.md)
- [Import existing resources](07-import-existing-resources.md)
- [Apply fails because of drift on live, critical infrastructure](18-drift-blocks-apply-on-critical-infra.md)
