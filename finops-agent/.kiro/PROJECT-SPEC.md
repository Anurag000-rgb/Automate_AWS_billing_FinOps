---
inclusion: always
---

# FinOps Agent - Complete Project Specification

## Overview
This document contains the complete specification to rebuild the FinOps Agent project from scratch using only the `.kiro` folder as reference.

## Project Structure

```
finops-agent/
├── .kiro/                          # Documentation (this folder)
├── tools/                          # AWS API integration tools
│   ├── __init__.py
│   ├── cost_explorer.py
│   ├── optimizer.py
│   ├── budgets.py
│   └── reporter.py
├── lambda/                         # Lambda deployment code
│   ├── handler.py
│   └── config.py
├── terraform/                      # Infrastructure as Code
│   ├── main.tf
│   ├── variables.tf
│   ├── lambda.tf
│   ├── iam.tf
│   ├── s3.tf
│   ├── sns.tf
│   ├── eventbridge.tf
│   ├── outputs.tf
│   └── terraform.tfvars
├── scripts/
│   └── package.sh                  # Build Lambda package
├── agent.py                        # Local testing agent
├── config.py                       # Local configuration
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment variables template
├── .gitignore
└── README.md
```

## Core Dependencies

### requirements.txt
```
boto3>=1.34.0
strands-agents>=1.30.0
strands-agents-tools>=0.1.0
python-dotenv>=1.0.0
tabulate>=0.9.0
```

## Configuration Files

### 1. Region Configuration
- **Primary Region**: ap-south-1 (Mumbai)
- **Cost Explorer**: ap-south-1
- **All Services**: ap-south-1

### 2. Environment Variables
```bash
# .env (for local testing)
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret
AWS_DEFAULT_REGION=ap-south-1
BEDROCK_MODEL_ID=us.amazon.nova-pro-v1:0
ALERT_EMAIL=your-email@example.com
SNS_TOPIC_ARN=arn:aws:sns:ap-south-1:ACCOUNT:finops-agent-reports
MONTHLY_BUDGET_THRESHOLD_USD=1000
ANOMALY_THRESHOLD_PERCENT=20
```

### 3. Terraform Variables
```hcl
# terraform/terraform.tfvars
aws_region                   = "ap-south-1"
environment                  = "prod"
project_name                 = "finops-agent"
alert_email                  = "your-email@example.com"
slack_webhook_url            = ""
bedrock_model_id             = "us.amazon.nova-pro-v1:0"
monthly_budget_threshold_usd = 1000
anomaly_threshold_percent    = 20
lambda_timeout_seconds       = 600
lambda_memory_mb             = 512
report_retention_days        = 90
schedule_expression          = "rate(1 hour)"
```

## Python Modules Specification

### tools/cost_explorer.py
**Purpose**: Query AWS Cost Explorer API for cost data

**Functions**:
- `get_cost_by_service(start, end, granularity)` - Get costs grouped by service
- `get_cost_forecast(forecast_days)` - ML-based cost forecast
- `detect_cost_anomalies(lookback_days)` - Detect unusual spending
- `get_cost_by_tag(tag_key, start, end)` - Costs by resource tags
- `get_month_over_month_comparison()` - Compare current vs previous month

**Key Implementation**:
```python
import boto3
from config import get_ce_client

def get_cost_by_service(start=None, end=None, granularity="MONTHLY"):
    ce = get_ce_client()
    resp = ce.get_cost_and_usage(
        TimePeriod={"Start": start, "End": end},
        Granularity=granularity,
        Metrics=["UnblendedCost"],
        GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}]
    )
    # Process and return JSON
```

### tools/optimizer.py
**Purpose**: Find cost optimization opportunities

**Functions**:
- `get_savings_plans_recommendations()` - Compute Savings Plans advice
- `get_rightsizing_recommendations()` - EC2 rightsizing suggestions
- `scan_idle_resources()` - Find unused EBS, EIPs, stopped instances

### tools/budgets.py
**Purpose**: Manage AWS Budgets

