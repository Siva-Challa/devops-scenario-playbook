# New image pushed, but pods still run the old version

> **Level:** Beginner → Intermediate · **Topic:** Kubernetes deployments / CI/CD

---

## 🧩 Scenario

> The CI/CD pipeline is green: it built the new image, pushed it, and ran the deploy step. But production still shows the old version. Sometimes half the pods are new and half are old. Why?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Tag** | A human-friendly label for an image version (`v1.4.2`, `latest`). Tags can be **moved** to point at a different image. |
| **Digest** | A unique fingerprint of an image (`sha256:9f2c…`). It never changes. |
| **imagePullPolicy** | When the node downloads the image: `Always`, `IfNotPresent` (use the cached copy if one exists), or `Never`. |
| **Rollout** | The process of replacing old pods with new ones. It starts only when the **pod template changes**. |

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — See which image the pods are actually running

```bash
kubectl get pods -l app=web \
  -o custom-columns=NAME:.metadata.name,IMAGE:.spec.containers[0].image,DIGEST:.status.containerStatuses[0].imageID
```

```
NAME                   IMAGE             DIGEST
web-6f7d8c9b5-abcde    myrepo/web:latest docker.io/myrepo/web@sha256:1111...
web-6f7d8c9b5-fghij    myrepo/web:latest docker.io/myrepo/web@sha256:1111...
```

Compare the digest with the one the pipeline pushed (shown in the pipeline logs or the registry).

### Step 2 — Using the same tag (e.g., `latest`)? That's the usual cause

If the Deployment says `image: myrepo/web:latest` and the pipeline pushes a new `latest`:

1. The Deployment YAML **didn't change**, so Kubernetes sees nothing new and **no rollout happens**.
2. Even if pods restart, nodes with `imagePullPolicy: IfNotPresent` reuse the **old cached** `latest`.

✅ **Fix:** use a **unique tag per build** (e.g., the Git commit SHA) and update the Deployment with it:

```bash
kubectl set image deployment/web web=myrepo/web:3f9a2c1
```

or in the pipeline with Helm:

```bash
helm upgrade web ./chart --set image.tag=$GIT_SHA
```

Even safer: deploy by **digest**, which can never point to a different image:

```yaml
image: myrepo/web@sha256:9f2c4b7e...
```

### Step 3 — Is the rollout stuck? (half old, half new)

```bash
kubectl rollout status deployment/web
```

```
Waiting for deployment "web" rollout to finish: 2 of 4 updated replicas are available...
```

If new pods are failing (CrashLoopBackOff, failing readiness), the rollout **pauses safely**, and the old pods keep running. That's why you see a mix.

```bash
kubectl get rs -l app=web           # old and new ReplicaSets side by side
kubectl describe deployment web     # look for "ProgressDeadlineExceeded"
```

Fix the new pods (see [CrashLoopBackOff](01-pod-crashloopbackoff.md)) or roll back.

Other reasons a rollout stops:
- A **paused** rollout (`kubectl rollout resume deployment/web`).
- Not enough cluster capacity for the surge pods (new pods stay `Pending`).
- A **PodDisruptionBudget** blocking removal of old pods.

### Step 4 — Using GitOps (Argo CD / Flux)?

With GitOps, the pipeline usually **doesn't** deploy directly. It must update the image tag in the **Git config repo**, and then Argo CD/Flux syncs it.

```bash
argocd app get web
```

Check:
- Did the pipeline **commit** the new tag to the config repo?
- Is the app `Synced`, or `OutOfSync` with auto-sync turned off?
- Is Argo CD watching the right **branch / path**?

### Step 5 — Is the app itself caching?

Sometimes the new pods run, but users see old content because of a **CDN or browser cache**. Check the response headers and the version endpoint directly against a pod.

---

## 🔍 Common causes and fixes

| Cause | Fix |
|---|---|
| Same tag reused (`latest`) | Unique tag per build (commit SHA) or digest |
| `IfNotPresent` with a reused tag | Stop reusing tags (better than setting `Always`) |
| Rollout stuck on failing new pods | Fix the new version or roll back |
| GitOps repo not updated / not synced | Make the pipeline update the config repo; check Argo CD sync |
| Deployed to the wrong cluster/namespace | Check the pipeline's kube context and namespace |
| CDN/browser cache | Cache-busting file names; invalidate the CDN |

---

## 🛡️ Prevention

- **Never deploy `latest`** to production; make tags immutable in the registry (ECR supports *tag immutability*).
- Expose a `/version` endpoint showing the Git SHA, and have the pipeline check it **after** deploying.
- Make the pipeline wait for `kubectl rollout status` and **fail** if the rollout doesn't complete.

---

### 🔗 Related
- [Pod stuck in ImagePullBackOff](03-imagepullbackoff.md)
- [Promote the same artifact from Dev to Prod](../cicd/04-promote-same-artifact.md)
- [Deployment succeeded, but traffic still goes to the old version](27-traffic-still-goes-to-old-version.md)
