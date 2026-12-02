# How does CI hand off to GitOps CD?

> **Level:** Intermediate · **Topic:** GitOps design

---

## 🧩 Scenario

> Your team is moving from "the pipeline runs `kubectl apply`" to **GitOps with Argo CD**. Developers ask: *"So after CI builds my image, how does the new version actually reach the cluster? Who updates what?"* Design the flow.

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **CI (Continuous Integration)** | Build, test, scan, and push the image. |
| **CD with GitOps** | Deployment happens when the **config repo** changes; Argo CD/Flux **pulls** it into the cluster. |
| **Push vs pull deployment** | Push = the pipeline connects to the cluster. Pull = an agent inside the cluster pulls from Git. |
| **App repo vs config repo** | The app repo has source code. The config repo has Kubernetes manifests/Helm values per environment. |

---

## 🧭 The flow

```
 App repo                       Config repo (GitOps)              Cluster
──────────                      ─────────────────────             ───────
 commit
   │
   ▼
 CI: build → test → scan
   → push image  myrepo/web:3f9a2c1
   │
   ▼
 CI updates the image tag ───►  envs/dev/web/values.yaml
 (commit or pull request)        image.tag: 3f9a2c1
                                       │
                                       ▼
                                 Argo CD notices the change ───► syncs → new pods
```

**CI never needs cluster credentials.** Only Argo CD, running **inside** the cluster, changes it. This is a big security improvement.

---

## 🛠️ Three ways to update the config repo

### Option 1 — CI commits directly (fast, good for dev)

```yaml
- name: Bump image tag in dev
  run: |
    git clone https://x-access-token:${{ secrets.CONFIG_REPO_TOKEN }}@github.com/acme/k8s-config.git
    cd k8s-config
    yq -i '.image.tag = "${{ github.sha }}"' envs/dev/web/values.yaml
    git commit -am "web: deploy ${{ github.sha }} to dev"
    git push
```

### Option 2 — CI opens a pull request (good for prod)

The PR is reviewed and approved, and **merging it is the deployment**. Git history becomes the audit trail of who approved what.

```bash
gh pr create --repo acme/k8s-config \
  --title "web: promote 3f9a2c1 to prod" \
  --body "Tested in staging: <link to test results>"
```

### Option 3 — Let a tool watch the registry

**Argo CD Image Updater** or **Flux image automation** watch the container registry and update the config repo when a new matching tag appears.

```yaml
# Argo CD Image Updater annotations on the Application
metadata:
  annotations:
    argocd-image-updater.argoproj.io/image-list: web=myrepo/web
    argocd-image-updater.argoproj.io/web.update-strategy: newest-build
    argocd-image-updater.argoproj.io/write-back-method: git
```

---

## 🗂️ Example config repo layout

```
k8s-config/
├── apps/
│   └── web/
│       ├── base/                 # shared manifests (Kustomize) or the Helm chart
│       └── overlays/
│           ├── dev/              # image tag + dev settings
│           ├── staging/
│           └── prod/
└── argocd/
    └── applications.yaml         # Argo CD Applications / ApplicationSets
```

---

## ⚖️ Separate repos or the same repo?

| Separate app and config repos | Config inside the app repo |
|---|---|
| ✅ Clear separation; CI commits don't trigger CI loops | ✅ Simpler for small teams |
| ✅ Different permissions (devs vs platform) | ❌ Image-tag commits re-trigger CI (needs path filters) |
| ✅ One place to see what runs in each environment | ❌ Harder to see all environments together |

Most teams with several services choose **separate config repos**.

---

## 🛡️ Good habits

- Use **immutable tags** (commit SHA) or digests in the config repo, never `latest`.
- Make CI wait for Argo CD to report **Healthy** (e.g., `argocd app wait web --health`) before running post-deploy tests.
- Protect the prod part of the config repo with **CODEOWNERS** and required reviews.

---

### 🔗 Related
- [Promoting releases across environments with GitOps](04-promote-across-environments.md)
- [Build once, promote the same artifact](../cicd/04-promote-same-artifact.md)
