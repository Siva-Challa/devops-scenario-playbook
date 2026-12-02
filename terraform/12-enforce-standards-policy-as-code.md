# Enforcing standards in Terraform with policy as code

> **Level:** Intermediate · **Topic:** Terraform governance

---

## 🧩 Scenario

> Different teams write Terraform for the same cloud accounts. Problems keep appearing: **public S3 buckets**, resources **without owner tags**, huge expensive instance types, unencrypted databases. Reviews miss things. How do you enforce standards automatically?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Policy as code** | Rules written as code and checked automatically, e.g., *"S3 buckets must not be public"*. |
| **Static scanning** | Checks the **Terraform files** before anything is created (Checkov, tfsec, Trivy, KICS). |
| **Plan-time policy** | Checks the **plan output** (what will actually change) with OPA/Conftest or Sentinel. |
| **Cloud guardrails** | Rules enforced **by the cloud itself**, whatever tool is used: AWS SCPs/Config, Azure Policy, GCP Organization Policies. |

---

## 🧭 Use layers

```
① Code scan in PR        →  catches most problems early (seconds)
② Plan policy check      →  catches problems in the real, computed values
③ Cloud guardrails       →  the final safety net, even for console/CLI changes
```

---

## 🛠️ Layer ① — Scan the Terraform code in every PR

```yaml
- name: Checkov
  run: |
    pip install checkov
    checkov -d infra/ --framework terraform --compact --quiet
```

Example finding:

```
Check: CKV_AWS_20: "S3 Bucket has an ACL defined which allows public READ access."
	FAILED for resource: aws_s3_bucket_acl.reports
	File: /infra/s3.tf:12-16
```

To skip a check deliberately, add a **documented** exception next to the resource:

```hcl
resource "aws_s3_bucket" "public_website" {
  #checkov:skip=CKV_AWS_20:Public static website, approved in ticket SEC-142
  bucket = "acme-public-site"
}
```

## 🛠️ Layer ② — Check the plan with OPA / Conftest

Some values are only known in the plan (e.g., values from variables or modules). Convert the plan to JSON and test it:

```bash
terraform plan -out=tfplan
terraform show -json tfplan > plan.json
conftest test plan.json -p policy/
```

**`policy/tags.rego`:** every new resource must have `owner` and `environment` tags.

```rego
package main

required_tags := {"owner", "environment"}

deny contains msg if {
  rc := input.resource_changes[_]
  rc.change.actions[_] == "create"
  tags := object.get(rc.change.after, "tags", {})
  missing := required_tags - {k | tags[k]}
  count(missing) > 0
  msg := sprintf("%s is missing tags: %v", [rc.address, missing])
}
```

**`policy/instance_size.rego`:** only allowed instance types.

```rego
package main

allowed := {"t3.micro", "t3.small", "t3.medium", "m6i.large", "m6i.xlarge"}

deny contains msg if {
  rc := input.resource_changes[_]
  rc.type == "aws_instance"
  not allowed[rc.change.after.instance_type]
  msg := sprintf("%s uses instance type %s, which is not allowed", [rc.address, rc.change.after.instance_type])
}
```

> HCP Terraform / Terraform Enterprise users can use **Sentinel** or **OPA policy sets** built into the platform.

## 🛠️ Layer ③ — Cloud guardrails

| Cloud | Examples |
|---|---|
| **AWS** | S3 **Block Public Access** at account level; **SCPs** (deny unapproved regions, deny disabling CloudTrail); **AWS Config** rules; tag policies |
| **Azure** | **Azure Policy** with `Deny` effects (no public storage, required tags, allowed SKUs/locations) |
| **GCP** | **Organization Policies** (no public IPs, uniform bucket access, allowed regions) |

These also stop **manual** changes in the console.

---

## 🛠️ Make "the right way" the easy way

- Provide **approved modules** (e.g., `modules/s3-bucket`) that are secure and tagged by default.
- **Default tags** at provider level:

```hcl
provider "aws" {
  region = "ap-southeast-2"
  default_tags {
    tags = {
      owner       = "team-orders"
      environment = "prod"
      managed_by  = "terraform"
    }
  }
}
```

---

## 🛡️ Rollout tips

- Start in **warning mode**, fix existing findings, then switch to **blocking**.
- Keep policies in **their own repo**, versioned and reviewed like code.
- Show a clear message telling developers **how** to fix each failure.

---

### 🔗 Related
- [terraform plan wants to destroy the production database](05-plan-destroys-prod-db.md)
- [Design a secure CI/CD pipeline](../devsecops/01-secure-pipeline-design.md)
