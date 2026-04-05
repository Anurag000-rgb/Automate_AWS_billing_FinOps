# AWS FinOps Agent

An agentic AI system for AWS cost management and optimization, powered by Amazon Bedrock (Nova Pro) and the [Strands Agents SDK](https://strandsagents.com).

## What it does

| Capability | Tools |
|---|---|
| Cost visibility | Costs by service, by tag, month-over-month comparison |
| Forecasting | 30/60/90-day spend forecast via Cost Explorer ML |
| Anomaly detection | Unexpected spend spikes via AWS Cost Anomaly Detection |
| Optimization | Savings Plans, Reserved Instance, EC2 rightsizing recommendations |
| Waste detection | Idle EBS volumes, unused Elastic IPs, stopped EC2 instances |
| Budget management | Create budgets, check alert status |
| Notifications | SNS alerts, Slack webhooks |

## Architecture

```
EventBridge Scheduler (every 1 hour)
        │
        ▼
  Lambda Function  ──► Amazon Bedrock (Nova Pro)
  (finops-agent)   ──► AWS Cost Explorer APIs
        │          ──► EC2 / Budgets APIs
        ├──► S3 (store markdown report)
        └──► SNS Topic ──► Email (hourly report)
                       └──► Slack (via webhook)
```

## Deploy with Terraform

### Prerequisites
- Terraform >= 1.5
- AWS CLI configured (`aws configure`)
- Python 3.12 + pip

### 1. Build the Lambda package

```bash
cd finops-agent
./scripts/package.sh
```

### 2. Configure variables

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars — set alert_email at minimum
```

### 3. Deploy

```bash
terraform init
terraform plan
terraform apply
```

Terraform creates:
- Lambda function (runs every hour via EventBridge Scheduler)
- Lambda Layer (Python dependencies)
- SNS topic + email subscription (confirm the email AWS sends you)
- S3 bucket for report storage (90-day retention)
- IAM role with least-privilege permissions
- CloudWatch log group + error alarm

## Local usage (interactive chat)

```bash
pip install -r requirements.txt
cp .env.example .env  # fill in AWS credentials
python agent.py
```

```bash
# One-shot query
python agent.py --query "What are my top 5 most expensive services this month?"

# Full report
python agent.py --report
```

## Example queries

- "Show me costs by service for the last 30 days"
- "Are there any cost anomalies this month?"
- "What Savings Plans should I buy to reduce my EC2 spend?"
- "Find all idle resources wasting money"
- "Create a $500/month budget and alert me at 80%"
- "Compare this month vs last month spend"
- "Forecast my AWS bill for the next 30 days"

## Reports

Hourly reports are stored in S3 at:
```
s3://<bucket>/finops-reports/YYYY-MM/YYYY-MM-DDTHH:MM:SSZ.md
```

And emailed to `alert_email` via SNS every hour.
