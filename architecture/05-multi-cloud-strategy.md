# "We want to be multi-cloud" — how do you respond?

> **Level:** Advanced · **Topic:** Cloud strategy

---

## 🧩 Scenario

> The CTO announces: *"We should run on AWS **and** Azure to avoid vendor lock-in."* Your company runs everything on AWS today. You're asked for a recommendation: should you go multi-cloud, and if so, how?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Multi-cloud** | Using more than one public cloud provider. |
| **Active-active multi-cloud** | The **same** application running in two clouds at the same time, serving traffic. |
| **Workload-based multi-cloud** | **Different** applications in different clouds (e.g., analytics on GCP, ERP on Azure). |
| **Vendor lock-in** | Being so dependent on one provider's services that leaving is very hard or expensive. |
| **Portability** | How easily something can move to another platform. |
| **Lowest common denominator** | Only using features **all** clouds offer, missing out on each one's best services. |

---

## 🧭 Start with "why?"

Different reasons lead to very different designs:

| Reason | Often the best answer |
|---|---|
| **Regulation** (e.g., a regulator requires an exit plan) | A documented, tested **exit strategy** + portable building blocks, not necessarily running in two clouds |
| **Resilience** against a provider outage | Multi-**region** in one cloud usually gives most of the benefit for far less cost |
| **Avoid lock-in / negotiating power** | Portable layers (containers, Terraform, open-source data formats) + avoid unnecessary proprietary services |
| **Best service for the job** (e.g., a specific AI/data service) | **Workload-based** multi-cloud |
| **Mergers / acquisitions** | Live with multi-cloud, standardise identity, networking, security and FinOps across them |
| **Customer requirements** (they demand a specific cloud) | Deploy the product to that cloud as a separate deployment |

---

## ⚖️ The real costs of active-active multi-cloud

| Cost | Why |
|---|---|
| **Double the skills** | Teams must know two clouds deeply (IAM, networking, security differ a lot) |
| **Lowest common denominator** | You avoid managed services that only one cloud has |
| **Data synchronisation** | Keeping databases consistent across clouds is hard and expensive |
| **Egress costs** | Moving data between clouds is charged |
| **Tooling and security** | Two sets of policies, logs, identities and compliance evidence |
| **Slower delivery** | Every feature must work in two environments |

---

## 🛠️ A pragmatic recommendation (example)

1. **Primary cloud** (AWS): use managed services where they bring real value.
2. **Portable foundations** that make a move possible later:
   - Containers + **Kubernetes** (or at least OCI images)
   - **Terraform** for infrastructure
   - **OpenTelemetry** for observability
   - Open data formats (Parquet, PostgreSQL-compatible databases)
   - Central **identity provider** (Entra ID / Okta) with SSO to any cloud
3. **High availability with multi-AZ + multi-region** inside the primary cloud.
4. **Workload-based** use of a second cloud **only** where there's a clear benefit.
5. A **documented and periodically tested exit plan** for critical systems (what would move, how long, how much).

---

## 🧭 If multi-cloud is required anyway

| Area | Standardise on |
|---|---|
| Identity | One IdP, SSO to every cloud; workload identity federation |
| Infrastructure | Terraform modules per cloud with similar interfaces |
| Runtime | Kubernetes (EKS/AKS/GKE) + GitOps (one Argo CD managing several clusters) |
| Networking | Planned IP ranges, private interconnects, clear ingress/egress patterns |
| Security & policy | Policy-as-code (OPA/Kyverno), a CSPM tool covering all clouds |
| Observability | One platform (Datadog, Grafana stack, Elastic) for all clouds |
| Cost | FinOps tooling across clouds, consistent tagging |

---

## 🧭 Summary for the CTO

> *"Let's be clear about the goal. If it's resilience, multi-region on AWS gives us most of it at a fraction of the cost. If it's avoiding lock-in, we should invest in portable foundations and a tested exit plan. Running everything active-active in two clouds would roughly double our operational complexity, so we should only do it for workloads where a regulator or customer requires it."*

---

### 🔗 Related
- [Disaster recovery: choosing a strategy](../aws/20-disaster-recovery-strategy.md)
- [Setting organisation-wide guardrails in Google Cloud](../gcp/03-org-policy-guardrails.md)
