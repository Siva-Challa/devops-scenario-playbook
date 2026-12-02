# Patching the container hosts' OS/kernel without downtime

> **Level:** Intermediate · **Topic:** Container operations

---

## 🧩 Scenario

> A critical Linux **kernel vulnerability** is announced. All your Docker/Kubernetes hosts need to be patched and **rebooted**. The applications running on them must stay available. How do you do it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Kernel patch** | An update to the core of the OS. Usually needs a **reboot** to take effect. |
| **Drain** | Move all workloads off a host before maintenance. |
| **Rolling maintenance** | Patch **one host at a time** (or a small batch), keeping the rest serving traffic. |
| **Immutable infrastructure** | Instead of patching a server, **replace** it with a new one built from an updated image. |
| **Live patching** | Applying some kernel fixes **without** a reboot (kpatch, Canonical Livepatch). A stopgap, not a replacement for proper updates. |

---

## 🧭 Two approaches

| Approach | How | Best for |
|---|---|---|
| **Replace (immutable)** ✅ | Build a new node image with the fix → roll new nodes in, old nodes out | Cloud, Kubernetes node groups, autoscaling groups |
| **Patch in place** | Drain → `apt/dnf upgrade` → reboot → return to service | On-prem, long-lived servers |

---

## 🛠️ Option A — Replace nodes (Kubernetes / cloud)

### Step 1 — Get an updated node image

- **EKS managed node groups:** update to the latest AMI release version.
- **AKS:** node image upgrade (`az aks nodepool upgrade --node-image-only`).
- **GKE:** node auto-upgrade or a manual node pool upgrade.
- **Custom images:** rebuild with Packer and the patched kernel.

### Step 2 — Roll the nodes

```bash
# EKS example
aws eks update-nodegroup-version --cluster-name prod --nodegroup-name apps
```

The provider creates a new node, **cordons and drains** an old one (respecting PodDisruptionBudgets), then removes it, one at a time.

### Step 3 — Watch

```bash
kubectl get nodes -o wide -w            # new kernel version appears
kubectl get pods -A | grep -v Running
```

---

## 🛠️ Option B — Patch in place (one host at a time)

### Step 1 — Take one host out of service

**Kubernetes:**

```bash
kubectl cordon node-3
kubectl drain node-3 --ignore-daemonsets --delete-emptydir-data
```

**Docker Swarm:**

```bash
docker node update --availability drain node-3
```

**Plain Docker hosts behind a load balancer:** remove the host from the load balancer (deregister the target), wait for connections to drain.

### Step 2 — Patch and reboot

```bash
sudo apt-get update && sudo apt-get -y upgrade     # Debian/Ubuntu
sudo dnf -y upgrade                                # RHEL/Amazon Linux
sudo reboot
```

### Step 3 — Verify and return it

```bash
uname -r                                 # new kernel?
kubectl uncordon node-3                  # or: docker node update --availability active node-3
```

Check the apps on it are healthy, then move to the next host.

---

## ✅ Preconditions for zero downtime

| Requirement | Why |
|---|---|
| **2+ replicas** of every app, on **different hosts** | Losing one host doesn't take an app down |
| **PodDisruptionBudgets** | Drains never remove too many replicas at once |
| **Spare capacity** (N+1) | Workloads from the drained host have somewhere to go |
| **Graceful shutdown** in the apps | In-flight requests finish during the drain |
| **Stateful services** planned separately | Databases need failover steps, not just a drain |

---

## 🛡️ Prevention / good habits

- Automate it: **Kured** (Kubernetes Reboot Daemon) reboots nodes one at a time when the OS says a reboot is needed.
- Rebuild node images **regularly** (e.g., monthly), so emergency patches are routine.
- Track kernel versions across the fleet, and alert on outdated hosts.

---

### 🔗 Related
- [Upgrading a production Kubernetes cluster](../kubernetes/14-cluster-upgrade.md)
- [A node shows NotReady](../kubernetes/08-node-notready.md)
