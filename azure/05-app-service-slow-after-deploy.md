# Azure App Service is slow (or down) right after every deployment

> **Level:** Beginner → Intermediate · **Topic:** Azure App Service

---

## 🧩 Scenario

> After each deployment to **Azure App Service**, users see errors and very slow responses for 2–5 minutes. Then everything is fine until the next deployment. How do you get smooth, zero-downtime deployments?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **App Service plan** | The VMs (instances) your web app runs on. |
| **Deployment slot** | A separate, live copy of your app (e.g., `staging`) with its own URL, on the same plan. |
| **Swap** | Exchange the staging and production slots. Production instantly runs the version that was warmed up in staging. |
| **Warm-up** | Calling the app before it gets real traffic, so caches, JIT compilation and connections are ready. |
| **Cold start** | The first requests to a freshly started app are slow. |

---

## 🛠️ Step-by-step

### Step 1 — Find out what happens during deployment

- **Application Insights → Live Metrics / Failures / Performance:** errors and slow requests during the deploy window.
- **App Service → Diagnose and solve problems → Availability and Performance:** restarts, slow start, memory.
- Deployment logs (Deployment Center / Kudu).

Typical finding: the deployment **restarts the app in place**, so while it starts up (cold start), requests fail or wait.

### Step 2 — Deploy to a staging slot and swap

```bash
# Create a staging slot (Standard tier or higher)
az webapp deployment slot create -g rg-prod -n shop-api --slot staging

# Deploy the new version to staging (not production)
az webapp deploy -g rg-prod -n shop-api --slot staging --src-path app.zip --type zip

# Test staging: https://shop-api-staging.azurewebsites.net/health

# Swap staging into production
az webapp deployment slot swap -g rg-prod -n shop-api --slot staging --target-slot production
```

During a swap, Azure **warms up** the staging instances first, then switches traffic. Users get the new version **already started**.

### Step 3 — Configure warm-up properly

Tell App Service which URL to call before swapping:

```bash
az webapp config appsettings set -g rg-prod -n shop-api --slot staging \
  --settings WEBSITE_SWAP_WARMUP_PING_PATH=/health WEBSITE_SWAP_WARMUP_PING_STATUSES=200
```

For .NET, you can also use `applicationInitialization` in `web.config` to pre-load important pages.

### Step 4 — Mark settings that must NOT move during a swap

Some settings belong to the **slot**, not the code (e.g., the staging slot should point to the staging database). Mark them as **deployment slot settings** ("sticky"):

Portal → Configuration → Application settings → tick **Deployment slot setting**.

### Step 5 — Check the other usual causes

| Cause | Fix |
|---|---|
| **Health check** not configured | Enable **Health check** (`/health`), so unhealthy instances are removed from the load balancer |
| Only **1 instance** | Use at least **2 instances**, so one can restart while the other serves |
| **Always On** disabled | Turn it on, so the app isn't unloaded when idle |
| App does heavy work at startup | Move it to background tasks; lazy-load |
| Plan too small (CPU/memory maxed during startup) | Scale up the plan, or scale out |
| ARR affinity (sticky sessions) on | Turn it off for stateless apps, so traffic spreads evenly |

### Step 6 — Roll back fast

If the new version misbehaves after the swap, **swap again**. The previous version is still in the staging slot, already warm.

---

## 🛡️ Good habits

- Use slots in the **pipeline**: deploy → test staging → swap (Azure DevOps and GitHub Actions both support it).
- Auto-swap only if you have good automated tests on the staging slot.
- Alerts on failed requests and response time in Application Insights.

---

### 🔗 Related
- [Azure DevOps: deploying safely from Dev to Prod](01-azure-devops-multi-env-pipeline.md)
- [Choosing a deployment strategy](../cicd/07-deployment-strategies.md)
