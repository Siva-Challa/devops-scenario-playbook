# DevOps Scenario Playbook

Real-world **DevOps, DevSecOps, Cloud and SRE** scenarios, the kind of production problems engineers face every day. Each one is explained **step by step**, so even someone new to the field can follow along.

**166 scenarios** across Kubernetes, Docker, CI/CD, GitOps, Terraform, AWS, Azure, Google Cloud, DevSecOps, SRE, Linux and architecture.

🌐 **Read it as a website, with search:** https://siva-challa.github.io/devops-scenario-playbook/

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
| ☸️ Kubernetes | 29 |
| 🐳 Docker | 12 |
| 🚀 CI/CD | 16 |
| 🔀 GitOps & Git | 9 |
| 🏗️ Terraform | 18 |
| ☁️ AWS | 21 |
| 🔷 Azure | 11 |
| 🟢 Google Cloud | 3 |
| 🔐 DevSecOps | 11 |
| 📟 SRE & Observability | 18 |
| 🐧 Linux & Networking | 13 |
| 🧭 Architecture & Leadership | 5 |

## 🔥 Toughest production scenarios

Ten situations that test whether you can stay calm and think clearly when production breaks. Try answering each one yourself before opening the walkthrough.

| # | Situation | Walkthrough |
|---|---|---|
| 1 | A deployment succeeded, but traffic still goes to the old version | [Kubernetes 27](kubernetes/27-traffic-still-goes-to-old-version.md) |
| 2 | Pods are healthy in `kubectl get pods`, but users get 504 errors | [Kubernetes 28](kubernetes/28-pods-healthy-but-504.md) |
| 3 | The AWS bill tripled overnight with no deployments | [AWS 21](aws/21-bill-tripled-overnight.md) |
| 4 | The CI/CD pipeline takes 40+ minutes and must get under 10 without more hardware | [CI/CD 2](cicd/02-slow-pipeline.md) |
| 5 | Infra team says stable, devs say slow, monitoring is all green | [SRE 2](sre/02-dashboards-green-users-complain.md) |
| 6 | Terraform apply fails due to drift on live, critical infrastructure | [Terraform 18](terraform/18-drift-blocks-apply-on-critical-infra.md) |
| 7 | The rollback script fails mid-outage, 5 minutes before SLA breach | [SRE 18](sre/18-rollback-script-fails-sla-clock.md) |
| 8 | A secret was committed to GitHub and has already been cloned | [DevSecOps 2](devsecops/02-secret-committed-to-git.md) |
| 9 | A cluster upgrade worked in staging but broke CoreDNS in production | [Kubernetes 29](kubernetes/29-coredns-broken-after-upgrade.md) |
| 10 | A failure you caused yourself: what happened and what changed | [SRE 17](sre/17-you-caused-an-outage.md) |

