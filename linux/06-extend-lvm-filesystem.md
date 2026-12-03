# Extending a full filesystem without downtime (LVM)

> **Level:** Intermediate · **Topic:** Linux storage

---

## 🧩 Scenario

> The `/data` filesystem on a production server is **95% full** and growing. The server uses **LVM**. You must add space **without stopping** the application. How?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **LVM** | Logical Volume Manager: a flexible layer between disks and filesystems. |
| **PV** (Physical Volume) | A disk or partition given to LVM. |
| **VG** (Volume Group) | A pool of space made from one or more PVs. |
| **LV** (Logical Volume) | A "virtual partition" carved from the VG. The filesystem lives on it. |
| **Online resize** | Growing the filesystem while it's mounted and in use. Supported by ext4 and XFS (grow only). |

```
Disks (PVs)  →  Volume Group (pool)  →  Logical Volume  →  Filesystem (/data)
/dev/sdb  ┐
/dev/sdc  ┴─►  vg_data  ──────────►  lv_data  ───────►  XFS, mounted on /data
```

---

## 🛠️ Step-by-step

### Step 1 — Look at the current layout

```bash
df -hT /data
lsblk
sudo pvs
sudo vgs
sudo lvs
```

```
Filesystem                  Type  Size  Used Avail Use% Mounted on
/dev/mapper/vg_data-lv_data xfs   100G   95G    5G  95% /data

  VG      #PV #LV  VSize   VFree
  vg_data   1   1  100.00g     0
```

`VFree = 0` → the volume group has no free space. We need more disk.

### Step 2 — Add space to the volume group

**Option A — Grow the existing disk** (cloud: resize the EBS volume / Azure disk / GCP disk in the console or CLI first):

```bash
# AWS example
aws ec2 modify-volume --volume-id vol-0abc123 --size 200
```

Then tell Linux about the bigger disk:

```bash
lsblk                         # check the new size is visible
# If LVM is on a PARTITION (e.g., /dev/nvme1n1p1), grow the partition first:
sudo growpart /dev/nvme1n1 1
# Then grow the PV:
sudo pvresize /dev/nvme1n1p1  # or /dev/nvme1n1 if the whole disk is the PV
```

**Option B — Add a new disk:**

```bash
sudo pvcreate /dev/sdc
sudo vgextend vg_data /dev/sdc
```

Check:

```bash
sudo vgs
#  VG      #PV #LV  VSize   VFree
#  vg_data   1   1  200.00g 100.00g
```

### Step 3 — Extend the logical volume and the filesystem in one step

```bash
sudo lvextend -r -l +100%FREE /dev/vg_data/lv_data
```

- `-l +100%FREE` uses all free space (or `-L +50G` for a specific amount).
- `-r` (**resize filesystem**) also grows the filesystem automatically (`xfs_growfs` for XFS, `resize2fs` for ext4).

### Step 4 — Verify

```bash
df -hT /data
# /dev/mapper/vg_data-lv_data xfs 200G 95G 105G 48% /data
```

No unmount, no restart.

---

## ⚠️ Things to know

| Topic | Note |
|---|---|
| **XFS can't shrink** | Only grow. Plan sizes carefully |
| **ext4 can shrink**, but only **offline** (unmounted) | Risky; back up first |
| **Without LVM** | You can still grow a partition + filesystem (`growpart` + `resize2fs`/`xfs_growfs`), but you can't span several disks |
| **Back up first** for anything risky | Snapshots in the cloud are quick |
| **Find out why it's filling up** | Logs? Old data? Plan cleanup and retention too |

---

## 🛡️ Good habits

- Alert at **80%** usage and on fast growth (predict when it will be full).
- Use LVM (or cloud disks you can resize online) for data volumes.
- Keep data on **separate volumes** from the OS.
- Set up **log rotation** and data retention policies.

---

### 🔗 Related
- [Disk is full, but du doesn't add up](02-disk-full-du-mismatch.md)
- [Server boots into emergency mode](07-boot-emergency-mode-fstab.md)
