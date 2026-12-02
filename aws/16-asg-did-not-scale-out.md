# The Auto Scaling group didn't scale out during high load

> **Level:** Beginner → Intermediate · **Topic:** AWS EC2 Auto Scaling

---

## 🧩 Scenario

> CPU on your web servers was at 95% for 30 minutes during a traffic spike. The **Auto Scaling group (ASG)** should have added instances, but it didn't (or it tried and failed). How do you find out why?

---

## 📖 Key terms

| Term | In simple words |
|---|---|
| **Auto Scaling group** | Keeps a group of EC2 instances between a **min** and **max** size, and replaces unhealthy ones. |
| **Desired capacity** | How many instances the ASG wants right now. |
| **Scaling policy** | Rules that change the desired capacity (e.g., target tracking: *"keep average CPU at 50%"*). |
| **Launch template** | The recipe for new instances: AMI, instance type, security groups, IAM role, user data. |
| **Cooldown / warm-up** | Waiting time after scaling, so the ASG doesn't react again before new instances help. |

---

## 🛠️ Step-by-step troubleshooting

### Step 1 — Read the activity history (it usually tells you)

EC2 → Auto Scaling groups → your ASG → **Activity** tab, or:

```bash
aws autoscaling describe-scaling-activities --auto-scaling-group-name web-asg --max-items 10
```

```
"StatusCode": "Failed",
"StatusMessage": "We currently do not have sufficient c5.xlarge capacity in the Availability Zone you requested (ap-southeast-2a)..."
```

or

```
"Description": "Launching a new EC2 instance. Status Reason: You have requested more vCPU capacity than your current vCPU limit of 64 allows..."
```

### Step 2 — Match the cause

| What you find | Cause | Fix |
|---|---|---|
| **No scaling activity at all** | The policy/alarm never fired | Step 3 |
| Desired = **max** | Already at the maximum size | Raise `max` |
| `InsufficientInstanceCapacity` | AWS has no spare capacity of that type in that AZ | **Several instance types** (mixed instances policy) and **several AZs** |
| `VcpuLimitExceeded` | Account **service quota** reached | Request a quota increase |
| Launch failed: AMI not found / invalid | The AMI was deregistered or isn't shared | Update the launch template |
| Subnet has no free IPs | Subnet too small | Add subnets/AZs, bigger CIDRs |
| Instances launch, then terminate | They fail **health checks** (app doesn't start, wrong health check path) | Check user data logs, ELB health check |
| IAM error for the instance profile | The launch template role is missing/invalid | Fix the IAM role/instance profile |

### Step 3 — If the policy never fired

```bash
aws autoscaling describe-policies --auto-scaling-group-name web-asg
aws cloudwatch describe-alarms --alarm-name-prefix TargetTracking-web-asg
```

Check:
- Is the policy based on the **right metric**? (Average CPU across the group may stay low if only **some** instances are busy.)
- Is the alarm in `INSUFFICIENT_DATA`? (Detailed monitoring off, metric name typo.)
- **Scale-in protection / suspended processes**: someone may have suspended `Launch` or `AlarmNotification`:

```bash
aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names web-asg \
  --query 'AutoScalingGroups[0].SuspendedProcesses'
```

- Long **cooldown / warm-up** settings delaying the next scale-out.

---

## ✅ A healthier configuration

```hcl
resource "aws_autoscaling_group" "web" {
  min_size            = 4
  max_size            = 30
  vpc_zone_identifier = [aws_subnet.private_a.id, aws_subnet.private_b.id, aws_subnet.private_c.id]
  health_check_type   = "ELB"
  health_check_grace_period = 120

  mixed_instances_policy {
    launch_template {
      launch_template_specification {
        launch_template_id = aws_launch_template.web.id
        version            = "$Latest"
      }
      override { instance_type = "c6i.xlarge" }
      override { instance_type = "c5.xlarge" }
      override { instance_type = "m6i.xlarge" }
    }
  }
}

resource "aws_autoscaling_policy" "cpu" {
  name                   = "cpu-target"
  autoscaling_group_name = aws_autoscaling_group.web.name
  policy_type            = "TargetTrackingScaling"
  target_tracking_configuration {
    predefined_metric_specification {
      predefined_metric_type = "ASGAverageCPUUtilization"
    }
    target_value = 50
  }
}
```

Also consider:
- **Request count per target** (ALB) as the scaling metric for web apps. It reacts faster than CPU.
- **Predictive scaling** for daily patterns, and **scheduled scaling** for known events.
- **Warm pools** to reduce the time new instances take to become ready.

---

## 🛡️ Prevention

- Alarm when the ASG is at **max capacity**, and on **failed launches**.
- Keep an eye on **service quotas** (vCPU limits) as you grow.
- Test scaling with a load test before big events.

---

### 🔗 Related
- [Design a highly available web application on AWS](08-high-availability-design.md)
- [The website returns 502, 503 or 504 errors](03-alb-502-503-504.md)