---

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
| 15 | [Evicted pods keep piling up](kubernetes/15-evicted-pods.md) | Intermediate |
| 16 | [Pod stuck in Terminating for a long time](kubernetes/16-pod-stuck-terminating.md) | Intermediate |
| 17 | [Debugging a pod that has no shell or debugging tools](kubernetes/17-debug-pod-without-shell.md) | Intermediate |
| 18 | [Ingress controller crashes under heavy traffic](kubernetes/18-ingress-controller-crashes-under-load.md) | Intermediate → Advanced |
| 19 | [Every pod in one namespace suddenly fails its readiness check](kubernetes/19-namespace-all-pods-fail-readiness.md) | Intermediate |
| 20 | [HPA can't scale fast enough for a sudden traffic surge](kubernetes/20-hpa-too-slow-for-surge.md) | Advanced |
| 21 | [HPA vs VPA vs Cluster Autoscaler — which one, and when?](kubernetes/21-hpa-vpa-cluster-autoscaler.md) | Beginner → Intermediate |
| 22 | [EKS: new nodes join, but pods stay Pending (IP address exhaustion)](kubernetes/22-eks-pod-ip-exhaustion.md) | Intermediate → Advanced |
| 23 | [The app works with 5 replicas but fails at 50](kubernetes/23-works-at-5-fails-at-50-replicas.md) | Advanced |
| 24 | [Someone deleted a namespace in production](kubernetes/24-namespace-deleted-in-production.md) | Intermediate → Advanced |
| 25 | [One team's workload starves everyone else in a shared cluster](kubernetes/25-multi-tenant-noisy-neighbour.md) | Intermediate → Advanced |
| 26 | [What happens between `kubectl apply` and a running pod?](kubernetes/26-what-happens-on-kubectl-apply.md) | Beginner → Intermediate |
| 27 | [Deployment succeeded, but traffic still goes to the old version](kubernetes/27-traffic-still-goes-to-old-version.md) | Intermediate → Advanced |
| 28 | [Pods are healthy, but users get 504 Gateway Timeout](kubernetes/28-pods-healthy-but-504.md) | Intermediate → Advanced |
| 29 | [Cluster upgrade worked in staging, but broke CoreDNS in production](kubernetes/29-coredns-broken-after-upgrade.md) | Advanced |

## 🐳 Docker

| # | Scenario | Level |
|---|---|---|
| 1 | [Docker image is 2 GB and builds are slow](docker/01-image-too-big-slow-builds.md) | Beginner → Intermediate |
| 2 | [Container exits immediately after starting](docker/02-container-exits-immediately.md) | Beginner |
| 3 | ["It works on my machine" but fails in the container](docker/03-works-locally-fails-in-container.md) | Beginner → Intermediate |
| 4 | [A secret was found inside a published Docker image](docker/04-secret-baked-into-image.md) | Intermediate |
| 5 | [Two containers can't talk to each other](docker/05-containers-cant-talk.md) | Beginner |
| 6 | [One container uses all the CPU/memory on a shared host](docker/06-container-resource-limits.md) | Beginner → Intermediate |
| 7 | [The Docker host's (or build server's) disk is full](docker/07-docker-host-disk-full.md) | Beginner |
| 8 | [Should containers run as root? Making them non-root](docker/08-run-containers-as-non-root.md) | Beginner → Intermediate |
| 9 | [DNS resolution fails inside Docker containers](docker/09-container-dns-failures.md) | Intermediate |
| 10 | [Container takes 10+ seconds to stop and loses in-flight work (PID 1 and signals)](docker/10-pid1-signals-graceful-shutdown.md) | Intermediate |
| 11 | [Patching the container hosts' OS/kernel without downtime](docker/11-patch-host-without-downtime.md) | Intermediate |
| 12 | [You inherit an app and must containerise and deploy it](docker/12-dockerize-inherited-app.md) | Beginner → Intermediate |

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
| 8 | [Flaky tests block every merge](cicd/08-flaky-tests.md) | Intermediate |
| 9 | [Controlling who can deploy to production](cicd/09-who-can-deploy-to-production.md) | Intermediate |
| 10 | [Monorepo: every commit rebuilds and redeploys everything](cicd/10-monorepo-build-only-what-changed.md) | Intermediate |
| 11 | [Jenkins jobs stuck "waiting for executor", or builds fail on only one agent](cicd/11-jenkins-jobs-stuck-or-one-agent-fails.md) | Intermediate |
| 12 | [A shared pipeline library change broke 30 pipelines](cicd/12-shared-library-broke-pipelines.md) | Intermediate |
| 13 | [Docker build fails in the pipeline with "permission denied"](cicd/13-docker-build-permission-denied-in-pipeline.md) | Intermediate |
| 14 | [Pipeline credentials suddenly stop working](cicd/14-pipeline-credentials-suddenly-fail.md) | Beginner → Intermediate |
| 15 | [The pipeline is green, but the application is broken after deployment](cicd/15-pipeline-green-app-broken.md) | Intermediate |
| 16 | [Pushes don't trigger the pipeline (webhook problems)](cicd/16-webhook-not-triggering-builds.md) | Beginner |

## 🔀 GitOps & Git

| # | Scenario | Level |
|---|---|---|
| 1 | [Argo CD application is always "OutOfSync"](gitops/01-argocd-app-outofsync-forever.md) | Intermediate |
| 2 | [How does CI hand off to GitOps CD?](gitops/02-ci-to-gitops-handoff.md) | Intermediate |
| 3 | [How do you handle secrets with GitOps?](gitops/03-secrets-in-gitops.md) | Intermediate |
| 4 | [Promoting releases from Dev to Prod with GitOps](gitops/04-promote-across-environments.md) | Intermediate |
| 5 | [Designing GitOps for 20+ teams](gitops/05-gitops-for-many-teams.md) | Advanced |
| 6 | [A kubectl hotfix got overwritten by the next deployment](gitops/06-kubectl-edit-hotfix-overwritten.md) | Beginner → Intermediate |
| 7 | [Someone force-pushed over the main branch](gitops/07-force-push-to-main-recovery.md) | Beginner → Intermediate |
| 8 | [Shipping an urgent hotfix while unreleased features are on the main branch](gitops/08-hotfix-with-unreleased-features.md) | Beginner → Intermediate |
| 9 | [Choosing a branching strategy: GitFlow vs trunk-based](gitops/09-branching-strategy.md) | Beginner → Intermediate |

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
| 9 | [Managing Dev, Staging and Prod with Terraform](terraform/09-managing-multiple-environments.md) | Intermediate |
| 10 | [The Terraform state file was deleted or corrupted](terraform/10-state-file-deleted-or-corrupted.md) | Intermediate → Advanced |
| 11 | [A provider upgrade broke the Terraform plan](terraform/11-provider-upgrade-broke-plan.md) | Intermediate |
| 12 | [Enforcing standards in Terraform with policy as code](terraform/12-enforce-standards-policy-as-code.md) | Intermediate |
| 13 | [A shared module upgrade broke 12 Terraform stacks](terraform/13-module-upgrade-broke-stacks.md) | Intermediate → Advanced |
| 14 | [The Terraform state is huge and `plan` takes 15 minutes](terraform/14-large-slow-state-split.md) | Advanced |
| 15 | [A Terraform-managed resource was deleted manually in the console](terraform/15-resource-deleted-in-console.md) | Beginner → Intermediate |
| 16 | [Running Terraform securely in a CI/CD pipeline](terraform/16-terraform-securely-in-cicd.md) | Intermediate |
| 17 | [Apply fails randomly because of hidden dependencies (`depends_on`)](terraform/17-hidden-dependencies-depends-on.md) | Intermediate |
| 18 | [Terraform apply fails because of drift, and the infrastructure is live and critical](terraform/18-drift-blocks-apply-on-critical-infra.md) | Advanced |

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
| 9 | [Lambda functions time out or get throttled](aws/09-lambda-timeouts-throttling.md) | Intermediate |
| 10 | [Giving one AWS account access to another (cross-account roles)](aws/10-cross-account-access.md) | Intermediate |
| 11 | [Giving EKS pods access to AWS services without access keys](aws/11-eks-pod-aws-access.md) | Intermediate |
| 12 | [The app runs in multiple AZs, yet one AZ failure caused an outage](aws/12-multi-az-still-down.md) | Advanced |
| 13 | [Migrating a 30 TB database to AWS with minimal downtime](aws/13-migrate-large-database.md) | Advanced |
| 14 | [RDS: free storage dropping fast and read replica lag growing](aws/14-rds-storage-and-replica-lag.md) | Intermediate |
| 15 | [Restoring a table that was deleted by mistake (without touching production)](aws/15-restore-deleted-table.md) | Intermediate |
| 16 | [The Auto Scaling group didn't scale out during high load](aws/16-asg-did-not-scale-out.md) | Beginner → Intermediate |
| 17 | [Designing a multi-account AWS setup (landing zone)](aws/17-multi-account-landing-zone.md) | Intermediate → Advanced |
| 18 | [Route 53: routing users and failing over between regions](aws/18-route53-routing-and-failover.md) | Beginner → Intermediate |
| 19 | [IAM policies vs permission boundaries vs SCPs](aws/19-iam-role-boundary-scp.md) | Intermediate |
| 20 | [Disaster recovery: choosing a strategy (RTO and RPO)](aws/20-disaster-recovery-strategy.md) | Intermediate → Advanced |
| 21 | [The AWS bill tripled overnight, and nobody deployed anything](aws/21-bill-tripled-overnight.md) | Intermediate → Advanced |

## 🔷 Azure

| # | Scenario | Level |
|---|---|---|
| 1 | [Azure DevOps: deploying safely from Dev to Prod](azure/01-azure-devops-multi-env-pipeline.md) | Intermediate |
| 2 | [Application on AKS is not reachable from outside](azure/02-aks-app-unreachable.md) | Intermediate |
| 3 | [An Azure Storage account was accidentally exposed to the internet](azure/03-storage-account-exposed.md) | Intermediate |
| 4 | [AKS pods reading Key Vault secrets without storing credentials](azure/04-aks-workload-identity-key-vault.md) | Intermediate |
| 5 | [Azure App Service is slow (or down) right after every deployment](azure/05-app-service-slow-after-deploy.md) | Beginner → Intermediate |
| 6 | [Enforcing standards across subscriptions with Azure Policy](azure/06-enforce-standards-azure-policy.md) | Intermediate |
| 7 | [Hub-and-spoke network: a spoke VNet can't reach on-premises](azure/07-hub-spoke-onprem-connectivity.md) | Intermediate → Advanced |
| 8 | [The Azure bill doubled in a month](azure/08-azure-bill-doubled.md) | Intermediate |
| 9 | [Entra ID roles vs Azure RBAC roles — who can do what?](azure/09-entra-roles-vs-azure-rbac.md) | Beginner → Intermediate |
| 10 | [NSG vs Azure Firewall vs Application Gateway — which one where?](azure/10-nsg-firewall-appgateway.md) | Beginner → Intermediate |
| 11 | [The application is slow only during peak hours (Azure)](azure/11-slow-only-at-peak-hours.md) | Intermediate |

## 🟢 Google Cloud

| # | Scenario | Level |
|---|---|---|
| 1 | [GKE: giving pods access to Google Cloud without service account keys](gcp/01-gke-workload-identity.md) | Intermediate |
| 2 | [CI/CD deploying to GCP without service account keys](gcp/02-ci-without-service-account-keys.md) | Intermediate |
| 3 | [Setting organisation-wide guardrails in Google Cloud](gcp/03-org-policy-guardrails.md) | Intermediate |

## 🔐 DevSecOps

| # | Scenario | Level |
|---|---|---|
| 1 | [Design a secure CI/CD pipeline (DevSecOps)](devsecops/01-secure-pipeline-design.md) | Intermediate |
| 2 | [A developer committed a secret to Git](devsecops/02-secret-committed-to-git.md) | Beginner → Intermediate |
| 3 | [The scanner reports hundreds of vulnerabilities and nobody fixes them](devsecops/03-too-many-vulnerabilities.md) | Intermediate |
| 4 | [A critical zero-day vulnerability is announced (Log4Shell-style)](devsecops/04-critical-cve-zero-day.md) | Intermediate → Advanced |
| 5 | [Hardening a Kubernetes cluster for production](devsecops/05-kubernetes-hardening.md) | Intermediate → Advanced |
| 6 | [Designing a secrets management strategy](devsecops/06-secrets-management-strategy.md) | Intermediate |
| 7 | [Protecting against software supply chain attacks](devsecops/07-supply-chain-attack.md) | Intermediate → Advanced |
| 8 | [Security checks are slowing releases, and developers are unhappy](devsecops/08-security-slows-releases.md) | Intermediate |
| 9 | [A container escape or compromised pod is suspected](devsecops/09-container-escape-suspected.md) | Advanced |
| 10 | [Runtime security: going beyond image scanning](devsecops/10-runtime-security.md) | Intermediate → Advanced |
| 11 | [Making the delivery pipeline auditable for compliance (SOC 2, ISO 27001, PCI)](devsecops/11-auditable-pipeline-compliance.md) | Intermediate |

## 📟 SRE & Observability

| # | Scenario | Level |
|---|---|---|
| 1 | [3 a.m. page: high latency and 5xx errors in production](sre/01-high-latency-5xx-incident.md) | Intermediate |
| 2 | [All dashboards are green, but users say the app is slow or broken](sre/02-dashboards-green-users-complain.md) | Intermediate |
| 3 | [You rolled back, but the errors continue](sre/03-rollback-didnt-fix.md) | Intermediate → Advanced |
| 4 | [Many services start timing out at once (cascading failure)](sre/04-cascading-timeouts.md) | Advanced |
| 5 | [Prometheus shows the alert firing, but nobody was notified](sre/05-alert-firing-no-notification.md) | Intermediate |
| 6 | [Too many alerts: define SLOs and fix alert fatigue](sre/06-slo-and-alert-fatigue.md) | Intermediate |
| 7 | [Enabling a service mesh increased latency](sre/07-service-mesh-increased-latency.md) | Advanced |
| 8 | [Prometheus keeps running out of memory](sre/08-prometheus-out-of-memory.md) | Intermediate → Advanced |
| 9 | [Using logs, metrics and traces together to find a problem](sre/09-logs-metrics-traces-together.md) | Beginner → Intermediate |
| 10 | [A third-party service (payment provider) is failing](sre/10-third-party-dependency-outage.md) | Intermediate |
| 11 | [Running a good postmortem after an incident](sre/11-running-a-postmortem.md) | Beginner → Intermediate |
| 12 | [Making a risky change in the middle of an incident](sre/12-risky-change-during-incident.md) | Intermediate → Advanced |
| 13 | [Preparing for a big, known traffic spike (sale day, launch)](sre/13-prepare-for-traffic-spike.md) | Intermediate → Advanced |
| 14 | [Handling a P1 incident: process, priorities and communication](sre/14-p1-incident-process.md) | Beginner → Intermediate |
| 15 | [How do you know your failover actually works? (Chaos engineering)](sre/15-test-failover-chaos-engineering.md) | Intermediate → Advanced |
| 16 | [Would you stop a production release under business pressure?](sre/16-stop-release-under-pressure.md) | Intermediate → Advanced |
| 17 | [You (or a teammate) caused a production outage](sre/17-you-caused-an-outage.md) | Beginner → Intermediate |
| 18 | [The rollback script fails mid-outage, with 5 minutes until SLA breach](sre/18-rollback-script-fails-sla-clock.md) | Advanced |

## 🐧 Linux & Networking

| # | Scenario | Level |
|---|---|---|
| 1 | [A Linux server is slow — where do you start?](linux/01-server-slow.md) | Beginner → Intermediate |
| 2 | [Disk is full, but `du` doesn't add up](linux/02-disk-full-du-mismatch.md) | Beginner → Intermediate |
| 3 | [High load average, but the CPU is mostly idle](linux/03-high-load-low-cpu.md) | Intermediate |
| 4 | [The application is unreachable, but the server is running](linux/04-app-unreachable-server-running.md) | Beginner → Intermediate |
| 5 | [SSH fails with "Permission denied (publickey)"](linux/05-ssh-permission-denied-publickey.md) | Beginner |
| 6 | [Extending a full filesystem without downtime (LVM)](linux/06-extend-lvm-filesystem.md) | Intermediate |
| 7 | [The server boots into emergency mode after a reboot](linux/07-boot-emergency-mode-fstab.md) | Intermediate |
| 8 | [SELinux is blocking the application](linux/08-selinux-blocking-app.md) | Intermediate |
| 9 | [An application won't start: "port already in use"](linux/09-port-already-in-use.md) | Beginner |
| 10 | [Keeping a long-running job alive after logout and reboot](linux/10-keep-job-running-systemd.md) | Beginner → Intermediate |
| 11 | [What happens when you type a URL into the browser?](linux/11-what-happens-when-you-type-a-url.md) | Beginner → Intermediate |
| 12 | [TLS/SSL errors after renewing a certificate](linux/12-tls-errors-after-cert-renewal.md) | Intermediate |
| 13 | [Choosing L4 vs L7 load balancing](linux/13-l4-vs-l7-load-balancing.md) | Beginner → Intermediate |

## 🧭 Architecture & Leadership

| # | Scenario | Level |
|---|---|---|
| 1 | [Your first 90 days as a senior DevOps engineer in a low-maturity team](architecture/01-first-90-days.md) | Advanced |
| 2 | [Teams adopted DevOps tools, but delivery didn't improve](architecture/02-tools-adopted-no-improvement.md) | Advanced |
| 3 | [Building a paved road (internal platform) for many teams](architecture/03-platform-paved-road.md) | Advanced |
| 4 | [Designing a self-healing platform for critical services](architecture/04-self-healing-platform.md) | Advanced |
| 5 | ["We want to be multi-cloud" — how do you respond?](architecture/05-multi-cloud-strategy.md) | Advanced |

---

## 🧭 Suggested learning path

1. **Foundations:** Linux & Networking, Docker 1–5, Kubernetes 1–6 and 26
2. **Build and ship:** CI/CD, GitOps & Git, Terraform 1–9
3. **Run it in the cloud:** AWS, Azure, Google Cloud
4. **Make it secure:** DevSecOps
5. **Keep it reliable:** SRE & Observability, then the advanced Kubernetes, Terraform and AWS scenarios
6. **Lead and design:** Architecture & Leadership

---

## 📄 License

[MIT](LICENSE)
