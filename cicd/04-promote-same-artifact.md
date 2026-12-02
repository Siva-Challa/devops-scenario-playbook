# Build once, promote the same artifact from Dev to Prod

> **Level:** Beginner → Intermediate · **Topic:** CI/CD design

---

## 🧩 Scenario

> Your pipeline currently **rebuilds** the application separately for Dev, QA and Production. A bug appeared in Prod that never showed up in QA. How should the pipeline be designed so that what you tested is exactly what you release?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Artifact** | The output of a build: a Docker image, JAR, ZIP, etc. |
| **Promotion** | Moving the **same** artifact to the next environment (Dev → QA → Prod) instead of building it again. |
| **Immutable** | Never changes after it's created. |
| **Image digest** | A unique fingerprint of a Docker image (`sha256:…`). The same digest always means the same image. |
| **Environment config** | Settings that differ per environment (database URL, log level, replica count). |

---

## 🧠 Why rebuilding per environment is a problem

Every build can pick up something slightly different:
- a **newer dependency version**,
- a different **base image** (`latest` moved),
- a different **compiler or tool version** on the build machine.

So the "Prod build" is a **different program** from the one QA tested, and bugs can slip through.

```
❌ Rebuild per environment
  commit ─► build ─► Dev
  commit ─► build ─► QA       (3 different artifacts!)
  commit ─► build ─► Prod

✅ Build once, promote
  commit ─► build ─► image:3f9a2c1 ─► Dev ─► QA ─► Prod   (1 artifact)
```

---

## 🛠️ How to design it

### Step 1 — Build once and tag uniquely

Tag the image with the **Git commit SHA**, so it's unique and traceable to the exact code:

```yaml
# GitHub Actions
- name: Build and push
  run: |
    docker build -t myregistry/shop:${{ github.sha }} .
    docker push myregistry/shop:${{ github.sha }}
```

Record the **digest** that comes back from the push. It's the safest reference.

### Step 2 — Keep configuration OUT of the artifact

The image must **not** contain environment-specific settings. Inject them at deploy time:

| Platform | How config is injected |
|---|---|
| Kubernetes | ConfigMaps, Secrets, Helm values per environment, Kustomize overlays |
| ECS | Task definition environment variables + Secrets Manager |
| App Service / VMs | App settings / environment variables |

**Example with Kustomize:**
```
deploy/
├── base/                  # shared deployment.yaml
└── overlays/
    ├── dev/               # replicas: 1, DB_URL=dev-db
    ├── qa/                # replicas: 2, DB_URL=qa-db
    └── prod/              # replicas: 6, DB_URL=prod-db
```

Each overlay sets the **same** image tag but different settings.

### Step 3 — Promote by changing *which* image each environment uses

```
Pipeline:
  build & test ─► push image:3f9a2c1
      │
      ├─► deploy to Dev  (automatic)
      ├─► run integration tests in Dev
      ├─► deploy to QA   (automatic)
      ├─► run E2E tests in QA
      └─► deploy to Prod (manual approval) ─► same image:3f9a2c1
```

With **GitOps (Argo CD / Flux)**, promotion is a Git change: update the image tag in the `prod` overlay through a pull request. The PR history becomes your audit trail.

### Step 4 — Optionally use separate registries or tags per stage

Some teams copy the image into a "prod" registry after approval, **without rebuilding**:

```bash
crane copy myregistry-dev/shop:3f9a2c1 myregistry-prod/shop:3f9a2c1
```

### Step 5 — Sign and verify (extra safety)

Sign the image once at build time, and check the signature before deploying to production:

```bash
cosign sign myregistry/shop@sha256:9f2c...
cosign verify myregistry/shop@sha256:9f2c... --key cosign.pub
```

---

## 🛡️ Good habits

- **Never use `latest`** in deployments.
- Turn on **tag immutability** in the registry (ECR, ACR and Harbor support it), so a tag can never be overwritten.
- Expose a `/version` endpoint showing the Git SHA, and check it after each deploy.
- Keep the **same deployment method** in every environment. Only the config should differ.

---

### 🔗 Related
- [New image pushed, but pods still run the old version](../kubernetes/11-old-image-still-running.md)
- [A bad release reached production](01-bad-release-rollback.md)
