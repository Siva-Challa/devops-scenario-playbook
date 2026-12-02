# Pod stuck in ImagePullBackOff / ErrImagePull

> **Level:** Beginner · **Topic:** Kubernetes troubleshooting

---

## 🧩 Scenario

> After a deployment, the new pods show `ErrImagePull`, then `ImagePullBackOff`. The application never starts. How do you troubleshoot it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Image** | The packaged application (e.g., `myrepo/my-app:1.4.2`) stored in a registry. |
| **Registry** | Where images are stored: Docker Hub, Amazon ECR, Azure ACR, Google Artifact Registry, Harbor… |
| **Tag** | The version label of an image (`1.4.2`, `latest`). |
| **ErrImagePull** | The node tried to download the image and failed. |
| **ImagePullBackOff** | It failed several times, so Kubernetes waits longer before each retry. |
| **imagePullSecret** | Credentials that let a node log in to a **private** registry. |

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Read the exact error

```bash
kubectl describe pod my-app-5f7c9d8b6-k2j9q
```

```
Events:
  Warning  Failed   kubelet  Failed to pull image "myrepo/my-app:1.4.3":
           rpc error: code = NotFound desc = manifest for myrepo/my-app:1.4.3 not found
  Warning  Failed   kubelet  Error: ErrImagePull
  Normal   BackOff  kubelet  Back-off pulling image "myrepo/my-app:1.4.3"
```

The message after `Failed to pull image` tells you which problem you have.

### Step 2 — Match the message to the cause

| Message contains | Meaning |
|---|---|
| `not found` / `manifest unknown` | The **image name or tag doesn't exist** (typo, or the CI pipeline never pushed it) |
| `unauthorized` / `authentication required` / `denied` | **No permission** to pull from a private registry |
| `i/o timeout` / `no such host` | The node **can't reach the registry** (network/DNS/firewall) |
| `toomanyrequests` | **Rate limit** hit (common with Docker Hub anonymous pulls) |
| `no matching manifest for linux/amd64` | Image was built for a **different CPU architecture** |

### Step 3 — Check that the image really exists

```bash
# Docker Hub / any registry from your laptop
docker pull myrepo/my-app:1.4.3

# Amazon ECR
aws ecr describe-images --repository-name my-app --image-ids imageTag=1.4.3
```

If it doesn't exist, check the CI pipeline: did the build/push step fail, or push a different tag?

### Step 4 — Check registry credentials (private registries)

```bash
kubectl get pod my-app-5f7c9d8b6-k2j9q -o jsonpath='{.spec.imagePullSecrets}'
kubectl get secret regcred -n my-namespace
```

Create a pull secret if it's missing:

```bash
kubectl create secret docker-registry regcred \
  --docker-server=myregistry.example.com \
  --docker-username=myuser \
  --docker-password='mypassword' \
  -n my-namespace
```

And reference it in the pod spec:

```yaml
spec:
  imagePullSecrets:
    - name: regcred
```

> ☁️ **On EKS with ECR**, nodes usually pull using their **IAM role**, not a secret. Make sure the node role has the `AmazonEC2ContainerRegistryReadOnly` policy.
> **On AKS with ACR**, attach the registry to the cluster: `az aks update -n myAKS -g myRG --attach-acr myACR`.

### Step 5 — Check network access from the node

If the error is a timeout, test from inside the cluster:

```bash
kubectl run nettest --rm -it --image=busybox -- sh
nslookup myregistry.example.com
wget -qO- https://myregistry.example.com/v2/   # should return 401, which is fine: it means it's reachable
```

On private subnets (no internet), the nodes need a **NAT gateway** or **VPC endpoints** for the registry (for ECR: `ecr.api`, `ecr.dkr`, and the **S3 gateway endpoint**, because image layers are stored in S3).

---

## 🔍 Common causes and fixes

| Cause | Fix |
|---|---|
| Typo in image name/tag | Correct the image in the Deployment |
| CI didn't push the image | Fix the pipeline; deploy only after a successful push |
| Missing/expired pull secret | Create or refresh the `imagePullSecret` |
| Node IAM role lacks ECR permissions | Attach `AmazonEC2ContainerRegistryReadOnly` |
| Private subnet with no route to registry | Add a NAT gateway or registry VPC endpoints |
| Docker Hub rate limit | Log in for pulls, or mirror images to your own registry |
| Wrong architecture | Build multi-arch: `docker buildx build --platform linux/amd64,linux/arm64` |

---

## 🛡️ Prevention

- Deploy using the **exact tag or digest** the pipeline just pushed, never a hand-typed tag.
- Avoid `latest`. Use versioned tags (e.g., the Git commit SHA).
- Mirror public base images into your **own registry** to avoid rate limits and outages.
- Add a pipeline step that verifies the image exists before deploying.

---

### 🔗 Related
- [Pod stuck in CrashLoopBackOff](01-pod-crashloopbackoff.md)
- [New image pushed, but pods still run the old version](11-old-image-still-running.md)
