# Making the delivery pipeline auditable for compliance (SOC 2, ISO 27001, PCI)

> **Level:** Intermediate · **Topic:** DevSecOps / compliance

---

## 🧩 Scenario

> Your company is going through a **SOC 2** (or ISO 27001 / PCI DSS) audit. The auditor asks: *"Show me that every production change was reviewed, tested and approved, and that only authorised people can deploy."* Today that means screenshots and spreadsheets. How do you make the pipeline produce audit evidence **automatically**?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Control** | A rule the company promises to follow (e.g., "every change is reviewed by a second person"). |
| **Evidence** | Proof that the control was followed (PR approvals, logs, reports). |
| **Separation of duties** | The person making a change isn't the only one approving it. |
| **Traceability** | You can follow a change from requirement → code → review → build → deployment. |
| **Compliance as code** | Controls enforced and checked automatically by tools and policies. |

---

## 🧭 Map controls to automation

| Control (what auditors ask) | How the pipeline proves it |
|---|---|
| **Changes are reviewed** | Branch protection: PR + required approvals; author can't approve their own PR |
| **Changes are tested** | Required status checks (tests, scans) must pass before merge |
| **Only authorised people deploy** | Protected environments with approvers; pipeline identity is the only one with prod access |
| **Changes are traceable** | Commit SHA in the image tag; ticket ID in the PR title; deployment records |
| **No direct changes in production** | Humans read-only in prod; cloud audit logs show changes only by the pipeline role |
| **Vulnerabilities are managed** | Scan results stored per build; SLAs tracked in a vulnerability tool |
| **Access is reviewed** | Periodic access reviews exported from the identity provider |
| **Logs are kept** | Pipeline logs, cloud audit logs retained (e.g., 1 year) in immutable storage |

---

## 🛠️ Step-by-step

### Step 1 — Enforce the rules in the tools (not in a document)

- **Branch protection / rulesets**: required reviews, status checks, CODEOWNERS, no force pushes, apply to admins.
- **Protected environments**: required reviewers for production, prevent self-approval, only `main` can deploy.
- **OIDC** for cloud access, with prod roles limited to the production environment.

### Step 2 — Link every deployment to its change

Require a ticket reference in PR titles (checked by a simple CI job):

```yaml
- name: Check PR title has a ticket ID
  if: github.event_name == 'pull_request'
  run: |
    echo "${{ github.event.pull_request.title }}" | grep -Eq '^[A-Z]+-[0-9]+' \
      || (echo "PR title must start with a ticket ID, e.g. SHOP-123" && exit 1)
```

Tag images with the commit SHA and record deployments (GitHub Deployments API, Argo CD history, your CD tool's deployment log).

### Step 3 — Produce artifacts that prove what was built

- **SBOM** per build (Syft/CycloneDX).
- **Signed images** and **build provenance** (Cosign, SLSA attestations).
- **Scan reports** attached to the build.

Store them with a retention policy (e.g., an S3 bucket with Object Lock).

### Step 4 — Centralise logs, immutably

- Pipeline/audit logs from GitHub/GitLab/Azure DevOps exported to a SIEM or log store.
- Cloud audit logs (CloudTrail/Activity Log/Audit Logs) in a separate **log-archive** account with write-once storage.

### Step 5 — Continuous compliance checks

- **AWS Config conformance packs / Security Hub**, **Azure Policy + Defender for Cloud regulatory compliance**, **GCP Security Command Center**: map cloud settings to frameworks like CIS, PCI and ISO.
- Policy as code in pipelines (Checkov/OPA) stops non-compliant infrastructure **before** it's deployed.

### Step 6 — Make evidence collection a report, not a project

A small script or a compliance tool (Vanta, Drata, Secureframe, or exports) that, for the audit period, lists:
- all production deployments,
- the PR, approvers and checks for each,
- who approved the deployment.

---

## 🛡️ Emergency changes

Auditors also ask: *"What happens in an emergency?"* Have a documented **break-glass** process:
- Time-limited elevated access (PIM / temporary role), fully logged.
- Change reviewed **after the fact** within e.g. 24 hours, with a ticket.

---

### 🔗 Related
- [Controlling who can deploy to production](../cicd/09-who-can-deploy-to-production.md)
- [Protecting against software supply chain attacks](07-supply-chain-attack.md)
