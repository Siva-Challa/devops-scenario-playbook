# Protecting against software supply chain attacks

> **Level:** Intermediate → Advanced · **Topic:** DevSecOps / supply chain

---

## 🧩 Scenario

> A popular open-source **GitHub Action** (or npm package) that your pipelines use was **compromised**: attackers changed it to steal CI secrets. Many companies leaked credentials. Were you affected, and how do you protect your pipelines against this kind of attack?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Software supply chain** | Everything that goes into your software: dependencies, base images, build tools, CI plugins/actions. |
| **Supply chain attack** | An attacker compromises something you **depend on**, instead of attacking you directly. |
| **Pinning** | Using an exact, unchangeable version (e.g., a **commit SHA**) instead of a tag that can be moved. |
| **Typosquatting** | A malicious package with a name similar to a real one (`reqeusts` vs `requests`). |
| **SLSA / provenance** | A standard and signed record of **how and where** an artifact was built. |
| **SBOM** | A list of all components in your software. |

---

## 🛠️ Step 1 — Respond to the incident

1. **Find out if you used it:** search all repos for the action/package and the affected versions.

```bash
# GitHub code search (org-wide), or locally across cloned repos:
grep -rn "uses: some-org/compromised-action" --include="*.yml" .
```

2. **Check pipeline logs** for runs during the compromised time window.
3. **Rotate every secret** those pipelines could access (cloud keys, tokens, registry passwords, signing keys).
4. **Check for misuse** of those secrets (cloud audit logs, registry pushes, package publishes).
5. **Pin** to a known-good version or remove the dependency.

---

## 🛠️ Step 2 — Harden the pipeline

### Pin third-party actions to a commit SHA

```yaml
# ❌ A tag can be moved to malicious code
- uses: some-org/setup-tool@v3

# ✅ A full commit SHA can't be changed
- uses: some-org/setup-tool@8f4b7f84864484a7bf31766abe9204da3cbe65b3 # v3.1.2
```

Use **Renovate/Dependabot** to update the pinned SHAs through reviewed PRs.

### Give the pipeline token minimal permissions

```yaml
permissions:
  contents: read      # default read-only; grant more only per job when needed
```

### Don't expose secrets to untrusted code

- Pull requests from **forks** shouldn't run with secrets.
- Be careful with `pull_request_target`: it runs with secrets **and** can check out untrusted PR code.
- Keep deploy secrets in **protected environments** that only run on `main`.

### Prefer short-lived credentials

**OIDC** instead of stored keys. A stolen token that expires in an hour is much less valuable.

### Restrict outbound network from runners (advanced)

Tools like **StepSecurity Harden-Runner** or egress firewalls on self-hosted runners detect or block unexpected outbound connections (e.g., sending secrets to an attacker's server).

---

## 🛠️ Step 3 — Harden dependencies

| Control | How |
|---|---|
| **Lock files** + `npm ci` / `pip install --require-hashes` | Exact, verified versions |
| **Private registry / proxy** (Artifactory, Nexus, CodeArtifact, Azure Artifacts) | Central control and caching; block known-bad packages |
| **SCA scanning** (Dependabot, Snyk, Trivy) | Known vulnerabilities and malicious packages |
| **Review new dependencies** | Popularity, maintainers, recent ownership changes |
| **Delay brand-new versions** (e.g., Renovate `minimumReleaseAge: "3 days"`) | Many malicious versions are found and removed within days |

---

## 🛠️ Step 4 — Prove what you build (provenance and signing)

```bash
# Sign the image (keyless, with the pipeline's OIDC identity)
cosign sign --yes registry.example.com/shop@sha256:<digest>

# Generate build provenance (GitHub)
# uses: actions/attest-build-provenance@<sha>

# Verify before deploying
cosign verify registry.example.com/shop@sha256:<digest> \
  --certificate-identity-regexp "https://github.com/acme/shop/.github/workflows/.*" \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

Enforce verification in Kubernetes with **Kyverno** or **Sigstore policy-controller**, so only images built by **your** pipeline can run.

---

## 🛡️ Checklist

- [ ] Third-party CI actions/plugins pinned by SHA and reviewed
- [ ] Pipeline tokens read-only by default
- [ ] No long-lived secrets; OIDC everywhere possible
- [ ] Dependencies locked and scanned; private proxy in place
- [ ] SBOMs generated; images signed; signatures verified at deploy
- [ ] An inventory to answer "**where do we use X?**" quickly

---

### 🔗 Related
- [A critical zero-day is announced](04-critical-cve-zero-day.md)
- [Design a secure CI/CD pipeline](01-secure-pipeline-design.md)
