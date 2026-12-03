# The server boots into emergency mode after a reboot

> **Level:** Intermediate · **Topic:** Linux boot troubleshooting

---

## 🧩 Scenario

> After a routine reboot, a Linux server doesn't come back. On the console you see:
> `You are in emergency mode. After logging in, type "journalctl -xb" to view system logs...`
> Yesterday someone added a new disk and edited `/etc/fstab`. How do you recover?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **`/etc/fstab`** | The list of filesystems to mount at boot (disk, mount point, type, options). |
| **Emergency mode** | A minimal recovery mode systemd enters when something required for boot fails, often a mount. |
| **UUID** | A unique ID for a filesystem. Safer than device names like `/dev/sdb`, which can change between boots. |
| **`nofail`** | An fstab option: *"if this disk is missing, keep booting anyway"*. |
| **Serial console** | A way to access the server's console when SSH isn't available (cloud providers offer this). |

---

## 🛠️ Step-by-step recovery

### Step 1 — Get console access

SSH won't work, because the network services didn't start. Use:
- **AWS:** EC2 **Serial Console** (or detach the root volume and attach it to a rescue instance).
- **Azure:** **Serial console** in the portal.
- **GCP:** **Serial console**.
- **VMware/physical:** the VM console / iLO / iDRAC.

Log in as root (or with the root password if prompted).

### Step 2 — Find out what failed

```bash
journalctl -xb | grep -i -E "fail|error|mount" | head -30
systemctl --failed
```

```
data.mount: Mount process exited, code=exited, status=32/n/a
Failed to mount /data.
Dependency failed for Local File Systems.
```

### Step 3 — Look at fstab

```bash
cat /etc/fstab
```

```
UUID=1a2b3c4d-...   /        xfs   defaults        0 0
/dev/sdc1           /data    xfs   defaults        0 2     ← suspicious
```

Typical mistakes:

| Mistake | Why it breaks boot |
|---|---|
| Device name (`/dev/sdc1`) instead of UUID | Device names can change, so the disk isn't found |
| Wrong or mistyped UUID | Disk not found |
| Disk was detached/removed | Disk not found |
| Wrong filesystem type (`ext4` vs `xfs`) | Mount fails |
| Typo in options | Mount fails |
| Network filesystem (NFS) without `_netdev` | Tries to mount before the network is up |

### Step 4 — Fix it

The root filesystem may be **read-only** in emergency mode. Remount it as writable:

```bash
mount -o remount,rw /
```

Find the correct UUID:

```bash
lsblk -f
blkid
```

```
/dev/nvme1n1p1: UUID="7e8f9a0b-1c2d-..." TYPE="xfs"
```

Edit fstab (comment out the bad line, or fix it):

```bash
vi /etc/fstab
```

```
UUID=7e8f9a0b-1c2d-...   /data   xfs   defaults,nofail   0 2
```

**Test before rebooting:**

```bash
systemctl daemon-reload
mount -a          # mounts everything in fstab; any error appears here, not at the next boot
findmnt --verify  # checks fstab for errors
```

Then reboot:

```bash
systemctl reboot
```

### Step 5 — If you can't get a console: the rescue-instance method (cloud)

1. Stop the broken instance.
2. **Detach** its root volume, **attach** it to a healthy "rescue" instance.
3. Mount it (`mount /dev/nvme1n1p1 /mnt/rescue`), fix `/mnt/rescue/etc/fstab`.
4. Unmount, detach, reattach to the original instance as the root volume, start it.

---

## 🛡️ Prevention

- Always use **UUIDs** (or labels) in fstab, never `/dev/sdX`.
- Add **`nofail`** for non-essential disks (and `_netdev` for network filesystems).
- **Always run `mount -a` and `findmnt --verify`** after editing fstab, before any reboot.
- Make sure **serial console access** is set up **before** you need it.
- Manage fstab with configuration management (Ansible), and test changes on a non-prod server.

---

### 🔗 Related
- [Extending a full filesystem without downtime (LVM)](06-extend-lvm-filesystem.md)
- [Can't SSH or connect to an EC2 instance](../aws/01-ec2-ssh-unreachable.md)
