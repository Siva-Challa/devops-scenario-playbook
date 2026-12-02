# Private instances need internet access (NAT gateway vs VPC endpoints)

> **Level:** Beginner → Intermediate · **Topic:** AWS networking

---

## 🧩 Scenario

> Your application servers are in **private subnets** (good for security). Now they can't download OS updates, pull container images from ECR, or reach S3. How do you give them the access they need, securely and without a huge bill?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Public subnet** | Its route table sends `0.0.0.0/0` to an **Internet Gateway**. Resources here can have public IPs. |
| **Private subnet** | No route to the Internet Gateway. Resources here **can't** be reached from the internet. |
| **NAT gateway** | Lets private resources make **outbound** connections to the internet (updates, external APIs), while blocking inbound connections. |
| **VPC endpoint** | A private connection from your VPC straight to an AWS service (S3, ECR, Secrets Manager), **without** using the internet or a NAT. |
| **Gateway endpoint** | Endpoint type for **S3 and DynamoDB** only. **Free**. |
| **Interface endpoint** | Endpoint type for most other services. Has an hourly + per-GB cost, but is cheaper than NAT for heavy traffic. |

---

## 🧭 The two options

```
                         ┌──────────────── VPC ────────────────┐
Internet ◄── IGW ◄── NAT gateway (public subnet)                │
                         │        ▲                             │
                         │        │ 0.0.0.0/0                   │
                         │  Private subnet: app servers ────────┼──► VPC endpoint ──► S3 / ECR / SSM
                         └──────────────────────────────────────┘     (stays inside AWS)
```

| Need | Best option |
|---|---|
| Reach the **public internet** (OS updates, GitHub, third-party APIs) | **NAT gateway** |
| Reach **AWS services** (S3, DynamoDB, ECR, Secrets Manager, SSM, CloudWatch) | **VPC endpoints** |

Most production setups use **both**.

---

## 🛠️ Step-by-step setup

### Step 1 — NAT gateway for internet access

1. Create a NAT gateway in a **public** subnet, with an Elastic IP.
2. In the **private** subnet's route table, add:

| Destination | Target |
|---|---|
| `0.0.0.0/0` | `nat-0abc123…` |

> 🏗️ **High availability:** a NAT gateway lives in **one AZ**. For production, create **one per AZ** and route each private subnet to the NAT in its own AZ. Otherwise an AZ outage cuts off internet access for every subnet, and you also pay cross-AZ charges.

**Terraform:**
```hcl
resource "aws_nat_gateway" "a" {
  allocation_id = aws_eip.nat_a.id
  subnet_id     = aws_subnet.public_a.id
}

resource "aws_route" "private_a_default" {
  route_table_id         = aws_route_table.private_a.id
  destination_cidr_block = "0.0.0.0/0"
  nat_gateway_id         = aws_nat_gateway.a.id
}
```

### Step 2 — Gateway endpoint for S3 (free)

```hcl
resource "aws_vpc_endpoint" "s3" {
  vpc_id            = aws_vpc.main.id
  service_name      = "com.amazonaws.ap-southeast-2.s3"
  vpc_endpoint_type = "Gateway"
  route_table_ids   = [aws_route_table.private_a.id, aws_route_table.private_b.id]
}
```

S3 traffic now goes **directly** to S3, not through the NAT. That's faster, more private and **cheaper**.

### Step 3 — Interface endpoints for other AWS services

Common ones for container workloads **without** internet access:

| Endpoint | Why |
|---|---|
| `ecr.api` + `ecr.dkr` | Pull images from ECR |
| **S3 gateway** | ECR image layers are stored in S3 |
| `logs` | Send logs to CloudWatch |
| `secretsmanager` / `ssm` | Read secrets and parameters |
| `ssm`, `ssmmessages`, `ec2messages` | Use **Session Manager** without internet |
| `sts` | Assume roles (needed for IRSA / Pod Identity on EKS) |

Turn on **private DNS** for interface endpoints, so the normal service hostnames automatically resolve to the private endpoint.

### Step 4 — Test from the instance

```bash
curl -I https://www.google.com                    # internet via NAT
aws s3 ls s3://my-bucket                          # S3 via gateway endpoint
nslookup ecr.api.ap-southeast-2.amazonaws.com     # should return private 10.x IPs
```

---

## 💰 Why endpoints matter for cost

NAT gateways charge **per GB processed** (~$0.045–0.059/GB). A cluster pulling **2 TB/month** of images and S3 data through a NAT costs about **$100/month in data processing alone**. With an S3 gateway endpoint (free) and ECR endpoints, most of that cost goes away.

---

## 🛡️ Good habits

- Use **endpoint policies** to restrict which buckets or repositories can be reached.
- Restrict outbound internet with security groups or **AWS Network Firewall** if you need tighter control.
- Use **VPC Flow Logs** to see what your instances actually connect to.

---

### 🔗 Related
- [The AWS bill suddenly jumped by 40%](04-bill-spike.md)
- [Pod stuck in ImagePullBackOff](../kubernetes/03-imagepullbackoff.md)
