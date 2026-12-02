# Secrets are visible in the Terraform state file

> **Level:** Intermediate · **Topic:** Terraform security

---

## 🧩 Scenario

> A security review found that the Terraform state file contains the **production database password** in plain text, even though the variable is marked `sensitive = true`. How is that possible, and how do you reduce the risk?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **State file** | Terraform's record of every resource and **all of its attributes**, including passwords and keys. |
| **`sensitive = true`** | Hides a value in the **terminal output** (`plan`/`apply` show `(sensitive value)`). It does **not** encrypt or remove it from the state. |
| **Secret manager** | A secure service for secrets: AWS Secrets Manager, Azure Key Vault, GCP Secret Manager, HashiCorp Vault. |
| **Ephemeral values** | Newer Terraform features (1.10+) for values that are used during a run but **never saved** to the state. |

---

## 🧠 Why it happens

```hcl
variable "db_password" {
  type      = string
  sensitive = true
}

resource "aws_db_instance" "main" {
  password = var.db_password
}
```

`sensitive = true` hides the value on screen:

```
  + password = (sensitive value)
```

But inside `terraform.tfstate`:

```json
"password": "Pr0d-P@ssw0rd!",
```

Terraform needs the full value in the state so it can detect changes later.

---

## 🛠️ How to reduce the risk

### Layer 1 — Protect the state file itself (must do)

| Control | How |
|---|---|
| **Encrypt at rest** | S3 with SSE-KMS (`encrypt = true` + a KMS key), Azure Storage encryption |
| **Restrict access** | Only the pipeline role and a few admins can read the state bucket |
| **Block public access** | On the bucket/storage account |
| **Audit access** | CloudTrail / storage logs for who read the state |
| **Never in Git** | `.gitignore`: `*.tfstate`, `*.tfstate.*` |

```hcl
terraform {
  backend "s3" {
    bucket     = "acme-terraform-state"
    key        = "prod/db/terraform.tfstate"
    region     = "ap-southeast-2"
    encrypt    = true
    kms_key_id = "arn:aws:kms:ap-southeast-2:123456789012:key/abcd-..."
  }
}
```

### Layer 2 — Don't pass secrets through Terraform at all (better)

**Option A: let the cloud service create and manage the password.**

```hcl
resource "aws_db_instance" "main" {
  # ...
  manage_master_user_password = true   # RDS stores the password in Secrets Manager
}
```

Terraform never sees the password. Applications read it from Secrets Manager.

**Option B: the app reads secrets at runtime** from a secret manager (External Secrets Operator in Kubernetes, ECS `secrets`, Key Vault references in App Service). Terraform only creates the **empty secret container** and grants access.

### Layer 3 — Use write-only / ephemeral values (Terraform 1.10+/1.11+)

Newer Terraform and provider versions support values that are **never stored in state**:

```hcl
ephemeral "random_password" "db" {
  length = 24
}

resource "aws_db_instance" "main" {
  # ...
  password_wo         = ephemeral.random_password.db.result   # write-only argument
  password_wo_version = 1                                     # bump to rotate
}
```

> Check that your provider version supports write-only arguments for the resource you're using.

### Layer 4 — Never put secrets in these places

- `.tf` files or `terraform.tfvars` committed to Git
- **Outputs** (unless absolutely necessary, and then marked `sensitive`)
- Pipeline **logs** (`TF_LOG=DEBUG` can print values, so use it carefully)

Pass required secrets through **environment variables** from the CI secret store:

```bash
export TF_VAR_db_password="$(aws secretsmanager get-secret-value --secret-id prod/db --query SecretString --output text)"
```

---

## 🛡️ If a secret already leaked from the state

1. **Rotate** the secret (change the password/key).
2. Check access logs for who read the state file.
3. Tighten access to the state storage.
4. Move to one of the patterns above so it doesn't happen again.

---

### 🔗 Related
- [Several engineers overwrite each other's changes](01-team-state-locking.md)
- [Secret committed to Git](../devsecops/02-secret-committed-to-git.md)
