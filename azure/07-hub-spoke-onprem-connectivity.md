# Hub-and-spoke network: a spoke VNet can't reach on-premises

> **Level:** Intermediate → Advanced · **Topic:** Azure networking

---

## 🧩 Scenario

> Your Azure network uses **hub-and-spoke**: a hub VNet with a VPN/ExpressRoute gateway and Azure Firewall, and several spoke VNets peered to the hub. A VM in a new spoke **can't reach an on-premises server**, while older spokes can. How do you troubleshoot it?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Hub VNet** | The central network with shared services: VPN/ExpressRoute gateway, firewall, DNS. |
| **Spoke VNet** | An application network connected to the hub with **VNet peering**. |
| **Gateway transit** | A peering setting that lets spokes use the **hub's** VPN/ExpressRoute gateway. |
| **UDR** (User-Defined Route) | A custom route table entry, e.g., *"send everything to the firewall"*. |
| **NSG** | Network Security Group: allow/deny rules on subnets/NICs. |
| **BGP route propagation** | Routes learned from on-premises being automatically added to subnets. |

---

## 🧭 The expected path

```
Spoke VM → (UDR: 0.0.0.0/0 or on-prem ranges → Azure Firewall)
         → Hub: Azure Firewall → VPN/ExpressRoute gateway → on-premises
Return:  on-premises → gateway → firewall → spoke
```

Every hop has to allow it, **in both directions**.

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Check the peering settings (most common cause)

```bash
az network vnet peering show -g rg-spoke3 --vnet-name vnet-spoke3 -n spoke3-to-hub \
  --query "{state:peeringState, remoteGW:useRemoteGateways, fwd:allowForwardedTraffic}"
az network vnet peering show -g rg-hub --vnet-name vnet-hub -n hub-to-spoke3 \
  --query "{state:peeringState, transit:allowGatewayTransit, fwd:allowForwardedTraffic}"
```

| Setting | Spoke → Hub peering | Hub → Spoke peering |
|---|---|---|
| Peering state | `Connected` | `Connected` |
| **Use remote gateways** | ✅ **true** | — |
| **Allow gateway transit** | — | ✅ **true** |
| **Allow forwarded traffic** | ✅ true (traffic via the firewall) | ✅ true |

A new spoke where someone forgot *Use remote gateways* is a very common cause.

### Step 2 — Check the effective routes on the VM's NIC

```bash
az network nic show-effective-route-table -g rg-spoke3 -n vm-app01-nic -o table
```

Look for the on-premises range (e.g., `10.100.0.0/16`):

| Finding | Meaning |
|---|---|
| Next hop = `VirtualNetworkGateway` | Goes straight to the gateway (no firewall) |
| Next hop = `VirtualAppliance 10.0.1.4` (the firewall) | Goes through the firewall ✅ (if that's the design) |
| **No route** for on-prem | Gateway transit/peering issue, or BGP propagation disabled on the route table |
| Next hop = `None` | Traffic is dropped |

### Step 3 — Check the firewall

- **Network rules** must allow spoke range → on-prem range on the needed ports.
- **Firewall logs** (Log Analytics, `AZFWNetworkRule`) show allowed/denied flows.

### Step 4 — Check the return path

On-premises must know the **new spoke's address range**:
- **ExpressRoute/BGP VPN:** the hub advertises it automatically only if peering and gateway transit are set up correctly.
- **Static VPN:** add the new spoke range to the **local network gateway/on-prem firewall** config.
- The **GatewaySubnet** route table must send traffic for the spoke **through the firewall** (if you inspect traffic), or the return path is asymmetric and gets dropped.

### Step 5 — Check NSGs

On the spoke subnet/NIC: outbound to on-prem allowed? Inbound from on-prem allowed (for connections started from on-prem)?

### Step 6 — Use Network Watcher

- **Connection troubleshoot**: tests from the VM to `10.100.5.20:1433` and shows where it fails.
- **IP flow verify**: tells you which **NSG rule** allows/blocks.
- **Next hop**: confirms the route chosen.

```bash
az network watcher test-connectivity -g rg-spoke3 --source-resource vm-app01 \
  --dest-address 10.100.5.20 --dest-port 1433
```

---

## 🔍 Common causes summary

| Cause | Fix |
|---|---|
| `useRemoteGateways` / `allowGatewayTransit` not set | Fix both peering sides |
| UDR missing or wrong next hop | Route on-prem ranges (or 0.0.0.0/0) to the firewall |
| Firewall rule missing | Add a network rule for spoke → on-prem |
| On-prem doesn't know the new spoke range | Update BGP/static routes and on-prem firewalls |
| Asymmetric routing via the firewall | GatewaySubnet UDR for spoke ranges → firewall |
| Overlapping IP ranges | Plan non-overlapping address spaces (IPAM) |

---

### 🔗 Related
- [Application on AKS is not reachable from outside](02-aks-app-unreachable.md)
- [NSG vs Azure Firewall vs Application Gateway](10-nsg-firewall-appgateway.md)
