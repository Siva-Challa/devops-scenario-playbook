# Application on AKS is not reachable from outside

> **Level:** Intermediate · **Topic:** Azure Kubernetes Service (AKS)

---

## 🧩 Scenario

> You deployed an application to **AKS**. The pods are `Running`, but users can't open the website from the internet: the browser times out or shows an error. How do you troubleshoot it end to end?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **LoadBalancer Service** | Makes AKS create an **Azure Load Balancer** with a public IP for the Service. |
| **Ingress controller** | Routes HTTP traffic by host/path (e.g., NGINX ingress, or **Application Gateway for Containers / AGIC**). |
| **NSG** | Network Security Group: Azure's firewall rules on subnets and network cards. |
| **Node resource group** | The `MC_...` resource group where AKS creates its load balancers, public IPs and VMs. |

---

## 🧭 The traffic path

```
Browser → DNS name → Public IP → Azure Load Balancer / App Gateway
      → NSG → AKS node → Service → Pod
```

Check each hop, starting from the **inside** (the pod) and moving **outwards**.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Does the app work inside the pod?

```bash
kubectl get pods -l app=shop
kubectl exec -it deploy/shop -- curl -s localhost:8080/health
```

If this fails, it's an **application** problem (check `kubectl logs`).

### Step 2 — Does the Service work inside the cluster?

```bash
kubectl get svc shop
kubectl get endpoints shop
kubectl run tmp --rm -it --image=curlimages/curl -- curl -s http://shop:80/health
```

- Endpoints `<none>` → the selector doesn't match the pod labels, or the pods aren't Ready.
- `targetPort` must match the port the container listens on.

### Step 3 — Did Azure create the public entry point?

**For a `LoadBalancer` Service:**

```bash
kubectl get svc shop
```

```
NAME   TYPE           CLUSTER-IP    EXTERNAL-IP   PORT(S)
shop   LoadBalancer   10.0.142.11   <pending>     80:31234/TCP
```

`<pending>` for more than a few minutes means Azure couldn't create the load balancer or IP:

```bash
kubectl describe svc shop
```

Common reasons:
- The AKS identity lacks permission on the **subnet** or on a **public IP in another resource group** (it needs the *Network Contributor* role there).
- The public IP quota for the subscription is reached.

**For an Ingress:**

```bash
kubectl get ingress
kubectl describe ingress shop
kubectl get pods -n ingress-nginx
kubectl logs -n ingress-nginx deploy/ingress-nginx-controller | tail -30
```

Check that the `ingressClassName` matches the installed controller, and that the host/path and backend service/port are correct.

### Step 4 — Check NSGs

Azure portal → the **NSG on the AKS subnet** (and on the nodes) → inbound rules. Make sure ports **80/443** are allowed from the internet (or from the App Gateway subnet). A custom NSG with a deny rule is a common cause.

> 💡 **Network Watcher → IP flow verify** tells you exactly which NSG rule allows or blocks a specific connection.

### Step 5 — DNS and TLS

```bash
nslookup shop.example.com      # does it point to the right public IP?
curl -v https://shop.example.com
```

- DNS points to an **old IP** (e.g., the load balancer was recreated and got a new address).
- Certificate errors → check cert-manager, or the certificate on the App Gateway.

### Step 6 — Is the cluster private, or using a firewall?

- **Private AKS / internal load balancer:** the service is only reachable **inside the VNet**, which is intended. Expose it through Application Gateway or Front Door.
- **Egress through Azure Firewall with UDRs:** return traffic from a public load balancer can be routed through the firewall and dropped (**asymmetric routing**). Use the firewall's DNAT rules or put an App Gateway in front instead.

---

## 🔍 Common causes and fixes

| Cause | Fix |
|---|---|
| Selector/port mismatch | Fix the Service selector and `targetPort` |
| `EXTERNAL-IP` pending | Give the AKS managed identity **Network Contributor** on the subnet/IP resource group; check quotas |
| Ingress class mismatch | Set the correct `ingressClassName` |
| NSG blocks 80/443 | Add an inbound allow rule |
| DNS points to an old IP | Use a **static public IP**, and update the DNS record |
| UDR/firewall asymmetric routing | Use firewall DNAT or App Gateway / Front Door |

---

## 🛡️ Good habits

- Reserve a **static public IP** for production ingress, so DNS never breaks when things are recreated.
- Put **Application Gateway (WAF)** or **Front Door** in front of public apps.
- Keep AKS networking (VNets, NSGs, IPs) in **Terraform/Bicep**.

---

### 🔗 Related
- [Pods are Running, but users get 503](../kubernetes/05-pods-running-but-503.md)
- [One app can't reach another app's Service](../kubernetes/06-service-not-reachable.md)
