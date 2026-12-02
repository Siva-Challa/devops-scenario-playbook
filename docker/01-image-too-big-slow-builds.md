# Docker image is 2 GB and builds are slow

> **Level:** Beginner → Intermediate · **Topic:** Docker images

---

## 🧩 Scenario

> Your application's Docker image is **2 GB**. The CI pipeline spends 8 minutes building and pushing it on every commit, and deployments are slow because every node has to download the huge image. How do you make the image smaller and the builds faster?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Layer** | Each instruction in a Dockerfile (`RUN`, `COPY`, `ADD`) creates a layer. An image is a stack of layers. |
| **Build cache** | Docker reuses a layer if nothing it depends on has changed. Once one layer changes, **every layer after it** is rebuilt. |
| **Multi-stage build** | Use one image to **build** the app, then copy only the result into a small image to **run** it. |
| **Base image** | The `FROM` image you start with (e.g., `node:20`, `python:3.12-slim`, `distroless`). |
| **Build context** | The files sent to Docker when you run `docker build .`, which is everything in the folder unless `.dockerignore` excludes it. |

---

## 🛠️ Step-by-step

### Step 1 — Find out what's taking the space

```bash
docker images myapp
docker history myapp:latest
```

```
IMAGE          CREATED BY                                      SIZE
<id>           COPY . /app                                     620MB
<id>           RUN npm install                                 480MB
<id>           RUN apt-get update && apt-get install -y build… 350MB
<id>           FROM node:20                                    1.1GB
```

For a nicer view, use **dive** (`dive myapp:latest`). It shows each layer and the wasted space.

### Step 2 — Look at a typical "bad" Dockerfile

```dockerfile
FROM node:20                 # full image, ~1 GB
WORKDIR /app
COPY . .                     # copies everything, including node_modules, .git, tests
RUN npm install              # runs again on EVERY code change (cache broken by COPY above)
RUN npm run build
CMD ["node", "dist/server.js"]
```

Problems:
1. A big base image.
2. `COPY . .` comes **before** `npm install`, so **any** code change invalidates the cache and dependencies are reinstalled every time.
3. Build tools and dev dependencies end up in the final image.
4. No `.dockerignore`, so `.git`, `node_modules` and test data are sent to the build.

### Step 3 — Rewrite it with a multi-stage build

```dockerfile
# ---------- Stage 1: build ----------
FROM node:20-alpine AS build
WORKDIR /app

# Copy ONLY dependency files first, so this layer stays cached until dependencies change
COPY package.json package-lock.json ./
RUN npm ci

# Now copy the source code and build
COPY . .
RUN npm run build && npm prune --omit=dev

# ---------- Stage 2: run ----------
FROM node:20-alpine
WORKDIR /app
ENV NODE_ENV=production
COPY --from=build /app/dist ./dist
COPY --from=build /app/node_modules ./node_modules
USER node
EXPOSE 3000
CMD ["node", "dist/server.js"]
```

The final image contains **only** what's needed to run the app.

### Step 4 — Add a `.dockerignore`

```
.git
node_modules
dist
*.log
tests/
.env
Dockerfile
```

This makes the build context smaller (faster uploads to the builder) and keeps secrets like `.env` out of the image.

### Step 5 — Clean up in the same layer

If you install OS packages, clean up **in the same `RUN`**. Files deleted in a *later* layer still take space in the earlier one.

```dockerfile
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl \
 && rm -rf /var/lib/apt/lists/*
```

### Step 6 — Speed up CI builds with caching

```bash
docker buildx build \
  --cache-from type=registry,ref=myrepo/myapp:buildcache \
  --cache-to   type=registry,ref=myrepo/myapp:buildcache,mode=max \
  -t myrepo/myapp:$GIT_SHA --push .
```

CI runners are often fresh machines with no local cache. This stores the cache in the registry, so the next build can reuse it.

---

## 📊 Typical results

| Change | Typical saving |
|---|---|
| `node:20` → `node:20-alpine` / `-slim` | ~1 GB → ~150 MB base |
| Multi-stage build (no build tools/dev deps) | 30–70% smaller |
| Dependency files copied first | Rebuilds drop from minutes to seconds when only code changes |
| `.dockerignore` | Faster context upload, no accidental files |

**Base image choices:**
- **Java:** `eclipse-temurin:21-jre` (JRE, not JDK) or distroless Java
- **Go:** build a static binary and use `scratch` or `distroless/static` (images under 20 MB)
- **Python:** `python:3.12-slim`

---

## 🛡️ Prevention

- Add an **image size check** in CI (fail or warn above a limit).
- Keep a set of approved **base images** for the team.
- Scan images (e.g., `trivy image myapp`): smaller images also mean **fewer vulnerabilities**.

---

### 🔗 Related
- [Container exits immediately](02-container-exits-immediately.md)
- [A secret was baked into an image](04-secret-baked-into-image.md)
