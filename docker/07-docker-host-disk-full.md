# The Docker host's (or build server's) disk is full

> **Level:** Beginner · **Topic:** Docker operations

---

## 🧩 Scenario

> Builds on the CI server start failing with `no space left on device`. The server has been running Docker builds for months. How do you free space safely, and keep it from filling up again?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Dangling image** | An image layer with no tag, left behind when a new build reuses the same tag. |
| **Stopped containers** | Containers that exited but were never removed. Their files stay on disk. |
| **Volumes** | Persistent data folders. **Not** removed automatically. Could contain real data! |
| **Build cache** | Saved layers from BuildKit builds, used to speed up rebuilds. Can grow very large. |
| **Container logs** | By default (`json-file` driver), logs grow **without limit**. |

---

## 🛠️ Step-by-step

### Step 1 — See what Docker is using

```bash
df -h /var/lib/docker
docker system df
```

```
TYPE            TOTAL   ACTIVE   SIZE      RECLAIMABLE
Images          184     6        92.4GB    88.1GB (95%)
Containers      41      3        6.2GB     6.1GB (98%)
Local Volumes   27      4        14.8GB    11.3GB (76%)
Build Cache     612     0        48.7GB    48.7GB
```

Most of the space is **reclaimable**: old images and build cache.

### Step 2 — Clean up, from safest to most aggressive

```bash
# 1. Stopped containers
docker container prune -f

# 2. Dangling images (untagged layers)
docker image prune -f

# 3. Build cache older than 3 days
docker builder prune -f --filter "until=72h"

# 4. ALL images not used by a running container (removes cached base images too)
docker image prune -a -f --filter "until=168h"
```

> ⚠️ **Volumes:** `docker volume prune` deletes volumes not attached to any container. On a server running databases or stateful apps, check **what's in them** first. Never run `docker system prune -a --volumes` on a production host without being sure.

### Step 3 — Check container logs

```bash
sudo du -sh /var/lib/docker/containers/*/*-json.log | sort -h | tail -5
```

A single chatty container can have a 30 GB log file. Truncate it safely:

```bash
sudo truncate -s 0 /var/lib/docker/containers/<id>/<id>-json.log
```

### Step 4 — Limit logs for the future

`/etc/docker/daemon.json`:

```json
{
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "50m",
    "max-file": "3"
  }
}
```

```bash
sudo systemctl restart docker
```

> This applies to **new** containers. Recreate existing ones to pick it up.

### Step 5 — Automate cleanup on build servers

A scheduled job (cron or systemd timer):

```bash
# /etc/cron.daily/docker-cleanup
#!/bin/sh
docker container prune -f
docker image prune -a -f --filter "until=72h"
docker builder prune -f --filter "until=72h"
```

---

## 🛡️ Prevention

| Practice | Why |
|---|---|
| **Ephemeral CI runners** (a fresh VM/container per job) | Nothing builds up; every build starts clean |
| **Log rotation** in `daemon.json` | Logs can't fill the disk |
| **Separate disk for `/var/lib/docker`** | A full Docker disk doesn't break the OS |
| **Disk usage alerts** at 75–80% | You notice before builds fail |
| **Registry cache instead of local cache** (`--cache-to type=registry`) | Fast builds without huge local caches |

---

### 🔗 Related
- [Disk is full, but du doesn't add up (Linux)](../linux/02-disk-full-du-mismatch.md)
- [Docker image is 2 GB and builds are slow](01-image-too-big-slow-builds.md)
