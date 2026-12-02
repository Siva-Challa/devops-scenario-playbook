# EKS: new nodes join, but pods stay Pending (IP address exhaustion)

> **Level:** Intermediate → Advanced · **Topic:** Kubernetes networking on AWS

---

## 🧩 Scenario

> On EKS, the cluster autoscaler adds new nodes, and they show `Ready`. But many new pods stay `Pending` or stuck in `ContainerCreating` with errors about IP addresses. CPU and memory are fine. What's wrong?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **AWS VPC CNI** | The default EKS networking plugin. Every pod gets a **real IP address from your VPC subnet**. |
| **ENI** | Elastic Network Interface: a virtual network card. Each EC2 type supports a limited number of ENIs and IPs per ENI. |
| **max pods per node** | Limited by how many IPs the instance type can hold (e.g., a `t3.medium` supports only 17 pods). |
| **Subnet exhaustion** | The subnet has no free IP addresses left. |
| **Prefix delegation** | Assigns small **blocks of IPs** (/28 = 16 addresses) to each ENI slot, allowing far more pods per node. |

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Read the pod events

```bash
kubectl describe pod web-5d8f7c9b6-k8s2l
```

Possible messages:

```
Warning  FailedScheduling  0/6 nodes are available: 6 Too many pods.
```
→ The **per-node pod limit** has been reached.

```
Warning  FailedCreatePodSandBox  ... failed to assign an IP address to container
```
→ The node (or the **subnet**) has run out of IPs.

### Step 2 — Check free IPs in the subnets

```bash
aws ec2 describe-subnets \
  --filters Name=vpc-id,Values=vpc-0abc123 \
  --query 'Subnets[].{ID:SubnetId,AZ:AvailabilityZone,CIDR:CidrBlock,FreeIPs:AvailableIpAddressCount}' \
  --output table
```

```
|  AZ               |  CIDR           |  FreeIPs |
|  ap-southeast-2a  |  10.0.1.0/24    |  3       |   ← nearly empty
|  ap-southeast-2b  |  10.0.2.0/24    |  0       |
```

A `/24` subnet has only ~250 usable IPs, which isn't many when every pod takes one.

### Step 3 — Check the CNI plugin logs and the node limits

```bash
kubectl logs -n kube-system -l k8s-app=aws-node --tail=50
kubectl get node ip-10-0-1-25.ec2.internal -o jsonpath='{.status.allocatable.pods}'
```

---

## ✅ Fixes

### Fix 1 — Enable prefix delegation (more pods per node)

```bash
kubectl set env daemonset aws-node -n kube-system ENABLE_PREFIX_DELEGATION=true
```

Each ENI slot then gets a `/28` prefix (16 IPs). A node can run many more pods (for example, up to 110 on many instance types). New nodes pick it up; update the node group's max-pods setting too (the EKS-optimised AMI / managed node groups can calculate it for you).

> ⚠️ Prefix delegation needs **contiguous free /28 blocks** in the subnet. Fragmented subnets can still fail.

### Fix 2 — Add more IP space

- Add a **secondary CIDR** to the VPC (e.g., `100.64.0.0/16` from the "carrier-grade NAT" range, which doesn't clash with your corporate network) and create new **pod subnets** in it.
- Use **custom networking** (`ENIConfig` per AZ), so pods get IPs from the big pod subnets while nodes stay in the original subnets.

### Fix 3 — Use larger instance types

Bigger instances support more ENIs and IPs, so more pods per node and fewer IPs "lost" to each node.

### Fix 4 — Tune warm IP settings

By default, the CNI keeps **extra IPs reserved** on each node for fast pod startup. In tight subnets, reduce this:

```bash
kubectl set env daemonset aws-node -n kube-system WARM_IP_TARGET=2 MINIMUM_IP_TARGET=10
```

### Fix 5 — Consider IPv6

An **IPv6 EKS cluster** gives pods addresses from a practically unlimited range, which removes this problem entirely (plan carefully; it's a new cluster).

---

## 🛡️ Prevention

- **Plan subnets big enough** for pods from day one (e.g., `/19` or larger per AZ for pod subnets).
- Monitor **AvailableIpAddressCount** per subnet and alert below a threshold.
- Turn on prefix delegation for new clusters.

---

### 🔗 Related
- [Pod stuck in Pending](02-pod-pending.md)
- [Private instances need internet access](../aws/06-private-subnet-internet-access.md)
