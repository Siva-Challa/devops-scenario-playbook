# One container uses all the CPU/memory on a shared host

> **Level:** Beginner → Intermediate · **Topic:** Docker resources

---

## 🧩 Scenario

> Several containers run on one Docker host (or with Docker Compose). One of them suddenly uses **all the CPU and memory**, and the other apps become slow or get killed. How do you find it and stop it happening again?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **cgroups** | A Linux feature that limits how much CPU/memory a group of processes (a container) can use. Docker uses it for limits. |
| **`--memory`** | Hard memory limit. Going over it gets the container **killed** (OOM). |
| **`--cpus`** | How many CPUs' worth of time the container may use (e.g., `1.5`). Going over it **slows** the container (throttling). |
| **No limits (the default)** | A container can use **everything** on the host. |

---

## 🛠️ Step-by-step

### Step 1 — Find the greedy container

```bash
docker stats --no-stream
```

```
CONTAINER ID   NAME        CPU %    MEM USAGE / LIMIT     MEM %
a1b2c3d4e5f6   reports     385.2%   6.8GiB / 7.7GiB       88.3%
b2c3d4e5f6a7   web         2.1%     210MiB / 7.7GiB       2.7%
c3d4e5f6a7b8   postgres    4.5%     520MiB / 7.7GiB       6.7%
```

`reports` is using almost 4 CPUs and 88% of the host's memory. The `LIMIT` column shows the **whole host's** memory, which means **no limit** is set.

### Step 2 — Check whether the kernel already killed something

```bash
dmesg -T | grep -i "killed process"
docker inspect web --format '{{.State.OOMKilled}}'
```

### Step 3 — Set limits

**docker run:**

```bash
docker run -d --name reports \
  --memory=2g --memory-swap=2g \
  --cpus=1.5 \
  myrepo/reports:1.4
```

(`--memory-swap` equal to `--memory` means no extra swap.)

**Docker Compose:**

```yaml
services:
  reports:
    image: myrepo/reports:1.4
    deploy:
      resources:
        limits:
          cpus: "1.5"
          memory: 2g
        reservations:
          memory: 512m
```

**Change limits on a running container without recreating it:**

```bash
docker update --memory=2g --memory-swap=2g --cpus=1.5 reports
```

### Step 4 — Make the app respect the limits

Some runtimes size themselves from the **host**, not the container:

| Runtime | Setting |
|---|---|
| Java | `-XX:MaxRAMPercentage=75` (modern JVMs are container-aware) |
| Node.js | `--max-old-space-size=1536` (MB) |
| Go | `GOMEMLIMIT=1800MiB` |
| Thread pools / worker counts | Base them on the **container's** CPU limit, not the host's CPU count |

### Step 5 — Find out *why* it used so much

Limits stop the damage, but you still need the cause: a memory leak, a huge report loading everything into memory, an infinite loop, or simply more load than expected.

---

## 🛡️ Prevention

- **Every container gets limits**, especially on shared hosts.
- Run heavy batch jobs on **separate hosts**, or schedule them off-peak.
- Monitor per-container usage (cAdvisor + Prometheus, or your cloud's container insights) and alert near the limits.
- For many containers across many hosts, use an orchestrator (Kubernetes, ECS) that schedules based on **requests**.

---

### 🔗 Related
- [Container keeps getting OOMKilled (Kubernetes)](../kubernetes/04-oomkilled.md)
- [The Docker host's disk is full](07-docker-host-disk-full.md)