**Functions**:
- `list_budgets()` - List all budgets with status
- `create_budget(name, amount, email)` - Create monthly budget
- `check_budget_alerts()` - Check for budget threshold breaches

### tools/reporter.py
**Purpose**: Generate and send reports

**Functions**:
- `generate_cost_summary_report(data)` - Create markdown report
- `send_sns_alert(subject, message)` - Send via SNS
- `send_slack_notification(message)` - Send to Slack webhook

### lambda/handler.py
**Purpose**: Lambda entrypoint for hourly reports

**Key Logic**:
```python
from strands import Agent
from strands.models import BedrockModel
from tools import ALL_TOOLS

def lambda_handler(event, context):
    model = BedrockModel(model_id=BEDROCK_MODEL_ID)
    agent = Agent(model=model, system_prompt=SYSTEM_PROMPT, tools=ALL_TOOLS)
    
    result = agent("Generate hourly FinOps report")
    
    # Store in S3
    s3.put_object(Bucket=BUCKET, Key=f"reports/{timestamp}.md", Body=result)
    
    return {"statusCode": 200}
```

### agent.py
**Purpose**: Local interactive testing

**Usage**:
```bash
python agent.py --query "What are my top 5 services?"
python agent.py --report
```

## Terraform Infrastructure

### main.tf
```hcl
terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
  default_tags {
    tags = {
      Project     = "finops-agent"
      ManagedBy   = "terraform"
      Environment = var.environment
    }
  }
}
```

### Resources to Create

1. **Lambda Function**
   - Runtime: python3.12
   - Timeout: 600s
   - Memory: 512MB
   - Handler: handler.lambda_handler

2. **Lambda Layer**
   - Python dependencies (boto3, strands-agents, etc.)
   - Upload to S3 (>70MB requires S3-backed layer)

3. **S3 Buckets**
   - `finops-agent-artifacts-{account}` - Lambda code/layer
   - `finops-agent-reports-{account}` - Cost reports

4. **SNS Topic**
   - Name: finops-agent-reports
   - Email subscription for alerts

5. **EventBridge Scheduler**
   - Schedule: rate(1 hour)
   - Target: Lambda function

6. **IAM Roles**
   - Lambda execution role with permissions:
     - Cost Explorer: ce:*
     - Budgets: budgets:*
     - EC2: ec2:Describe*
     - Bedrock: bedrock:InvokeModel
     - S3: s3:PutObject, s3:GetObject
     - SNS: sns:Publish

7. **CloudWatch Log Group**
   - Name: /aws/lambda/finops-agent
   - Retention: 30 days

## Build & Deployment Process

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Build Lambda Package
```bash
./scripts/package.sh
```

**Script does**:
1. Copy tools/ into lambda/
2. Install dependencies to dist/layer/python/
3. Remove tests, __pycache__, unused packages
4. Zip layer (should be ~213MB after slimming)

### Step 3: Deploy Infrastructure
```bash
cd terraform
terraform init
terraform plan
terraform apply -auto-approve
```

### Step 4: Verify Deployment
```bash
# Check Lambda
aws lambda get-function --function-name finops-agent --region ap-south-1

# Check SNS (confirm email subscription)
aws sns list-subscriptions --region ap-south-1

# Check EventBridge schedule
aws scheduler get-schedule --name finops-agent-hourly --region ap-south-1

# View logs
aws logs tail /aws/lambda/finops-agent --region ap-south-1 --follow
```

## Testing

### Local Testing
```bash
# Set environment variables
cp .env.example .env
# Edit .env with your AWS credentials

# Test individual tools
python -c "from tools.cost_explorer import get_cost_by_service; print(get_cost_by_service())"

# Test full agent
python agent.py --query "Show me my top 5 services this month"
```

### Lambda Testing
```bash
# Invoke manually
aws lambda invoke \
  --function-name finops-agent \
  --region ap-south-1 \
  --payload '{"test": true}' \
  response.json

cat response.json
```

## Cost Estimates

### Monthly Costs (ap-south-1)
- Bedrock Nova Pro: $15-25
- Cost Explorer API: $7
- Lambda: $2
- S3: $0.50
- SNS: $0.50
- **Total: $25-35/month**

