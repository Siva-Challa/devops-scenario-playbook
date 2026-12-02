# You inherit an app and must containerise and deploy it

> **Level:** Beginner → Intermediate · **Topic:** Docker / delivery

---

## 🧩 Scenario

> A development team hands you an existing application that runs on a VM today. Your task: **containerise it and deploy it** (to Kubernetes, ECS or Cloud Run) with a CI/CD pipeline. Nobody has written down how it works. Where do you start?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Twelve-factor app** | Well-known rules for cloud-friendly apps: config in environment variables, logs to stdout, no local state, and so on. |
| **Stateless** | The app doesn't keep important data on its own disk, so any copy can be replaced. |
| **Health endpoint** | A URL (e.g., `/health`) that says whether the app is OK. Used by load balancers and Kubernetes. |

---

## 🛠️ Step-by-step

### Step 1 — Talk to the developers first (discovery)

Ask these questions **before** writing a Dockerfile:

| Area | Questions |
|---|---|
| **Runtime** | Language and version? Build tool? How do you build and start it? |
| **Dependencies** | Database, cache, queue, external APIs? Which versions? |
| **Configuration** | Which settings differ per environment? Any config files? |
| **Secrets** | Passwords, keys, certificates. Where do they live today? |
| **State** | Does it write files to disk (uploads, sessions, temp files)? |
| **Network** | Which port? HTTP/HTTPS? Does it call internal services? |
| **Health** | Is there a health endpoint? How do you know it's working? |
| **Operations** | Logs: where? Scheduled jobs (cron)? Expected traffic? Startup time? |

Write the answers down. This becomes the README/runbook.

### Step 2 — Run it locally in a container

A first Dockerfile (Node.js example):

```dockerfile
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build && npm prune --omit=dev

FROM node:20-alpine
WORKDIR /app
ENV NODE_ENV=production
COPY --from=build /app/dist ./dist
COPY --from=build /app/node_modules ./node_modules
USER node
EXPOSE 8080
CMD ["node", "dist/server.js"]
```

Use **Docker Compose** to run it with its dependencies:

```yaml
services:
  app:
    build: .
    ports: ["8080:8080"]
    environment:
      DB_HOST: db
      DB_PASSWORD: example
    depends_on:
      db: { condition: service_healthy }
  db:
    image: postgres:16
    environment: { POSTGRES_PASSWORD: example }
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
```

### Step 3 — Fix what doesn't fit containers

| Found | Change |
|---|---|
| Config in a file with hard-coded hosts | Read from **environment variables** |
| Logs written to `/var/log/app.log` | Log to **stdout/stderr** |
| Uploads saved to local disk | Store them in **S3 / Blob Storage** |
| Sessions in memory | Move them to **Redis**, or use stateless tokens |
| A cron job inside the server | Separate **scheduled job** (Kubernetes CronJob, EventBridge, Cloud Scheduler) |
| No health endpoint | Add `/health` (and `/ready`) |
| Listens on `localhost` | Listen on `0.0.0.0` |

### Step 4 — Build the CI/CD pipeline

```
commit → build → unit tests → build image (tag = commit SHA) → scan image
→ push to registry → deploy to dev → smoke test → deploy to prod (approval)
```

### Step 5 — Deploy to the platform

Choose based on the team's needs:

| Platform | Good when |
|---|---|
| **Cloud Run / App Runner / Azure Container Apps** | Simple web app, minimal ops, scales to zero |
| **ECS Fargate** | AWS shop, no Kubernetes needed |
| **Kubernetes (EKS/AKS/GKE)** | Many services, an existing platform team, advanced needs |

Add: health checks, resource requests/limits, autoscaling, secrets from a secret manager, logs and metrics.

### Step 6 — Hand over properly

Write a short **README/runbook**: how to build, run locally, deploy, roll back, where the logs and dashboards are, and who owns what. Agree with the dev team who's on call for what.

---

## 🛡️ Good habits

- Keep the **Dockerfile and pipeline in the app's repository**, owned together with the developers.
- Start simple and improve step by step, rather than redesigning everything at once.
- Run the old and new deployments **side by side** for a while, and switch traffic gradually.

---

### 🔗 Related
- ["It works on my machine" but fails in the container](03-works-locally-fails-in-container.md)
- [Build once, promote the same artifact](../cicd/04-promote-same-artifact.md)
