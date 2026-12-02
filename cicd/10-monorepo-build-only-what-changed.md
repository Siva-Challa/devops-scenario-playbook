# Monorepo: every commit rebuilds and redeploys everything

> **Level:** Intermediate · **Topic:** CI/CD design

---

## 🧩 Scenario

> Your company keeps 25 microservices in **one Git repository** (a monorepo). Any commit, even a README change, triggers builds, tests and deploys of **all 25 services**. Pipelines take an hour and unchanged services get redeployed for no reason. How do you build and deploy only what changed?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Monorepo** | Many projects/services in a single repository. |
| **Path filter** | A pipeline rule: *run this job only if files under `services/orders/**` changed*. |
| **Affected projects** | The services changed **directly**, plus any that **depend on** a changed shared library. |
| **Dependency graph** | A map of which projects use which libraries. |

---

## 🛠️ Step-by-step

### Step 1 — Organise the repo clearly

```
repo/
├── services/
│   ├── orders/
│   ├── payments/
│   └── catalog/
├── libs/
│   ├── auth-client/      ← shared by several services
│   └── logging/
└── .github/workflows/
```

### Step 2 — Simple approach: path filters per service

**GitHub Actions** (one workflow per service, calling a shared reusable workflow):

```yaml
# .github/workflows/orders.yml
name: orders
on:
  push:
    branches: [main]
    paths:
      - 'services/orders/**'
      - 'libs/auth-client/**'     # orders depends on this library
      - 'libs/logging/**'
  pull_request:
    paths:
      - 'services/orders/**'
      - 'libs/auth-client/**'
      - 'libs/logging/**'

jobs:
  build-deploy:
    uses: ./.github/workflows/service-template.yml
    with:
      service: orders
```

**GitLab CI:**

```yaml
orders-build:
  script: ./ci/build.sh orders
  rules:
    - changes:
        - services/orders/**/*
        - libs/auth-client/**/*
```

✅ Easy to start. ❌ You must keep the library lists up to date by hand.

### Step 3 — Better approach: let a tool work out what's affected

Monorepo build tools read the **dependency graph** and compare against the base branch:

| Tool | Ecosystem |
|---|---|
| **Nx** | JS/TS (also others) |
| **Turborepo** | JS/TS |
| **Bazel** / **Pants** | Polyglot, very large repos |
| **Gradle** / **Maven** multi-module | Java |

```bash
# Nx: build and test only affected projects compared to main
npx nx affected -t build test --base=origin/main --head=HEAD
```

A **dynamic matrix** can deploy only the changed services:

```yaml
jobs:
  detect:
    runs-on: ubuntu-latest
    outputs:
      services: ${{ steps.changed.outputs.services }}
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }
      - id: changed
        run: echo "services=$(npx nx show projects --affected --base=origin/main --json)" >> "$GITHUB_OUTPUT"

  deploy:
    needs: detect
    if: needs.detect.outputs.services != '[]'
    strategy:
      matrix:
        service: ${{ fromJson(needs.detect.outputs.services) }}
    runs-on: ubuntu-latest
    steps:
      - run: ./ci/deploy.sh ${{ matrix.service }}
```

### Step 4 — Cache builds remotely

Tools like Nx Cloud, Turborepo remote cache and Bazel remote cache **reuse results** from earlier builds, even on other machines. Unchanged projects finish in seconds.

### Step 5 — Keep a safety net

- A **nightly "build everything"** job catches anything the change detection missed.
- Changes to **shared CI files** or root configs (`package.json`, `tsconfig.base.json`) should trigger **all** services.

---

## 🛡️ Good habits

- Keep shared libraries **versioned and stable**. Every change there affects many services.
- Give each service its own **CODEOWNERS** entry.
- Track pipeline duration per service, so you notice when change detection stops working.

---

### 🔗 Related
- [The CI/CD pipeline takes 45 minutes](02-slow-pipeline.md)
- [Build once, promote the same artifact](04-promote-same-artifact.md)
