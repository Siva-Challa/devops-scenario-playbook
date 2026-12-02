# The Terraform state file was deleted or corrupted

> **Level:** Intermediate → Advanced · **Topic:** Terraform state recovery

---

## 🧩 Scenario

> Someone accidentally deleted `prod/network/terraform.tfstate` from the S3 bucket (or a bad manual edit corrupted it). Now `terraform plan` wants to **create everything from scratch**: the VPC, subnets, gateways, all of which already exist. How do you recover?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **State** | Terraform's record of which real resources belong to which code. Without it, Terraform thinks **nothing exists**. |
| **Bucket versioning** | S3/Azure Blob/GCS keep **old versions** of a file when it's overwritten or deleted. |
| **Serial / lineage** | Fields inside the state file. `serial` increases on every change; `lineage` identifies a state's history. |
| **Import** | Re-attach an existing real resource to Terraform's state. |

> ⚠️ **Don't run `apply`** while the state is missing. Terraform would try to create duplicates, or fail on name conflicts halfway through.

---

## 🛠️ Step-by-step recovery

### Step 1 — Freeze changes

Stop pipelines for that state, and tell the team not to run Terraform there.

### Step 2 — Restore a previous version (if versioning is on)

**AWS S3:**

```bash
aws s3api list-object-versions \
  --bucket acme-terraform-state \
  --prefix prod/network/terraform.tfstate \
  --query '{Versions:Versions[].{Id:VersionId,Modified:LastModified,Latest:IsLatest},Deletes:DeleteMarkers[].{Id:VersionId,Modified:LastModified}}'
```

If it was **deleted**, there's a **delete marker** on top. Remove it to bring the file back:

```bash
aws s3api delete-object \
  --bucket acme-terraform-state \
  --key prod/network/terraform.tfstate \
  --version-id <delete-marker-version-id>
```

If it was **corrupted**, download a good older version and upload it again:

```bash
aws s3api get-object --bucket acme-terraform-state \
  --key prod/network/terraform.tfstate \
  --version-id <good-version-id> good.tfstate

terraform state push good.tfstate
```

> `terraform state push` refuses a state with a lower `serial` or a different `lineage` than the current one, to protect you. Only use `-force` if you understand why it differs.

**Azure Storage:** restore from **blob versioning** or **soft delete**. **GCS:** restore a noncurrent object version.

**HCP Terraform / Terraform Cloud:** *Workspace → States* shows every previous state version, and you can roll back to one.

### Step 3 — Verify

```bash
terraform plan
```

Ideally: **No changes**, or only the small changes made since that backup. If recent applies are missing from the restored version, the plan will show them; review carefully before applying.

### Step 4 — No backup? Rebuild the state with imports

This is slow but possible. Write (or keep) the code, then add an `import` block for each resource:

```hcl
import {
  to = aws_vpc.main
  id = "vpc-0a1b2c3d4e5f67890"
}
import {
  to = aws_subnet.private["a"]
  id = "subnet-0123456789abcdef0"
}
```

```bash
terraform plan    # repeat until it shows only imports, no create/destroy
terraform apply
```

Tools like **Terraformer** or `terraform plan -generate-config-out` help with many resources.

---

## 🛡️ Prevention

| Control | How |
|---|---|
| **Versioning ON** for the state bucket/container | The single most important protection |
| **Deny deletes** on the state bucket | Bucket policy denying `s3:DeleteObject` except for a break-glass role; **MFA delete** |
| **Replication** to another region/account | Survives an account-level mistake |
| **Least privilege** | Only the CI role can write state; humans read-only |
| **Never edit state files by hand** | Use `terraform state mv/rm`, `moved`/`removed`/`import` blocks |
| **Small states** | Losing one small state is much easier to rebuild |

---

### 🔗 Related
- [Several engineers keep overwriting each other's changes](01-team-state-locking.md)
- [Bringing manually created resources under Terraform](07-import-existing-resources.md)
