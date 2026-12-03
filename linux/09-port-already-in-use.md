# An application won't start: "port already in use"

> **Level:** Beginner · **Topic:** Linux networking

---

## 🧩 Scenario

> After a deployment, the application fails to start with:
> `Error: listen EADDRINUSE: address already in use :::8080` (or `java.net.BindException: Address already in use`).
> How do you find what's using the port and fix it safely?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Port** | A number (0–65535) that identifies a service on a machine. Only **one** process can listen on a given IP + port. |
| **Listening socket** | A process waiting for connections on a port. |
| **TIME_WAIT** | A short state after a connection closes. Usually harmless, but can briefly block re-binding without `SO_REUSEADDR`. |
| **Privileged ports** | Ports below 1024. Normal users can't listen on them without extra permissions. |

---

## 🛠️ Step-by-step

### Step 1 — Find what's using the port

```bash
sudo ss -ltnp 'sport = :8080'
```

```
State   Recv-Q  Send-Q  Local Address:Port  Peer Address:Port  Process
LISTEN  0       511     *:8080              *:*                users:(("node",pid=21455,fd=19))
```

Alternatives:

```bash
sudo lsof -i :8080
sudo fuser -v 8080/tcp
```

### Step 2 — Find out what that process is

```bash
ps -fp 21455
systemctl status 21455      # shows which systemd service owns the PID, if any
ls -l /proc/21455/cwd        # its working directory
```

Common answers:

| What you find | Meaning |
|---|---|
| An **old copy** of the same app | The previous version didn't stop (stuck process, or the deploy script starts a new one without stopping the old one) |
| A **different service** configured with the same port | Port conflict: change one of them |
| A **container** (`docker-proxy`) | A container publishes that port (`docker ps`) |
| Nothing listening, but the error still appears | Another IP/port combination, or IPv4 vs IPv6 binding; or TIME_WAIT re-binding without `SO_REUSEADDR` |

### Step 3 — Stop it the right way

If it's managed by **systemd**, use systemd (otherwise it may restart itself):

```bash
sudo systemctl stop myapp-old
```

Otherwise, ask it nicely first (SIGTERM), so it can shut down cleanly:

```bash
kill 21455
sleep 5
ps -p 21455 && kill -9 21455   # only if it's still running
```

> ⚠️ `kill -9` doesn't let the app close connections, flush data or remove lock files. Use it only as a last resort.

For a container:

```bash
docker ps --filter "publish=8080"
docker stop <container-id>
```

### Step 4 — Start the app and check

```bash
sudo systemctl start myapp
sudo ss -ltnp 'sport = :8080'
curl -s localhost:8080/health
```

---

## 🛡️ Prevention

- Run apps as **systemd services** (or containers), so start/stop is reliable and there's only one instance.
- Make deploy scripts **stop the old version and wait** before starting the new one (or use blue/green on different ports behind a load balancer).
- Handle **SIGTERM** properly in the app, so it shuts down quickly.
- Keep a simple **port registry** for servers that run several services.
- Set `SO_REUSEADDR` in servers (most frameworks do), so quick restarts aren't blocked by TIME_WAIT.

---

### 🔗 Related
- [Keeping a long-running job alive after logout and reboot](10-keep-job-running-systemd.md)
- [Container takes 10+ seconds to stop (PID 1 and signals)](../docker/10-pid1-signals-graceful-shutdown.md)
