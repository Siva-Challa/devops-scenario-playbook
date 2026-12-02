# A secret was found inside a published Docker image

> **Level:** Intermediate · **Topic:** Docker security

---

## 🧩 Scenario

> A security scan finds an **AWS access key** inside one of the layers of an image that's already pushed to your registry and running in production. What do you do right now, and how do you stop it happening again?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Layer** | Each Dockerfile step creates a layer. **Every layer is kept in the image**, even if a later step deletes a file. |
| **Build-time secret** | A secret needed *while building* (e.g., a token to download private packages). |
| **Runtime secret** | A secret the app needs *while running* (DB password, API key). |
| **Secret rotation** | Replacing a secret with a new one and disabling the old one. |

> 💡 Deleting a secret in a later layer does **not** remove it. Anyone who pulls the image can extract every layer and read it.

---

## 🧠 How secrets usually end up in images

```dockerfile
COPY . .                              # copies .env, credentials files, keys...
ARG AWS_SECRET_ACCESS_KEY             # build args are visible in image history
RUN echo $NPM_TOKEN > ~/.npmrc && npm install && rm ~/.npmrc   # the token stays in this layer
ENV DB_PASSWORD=SuperSecret123        # ENV values are stored in the image config
```

Anyone can see them:

```bash
docker history --no-trunc myapp:1.4
docker inspect myapp:1.4 | grep -i -A3 env
```

---

## 🛠️ Step-by-step response

### Step 1 — Revoke and rotate the secret immediately

This is the **most important step**, and it comes before any cleanup. Assume the key is already leaked.

```bash
# AWS example
aws iam update-access-key --user-name ci-user --access-key-id AKIA... --status Inactive
aws iam create-access-key --user-name ci-user        # new key for the apps that need it
aws iam delete-access-key --user-name ci-user --access-key-id AKIA...
```

Update every system that legitimately used the old key.

### Step 2 — Check whether it was misused

- **AWS CloudTrail:** search for API calls made with that access key ID, especially from unknown IPs, new regions, or calls like `CreateUser`, `RunInstances` (crypto-mining is common).
- Check the registry: is the image **public**? Who pulled it?

### Step 3 — Rebuild the image without the secret

Remove the secret from the Dockerfile and the build context, rebuild, redeploy, then **delete the old image tags** from the registry.

### Step 4 — Was it in Git too?

If the secret was committed to the repo, it's also in Git history (see [Secret committed to Git](../devsecops/02-secret-committed-to-git.md)).

---

## ✅ The right way to handle secrets

### For build-time secrets: BuildKit secret mounts

The secret is available **only during that one `RUN` step** and is **never** written into a layer:

```dockerfile
# syntax=docker/dockerfile:1
FROM node:20-alpine
WORKDIR /app
COPY package*.json ./
RUN --mount=type=secret,id=npmrc,target=/root/.npmrc npm ci
COPY . .
```

```bash
docker buildx build --secret id=npmrc,src=$HOME/.npmrc -t myapp .
```

### For runtime secrets: inject them when the container starts

- **Kubernetes:** Secrets, or better, an external secret store (AWS Secrets Manager, Azure Key Vault, HashiCorp Vault) through the **External Secrets Operator** or the **Secrets Store CSI driver**.
- **ECS:** the `secrets` field pointing to Secrets Manager / SSM Parameter Store.
- **Docker:** `docker run --env-file` (from a file that is **not** in the image).

### Keep secrets out of the build context

`.dockerignore`:
```
.env
*.pem
*.key
.aws/
credentials*
```

---

## 🛡️ Prevention

| Control | Tool examples |
|---|---|
| Scan code for secrets before commit | `gitleaks`, `trufflehog`, pre-commit hooks |
| Scan images for secrets in CI | `trivy image --scanners secret myapp` |
| Block pushes that contain secrets | GitHub push protection |
| No long-lived cloud keys at all | IAM roles, OIDC for CI, workload identity for pods |

---

### 🔗 Related
- [Secret committed to Git](../devsecops/02-secret-committed-to-git.md)
- [Docker image is 2 GB and builds are slow](01-image-too-big-slow-builds.md)
