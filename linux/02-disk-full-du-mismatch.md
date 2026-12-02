# Disk is full, but `du` doesn't add up

> **Level:** Beginner → Intermediate · **Topic:** Linux troubleshooting

---

## 🧩 Scenario

> An alert says the root disk is **100% full** and the application is failing with `No space left on device`. You delete some large log files, but `df` **still shows 100%**. And when you add up folder sizes with `du`, they're far less than what `df` reports. What's happening?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **`df`** | Shows how full each **file system** is, from the file system's point of view. |
| **`du`** | Adds up the sizes of the **files you can see** in folders. |
| **Inode** | A small record for each file. A disk can run out of inodes (too many tiny files) even with free space. |
| **Open file handle** | When a program opens a file, it keeps a reference to it. If the file is deleted, the space isn't freed **until the program closes it**. |

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Which file system is full?

```bash
df -h
```

```
Filesystem      Size  Used Avail Use% Mounted on
/dev/nvme0n1p1   50G   50G     0 100% /
/dev/nvme1n1    200G   80G  120G  40% /data
```

### Step 2 — Is it space or inodes?

```bash
df -i /
```

```
Filesystem      Inodes   IUsed  IFree IUse% Mounted on
/dev/nvme0n1p1  3.2M     3.2M      0  100% /
```

**100% inodes** = millions of tiny files (session files, cache files, mail queue). Find where:

```bash
sudo find / -xdev -type d -size +1M 2>/dev/null | head
# or count files per directory:
sudo du --inodes -x / 2>/dev/null | sort -n | tail -10
```

### Step 3 — Find the biggest folders and files

```bash
sudo du -xh / --max-depth=1 2>/dev/null | sort -h | tail -10
```

```
1.2G    /usr
2.1G    /home
4.8G    /var
8.5G    /
```

`-x` stays on this one file system (doesn't count `/data`). Drill down:

```bash
sudo du -xh /var --max-depth=2 | sort -h | tail -10
sudo find / -xdev -type f -size +500M -exec ls -lh {} \; 2>/dev/null
```

### Step 4 — `du` says 8.5G but `df` says 50G? Look for deleted-but-open files

This is the classic answer. A process (often the app or a logging agent) still has a **deleted** file open, so the disk space can't be freed.

```bash
sudo lsof -nP +L1
# or
sudo lsof -nP | grep '(deleted)'
```

```
COMMAND   PID  USER   FD   TYPE  SIZE/OFF    NLINK NAME
java     2314  app    12w  REG   41234567890     0 /var/log/app/app.log (deleted)
```

The `java` process is still writing to a 41 GB log file that someone deleted with `rm`.

### Step 5 — Free the space

**Option A (best):** restart or reload the process, so it closes the file:

```bash
sudo systemctl restart myapp
```

**Option B (if you can't restart right now):** empty the file through the process's open handle:

```bash
sudo truncate -s 0 /proc/2314/fd/12
```

Check again:

```bash
df -h /
```

### Step 6 — Other common space eaters

| Location | Cleanup |
|---|---|
| `/var/log`, `journalctl` | `sudo journalctl --vacuum-size=500M`; fix logrotate |
| Docker images/containers | `docker system df`, then `docker system prune -a` (carefully) |
| containerd (Kubernetes nodes) | `sudo crictl rmi --prune` |
| Package caches | `sudo apt-get clean` / `sudo dnf clean all` |
| Old kernels | `sudo apt autoremove` |
| Core dumps | `/var/lib/systemd/coredump`, `/var/crash` |

---

## ⚠️ How NOT to delete log files

```bash
rm /var/log/app/app.log          # ❌ space isn't freed while the app has it open
truncate -s 0 /var/log/app/app.log   # ✅ empties it in place; space freed immediately
```

---

## 🛡️ Prevention

- **logrotate** for every application log, with `compress`, a `rotate` count, and `copytruncate` (or a proper reload signal):

```
/var/log/app/*.log {
    daily
    rotate 7
    compress
    missingok
    notifempty
    copytruncate
}
```

- Cap the systemd journal: `SystemMaxUse=1G` in `/etc/systemd/journald.conf`.
- Docker log limits: `"log-opts": {"max-size": "50m", "max-file": "3"}` in `daemon.json`.
- Alert at **80%** disk usage **and** on a fast growth trend, plus inode usage.
- Put application data and logs on a **separate volume** from the OS.

---

### 🔗 Related
- [A Linux server is slow](01-server-slow.md)
- [A node shows NotReady (Kubernetes)](../kubernetes/08-node-notready.md)
