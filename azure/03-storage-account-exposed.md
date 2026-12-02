# An Azure Storage account was accidentally exposed to the internet

> **Level:** Intermediate · **Topic:** Azure security

---

## 🧩 Scenario

> A security scan reports that a **storage account containing customer documents** allows **anonymous public access** and is reachable from any network. How do you lock it down right away, check whether data was accessed, and stop it happening again?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Storage account** | Azure's storage service: blobs (files), file shares, queues, tables. |
| **Anonymous blob access** | Anyone with the URL can read the files, with **no login**. |
| **Shared key / account key** | A "master password" for the whole storage account. |
| **SAS token** | A link with permissions built in (e.g., *"read this file until Friday"*). |
| **Private endpoint** | Gives the storage account a **private IP inside your VNet**, so it doesn't need to be on the internet. |
| **Azure Policy** | Rules that **block or flag** non-compliant resources across subscriptions. |

---

## 🛠️ Step-by-step response

### Step 1 — Turn off anonymous access immediately

**Portal:** Storage account → **Settings → Configuration** → *Allow Blob anonymous access* → **Disabled**.

**CLI:**
```bash
az storage account update \
  --name acmecustomerdocs \
  --resource-group rg-prod \
  --allow-blob-public-access false
```

This overrides any container set to "public".

### Step 2 — Restrict network access

```bash
az storage account update \
  --name acmecustomerdocs \
  --resource-group rg-prod \
  --public-network-access Disabled
```

Then allow access only through a **private endpoint**, or at least only from **selected virtual networks and IP addresses** (Networking → Firewalls and virtual networks).

> ⚠️ Check which apps use this storage account **before** cutting network access, or you might break production. If you're unsure, start with "selected networks" and add the known app subnets.

### Step 3 — Rotate keys and SAS tokens

If keys or SAS links may have been shared or leaked:

```bash
az storage account keys renew --account-name acmecustomerdocs --resource-group rg-prod --key key1
az storage account keys renew --account-name acmecustomerdocs --resource-group rg-prod --key key2
```

Rotating the keys also **invalidates SAS tokens** signed with them. Update the apps that used the keys, preferably by moving them to **Microsoft Entra ID authentication** (managed identity) instead.

### Step 4 — Check whether data was accessed

- **Diagnostic settings** → send **StorageBlobLogs** to Log Analytics (turn this on now if it was off).
- Query for anonymous reads:

```kusto
StorageBlobLogs
| where TimeGenerated > ago(30d)
| where AuthenticationType == "Anonymous"
| summarize count() by CallerIpAddress, Uri
| order by count_ desc
```

- **Microsoft Defender for Storage** shows alerts for unusual access patterns.

If customer data was read by unknown parties, follow your company's **incident/breach process** (legal and privacy teams, possible notification requirements).

### Step 5 — Find out how it happened

Check the **Activity Log** for who changed the setting and when (`Microsoft.Storage/storageAccounts/write`). Was it created manually? From an IaC template with the wrong default?

---

## 🛡️ Prevention

| Control | How |
|---|---|
| **Azure Policy (Deny)** | Built-in policies such as *"Storage account public access should be disallowed"* and *"Storage accounts should restrict network access"*, assigned at the **management group** level |
| **No shared keys** | Set `allowSharedKeyAccess = false`; apps use **managed identities** + RBAC (`Storage Blob Data Reader`) |
| **Private endpoints by default** | Built into your Terraform/Bicep modules |
| **Scan IaC before deploy** | Checkov / tfsec / Trivy in the pipeline |
| **Defender for Cloud** | Continuous checks and recommendations |

**Terraform example of a secure default:**

```hcl
resource "azurerm_storage_account" "docs" {
  name                            = "acmecustomerdocs"
  resource_group_name             = "rg-prod"
  location                        = "australiaeast"
  account_tier                    = "Standard"
  account_replication_type        = "ZRS"
  allow_nested_items_to_be_public = false
  public_network_access_enabled   = false
  shared_access_key_enabled       = false
  min_tls_version                 = "TLS1_2"
}
```

---

### 🔗 Related
- [AccessDenied on S3 (the AWS equivalent of permission layers)](../aws/02-s3-access-denied.md)
- [Design a secure CI/CD pipeline](../devsecops/01-secure-pipeline-design.md)
