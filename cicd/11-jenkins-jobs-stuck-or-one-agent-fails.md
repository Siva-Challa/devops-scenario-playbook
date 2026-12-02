# Jenkins jobs stuck "waiting for executor", or builds fail on only one agent

> **Level:** Intermediate · **Topic:** Jenkins troubleshooting

---

## 🧩 Scenario

> Two problems on your Jenkins setup this week:
> 1. During busy hours, jobs sit in the queue for 20+ minutes with *"Waiting for next available executor"*.
> 2. One job fails only when it runs on `agent-04`, and passes everywhere else.
>
> How do you troubleshoot both?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Controller** (formerly "master") | The Jenkins server: UI, scheduling, configuration. It should **not** run builds. |
| **Agent** (formerly "slave") | A machine that runs the build jobs. |
| **Executor** | A slot on an agent for one build at a time. An agent with 2 executors runs 2 builds in parallel. |
| **Label** | A tag on agents (`docker`, `linux`, `java17`). Jobs request a label: `agent { label 'docker' }`. |
| **Ephemeral agent** | An agent created for one build and destroyed afterwards (Kubernetes pods, cloud VMs). |

---

## 🛠️ Problem 1 — "Waiting for next available executor"

### Step 1 — Read the exact queue message

Hover over the queued job (or open it). The message tells you why:

| Message | Meaning |
|---|---|
| `Waiting for next available executor on 'docker'` | All agents with that label are **busy** |
| `There are no nodes with the label 'docker-java21'` | **No agent has that label** (typo, or the agent was removed) |
| `'agent-03' is offline` | The only matching agent is **down** |
| `Waiting for next available executor` (on built-in) | The job runs on the controller, which has 0 or few executors |

### Step 2 — Fix the cause

**Not enough capacity:**
- Add agents, or better, use **autoscaling ephemeral agents**:
  - **Kubernetes plugin:** each build gets its own pod.
  - **EC2 Fleet / Azure VM agents plugin:** VMs scale with the queue.

```groovy
// Jenkinsfile using a Kubernetes pod agent
pipeline {
  agent {
    kubernetes {
      yaml '''
        apiVersion: v1
        kind: Pod
        spec:
          containers:
            - name: maven
              image: maven:3.9-eclipse-temurin-21
              command: ["sleep"]
              args: ["infinity"]
      '''
    }
  }
  stages {
    stage('Build') {
      steps { container('maven') { sh 'mvn -B package' } }
    }
  }
}
```

**Label typo / missing agent:** fix the label in the Jenkinsfile or add the label to an agent.

**Agent offline:** *Manage Jenkins → Nodes* → check the reason (disk full, Java version mismatch, network/agent process stopped). Reconnect or replace it.

**Long-running jobs hogging executors:** add timeouts, so a stuck job can't block a slot forever:

```groovy
options { timeout(time: 30, unit: 'MINUTES') }
```

> ⚙️ Set the **controller's executors to 0**. Builds on the controller are a security risk and steal resources from the UI and scheduling.

---

## 🛠️ Problem 2 — Builds fail only on one agent

When a job fails on one machine and passes on others, the **agent** is different (it has "drifted").

### Step 1 — Compare the agent with a healthy one

```bash
# on each agent
java -version; mvn -v; node -v; docker version
df -h; free -m
env | sort
```

### Step 2 — Usual suspects

| Cause | Fix |
|---|---|
| **Different tool versions** installed manually | Use containers or tool installers with fixed versions |
| **Disk full** | Clean workspaces (`cleanWs()`), Docker images; resize the disk |
| **Leftover files** from old builds in the workspace | `cleanWs()` at the start/end; `skipDefaultCheckout` + fresh checkout |
| **Old cached dependencies** (`~/.m2`, `~/.npm`) | Clear the cache on that agent |
| **Missing credentials/certificates** | Re-add them; manage them centrally |
| **Clock wrong** (certificate errors, signed URLs fail) | Enable NTP time sync |

### Step 3 — Take it out of rotation while you fix it

*Manage Jenkins → Nodes → agent-04 → Mark this node temporarily offline*, so no new builds land there.

---

## 🛡️ Prevention

- **Ephemeral, container-based agents.** Every build gets a clean, identical environment, which makes "only on one agent" problems almost disappear.
- Build agent images with code (Packer/Dockerfile), never by hand.
- Monitor **queue time**, agent disk space and offline agents (Prometheus plugin for Jenkins).
- Back up `JENKINS_HOME` and keep plugins updated (and pinned).

---

### 🔗 Related
- [A shared library change broke 30 pipelines](12-shared-library-broke-pipelines.md)
- [Pipeline was green yesterday, red today](03-green-yesterday-red-today.md)
