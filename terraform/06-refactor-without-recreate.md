# Refactoring Terraform code without recreating resources

> **Level:** Intermediate · **Topic:** Terraform refactoring

---

## 🧩 Scenario

> Your Terraform code has grown messy. You want to rename resources and move them into reusable modules. But when you try, the plan wants to **destroy and recreate** production servers. How do you refactor safely?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Resource address** | How Terraform identifies a resource, e.g., `aws_instance.web` or `module.app.aws_instance.this`. |
| **Refactoring** | Changing how code is organised **without** changing what it creates. |
| **`moved` block** | Tells Terraform: *"the resource that was at address A is now at address B. Same thing, don't recreate it."* |
| **`count` vs `for_each`** | Two ways to create multiple copies. `count` uses numbers (0, 1, 2); `for_each` uses names (keys). |

> 💡 Terraform tracks resources **by address**. Change the address and Terraform thinks the old resource was deleted and a brand-new one was added, unless you tell it about the move.

---

## 🛠️ Case 1: Renaming a resource

**Before:**
```hcl
resource "aws_instance" "web" { ... }
```

**After:**
```hcl
resource "aws_instance" "frontend" { ... }
```

Plan without a `moved` block:

```
  # aws_instance.web will be destroyed
  # aws_instance.frontend will be created
Plan: 1 to add, 0 to change, 1 to destroy.   ❌
```

✅ Add a `moved` block (Terraform 1.1+):

```hcl
moved {
  from = aws_instance.web
  to   = aws_instance.frontend
}
```

```
  # aws_instance.web has moved to aws_instance.frontend
Plan: 0 to add, 0 to change, 0 to destroy.   ✅
```

---

## 🛠️ Case 2: Moving resources into a module

```hcl
module "web" {
  source = "./modules/web-server"
}

moved {
  from = aws_instance.frontend
  to   = module.web.aws_instance.this
}

moved {
  from = aws_security_group.frontend
  to   = module.web.aws_security_group.this
}
```

Run `terraform plan` until it shows **0 to add, 0 to destroy**. Then apply. The apply only updates the **state**; nothing changes in the cloud.

> 🧹 You can delete the `moved` blocks after **every** environment and workspace has applied them. Many teams keep them for a while to be safe.

---

## 🛠️ Case 3: `count` index shifting

```hcl
variable "subnets" {
  default = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]
}

resource "aws_subnet" "this" {
  count      = length(var.subnets)
  cidr_block = var.subnets[count.index]
  # ...
}
```

Remove the **middle** subnet → index 1 now points to what used to be index 2 → Terraform wants to **change or replace subnets 1 and 2**. ❌

✅ Use `for_each` with **stable keys**:

```hcl
variable "subnets" {
  default = {
    app-a = "10.0.1.0/24"
    app-b = "10.0.2.0/24"
    app-c = "10.0.3.0/24"
  }
}

resource "aws_subnet" "this" {
  for_each   = var.subnets
  cidr_block = each.value
  # ...
}

# Move the existing ones without recreating them:
moved {
  from = aws_subnet.this[0]
  to   = aws_subnet.this["app-a"]
}
moved {
  from = aws_subnet.this[1]
  to   = aws_subnet.this["app-b"]
}
moved {
  from = aws_subnet.this[2]
  to   = aws_subnet.this["app-c"]
}
```

Now removing `app-b` only removes **that** subnet.

---

## 🛠️ Older Terraform versions (before 1.1)

Use the CLI instead of `moved` blocks:

```bash
terraform state mv aws_instance.web aws_instance.frontend
terraform state mv aws_instance.frontend 'module.web.aws_instance.this'
```

⚠️ `state mv` changes the state **immediately** and isn't reviewed in a PR, which is why `moved` blocks are preferred.

---

## ✅ Safe refactoring checklist

1. Make sure the current code shows **no changes** (`terraform plan` is clean) before you start.
2. Refactor in a **branch**.
3. Add `moved` blocks for every address change.
4. Run `plan` for **each environment**. The goal is **0 to add / 0 to destroy**.
5. Get the PR reviewed and apply through the pipeline.

---

### 🔗 Related
- [Plan wants to destroy the production database](05-plan-destroys-prod-db.md)
- [Import existing resources](07-import-existing-resources.md)
