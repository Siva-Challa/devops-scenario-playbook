# Should containers run as root? Making them non-root

> **Level:** Beginner → Intermediate · **Topic:** Docker security

---

## 🧩 Scenario

> A security review says *"most of your containers run as root"*. A developer replies: *"It's inside a container, so it's isolated. Why does it matter?"* Explain the risk, and show how to make the images run as a normal user without breaking them.

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **root (UID 0)** | The all-powerful Linux user. Inside a container, root is by default the **same UID 0** as on the host. |
| **Container escape** | A bug (in the kernel, runtime or a misconfiguration) that lets a process break out of the container onto the host. |
| **Linux capabilities** | Root's powers split into pieces (`NET_ADMIN`, `SYS_ADMIN`…). Containers get some by default. |
| **Least privilege** | Give a process only the permissions it really needs. |

---

## 🧠 Why root in a container is risky

Containers share the **host's kernel**. Isolation is strong, but not perfect:

| If the app runs as root and… | Then… |
|---|---|
| A container-escape vulnerability exists | The attacker may become **root on the host** |
| A host folder is mounted (`-v /:/host`, the Docker socket) | Root in the container can **change host files** or control Docker |
| The app has a remote-code-execution bug | The attacker can install tools and change anything inside the container |

Running as a normal user makes all of these **much harder**. It's a cheap, effective layer of defence.

---

## 🛠️ Step-by-step: make an image non-root

### Step 1 — Check who the container runs as

```bash
docker run --rm myrepo/shop:1.4 id
# uid=0(root) gid=0(root) groups=0(root)
```

### Step 2 — Add a user in the Dockerfile

```dockerfile
FROM python:3.12-slim

# Create a user with a fixed UID (useful for Kubernetes runAsUser)
RUN groupadd --gid 10001 app && useradd --uid 10001 --gid app --no-create-home app

WORKDIR /app
COPY --chown=app:app requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=app:app . .

USER 10001
EXPOSE 8080
CMD ["gunicorn", "-b", "0.0.0.0:8080", "app:app"]
```

Many official images already include a user: `node` in Node images, `nginx` in `nginxinc/nginx-unprivileged`, and `nonroot` in distroless (`gcr.io/distroless/...:nonroot`).

### Step 3 — Fix the things that usually break

| Problem | Fix |
|---|---|
| `permission denied` writing files | `chown` the folders the app writes to, or write to `/tmp` or a mounted volume |
| Can't bind to port 80/443 | Ports below 1024 need privileges. Listen on **8080** and map it (`-p 80:8080`, or a Service port 80 → targetPort 8080) |
| Installing packages at runtime | Install everything at **build** time (as root, before `USER`) |
| Mounted volume owned by root | Kubernetes: `fsGroup`; Docker: `chown` the volume, or use a matching UID |

### Step 4 — Enforce it at runtime

**Docker:**

```bash
docker run --user 10001:10001 --read-only --cap-drop=ALL \
  --security-opt no-new-privileges myrepo/shop:1.4
```

**Kubernetes:**

```yaml
securityContext:
  runAsNonRoot: true
  runAsUser: 10001
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: true
  capabilities:
    drop: ["ALL"]
```

With `runAsNonRoot: true`, Kubernetes **refuses to start** a container that would run as root.

---

## 🛡️ Other rules that go with it

- **Never** mount the Docker socket (`/var/run/docker.sock`) into app containers. It's equivalent to root on the host.
- Avoid `--privileged`.
- Use **rootless Docker/Podman** or **user namespaces** for extra isolation where possible.
- Add a **policy check** in CI (Checkov/Trivy flag images without `USER`), and Pod Security Admission `restricted` in clusters.

---

### 🔗 Related
- [Hardening a Kubernetes cluster](../devsecops/05-kubernetes-hardening.md)
- [A secret was found inside a Docker image](04-secret-baked-into-image.md)
