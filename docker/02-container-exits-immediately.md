# Container exits immediately after starting

> **Level:** Beginner · **Topic:** Docker troubleshooting

---

## 🧩 Scenario

> You run `docker run -d myapp`, but `docker ps` shows nothing. The container started and stopped within a second. How do you find out why?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **PID 1** | The main process inside the container. **When it exits, the container stops.** |
| **ENTRYPOINT / CMD** | What the container runs on start. `ENTRYPOINT` is the fixed command; `CMD` gives default arguments (or the command, if there's no ENTRYPOINT). |
| **Exit code** | A number the process returns when it ends. `0` = success, anything else = an error. |
| **Foreground process** | A process that keeps running and holds the terminal, like a web server. Containers need one. |

> 💡 A container is **not** a virtual machine. It lives only as long as its main process. No long-running process means no running container.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — See stopped containers and their exit codes

```bash
docker ps -a
```

```
CONTAINER ID   IMAGE   COMMAND              STATUS                     NAMES
a1b2c3d4e5f6   myapp   "python app.py"      Exited (1) 3 seconds ago   eager_turing
```

### Step 2 — Read the logs

```bash
docker logs a1b2c3d4e5f6
```

```
Traceback (most recent call last):
  File "app.py", line 3, in <module>
    import flask
ModuleNotFoundError: No module named 'flask'
```

Most of the time, the logs tell you directly.

### Step 3 — Use the exit code if the logs are empty

| Exit code | Meaning | Common cause |
|---|---|---|
| `0` | The process **finished successfully** | Nothing keeps running: a script ended, or a service started in the **background** |
| `1` | Application error | Missing dependency, bad config, exception |
| `126` | Command can't be executed | Script isn't executable (`chmod +x`), or wrong line endings |
| `127` | Command not found | Wrong path in `CMD`/`ENTRYPOINT`, or the tool isn't installed in the image |
| `137` | Killed (SIGKILL) | Out of memory (`--memory` limit) or `docker kill` |

More detail:

```bash
docker inspect a1b2c3d4e5f6 --format '{{.State.ExitCode}} {{.State.Error}} OOM={{.State.OOMKilled}}'
```

### Step 4 — Get a shell to explore the image

Override the entrypoint so the container doesn't run the failing command:

```bash
docker run -it --entrypoint sh myapp
```

Inside, check:
```bash
ls -la /app            # are the files there?
which python node java # is the runtime installed?
cat /app/start.sh      # is the start script correct?
env                    # are the expected environment variables set?
```

Then run the start command by hand and watch the error.

---

## 🔍 Common causes and fixes

### 🔹 Cause 1: The process runs in the background (exit code 0)

```dockerfile
CMD service nginx start        # starts nginx in the background, then the command ends → container exits
```

✅ Run it in the **foreground**:

```dockerfile
CMD ["nginx", "-g", "daemon off;"]
```

### 🔹 Cause 2: Script not executable or wrong line endings (126 / "no such file")

A script edited on **Windows** may have `CRLF` line endings, which Linux can't run (error: `/bin/sh^M: bad interpreter`).

✅ Fix:
```dockerfile
COPY start.sh /start.sh
RUN chmod +x /start.sh && sed -i 's/\r$//' /start.sh
```
Better: configure Git to keep `LF` endings for `.sh` files (`.gitattributes`: `*.sh text eol=lf`).

### 🔹 Cause 3: Missing dependency (exit code 1)

✅ Install it in the Dockerfile (`pip install -r requirements.txt`, `npm ci`), and check that the build step actually ran.

### 🔹 Cause 4: Required environment variable or config missing

✅ Pass it in:
```bash
docker run -e DATABASE_URL=postgres://... myapp
```

### 🔹 Cause 5: Wrong CPU architecture

`exec format error` = the image was built for ARM (e.g., an Apple Silicon Mac) and is running on x86, or the reverse.

✅ Build for the target platform:
```bash
docker buildx build --platform linux/amd64 -t myapp .
```

---

## 🛡️ Prevention

- Always use the **exec form** of `CMD`/`ENTRYPOINT` (`["node", "server.js"]`), so your app is PID 1 and receives stop signals properly.
- Add a `HEALTHCHECK` and test the image in CI (`docker run` + a curl check).
- Make the app log a **clear error** when config is missing, instead of failing silently.

---

### 🔗 Related
- [Pod stuck in CrashLoopBackOff](../kubernetes/01-pod-crashloopbackoff.md)
- [Works locally, fails in the container](03-works-locally-fails-in-container.md)
