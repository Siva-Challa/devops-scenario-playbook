# DevOps Scenario Playbook

Real-world **DevOps, DevSecOps, Cloud and SRE** scenarios, the kind of production problems engineers face every day. Each one is explained **step by step**, so even someone new to the field can follow along.

**60 scenarios** across Kubernetes, Docker, CI/CD, Terraform, AWS, Azure, DevSecOps, SRE and Linux.

---

## 📘 How each scenario is written

Every file follows the same structure:

1. **🧩 Scenario:** the problem, as it would happen in real life
2. **📖 Key terms:** the concepts you need, explained in simple words
3. **🛠️ Step-by-step troubleshooting:** commands to run, example output, and what it means
4. **🔍 Common causes and fixes:** the usual culprits, and how to fix each one
5. **🛡️ Prevention:** how to stop it from happening again
6. **🔗 Related:** links to connected scenarios

> 💡 **Tip:** read the scenario, try to work out your own approach first, then compare it with the walkthrough.

---

## 🗂️ Topics

| Topic | Scenarios |
|---|---|
| ☸️ Kubernetes | 14 |
| 🐳 Docker | 5 |
| 🚀 CI/CD | 7 |
| 🏗️ Terraform | 8 |
| ☁️ AWS | 8 |
| 🔷 Azure | 3 |
| 🔐 DevSecOps | 5 |
| 📟 SRE & Observability | 6 |
| 🐧 Linux & Networking | 4 |

## ☸️ Kubernetes

