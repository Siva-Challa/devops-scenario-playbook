# High load average, but the CPU is mostly idle

> **Level:** Intermediate · **Topic:** Linux performance

---

## 🧩 Scenario

> A 4-vCPU server shows a **load average of 18**, but `top` says the CPU is only **15% busy**. The application is very slow. How can load be so high when the CPU is idle?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Load average** | On Linux, it counts processes that are **running**, **waiting for CPU**, *and* **waiting in uninterruptible sleep** (state `D`). |
| **D state (uninterruptible sleep)** | A process waiting for **I/O** (disk, network file system) that can't be interrupted, not even by `kill -9`. |
| **iowait** | CPU time spent idle while waiting for I/O to finish. |
| **NFS / EFS** | Network file systems. If the storage server is slow or unreachable, processes using it get stuck in D state. |

> 💡 **High load + low CPU = processes are waiting for something other than the CPU.** Usually disk or network storage.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Confirm the picture

```bash
uptime
# load average: 18.40, 17.95, 15.20
nproc
# 4
vmstat 1 5
```

```
 r  b   swpd   free   ...   us sy id wa st
 1 17      0  2.1G   ...    5  4 20 71  0
```

- `r` = 1 → only 1 process wants CPU (the CPU isn't the problem).
- `b` = **17** → 17 processes **blocked**, waiting for I/O.
- `wa` = **71%** → the CPU is mostly waiting for I/O.

### Step 2 — Find the processes in D state

```bash
ps -eo state,pid,user,cmd | awk '$1=="D"'
```

```
D  4121 app   java -jar orders.jar
D  4188 app   java -jar orders.jar
D  5022 root  rsync -a /data/ /mnt/backup/
D  5110 root  du -sh /mnt/shared
```

What are they waiting on?

```bash
sudo cat /proc/4121/wchan; echo
# nfs_wait_bit_killable   ← waiting on NFS
sudo cat /proc/4121/stack 2>/dev/null | head
```

### Step 3 — Is it local disk or network storage?

**Local disk:**

```bash
iostat -xz 1 3
```

```
Device   r/s   w/s   await  %util
xvda     12   1850   210.5   99.9
```

`%util` near 100% and `await` 210ms → the disk is overloaded. Find who's writing:

```bash
sudo iotop -o -b -n 3
```

**Network file system (NFS/EFS/SMB):**

```bash
mount | grep -E "nfs|cifs"
nfsiostat 1 3            # NFS latency per mount
dmesg -T | grep -i -E "nfs|server not responding"
```

```
nfs: server fs-0abc.efs.ap-southeast-2.amazonaws.com not responding, still trying
```

The storage server is slow or unreachable, and every process touching that mount hangs.

### Step 4 — Fix the cause

| Cause | Fix |
|---|---|
| **Local disk saturated** (backup, heavy logging, database) | Move/reschedule the heavy job; use a faster disk (AWS gp3 with more IOPS, io2; Azure Premium SSD); spread I/O across volumes |
| **Cloud disk out of burst credits** (AWS gp2 `BurstBalance` = 0) | Switch to **gp3** with provisioned IOPS/throughput |
| **NFS/EFS slow or unreachable** | Check network/security groups to the file server; check its throughput limits (EFS throughput mode); remount |
| **Hung NFS mount** | Use mount options like `timeo`/`retrans`; prefer `soft` only for non-critical read-only data (it can cause data errors on writes) |
| **Swapping** | Add memory or fix the leak (heavy swap also creates I/O wait) |

---

## 🧠 Quick comparison

| Situation | Load | CPU usage | `wa` | `b` column |
|---|---|---|---|---|
| CPU-bound | High | **High** | Low | Low |
| I/O-bound (this scenario) | High | **Low** | **High** | **High** |
| Healthy | ≤ cores | Moderate | Low | ~0 |

---

## 🛡️ Prevention

- Monitor **iowait**, disk `await`/`%util`, **BurstBalance** (AWS gp2) and NFS latency, not only CPU and load.
- Run backups and batch jobs **off-peak**, and limit their I/O priority (`ionice -c3 rsync ...`).
- Size disks for **IOPS and throughput**, not just capacity.

---

### 🔗 Related
- [A Linux server is slow](01-server-slow.md)
- [Disk is full, but du doesn't add up](02-disk-full-du-mismatch.md)
