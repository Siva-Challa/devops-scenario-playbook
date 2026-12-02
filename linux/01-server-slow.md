# A Linux server is slow — where do you start?

> **Level:** Beginner → Intermediate · **Topic:** Linux troubleshooting

---

## 🧩 Scenario

> Users say an application server is **very slow**. You SSH in and the terminal itself feels sluggish. How do you find out what's wrong, step by step?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Load average** | The average number of processes **running or waiting** over 1, 5 and 15 minutes. Compare it with the number of CPU cores. |
| **CPU iowait (`wa`)** | % of time the CPU sits **idle waiting for disk**. |
| **CPU steal (`st`)** | % of time your VM wanted CPU but the hypervisor gave it to another VM (cloud "noisy neighbour" or burst credits used up). |
| **Swap** | Disk space used as extra memory. Very slow, so heavy swapping makes everything slow. |
| **USE method** | A checklist for every resource: **U**tilisation, **S**aturation, **E**rrors. |

---

## 🛠️ Step-by-step (first 60 seconds)

### Step 1 — Overall load

```bash
uptime
```

```
 10:42:01 up 21 days,  load average: 14.20, 12.85, 8.10
nproc
4
```

Load **14** on **4** cores means lots of work is waiting. The numbers are rising (8 → 12 → 14), so the problem is getting worse.

### Step 2 — CPU, memory, swapping and I/O in one view

```bash
vmstat 1 5
```

```
procs -----------memory---------- ---swap-- -----io---- -system-- ------cpu-----
 r  b   swpd   free   buff  cache   si   so    bi    bo   in   cs us sy id wa st
 9  3 812000  52000   1200 120000  950  870  4200  3100 2100 3900 35 10  5 48  2
```

| Column | What to look for |
|---|---|
| `r` | Processes waiting for CPU. Higher than the core count = CPU saturated |
| `b` | Processes blocked (usually waiting for disk) |
| `si` / `so` | Swap in/out. **Anything constant above 0 = memory pressure** |
| `wa` | High iowait = disk is the bottleneck |
| `st` | High steal = the cloud host is limiting you |

Here: swapping (`si/so` high) **and** high `wa` → the server is **out of memory** and swapping to disk.

### Step 3 — Which processes are responsible?

```bash
top          # press P to sort by CPU, M to sort by memory
# or
htop
```

```bash
ps aux --sort=-%mem | head -10    # top memory users
ps aux --sort=-%cpu | head -10    # top CPU users
```

### Step 4 — Memory details

```bash
free -h
```

```
               total   used   free   shared  buff/cache  available
Mem:            7.7G   7.4G   110M     12M       200M        150M
Swap:           2.0G   1.9G   100M
```

Look at **available**, not just "free". 150M available + swap almost full = real memory shortage.

Check whether the kernel already killed processes:

```bash
dmesg -T | grep -i -E "killed process|out of memory"
```

### Step 5 — Disk I/O

```bash
iostat -xz 1 3
```

```
Device   r/s    w/s   rkB/s   wkB/s  await  %util
nvme0n1  850   1200   9800   42000   48.2   99.8
```

`%util` near 100% and high `await` (ms per request) = the disk is **saturated**. Find who's doing the I/O:

```bash
sudo iotop -o
```

### Step 6 — Network

```bash
sar -n DEV 1 3       # traffic per interface
ss -s                # connection counts
ss -tan state time-wait | wc -l
```

### Step 7 — Errors and logs

```bash
dmesg -T | tail -30                  # hardware, disk, OOM, network errors
journalctl -p err --since "1 hour ago"
```

---

## 🔍 Common findings and fixes

| Finding | Likely cause | Fix |
|---|---|---|
| High CPU, one process at 100% | Busy loop, heavy job, inefficient code | Profile/fix it; move batch jobs off-peak; scale out |
| Swapping + low available memory | Memory leak or too little RAM | Restart the leaking process (short-term), fix the leak, add RAM |
| High iowait, disk at 100% | Heavy logging, backups, DB without indexes | Move logs/backups, tune queries, faster disk (gp3/io2, Premium SSD) |
| High steal (`st`) | Burstable instance out of CPU credits (t2/t3/B-series), or a noisy host | Switch to a non-burstable instance type, or enable unlimited mode |
| Load high but CPU idle | Processes stuck on slow disk/NFS | See [High load, low CPU](03-high-load-low-cpu.md) |

---

## 🛡️ Prevention

- Monitor CPU, memory, swap, disk I/O, **steal** and load, with alerts on sustained saturation.
- Set **memory limits** for services (systemd `MemoryMax=`, container limits).
- Rotate logs (`logrotate`) and schedule heavy jobs off-peak.
- Capacity planning: watch long-term trends, not only today's peak.

---

### 🔗 Related
- [Disk is full, but du doesn't add up](02-disk-full-du-mismatch.md)
- [High load average, but CPU is mostly idle](03-high-load-low-cpu.md)