| # | Scenario | Level |
|---|---|---|
| 1 | [Pod stuck in CrashLoopBackOff after a deployment](kubernetes/01-pod-crashloopbackoff.md) | Beginner → Intermediate |
| 2 | [Pod stuck in Pending](kubernetes/02-pod-pending.md) | Beginner → Intermediate |
| 3 | [Pod stuck in ImagePullBackOff / ErrImagePull](kubernetes/03-imagepullbackoff.md) | Beginner |
| 4 | [Container keeps getting OOMKilled](kubernetes/04-oomkilled.md) | Intermediate |
| 5 | [Pods are Running, but users get 503 errors](kubernetes/05-pods-running-but-503.md) | Intermediate |
| 6 | [One app can't reach another app's Service](kubernetes/06-service-not-reachable.md) | Beginner → Intermediate |
| 7 | [Rolling updates still cause a few seconds of errors](kubernetes/07-rolling-update-drops-requests.md) | Intermediate |
| 8 | [A node shows NotReady](kubernetes/08-node-notready.md) | Intermediate |
| 9 | [HPA isn't scaling during high traffic](kubernetes/09-hpa-not-scaling.md) | Intermediate |
| 10 | [PersistentVolumeClaim stuck in Pending / volume won't attach](kubernetes/10-pvc-pending.md) | Intermediate |
| 11 | [New image pushed, but pods still run the old version](kubernetes/11-old-image-still-running.md) | Beginner → Intermediate |
| 12 | [Pods restart in waves during peak traffic (liveness probe problem)](kubernetes/12-liveness-probe-restarts-under-load.md) | Intermediate |
| 13 | [Intermittent DNS failures inside the cluster](kubernetes/13-dns-intermittent-failures.md) | Intermediate → Advanced |
| 14 | [Upgrading a production Kubernetes cluster safely](kubernetes/14-cluster-upgrade.md) | Intermediate → Advanced |

## 🐳 Docker

| # | Scenario | Level |
|---|---|---|
| 1 | [Docker image is 2 GB and builds are slow](docker/01-image-too-big-slow-builds.md) | Beginner → Intermediate |
| 2 | [Container exits immediately after starting](docker/02-container-exits-immediately.md) | Beginner |
| 3 | ["It works on my machine" but fails in the container](docker/03-works-locally-fails-in-container.md) | Beginner → Intermediate |
| 4 | [A secret was found inside a published Docker image](docker/04-secret-baked-into-image.md) | Intermediate |
| 5 | [Two containers can't talk to each other](docker/05-containers-cant-talk.md) | Beginner |

## 🚀 CI/CD

| # | Scenario | Level |
|---|---|---|
| 1 | [A bad release reached production — roll back safely](cicd/01-bad-release-rollback.md) | Beginner → Intermediate |
| 2 | [The CI/CD pipeline takes 45 minutes — make it faster](cicd/02-slow-pipeline.md) | Intermediate |
| 3 | [Pipeline was green yesterday, red today — with no code change](cicd/03-green-yesterday-red-today.md) | Intermediate |
| 4 | [Build once, promote the same artifact from Dev to Prod](cicd/04-promote-same-artifact.md) | Beginner → Intermediate |
| 5 | [Giving a pipeline cloud access without storing secret keys (OIDC)](cicd/05-cloud-credentials-oidc.md) | Intermediate |
| 6 | [Running database migrations safely in a pipeline](cicd/06-database-migrations.md) | Intermediate |
| 7 | [Choosing a deployment strategy: rolling vs blue/green vs canary](cicd/07-deployment-strategies.md) | Beginner → Intermediate |

## 🏗️ Terraform

| # | Scenario | Level |
|---|---|---|
| 1 | [Several engineers keep overwriting each other's Terraform changes](terraform/01-team-state-locking.md) | Beginner → Intermediate |
| 2 | [Terraform state lock is stuck](terraform/02-state-lock-stuck.md) | Beginner → Intermediate |
| 3 | [Someone changed infrastructure manually in the console (drift)](terraform/03-drift-manual-changes.md) | Intermediate |
| 4 | [terraform apply failed halfway through](terraform/04-apply-failed-halfway.md) | Intermediate |
| 5 | [terraform plan wants to destroy the production database](terraform/05-plan-destroys-prod-db.md) | Intermediate |
| 6 | [Refactoring Terraform code without recreating resources](terraform/06-refactor-without-recreate.md) | Intermediate |
| 7 | [Bringing manually created resources under Terraform](terraform/07-import-existing-resources.md) | Intermediate |
| 8 | [Secrets are visible in the Terraform state file](terraform/08-secrets-in-state.md) | Intermediate |

## ☁️ AWS

| # | Scenario | Level |
|---|---|---|
| 1 | [Can't SSH or connect to an EC2 instance](aws/01-ec2-ssh-unreachable.md) | Beginner |
| 2 | [AccessDenied when reading from or writing to S3](aws/02-s3-access-denied.md) | Beginner → Intermediate |
| 3 | [The website returns 502, 503 or 504 errors (AWS load balancer)](aws/03-alb-502-503-504.md) | Intermediate |
| 4 | [The AWS bill suddenly jumped by 40%](aws/04-bill-spike.md) | Intermediate |
| 5 | [An AWS access key was leaked publicly](aws/05-leaked-access-key.md) | Intermediate |
| 6 | [Private instances need internet access (NAT gateway vs VPC endpoints)](aws/06-private-subnet-internet-access.md) | Beginner → Intermediate |
| 7 | [RDS database at 95% CPU and "too many connections"](aws/07-rds-high-cpu-connections.md) | Intermediate |
| 8 | [Design a highly available web application on AWS](aws/08-high-availability-design.md) | Intermediate |

## 🔷 Azure

| # | Scenario | Level |
|---|---|---|
| 1 | [Azure DevOps: deploying safely from Dev to Prod](azure/01-azure-devops-multi-env-pipeline.md) | Intermediate |
| 2 | [Application on AKS is not reachable from outside](azure/02-aks-app-unreachable.md) | Intermediate |
| 3 | [An Azure Storage account was accidentally exposed to the internet](azure/03-storage-account-exposed.md) | Intermediate |

## 🔐 DevSecOps

| # | Scenario | Level |
|---|---|---|
| 1 | [Design a secure CI/CD pipeline (DevSecOps)](devsecops/01-secure-pipeline-design.md) | Intermediate |
| 2 | [A developer committed a secret to Git](devsecops/02-secret-committed-to-git.md) | Beginner → Intermediate |
| 3 | [The scanner reports hundreds of vulnerabilities and nobody fixes them](devsecops/03-too-many-vulnerabilities.md) | Intermediate |
| 4 | [A critical zero-day vulnerability is announced (Log4Shell-style)](devsecops/04-critical-cve-zero-day.md) | Intermediate → Advanced |
| 5 | [Hardening a Kubernetes cluster for production](devsecops/05-kubernetes-hardening.md) | Intermediate → Advanced |

## 📟 SRE & Observability

| # | Scenario | Level |
|---|---|---|
| 1 | [3 a.m. page: high latency and 5xx errors in production](sre/01-high-latency-5xx-incident.md) | Intermediate |
| 2 | [All dashboards are green, but users say the app is slow or broken](sre/02-dashboards-green-users-complain.md) | Intermediate |
| 3 | [You rolled back, but the errors continue](sre/03-rollback-didnt-fix.md) | Intermediate → Advanced |
| 4 | [Many services start timing out at once (cascading failure)](sre/04-cascading-timeouts.md) | Advanced |
| 5 | [Prometheus shows the alert firing, but nobody was notified](sre/05-alert-firing-no-notification.md) | Intermediate |
| 6 | [Too many alerts: define SLOs and fix alert fatigue](sre/06-slo-and-alert-fatigue.md) | Intermediate |

## 🐧 Linux & Networking

| # | Scenario | Level |
|---|---|---|
| 1 | [A Linux server is slow — where do you start?](linux/01-server-slow.md) | Beginner → Intermediate |
| 2 | [Disk is full, but `du` doesn't add up](linux/02-disk-full-du-mismatch.md) | Beginner → Intermediate |
| 3 | [High load average, but the CPU is mostly idle](linux/03-high-load-low-cpu.md) | Intermediate |
| 4 | [The application is unreachable, but the server is running](linux/04-app-unreachable-server-running.md) | Beginner → Intermediate |

---

## 🧭 Suggested learning path

1. **Start with the basics:** Linux 1–4, Docker 1–3, Kubernetes 1–6
2. **Build and ship:** CI/CD 1–7, Terraform 1–4
3. **Run it in the cloud:** AWS 1–8, Azure 1–3
4. **Make it secure:** DevSecOps 1–5
5. **Keep it reliable:** SRE 1–6, then the advanced Kubernetes and Terraform scenarios

---

## 📄 License

[MIT](LICENSE)
