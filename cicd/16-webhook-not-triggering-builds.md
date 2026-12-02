# Pushes don't trigger the pipeline (webhook problems)

> **Level:** Beginner · **Topic:** CI/CD troubleshooting

---

## 🧩 Scenario

> Developers push code to GitHub/GitLab/Bitbucket, but the Jenkins (or other external CI) job doesn't start. Running the job manually works fine. What's wrong?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Webhook** | When something happens (a push, a PR), the Git server sends an **HTTP request** to a URL you configured, e.g., your CI server. |
| **Payload** | The data in that request: which repo, branch and commits. |
| **Webhook secret** | A shared secret used to sign the payload, so the CI server knows it's genuine. |
| **Polling** | The alternative: CI checks the repo every few minutes for changes. Slower, but doesn't need inbound network access. |

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Check the delivery history on the Git server

- **GitHub:** Repo → *Settings → Webhooks* → the webhook → **Recent Deliveries**
- **GitLab:** *Settings → Webhooks* → **Edit** → *Recent events*
- **Bitbucket:** *Repository settings → Webhooks* → **View requests**

Each delivery shows the **response code**:

| Result | Meaning | Where the problem is |
|---|---|---|
| No deliveries at all | Webhook not triggered (wrong events selected, or wrong repo) | Git server webhook settings |
| ❌ Timeout / connection refused | Git server **can't reach** your CI | Network / firewall / URL |
| ❌ `404` | Wrong URL path | Webhook URL |
| ❌ `403` / `401` | CI rejected it (CSRF, auth, bad secret) | CI configuration |
| ❌ `5xx` | CI received it but crashed | CI logs |
| ✅ `200`, but no build | CI received it but **didn't match any job** | Job trigger settings |

You can **redeliver** a payload from the same page after each fix.

### Step 2 — Check network reachability

GitHub.com/GitLab.com are on the internet; your Jenkins may be in a **private network**.

- Is the Jenkins URL publicly reachable (or reachable from the Git server, for self-hosted Git)?
- Is a firewall or security group blocking the Git provider's IP ranges? (GitHub publishes them at `https://api.github.com/meta`.)
- Did the CI server's DNS name or IP change?

If you can't open inbound access, use **polling**, a webhook relay (smee.io for testing, a reverse proxy or API gateway in production), or a CI system that runs runners/agents which connect **outbound** (GitHub Actions, GitLab runners).

### Step 3 — Check the webhook URL format (Jenkins)

| Plugin | URL |
|---|---|
| GitHub plugin | `https://jenkins.example.com/github-webhook/` (trailing slash matters!) |
| Generic Webhook Trigger | `https://jenkins.example.com/generic-webhook-trigger/invoke?token=...` |
| GitLab plugin | `https://jenkins.example.com/project/<job-name>` |

### Step 4 — Check the job's trigger settings

- **Freestyle/Pipeline job:** "GitHub hook trigger for GITScm polling" (or the GitLab equivalent) must be **enabled**.
- **Multibranch pipeline:** the branch source must be configured, and the **branch must contain a Jenkinsfile**.
- Branch filters: does the job only build `main` while you pushed `feature/x`?
- The repo URL in the job must **exactly match** the repo in the payload (https vs ssh, `.git` suffix).

### Step 5 — Check the secret / authentication

If you set a webhook secret, the same secret must be configured in Jenkins (GitHub plugin → "Shared secrets"). A mismatch → the payload is rejected.

### Step 6 — Check the CI logs

*Manage Jenkins → System Log* (add a logger for `com.cloudbees.jenkins.GitHubWebHook` / the GitLab plugin) shows whether the hook was received and why it was ignored.

---

## 🛡️ Prevention

- Add an **alert** if no build has run for a busy repo in X hours.
- Keep webhook configuration in code (Terraform `github_repository_webhook`, or org-level webhooks).
- Prefer CI systems with **outbound-only runners** for private networks.

---

### 🔗 Related
- [Jenkins jobs stuck or failing on one agent](11-jenkins-jobs-stuck-or-one-agent-fails.md)
- [Pipeline credentials suddenly stop working](14-pipeline-credentials-suddenly-fail.md)
