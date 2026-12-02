# PersistentVolumeClaim stuck in Pending / volume won't attach

> **Level:** Intermediate · **Topic:** Kubernetes storage

---

## 🧩 Scenario

> A database pod is stuck because its PersistentVolumeClaim (PVC) stays `Pending`. In another case, the PVC is `Bound`, but the pod is stuck in `ContainerCreating` with a volume attach error. How do you troubleshoot both?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **PersistentVolume (PV)** | A piece of real storage (e.g., an AWS EBS disk or Azure Disk) that survives pod restarts. |
| **PersistentVolumeClaim (PVC)** | A pod's *request* for storage: *"I need 20Gi of fast disk."* |
| **StorageClass** | A template that tells Kubernetes **how to create** volumes automatically (which disk type, which provisioner). |
| **CSI driver** | The plugin that talks to the cloud to create and attach disks (e.g., `ebs.csi.aws.com`). |
| **Access mode** | `ReadWriteOnce` (RWO) = one node at a time. `ReadWriteMany` (RWX) = many nodes at once. |

> 💡 Most cloud block disks (AWS EBS, Azure Disk, GCP PD) live in **one availability zone** and can attach to **one node** at a time.

---

## 🛠️ Case 1: PVC stays Pending

### Step 1 — Read the PVC events

```bash
kubectl describe pvc data-postgres-0
```

```
Events:
  Warning  ProvisioningFailed  persistentvolume-controller
           storageclass.storage.k8s.io "fast-ssd" not found
```

| Message | Cause |
|---|---|
| `storageclass ... not found` | The PVC names a StorageClass that doesn't exist |
| `no persistent volumes available` and no StorageClass | No default StorageClass, so nothing creates the volume |
| `waiting for first consumer to be created before binding` | **Normal** with `WaitForFirstConsumer`: the volume is created once a pod uses it |
| `failed to provision volume ... UnauthorizedOperation` | The CSI driver lacks cloud permissions (IAM) |
| `exceeded quota` | Storage quota reached in the namespace or cloud account |

### Step 2 — Check StorageClasses and the CSI driver

```bash
kubectl get storageclass
```

```
NAME            PROVISIONER       RECLAIMPOLICY   VOLUMEBINDINGMODE
gp3 (default)   ebs.csi.aws.com   Delete          WaitForFirstConsumer
```

```bash
kubectl get pods -n kube-system | grep -i csi
kubectl logs -n kube-system deploy/ebs-csi-controller -c csi-provisioner | tail -20
```

> ☁️ On EKS, the **EBS CSI driver** is an add-on that must be installed, and it needs an IAM role with permissions to create volumes.

---

## 🛠️ Case 2: PVC is Bound, but the pod is stuck in ContainerCreating

```bash
kubectl describe pod postgres-0
```

```
Warning  FailedAttachVolume  attachdetach-controller
         Multi-Attach error for volume "pvc-1a2b..." Volume is already
         exclusively attached to one node and can't be attached to another
```

or

```
Warning  FailedScheduling  ... 1 node(s) had volume node affinity conflict
```

| Message | Cause | Fix |
|---|---|---|
| `Multi-Attach error` | The old node still holds the RWO disk (e.g., it crashed) | Wait for detach (~6 min), or confirm the old pod is gone and detach manually |
| `volume node affinity conflict` | The disk is in **zone A**, the pod was scheduled in **zone B** | Use `WaitForFirstConsumer`; keep StatefulSets zone-aware |
| `MountVolume.SetUp failed ... permission denied` | Filesystem permissions | Set `securityContext.fsGroup` |

**Example — let the pod write to the volume as a non-root user:**

```yaml
securityContext:
  fsGroup: 1000
```

---

## 🧱 Choosing the right storage

| Need | Use |
|---|---|
| One pod, fast disk (databases) | Block storage, RWO (EBS gp3, Azure Managed Disk, GCP PD) |
| Many pods sharing files | File storage, RWX (EFS, Azure Files, Filestore) |
| Several database replicas | A **StatefulSet** with `volumeClaimTemplates`, so each replica gets its own disk |

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: gp3
provisioner: ebs.csi.aws.com
parameters:
  type: gp3
volumeBindingMode: WaitForFirstConsumer   # create the disk in the zone where the pod lands
allowVolumeExpansion: true
reclaimPolicy: Retain                       # keep the disk if the PVC is deleted
```

---

## 🛡️ Prevention

- Always set a **default StorageClass** with `WaitForFirstConsumer`.
- Use `reclaimPolicy: Retain` for important data, so deleting a PVC doesn't delete the disk.
- **Back up volumes** (VolumeSnapshots or Velero) and **test restoring** them.
- For production databases, consider **managed services** (RDS, Azure SQL, Cloud SQL) instead of running them in the cluster.

---

### 🔗 Related
- [Pod stuck in Pending](02-pod-pending.md)
- [A node shows NotReady](08-node-notready.md)
