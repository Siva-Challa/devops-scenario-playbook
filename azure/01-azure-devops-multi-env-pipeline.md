# Azure DevOps: deploying safely from Dev to Prod

> **Level:** Intermediate · **Topic:** Azure DevOps pipelines

---

## 🧩 Scenario

> Your team deploys to Azure manually, and each environment (Dev, QA, Prod) is set up slightly differently. You're asked to build **one Azure DevOps pipeline** that builds once and deploys to all three, with **approvals before Prod** and **no passwords stored** in the pipeline. How do you design it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **YAML pipeline** | The pipeline defined as code (`azure-pipelines.yml`) in the repo. |
| **Stage** | A big phase: Build, Deploy-Dev, Deploy-QA, Deploy-Prod. |
| **Environment** | An Azure DevOps object representing a target (e.g., `prod`). You attach **approvals and checks** to it. |
| **Service connection** | How the pipeline authenticates to Azure. |
| **Workload identity federation** | A service connection that uses **short-lived tokens**, with no client secret to store or rotate. |
| **Variable group** | A shared set of variables, which can be **linked to Azure Key Vault**. |

---

## 🧭 The pipeline design

```
Commit to main
     │
     ▼
[Build] ─ compile, unit tests, scan, build image ONCE → publish artifact
     │
     ▼
[Deploy Dev] ─ automatic → smoke tests
     │
     ▼
[Deploy QA] ─ automatic → integration/E2E tests
     │
     ▼
[Deploy Prod] ─ ⏸️ waits for APPROVAL (+ checks) → deploy → smoke tests
```

---

## 🛠️ Step-by-step

### Step 1 — Create service connections with workload identity federation

Project settings → **Service connections** → *Azure Resource Manager* → **Workload identity federation**.

Create **separate connections per environment** (e.g., `sc-dev`, `sc-prod`), each with access **only** to its own subscription or resource group. That way, a Dev pipeline job can't touch Prod.

### Step 2 — Create Environments with approvals

Pipelines → **Environments** → create `dev`, `qa`, `prod`.

On `prod`, add **Approvals and checks**:
- **Approvals:** e.g., the release manager or team lead.
- **Business hours:** only deploy during working hours.
- **Branch control:** only the `main` branch can deploy to prod.
- Optional: an **Azure Monitor alerts** check (don't deploy while there's an active incident).

### Step 3 — Keep secrets in Key Vault

Library → **Variable groups** → *Link secrets from an Azure key vault*. Create one group per environment (`vg-dev`, `vg-prod`).

### Step 4 — Write the pipeline

```yaml
trigger:
  branches:
    include: [main]

variables:
  imageTag: $(Build.SourceVersion)          # Git commit SHA

stages:
- stage: Build
  jobs:
  - job: build
    pool: { vmImage: ubuntu-latest }
    steps:
    - script: npm ci && npm test
      displayName: Install and test
    - task: Docker@2
      inputs:
        containerRegistry: acr-connection
        repository: shop-api
        command: buildAndPush
        tags: $(imageTag)

- template: deploy.yml
  parameters: { env: dev, serviceConnection: sc-dev, variableGroup: vg-dev }

- template: deploy.yml
  parameters: { env: qa,  serviceConnection: sc-qa,  variableGroup: vg-qa }

- template: deploy.yml
  parameters: { env: prod, serviceConnection: sc-prod, variableGroup: vg-prod }
```

**`deploy.yml` (a reusable template, so every environment deploys the same way):**

```yaml
parameters:
  - name: env
  - name: serviceConnection
  - name: variableGroup

stages:
- stage: Deploy_${{ parameters.env }}
  variables:
    - group: ${{ parameters.variableGroup }}
  jobs:
  - deployment: deploy
    environment: ${{ parameters.env }}      # approvals/checks on this environment apply here
    pool: { vmImage: ubuntu-latest }
    strategy:
      runOnce:
        deploy:
          steps:
          - task: AzureWebAppContainer@1
            inputs:
              azureSubscription: ${{ parameters.serviceConnection }}
              appName: shop-api-${{ parameters.env }}
              containers: myacr.azurecr.io/shop-api:$(imageTag)
          - script: curl -fsS https://shop-api-${{ parameters.env }}.azurewebsites.net/health
            displayName: Smoke test
```

### Step 5 — Use deployment slots for zero downtime (App Service)

Deploy to a **staging slot**, warm it up and test it, then **swap** into production. If something's wrong, **swap back**, which takes seconds.

---

## 🔍 Common problems

| Problem | Cause / fix |
|---|---|
| `AuthorizationFailed` during deploy | The service connection identity lacks a role on the resource group (give it **Contributor** or a narrower role) |
| Prod stage runs without approval | Approvals must be set on the **Environment** used by a `deployment` job (not a normal job) |
| Different behaviour per environment | Use **one template** for all environments; only variables should differ |
| Key Vault secrets not loaded | The service connection needs **Get/List** on secrets (or the *Key Vault Secrets User* role) |

---

## 🛡️ Good habits

- **Build once**, promote the same image (tagged with the commit SHA).
- Keep the pipeline YAML in Git, reviewed like any other code.
- Infrastructure (App Service, AKS, Key Vault) also deployed as code: **Bicep** or **Terraform** stages in the same pipeline.

---

### 🔗 Related
- [Build once, promote the same artifact](../cicd/04-promote-same-artifact.md)
- [Giving a pipeline cloud access without secret keys](../cicd/05-cloud-credentials-oidc.md)
