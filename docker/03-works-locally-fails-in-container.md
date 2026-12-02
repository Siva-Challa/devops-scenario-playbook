# "It works on my machine" but fails in the container

> **Level:** Beginner → Intermediate · **Topic:** Docker troubleshooting

---

## 🧩 Scenario

> A developer's app runs perfectly on their laptop. Inside a Docker container (or in production), it fails: it can't be reached, can't connect to the database, or crashes with strange errors. What are the usual reasons?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **localhost / 127.0.0.1** | "This same machine". Inside a container, it means **the container itself**, not your laptop. |
| **0.0.0.0** | "Listen on all network interfaces". Needed so traffic from outside the container can reach the app. |
| **Port publishing (`-p`)** | Connects a port on your host to a port in the container: `-p 8080:3000` = host 8080 → container 3000. |
| **User-defined network** | A Docker network where containers can reach each other **by name**. |
| **Architecture** | The CPU type: `amd64` (Intel/AMD) or `arm64` (Apple Silicon, AWS Graviton). |

---

## 🛠️ Step-by-step: the usual suspects

### 1️⃣ The app listens on `127.0.0.1` instead of `0.0.0.0`

On a laptop, `localhost:3000` works. In a container, an app bound to `127.0.0.1` only accepts connections **from inside the container**, so `-p 8080:3000` doesn't help.

Check:
```bash
docker exec -it myapp sh -c "netstat -tlnp || ss -tlnp"
```
```
tcp   0   0 127.0.0.1:3000   0.0.0.0:*   LISTEN   ← only local
```

✅ Fix: make the app listen on all interfaces:
- Node/Express: `app.listen(3000, '0.0.0.0')`
- Flask: `flask run --host=0.0.0.0`
- Spring Boot: `server.address=0.0.0.0` (the default is already fine)

### 2️⃣ The app connects to `localhost` for the database

The config says `DB_HOST=localhost`. On the laptop the database runs locally. Inside the container, `localhost` is the container itself, and there's no database there.

✅ Fix: use the **service/container name** on a shared network:

```yaml
# docker-compose.yml
services:
  app:
    build: .
    environment:
      DB_HOST: db          # the service name, not localhost
    depends_on:
      - db
  db:
    image: postgres:16
    environment:
      POSTGRES_PASSWORD: example
```

### 3️⃣ Missing environment variables or files

The laptop has a `.env` file or variables set in the shell. The container doesn't.

```bash
docker exec myapp env | sort
```

✅ Fix: pass them with `-e`, `--env-file`, or the platform's config (Kubernetes ConfigMaps/Secrets).

### 4️⃣ Different versions (runtime, OS libraries)

The laptop has Node 20, the image has Node 16. Or the app needs a system library (`libpq`, `ffmpeg`, fonts) that isn't installed in a slim image.

✅ Fix: pin the **exact runtime version** in the `FROM` line, and install the needed OS packages in the Dockerfile.

### 5️⃣ CPU architecture mismatch

Built on an Apple Silicon Mac (`arm64`), run on an `amd64` server → `exec format error`.

✅ Fix:
```bash
docker buildx build --platform linux/amd64,linux/arm64 -t myrepo/myapp:1.0 --push .
```

### 6️⃣ File permissions when running as non-root

The image runs as a non-root user (good practice), but the app writes to a folder owned by root → `permission denied`.

✅ Fix:
```dockerfile
RUN mkdir -p /app/uploads && chown -R node:node /app/uploads
USER node
```

### 7️⃣ Case-sensitive file names

Windows/macOS file systems ignore upper/lower case, but Linux doesn't. `import './Utils'` works on a laptop and fails in Linux if the file is `utils.js`.

✅ Fix: match the case exactly; add a linter rule for it.

### 8️⃣ Time zone, locale or memory limits

- Dates are off → set `TZ` (e.g., `-e TZ=Australia/Sydney`).
- Container killed under load → it has a memory limit the laptop didn't have.

---

## 🧰 Handy debugging commands

```bash
docker logs myapp                       # what the app printed
docker exec -it myapp sh                # explore inside
docker inspect myapp | less             # env, mounts, network, ports
docker run --rm -it --network container:myapp nicolaka/netshoot   # network tools in the same network
```

---

## 🛡️ Prevention

- Use **Docker Compose** for local development, so developers run the *same* image as production.
- Keep config in **environment variables** (12-factor app), never hard-coded hosts.
- Build and test the image **in CI** on the same architecture as production.

---

### 🔗 Related
- [Container exits immediately](02-container-exits-immediately.md)
- [Containers can't talk to each other](05-containers-cant-talk.md)
