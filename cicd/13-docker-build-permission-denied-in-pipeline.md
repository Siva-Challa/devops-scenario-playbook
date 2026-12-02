# Docker build fails in the pipeline with "permission denied"

> **Level:** Intermediate · **Topic:** CI/CD and containers

---

## 🧩 Scenario

> You moved your CI builds into Kubernetes-based runners (or a new Jenkins agent). Now the image build step fails with:
> `permission denied while trying to connect to the Docker daemon socket at unix:///var/run/docker.sock`
> How do you fix it, and what's the **secure** way to build images in CI?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Docker daemon** | The background service that actually builds and runs containers. The `docker` CLI talks to it through a **socket** file. |
| **`/var/run/docker.sock`** | That socket. Whoever can use it can control Docker, which is effectively **root on the host**. |
| **Docker-in-Docker (DinD)** | Running a separate Docker daemon inside a (privileged) container. |
| **Daemonless builders** | Tools that build images **without** a Docker daemon: **Kaniko**, **Buildah**, rootless **BuildKit**. |

---

## 🛠️ Step-by-step

### Step 1 — Understand the error

```
permission denied while trying to connect to the Docker daemon socket
```

| Situation | Cause |
|---|---|
| Plain Linux agent | The CI user isn't in the `docker` group |
| Kubernetes pod runner | There's **no Docker daemon** in the pod (and modern nodes use containerd, not Docker) |
| Socket mounted, still denied | The container runs as a non-root user that can't access the socket |

### Step 2 — Quick fix on a plain VM agent

```bash
sudo usermod -aG docker jenkins
sudo systemctl restart jenkins     # or log out/in so the group applies
```

> ⚠️ Membership in the `docker` group = **root-equivalent** on that machine. OK for a dedicated build VM, not for a shared server.

### Step 3 — Better: build without a Docker daemon

**Kaniko** (runs as a normal container, no daemon, no privileges):

```yaml
# GitLab CI example
build-image:
  image:
    name: gcr.io/kaniko-project/executor:debug
    entrypoint: [""]
  script:
    - /kaniko/executor
      --context "$CI_PROJECT_DIR"
      --dockerfile "$CI_PROJECT_DIR/Dockerfile"
      --destination "$CI_REGISTRY_IMAGE:$CI_COMMIT_SHA"
      --cache=true
```

**Buildah** (rootless):

```bash
buildah bud -t registry.example.com/shop:$GIT_SHA .
buildah push registry.example.com/shop:$GIT_SHA
```

**BuildKit rootless** or a **remote builder** (a shared BuildKit service the runners connect to):

```bash
docker buildx create --name remote --driver remote tcp://buildkitd.ci.svc:1234 --use
docker buildx build -t registry.example.com/shop:$GIT_SHA --push .
```

### Step 4 — Options compared

| Option | Security | Notes |
|---|---|---|
| Mount host `docker.sock` into the job | ❌ Job can control the host and other jobs' containers | Avoid on shared runners |
| **Docker-in-Docker** (privileged) | ⚠️ Privileged container, weaker isolation | Works, common in GitLab, but needs `privileged: true` |
| **Kaniko** | ✅ No daemon, no privileges | Very popular for Kubernetes runners |
| **Buildah / rootless BuildKit** | ✅ Rootless | Good alternatives |
| **Managed build services** (Cloud Build, CodeBuild, ACR Tasks) | ✅ Isolated by the provider | No infrastructure to manage |

### Step 5 — Other "permission denied" causes during the build itself

| Error inside the build | Fix |
|---|---|
| `permission denied` running a script | `RUN chmod +x script.sh`, or fix line endings (CRLF) |
| Can't write to a folder after `USER app` | `chown` the folder before switching users |
| `denied: requested access to the resource is denied` on **push** | Registry login/credentials, or the repository doesn't exist |

---

## 🛡️ Good habits

- Don't give CI jobs root-equivalent access to shared machines.
- Use **ephemeral runners**, so each build gets a clean, isolated environment.
- Authenticate to registries with **short-lived tokens** (OIDC → ECR/ACR/GAR), not stored passwords.

---

### 🔗 Related
- [Should containers run as root?](../docker/08-run-containers-as-non-root.md)
- [Design a secure CI/CD pipeline](../devsecops/01-secure-pipeline-design.md)
