# Design a secure CI/CD pipeline (DevSecOps)

> **Level:** Intermediate · **Topic:** DevSecOps

---

## 🧩 Scenario

> Your company's pipelines build and deploy code, but there are **no security checks**. After a security audit, you're asked to add security to the pipeline **without slowing developers down too much**. What do you add, and where?

---

## 📖 Key terms

| Term | What it checks | Example tools |
|---|---|---|
| **Secret scanning** | Passwords/keys accidentally put in code | gitleaks, trufflehog, GitHub secret scanning |
| **SAST** (Static Application Security Testing) | Your **own source code** for insecure patterns (SQL injection, XSS) | Semgrep, SonarQube, CodeQL |
| **SCA** (Software Composition Analysis) | **Third-party libraries** with known vulnerabilities (CVEs) | Dependabot, Snyk, OWASP Dependency-Check, Trivy |
| **IaC scanning** | Terraform/Kubernetes files for risky settings (public buckets, privileged pods) | Checkov, tfsec, Trivy, KICS |
| **Container image scanning** | Vulnerabilities in the OS packages and libraries **inside the image** | Trivy, Grype, ECR/ACR scanning |
| **DAST** (Dynamic Application Security Testing) | The **running** app, attacked from outside like a hacker would | OWASP ZAP, Burp Suite |
| **SBOM** (Software Bill of Materials) | A list of **every component** inside your software | Syft, CycloneDX |
| **Image signing** | Proves an image came from your pipeline and wasn't changed | Cosign (Sigstore) |

---

## 🧭 Where each check goes ("shift left")

Put **fast** checks **early**, so developers get feedback in minutes, and **slow** checks **later**.

```
💻 Developer laptop     → pre-commit: secret scanning, linters
        │
🔀 Pull request (fast)  → SAST, SCA, IaC scan, secret scan        ⏱️ < 5 min
        │
🏗️ Build                → build image → image scan → SBOM → sign
        │
🧪 Staging              → DAST scan against the running app
        │
🚦 Deploy gate          → only signed, scanned images allowed (admission policy)
        │
🏃 Runtime              → runtime threat detection, cloud posture checks
```

---

## 🛠️ Example: GitHub Actions pipeline with security stages

```yaml
name: ci
on: [pull_request, push]

permissions:
  contents: read
  id-token: write          # for keyless signing / OIDC
  security-events: write   # to upload results to the Security tab

jobs:
  security-scans:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }

      - name: Secret scan
        uses: gitleaks/gitleaks-action@v2

      - name: SAST (Semgrep)
        run: pipx run semgrep scan --config auto --error

      - name: Dependency scan (SCA)
        run: |
          curl -sfL https://raw.githubusercontent.com/aquasecurity/trivy/main/contrib/install.sh | sh -s -- -b /usr/local/bin
          trivy fs --scanners vuln --severity HIGH,CRITICAL --exit-code 1 .

      - name: IaC scan
        run: trivy config --severity HIGH,CRITICAL --exit-code 1 ./infra

  build:
    needs: security-scans
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Build image
        run: docker build -t myrepo/shop:${{ github.sha }} .
      - name: Scan image
        run: trivy image --severity CRITICAL --exit-code 1 --ignore-unfixed myrepo/shop:${{ github.sha }}
      - name: Generate SBOM
        run: syft myrepo/shop:${{ github.sha }} -o cyclonedx-json > sbom.json
      # push the image, then sign it:
      # cosign sign --yes myrepo/shop@sha256:<digest>
```

---

## ⚖️ Don't block on everything

If every low-severity finding fails the build, developers stop trusting the tools. A practical policy:

| Finding | Action |
|---|---|
| **Secret found** | ❌ Block, always |
| **Critical/High with a fix available** in new code | ❌ Block |
| **Critical/High with no fix yet** | ⚠️ Warn + create a ticket |
| **Medium/Low** | 📋 Report only; fix in normal work |

---

## 🔒 Secure the pipeline itself

The pipeline has powerful access, so attackers target it too.

| Risk | Protection |
|---|---|
| Long-lived cloud keys in CI secrets | **OIDC** short-lived credentials |
| Anyone can change the pipeline or deploy | **Branch protection**, required reviews, protected environments with approvers |
| Malicious third-party action/plugin | Pin actions to a **commit SHA**; allow-list approved actions |
| Untrusted PR code running with secrets | Don't expose secrets to PRs from forks; be careful with `pull_request_target` |
| Too-powerful pipeline token | Set `permissions:` to the minimum needed |
| Tampered images | **Sign** images; verify signatures at deploy time (Kyverno / Sigstore policy-controller) |

---

## 🛡️ Make it stick

- Start in **report-only mode** for a few weeks, fix the existing backlog, **then** turn on blocking.
- Use **auto-fix PRs** (Dependabot/Renovate) for dependency updates.
- Create **reusable pipeline templates**, so every team gets the same checks without copying.
- Measure both **lead time** and **time to fix vulnerabilities**: security shouldn't destroy speed.

---

### 🔗 Related
- [Hundreds of vulnerabilities and nobody fixes them](03-too-many-vulnerabilities.md)
- [Giving a pipeline cloud access without secret keys](../cicd/05-cloud-credentials-oidc.md)
