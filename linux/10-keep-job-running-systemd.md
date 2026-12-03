# Keeping a long-running job alive after logout and reboot

> **Level:** Beginner → Intermediate · **Topic:** Linux services

---

## 🧩 Scenario

> A colleague starts a data-processing script over SSH with `python3 worker.py &`. When they log out, it stops. When it does keep running, it's gone after the next server reboot, and nobody notices for days. How should it be run?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **SIGHUP** | The "hang up" signal sent to processes when your terminal session ends. Many programs stop when they get it. |
| **`nohup` / `tmux` / `screen`** | Ways to keep a process running after you log out. Fine for **one-off** tasks. |
| **systemd** | The service manager on most Linux systems. It starts, stops, restarts and logs services. |
| **Unit file** | The config file that defines a systemd service (`/etc/systemd/system/<name>.service`). |
| **journald** | systemd's logging system. View logs with `journalctl`. |

---

## 🧭 Options compared

| Method | Survives logout | Survives reboot | Auto-restart on crash | Logs | Use for |
|---|---|---|---|---|---|
| `cmd &` | ❌ (usually) | ❌ | ❌ | ❌ | Nothing important |
| `nohup cmd &` | ✅ | ❌ | ❌ | `nohup.out` | Quick one-off |
| `tmux` / `screen` | ✅ | ❌ | ❌ | In the session | Interactive one-off tasks |
| **systemd service** | ✅ | ✅ | ✅ | ✅ `journalctl` | **Anything that should keep running** |
| systemd **timer** / cron | — | ✅ | — | ✅ | Scheduled jobs |

---

## 🛠️ Step-by-step: run it as a systemd service

### Step 1 — Create a dedicated user (don't run as root)

```bash
sudo useradd --system --no-create-home --shell /usr/sbin/nologin worker
```

### Step 2 — Write the unit file

```ini
# /etc/systemd/system/data-worker.service
[Unit]
Description=Data processing worker
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=worker
WorkingDirectory=/opt/data-worker
EnvironmentFile=/etc/data-worker/env          # settings, not in the code
ExecStart=/usr/bin/python3 /opt/data-worker/worker.py
Restart=on-failure
RestartSec=5
# Resource limits and basic hardening
MemoryMax=1G
NoNewPrivileges=true
ProtectSystem=full

[Install]
WantedBy=multi-user.target
```

### Step 3 — Enable and start it

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now data-worker    # start now AND at every boot
sudo systemctl status data-worker
```

```
● data-worker.service - Data processing worker
     Loaded: loaded (/etc/systemd/system/data-worker.service; enabled)
     Active: active (running) since Thu 2026-12-03 10:12:04 AEDT; 5s ago
```

### Step 4 — Read the logs

```bash
journalctl -u data-worker -f                  # follow live
journalctl -u data-worker --since "1 hour ago"
```

### Step 5 — Common operations

```bash
sudo systemctl restart data-worker
sudo systemctl stop data-worker
sudo systemctl disable data-worker
systemctl list-units --type=service --state=failed
```

---

## 🛠️ For scheduled jobs: a systemd timer (instead of cron)

```ini
# /etc/systemd/system/nightly-report.service
[Service]
Type=oneshot
User=worker
ExecStart=/opt/reports/run.sh
```

```ini
# /etc/systemd/system/nightly-report.timer
[Timer]
OnCalendar=*-*-* 02:00:00
Persistent=true        # run after boot if the server was off at 02:00

[Install]
WantedBy=timers.target
```

```bash
sudo systemctl enable --now nightly-report.timer
systemctl list-timers
```

---

## 🛡️ Good habits

- **Alert** when the service fails (monitor `systemctl is-failed` or use node exporter's systemd collector).
- Keep unit files in **Git** and deploy them with configuration management (Ansible).
- Handle **SIGTERM** in the app, so `systemctl stop` is clean.
- In containers/Kubernetes, the platform does this job instead (Deployments, CronJobs).

---

### 🔗 Related
- [An application won't start: "port already in use"](09-port-already-in-use.md)
- [Container takes 10+ seconds to stop](../docker/10-pid1-signals-graceful-shutdown.md)