### Per Report Cost
- Bedrock tokens: ~$0.004
- Cost Explorer call: ~$0.01
- Lambda execution: ~$0.0001
- **Total per report: ~$0.014**

## Prerequisites

### AWS Account Setup
1. Enable Cost Explorer (takes 24 hours)
2. Enable Bedrock model access (Amazon Nova Pro)
3. Create IAM user with admin permissions
4. Configure AWS CLI: `aws configure`

### Local Development
1. Python 3.12+
2. Terraform 1.5+
3. AWS CLI configured
4. pip for Python packages

## Security Considerations

1. **IAM Roles**: Least-privilege policies
2. **S3 Encryption**: AES256 server-side encryption
3. **SNS**: AWS-managed KMS encryption
4. **Secrets**: Mark sensitive variables in Terraform
5. **Public Access**: All S3 buckets block public access

## Monitoring

### CloudWatch Metrics
- Lambda invocations
- Lambda errors
- Lambda duration
- Bedrock invocations

### CloudWatch Alarms
- Lambda errors > 0 (sends SNS alert)

### Cost Monitoring
```bash
# View Bedrock usage
aws cloudwatch get-metric-statistics \
  --namespace AWS/Bedrock \
  --metric-name Invocations \
  --dimensions Name=ModelId,Value=us.amazon.nova-pro-v1:0 \
  --start-time $(date -u -d '1 day ago' +%Y-%m-%dT%H:%M:%S) \
  --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
  --period 3600 \
  --statistics Sum \
  --region ap-south-1
```

## Troubleshooting

### Common Issues

1. **Layer too large (>70MB)**
   - Solution: Use S3-backed layer (already implemented)

2. **Bedrock AccessDeniedException**
   - Solution: Enable model access in Bedrock console

3. **Cost Explorer AccessDenied**
   - Solution: Wait 24 hours after enabling Cost Explorer

4. **SNS email not received**
   - Solution: Check spam folder, confirm subscription

5. **Lambda timeout**
   - Solution: Increase timeout to 900s or optimize queries

## Maintenance

### Update Lambda Code
```bash
cd terraform
terraform apply -target=aws_lambda_function.finops_agent
```

### Update Dependencies
```bash
./scripts/package.sh
cd terraform
terraform apply -target=aws_lambda_layer_version.deps
```

### Change Report Frequency
```hcl
# terraform.tfvars
schedule_expression = "rate(2 hours)"  # Every 2 hours
schedule_expression = "rate(1 day)"    # Daily
```

### Destroy Everything
```bash
cd terraform
terraform destroy -auto-approve
```

## Migration to Another Region

```bash
# 1. Update all configs
sed -i 's/ap-south-1/us-east-1/g' terraform/terraform.tfvars
sed -i 's/ap-south-1/us-east-1/g' lambda/config.py
sed -i 's/ap-south-1/us-east-1/g' config.py

# 2. Destroy old resources
cd terraform
terraform destroy -auto-approve

# 3. Deploy to new region
terraform apply -auto-approve
```

## Quick Start Commands

```bash
# Clone/create project structure
mkdir -p finops-agent/{tools,lambda,terraform,scripts,.kiro}

# Install dependencies
pip install boto3 strands-agents strands-agents-tools python-dotenv tabulate

# Build package
./scripts/package.sh

# Deploy
cd terraform
terraform init
terraform apply -auto-approve

# Test
python agent.py --report
```

## Support & Documentation

All documentation is in `.kiro/` folder:
- `steering/finops-agentic-ai.md` - Project overview
- `steering/ap-south-1-config.md` - Region configuration
- `steering/bedrock-only-config.md` - Bedrock setup
- `steering/deployment-notes.md` - Deployment lessons
- `skills/terraform-deployment-checklist.md` - Step-by-step guide
- `skills/finops-tool-implementation.md` - Tool patterns

## License & Credits

- Built with Strands Agents SDK
- Uses Amazon Bedrock (Nova Pro)
- AWS Cost Explorer API
- Terraform for IaC
