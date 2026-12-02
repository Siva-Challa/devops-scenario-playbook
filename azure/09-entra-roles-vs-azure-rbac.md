# Entra ID roles vs Azure RBAC roles — who can do what?

> **Level:** Beginner → Intermediate · **Topic:** Azure identity and access

---

## 🧩 Scenario

> A new engineer is a **Global Administrator** in Microsoft Entra ID, but gets `AuthorizationFailed` when trying to create a VM. Another engineer is **Owner** of a subscription but can't create users. Why? How do the two permission systems work?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Microsoft Entra ID** (formerly Azure AD) | The identity system: users, groups, app registrations, sign-in. |
| **Entra ID roles** (directory roles) | Permissions to manage **identity things**: users, groups, apps, licences. E.g., Global Administrator, User Administrator. |
| **Azure RBAC roles** | Permissions to manage **Azure resources**: VMs, storage, networks, Key Vault. E.g., Owner, Contributor, Reader. |
| **Scope** | Where an Azure RBAC role applies: management group → subscription → resource group → resource. Lower levels inherit from higher ones. |
| **PIM** (Privileged Identity Management) | Gives powerful roles **just in time**, for a limited time, with approval. |

---

## 🧭 Two separate systems

| | **Entra ID roles** | **Azure RBAC roles** |
|---|---|---|
| Controls | The **directory** (identities) | **Azure resources** |
| Examples | Global Administrator, User Administrator, Application Administrator | Owner, Contributor, Reader, Key Vault Secrets User, AcrPull |
| Assigned at | Tenant (or administrative unit) | Management group / subscription / resource group / resource |
| Can create users? | ✅ (User Administrator) | ❌ |
| Can create VMs? | ❌ | ✅ (Contributor) |

That explains both engineers:
- **Global Administrator**: full control of the **directory**, but **no** access to resources by default.
- **Subscription Owner**: full control of **resources** in that subscription, but **no** directory permissions.

> 💡 A Global Administrator **can** grant themselves access to all subscriptions (*"Access management for Azure resources"* toggle), but it's off by default and should only be used in emergencies.

---

## 🛠️ Common Azure RBAC roles

| Role | Can do |
|---|---|
| **Owner** | Everything, **including giving access to others** |
| **Contributor** | Create/change/delete resources, but **not** manage access |
| **Reader** | View only |
| **User Access Administrator** | Manage access only |
| Service-specific roles | e.g., `Storage Blob Data Reader`, `Key Vault Secrets User`, `AcrPush`, `Azure Kubernetes Service RBAC Reader` |

> ⚠️ **Management-plane vs data-plane:** *Contributor* on a storage account lets you change its **settings**, but reading **blobs** with Entra ID needs a **data** role like `Storage Blob Data Reader`.

---

## 🛠️ Troubleshooting `AuthorizationFailed`

```
The client 'dev@acme.com' with object id '...' does not have authorization to perform action
'Microsoft.Compute/virtualMachines/write' over scope '/subscriptions/.../resourceGroups/rg-app'
```

The message tells you the **action** and the **scope**. Then:

```bash
az role assignment list --assignee dev@acme.com --all -o table
```

Check:
- Is there a role assignment at that scope (or above)?
- Does the role include that action? (`az role definition list --name Contributor`)
- Is there a **deny assignment** (e.g., from a managed application or Blueprints)?
- Is the role **eligible** in PIM but not **activated**?
- Was the assignment just made? It can take a few minutes; sign out and back in.

---

## 🛡️ Good practice

| Practice | Why |
|---|---|
| Assign roles to **groups**, not individual users | Easier to manage and review |
| **Least privilege** at the **smallest scope** | e.g., Contributor on one resource group, not the whole subscription |
| **PIM** for Owner, User Access Administrator and Global Administrator | No standing admin access |
| Very few Global Administrators (2–4, incl. break-glass accounts) | Limit the blast radius |
| Managed identities for apps (with data-plane roles) | No secrets |
| Regular **access reviews** | Remove access people no longer need |

---

### 🔗 Related
- [AKS pods reading Key Vault secrets without stored credentials](04-aks-workload-identity-key-vault.md)
- [IAM policies vs permission boundaries vs SCPs (AWS)](../aws/19-iam-role-boundary-scp.md)
