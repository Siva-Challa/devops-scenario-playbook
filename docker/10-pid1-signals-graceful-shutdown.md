# Container takes 10+ seconds to stop and loses in-flight work (PID 1 and signals)

> **Level:** Intermediate · **Topic:** Docker internals

---

## 🧩 Scenario

> Every time a container is stopped (`docker stop`, or a Kubernetes rollout), it hangs for exactly **10 seconds** (or 30 in Kubernetes) and is then killed. In-flight requests fail and temporary files aren't cleaned up. The Dockerfile ends with `CMD ./start.sh`. What's wrong?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **PID 1** | The first process in the container. It receives the stop signal. |
| **SIGTERM** | "Please stop" — the polite signal sent by `docker stop`/Kubernetes. The app should finish its work and exit. |
| **SIGKILL** | "Stop now" — sent after the grace period (10s in Docker, 30s in Kubernetes). It can't be caught; the process dies immediately. |
| **Shell form vs exec form** | `CMD ./start.sh` (shell form) runs through `/bin/sh -c`. `CMD ["./start.sh"]` (exec form) runs the program directly. |
| **ENTRYPOINT vs CMD** | `ENTRYPOINT` = the fixed program. `CMD` = default arguments, easy to override. |

---

## 🧠 Why it happens

With **shell form** (or a wrapper script that doesn't use `exec`), the process tree looks like this:

```
PID 1: /bin/sh -c ./start.sh      ← receives SIGTERM… and ignores it
   └── PID 7: java -jar app.jar    ← never told to stop
```

The shell doesn't pass SIGTERM on to your app. Nothing stops, the grace period runs out, and everything is **SIGKILLed**: no graceful shutdown.

---

## 🛠️ Step-by-step fix

### Step 1 — Confirm the problem

```bash
docker exec myapp ps -ef
```

```
PID   CMD
1     /bin/sh -c ./start.sh
7     java -jar app.jar
```

If PID 1 is `sh` (and not your app), signals aren't reaching the app.

```bash
time docker stop myapp
# real  0m10.4s   ← it waited the full timeout
```

### Step 2 — Use exec form

```dockerfile
# ❌ shell form
CMD java -jar app.jar

# ✅ exec form: java becomes PID 1 and receives SIGTERM
CMD ["java", "-jar", "app.jar"]
```

### Step 3 — If you need a startup script, end it with `exec`

```bash
#!/bin/sh
set -e
# do setup work...
export JAVA_OPTS="-XX:MaxRAMPercentage=75"
exec java $JAVA_OPTS -jar /app/app.jar   # replaces the shell with java (PID 1)
```

```dockerfile
ENTRYPOINT ["/app/start.sh"]
```

### Step 4 — Use a tiny init process when needed

If your app starts child processes, or doesn't handle signals well as PID 1, add a minimal init (it forwards signals and cleans up "zombie" processes):

```bash
docker run --init myapp
```

or in the image:

```dockerfile
RUN apt-get update && apt-get install -y --no-install-recommends tini && rm -rf /var/lib/apt/lists/*
ENTRYPOINT ["/usr/bin/tini", "--", "/app/start.sh"]
```

### Step 5 — Make the app itself handle SIGTERM

Stop accepting new work, finish in-flight requests, close connections, then exit:

```javascript
// Node.js
process.on('SIGTERM', () => {
  server.close(() => process.exit(0));   // finish open requests, then exit
});
```

Spring Boot: `server.shutdown=graceful`. Gunicorn and most web servers handle SIGTERM gracefully by default.

### Step 6 — Check the result

```bash
time docker stop myapp
# real  0m0.9s   ✅ stopped gracefully
```

---

## 📖 ENTRYPOINT vs CMD (quick reference)

```dockerfile
ENTRYPOINT ["/app/server"]
CMD ["--port=8080"]
```

| Command | What runs |
|---|---|
| `docker run img` | `/app/server --port=8080` |
| `docker run img --port=9090` | `/app/server --port=9090` (CMD replaced) |
| `docker run --entrypoint sh img` | `sh` (debugging) |

---

## 🛡️ Prevention

- Always use **exec form** for `CMD`/`ENTRYPOINT`.
- Use `exec` at the end of wrapper scripts.
- Test graceful shutdown in CI: start the container, send traffic, `docker stop`, check that no requests failed.

---

### 🔗 Related
- [Rolling updates still cause a few seconds of errors](../kubernetes/07-rolling-update-drops-requests.md)
- [Container exits immediately after starting](02-container-exits-immediately.md)
