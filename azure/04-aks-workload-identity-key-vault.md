# AKS pods reading Key Vault secrets without storing credentials

> **Level:** Intermediate · **Topic:** Azure AKS security

---

## 🧩 Scenario

> An application on **AKS** needs a database password and an API key stored in **Azure Key Vault**. Today the app uses a service principal **client secret** saved in a Kubernetes Secret, and that secret expires every year and breaks production. How do you give pods access to Key Vault **without any stored credentials**?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Microsoft Entra Workload ID** | Lets a Kubernetes ServiceAccount act as an Azure identity, using OIDC federation. No secrets. |
| **Managed identity** | An Azure identity managed by Azure itself. No password to handle. |
| **Federated credential** | A trust rule: *"tokens from this AKS cluster, for this ServiceAccount, may act as this managed identity"*. |
| **Secrets Store CSI Driver** | Mounts Key Vault secrets into pods as files (and optionally as Kubernetes Secrets). |
| **AAD Pod Identity** | The **old, deprecated** approach. Don't use it for new work. |

---

## 🧭 How it works

```
Pod (ServiceAccount: orders-api)
  → AKS issues a signed token for that ServiceAccount (OIDC issuer)
  → Entra ID checks the federated credential on the managed identity
  → returns an Azure access token
  → the pod reads secrets from Key Vault
```

---

## 🛠️ Step-by-step setup

### Step 1 — Enable the OIDC issuer and Workload Identity on the cluster

```bash
az aks update -g rg-prod -n aks-prod --enable-oidc-issuer --enable-workload-identity

OIDC_ISSUER=$(az aks show -g rg-prod -n aks-prod --query oidcIssuerProfile.issuerUrl -o tsv)
```

### Step 2 — Create a user-assigned managed identity

```bash
az identity create -g rg-prod -n id-orders-api
CLIENT_ID=$(az identity show -g rg-prod -n id-orders-api --query clientId -o tsv)
PRINCIPAL_ID=$(az identity show -g rg-prod -n id-orders-api --query principalId -o tsv)
```

### Step 3 — Give it access to Key Vault (RBAC model)

```bash
KV_ID=$(az keyvault show -n kv-orders-prod --query id -o tsv)
az role assignment create \
  --assignee-object-id $PRINCIPAL_ID --assignee-principal-type ServicePrincipal \
  --role "Key Vault Secrets User" \
  --scope $KV_ID
```

### Step 4 — Create the federated credential (trust one ServiceAccount)

```bash
az identity federated-credential create \
  --name fc-orders-api \
  --identity-name id-orders-api \
  --resource-group rg-prod \
  --issuer "$OIDC_ISSUER" \
  --subject system:serviceaccount:orders:orders-api \
  --audiences api://AzureADTokenExchange
```

### Step 5 — Create the ServiceAccount and use it in the pod

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: orders-api
  namespace: orders
  annotations:
    azure.workload.identity/client-id: "<CLIENT_ID>"
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: orders-api
  namespace: orders
spec:
  template:
    metadata:
      labels:
        app: orders-api
        azure.workload.identity/use: "true"     # required label
    spec:
      serviceAccountName: orders-api
      containers:
        - name: app
          image: myacr.azurecr.io/orders-api:3f9a2c1
```

The app can now use the Azure SDK's `DefaultAzureCredential` to read Key Vault directly.

### Step 6 (optional) — Mount secrets as files with the CSI driver

```bash
az aks enable-addons -g rg-prod -n aks-prod --addons azure-keyvault-secrets-provider
```

```yaml
apiVersion: secrets-store.csi.x-k8s.io/v1
kind: SecretProviderClass
metadata:
  name: orders-kv
  namespace: orders
spec:
  provider: azure
  parameters:
    clientID: "<CLIENT_ID>"
    keyvaultName: kv-orders-prod
    tenantId: "<TENANT_ID>"
    objects: |
      array:
        - |
          objectName: db-password
          objectType: secret
```

Mount it as a `csi` volume in the pod, and the secret appears as `/mnt/secrets/db-password`.

---

## 🔍 Troubleshooting

| Error | Check |
|---|---|
| `AADSTS70021: No matching federated identity record found` | The `subject` must be exactly `system:serviceaccount:<namespace>:<name>`; the issuer URL must match |
| Token not injected | Pod is missing the `azure.workload.identity/use: "true"` label; restart pods after changes |
| `403 Forbidden` from Key Vault | Missing role assignment, or the vault uses **access policies** instead of RBAC; network firewall on the vault |
| Works in dev, not prod | Different vault, identity or tenant ID |

---

## 🛡️ Good habits

- **One managed identity per app**, least privilege on specific vaults.
- Private endpoints for Key Vault; disable public network access.
- The same pattern exists on **EKS** (Pod Identity/IRSA) and **GKE** (Workload Identity).

---

### 🔗 Related
- [Giving EKS pods access to AWS without access keys](../aws/11-eks-pod-aws-access.md)
- [How do you handle secrets with GitOps?](../gitops/03-secrets-in-gitops.md)
