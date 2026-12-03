# You (or a teammate) caused a production outage

> **Level:** Beginner → Intermediate · **Topic:** SRE / behaviour and culture

---

## 🧩 Scenario

> You ran a command you thought was against the **staging** cluster, but your terminal was connected to **production**. A service went down for 20 minutes. Or a junior engineer on your team did the same. What do you do in the moment, and afterwards?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Blameless culture** | Treat mistakes as **system problems** to fix, not as personal failures to punish. People then report problems quickly and honestly. |
| **Psychological safety** | People feel safe to admit mistakes and ask questions. |
| **Guardrail** | A technical control that makes the wrong action hard or impossible. |

> 💡 Everyone who works in production long enough will cause an incident. What matters is how quickly you **say so**, **fix it**, and **make it harder to repeat**.

---

## 🛠️ In the moment (if it was you)

### Step 1 — Say it immediately and clearly

In the team/incident channel:

> *"I just ran `kubectl delete deployment payments` against **prod** instead of staging at 14:32. Payments are down. I'm redeploying from Git now. Need help verifying."*

Hiding it, even for a few minutes, makes the incident longer and harder to diagnose.

### Step 2 — Fix it (with help)

- Follow the normal recovery path: redeploy from Git/pipeline, roll back, restore.
- Ask for a second person to **check** your commands. You're stressed, and stress causes more mistakes.
- Let someone else coordinate if the incident is big.

### Step 3 — Write down what happened

Exact commands, times, what you saw. This is crucial for the postmortem.

---

## 🛠️ If it was a junior teammate

- **Support them publicly**: *"Thanks for raising it so quickly. Let's fix it together."*
- Take over coordination if they're overwhelmed, but let them stay involved and learn.
- Give feedback **privately** and calmly afterwards, focused on what **the system** should have prevented.

---

## 🛠️ Afterwards: fix the system, not the person

Run a **blameless postmortem** and ask: *"Why was this mistake so easy to make?"*

| Weakness | Guardrail |
|---|---|
| Easy to confuse prod and staging contexts | **Colour-coded prompts** showing the current context (`kube-ps1`, Starship); different terminal profiles |
| Humans have delete permissions in prod | **Read-only RBAC** for people in prod; changes through GitOps/pipelines |
| Manual commands for routine tasks | **Automate** the task (pipeline job, runbook automation) |
| No confirmation for destructive actions | Wrapper scripts / plugins that ask for confirmation in prod (e.g., `kubectl` aliases, admission policies blocking deletes of protected resources) |
| Slow recovery | **GitOps** with self-heal; tested restore procedures |

**Example: make the prod context very visible:**

```bash
# ~/.bashrc
source /opt/kube-ps1/kube-ps1.sh
PS1='$(kube_ps1) \w $ '
# shows (⎈ |prod-cluster:payments) in red for prod (configure colours per context)
```

---

## 🧭 How to talk about it later (e.g., in reviews)

Describe it honestly, briefly, and focus on the outcome:

1. **What happened** (one or two sentences, no excuses).
2. **What you did** to restore service and communicate.
3. **What changed** afterwards (the guardrails you added).
4. **What you learned**.

Owning mistakes and improving the system is a sign of a mature engineer.

---

### 🔗 Related
- [Running a good postmortem](11-running-a-postmortem.md)
- [Someone deleted a namespace in production](../kubernetes/24-namespace-deleted-in-production.md)
