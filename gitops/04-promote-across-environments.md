# Promoting releases from Dev to Prod with GitOps

> **Level:** Intermediate · **Topic:** GitOps release flow

---

## 🧩 Scenario

> You run Argo CD with three environments: dev, staging and prod. Some people want a **Git branch per environment** (`dev`, `staging`, `main`). Others want **folders**. How should promotion work, and how do you avoid environments drifting apart?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Promotion** | Moving a tested version to the next environment. In GitOps, it's a **Git change**. |
| **Environment overlay** | The small set of settings that differ per environment (Kustomize overlays or Helm values files). |
| **Branch-per-environment** | Each environment has its own Git branch; promotion = merge one branch into the next. |
| **Folder-per-environment** | One branch (`main`); each environment is a folder; promotion = change a value in the next folder. |

---

## ⚖️ Branches vs folders

| | Branch per environment | Folder per environment ✅ |
|---|---|---|
| How promotion works | Merge `dev` → `staging` → `main` | PR that changes the image tag in `envs/prod/` |
| Environment-specific settings | Must stay different on each branch, so merges keep conflicting | Live in separate files, so no conflicts |
| Seeing what runs where | Compare branches | Look at the folders side by side on `main` |
| Risk of drift | High: branches slowly diverge | Low: one branch, clearly separated differences |

**Most GitOps teams recommend folders on one branch.**

---

## 🗂️ Recommended layout (Kustomize)

```
k8s-config/
└── apps/web/
    ├── base/
    │   ├── deployment.yaml
    │   ├── service.yaml
    │   └── kustomization.yaml
    └── envs/
        ├── dev/
        │   └── kustomization.yaml
        ├── staging/
        │   └── kustomization.yaml
        └── prod/
            ├── kustomization.yaml
            └── replicas-patch.yaml
```

**`envs/prod/kustomization.yaml`:**

```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
  - ../../base
patches:
  - path: replicas-patch.yaml
images:
  - name: myrepo/web
    newTag: 3f9a2c1          # ← promotion changes ONLY this line
configMapGenerator:
  - name: web-config
    literals:
      - LOG_LEVEL=warn
```

Each Argo CD Application points to one folder:

```yaml
spec:
  source:
    repoURL: https://github.com/acme/k8s-config
    targetRevision: main
    path: apps/web/envs/prod
```

---

## 🛠️ The promotion flow

```
1. CI builds image 3f9a2c1
2. CI updates envs/dev       (automatic commit)        → Argo CD deploys to dev
3. Tests pass in dev → PR updates envs/staging          → merge → deploys to staging
4. E2E tests pass       → PR updates envs/prod          → review + approve → merge → prod
```

Promotion PRs can be created by CI, by a small script, or by tools like **Kargo** or **Argo CD Image Updater**.

```bash
# promote whatever is in staging to prod
TAG=$(yq '.images[0].newTag' apps/web/envs/staging/kustomization.yaml)
yq -i ".images[0].newTag = \"$TAG\"" apps/web/envs/prod/kustomization.yaml
git checkout -b promote-web-$TAG
git commit -am "web: promote $TAG to prod"
git push -u origin HEAD && gh pr create --fill
```

---

## 🛡️ Keeping environments consistent

- Put **as much as possible in `base/`**; overlays only contain real differences (replicas, resources, URLs, log level).
- Review the overlays regularly: if dev has settings prod doesn't, ask why.
- Use **CODEOWNERS** so `envs/prod/` changes need approval from the right people.
- Render and diff manifests in CI (`kustomize build envs/prod | kubeconform`) to catch errors before Argo CD does.

---

### 🔗 Related
- [How does CI hand off to GitOps CD?](02-ci-to-gitops-handoff.md)
- [Build once, promote the same artifact](../cicd/04-promote-same-artifact.md)
