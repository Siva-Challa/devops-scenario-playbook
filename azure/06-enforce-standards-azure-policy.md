# Enforcing standards across subscriptions with Azure Policy

> **Level:** Intermediate · **Topic:** Azure governance

---

## 🧩 Scenario

> Your organisation has 15 Azure subscriptions. Resources keep appearing **without tags**, in **unapproved regions**, with **public IPs** on VMs, and storage accounts open to the internet. How do you enforce rules automatically across everything?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Azure Policy** | Rules that Azure checks when resources are created or changed (and on existing resources). |
| **Policy definition** | One rule, e.g., *"allowed locations"*. |
| **Initiative (policy set)** | A group of policies assigned together, e.g., "Company baseline". |
| **Assignment** | Applying a policy/initiative to a **scope**: management group, subscription or resource group. |
| **Effect** | What happens when a resource breaks the rule: `Audit`, `Deny`, `Modify`, `DeployIfNotExists`, `Append`. |
| **Management group** | A folder above subscriptions. Policies assigned here apply to all subscriptions below. |

---

## 🧭 Choosing the effect

| Effect | Use for |
|---|---|
| **Audit** | Just report non-compliance (good for a first rollout) |
| **Deny** | Block creation (no public storage, only approved regions) |
| **Modify** | Fix automatically (add a missing tag, inherit tags from the resource group) |
| **DeployIfNotExists** | Deploy something missing (diagnostic settings, Defender, backup) |

---

## 🛠️ Step-by-step

### Step 1 — Organise subscriptions with management groups

```
Tenant Root Group
└── Company
    ├── Platform        (connectivity, identity, management)
    ├── Landing Zones
    │   ├── Corp        (internal apps)
    │   └── Online      (internet-facing apps)
    └── Sandbox
```

### Step 2 — Assign built-in policies at the management group level

**Allowed locations (Deny):**

```bash
az policy assignment create \
  --name allowed-locations \
  --scope /providers/Microsoft.Management/managementGroups/Company \
  --policy e56962a6-4747-49cd-b67b-bf8b01975c4c \
  --params '{ "listOfAllowedLocations": { "value": ["australiaeast", "australiasoutheast"] } }'
```

**Useful built-in policies:**

| Policy | Effect |
|---|---|
| Allowed locations | Deny |
| Storage accounts should prevent public access | Deny |
| Network interfaces should not have public IPs | Deny |
| Require a tag on resource groups | Deny |
| Inherit a tag from the resource group if missing | Modify |
| Configure diagnostic settings to Log Analytics | DeployIfNotExists |
| Azure Defender plans should be enabled | DeployIfNotExists / Audit |

### Step 3 — Write a custom policy when needed

**Require an `owner` tag on every resource:**

```json
{
  "mode": "Indexed",
  "policyRule": {
    "if": {
      "field": "tags['owner']",
      "exists": "false"
    },
    "then": {
      "effect": "deny"
    }
  }
}
```

### Step 4 — Roll out safely

1. Assign with **Audit** (or `enforcementMode: DoNotEnforce`) first.
2. Look at the **Compliance** dashboard; fix existing resources (**remediation tasks** for Modify/DeployIfNotExists policies).
3. Switch to **Deny**.
4. Create **exemptions** (with an expiry date and a reason) for approved exceptions.

### Step 5 — Manage policy as code

Keep definitions and assignments in **Git** (Terraform `azurerm_policy_definition` / `azurerm_management_group_policy_assignment`, Bicep, or Enterprise Policy as Code), deployed by a pipeline.

---

## 🧩 Policy + pipeline scanning = two layers

| Layer | Catches |
|---|---|
| **IaC scanning in CI** (Checkov, tfsec) | Problems **before** deployment, with fast feedback to developers |
| **Azure Policy** | Everything, including portal and CLI changes, as the **final guardrail** |

---

## 🛡️ Good habits

- Start from Microsoft's **Azure Landing Zone** policy baseline instead of building everything from scratch.
- Review compliance monthly.
- Combine with **Microsoft Defender for Cloud** recommendations and secure score.

---

### 🔗 Related
- [An Azure Storage account was exposed to the internet](03-storage-account-exposed.md)
- [Enforcing standards in Terraform with policy as code](../terraform/12-enforce-standards-policy-as-code.md)
