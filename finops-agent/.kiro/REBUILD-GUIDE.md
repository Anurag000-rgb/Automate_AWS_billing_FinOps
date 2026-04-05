---
inclusion: always
---

# How to Rebuild This Project from .kiro Folder Only

## Overview
This guide shows how to recreate the entire FinOps Agent project using only the documentation in the `.kiro` folder.

## What You Need

### Prerequisites
- AWS Account with admin access
- Python 3.12+
- Terraform 1.5+
- AWS CLI configured
- Text editor or IDE

### Time Required
- Reading documentation: 30 minutes
- Writing code: 2-3 hours
- Testing & deployment: 1 hour
- **Total: 3-4 hours**

## Step-by-Step Rebuild Process

### Phase 1: Read Documentation (30 min)

1. **Start with PROJECT-SPEC.md** (this folder)
   - Understand project structure
   - Review all required files
   - Note dependencies

2. **Read steering guides**:
   - `steering/finops-agentic-ai.md` - Architecture overview
   - `steering/ap-south-1-config.md` - Region setup
   - `steering/bedrock-only-config.md` - AI model config

3. **Read implementation guides**:
   - `skills/finops-tool-implementation.md` - Tool patterns
   - `skills/terraform-deployment-checklist.md` - Deployment steps

### Phase 2: Create Project Structure (10 min)

```bash
# Create directory structure
mkdir -p finops-agent/{tools,lambda,terraform,scripts}
cd finops-agent

# Create empty files
touch tools/{__init__.py,cost_explorer.py,optimizer.py,budgets.py,reporter.py}
touch lambda/{handler.py,config.py}
touch terraform/{main.tf,variables.tf,lambda.tf,iam.tf,s3.tf,sns.tf,eventbridge.tf,outputs.tf}
touch scripts/package.sh
touch agent.py config.py requirements.txt .env.example .gitignore README.md
```

### Phase 3: Write Configuration Files (15 min)

#### 1. requirements.txt
```
boto3>=1.34.0
strands-agents>=1.30.0
strands-agents-tools>=0.1.0
python-dotenv>=1.0.0
tabulate>=0.9.0
```

#### 2. .env.example
```bash
AWS_ACCESS_KEY_ID=your-key-here
AWS_SECRET_ACCESS_KEY=your-secret-here
AWS_DEFAULT_REGION=ap-south-1
BEDROCK_MODEL_ID=us.amazon.nova-pro-v1:0
ALERT_EMAIL=your-email@example.com
MONTHLY_BUDGET_THRESHOLD_USD=1000
ANOMALY_THRESHOLD_PERCENT=20
```

#### 3. .gitignore
```
.env
*.pyc
__pycache__/
dist/
.terraform/
*.tfstate
*.tfstate.backup
.terraform.lock.hcl
*.zip
```

### Phase 4: Write Python Code (2 hours)

#### 1. config.py (10 min)
Reference: `PROJECT-SPEC.md` section "Python Modules Specification"

```python
import os
import boto3
from dotenv import load_dotenv

load_dotenv()

CE_REGION = "ap-south-1"
DEFAULT_REGION = os.getenv("AWS_DEFAULT_REGION", "ap-south-1")
BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "us.amazon.nova-pro-v1:0")
# ... (see PROJECT-SPEC.md for complete code)

def get_ce_client():
    return boto3.Session(region_name=DEFAULT_REGION).client("ce", region_name=CE_REGION)
```

#### 2. tools/cost_explorer.py (30 min)
Reference: `skills/finops-tool-implementation.md`

Key functions to implement:
- `get_cost_by_service()` - Use boto3 ce.get_cost_and_usage()
- `get_cost_forecast()` - Use ce.get_cost_forecast()
- `detect_cost_anomalies()` - Use ce.get_anomalies()
- `get_cost_by_tag()` - Group by TAG dimension
- `get_month_over_month_comparison()` - Compare two time periods

#### 3. tools/optimizer.py (20 min)
Functions:
- `get_savings_plans_recommendations()` - ce.get_savings_plans_purchase_recommendation()
- `get_rightsizing_recommendations()` - ce.get_rightsizing_recommendation()
- `scan_idle_resources()` - ec2.describe_volumes(), describe_addresses()

#### 4. tools/budgets.py (15 min)
Functions:
- `list_budgets()` - budgets.describe_budgets()
- `create_budget()` - budgets.create_budget()
- `check_budget_alerts()` - Check budget vs actual spend

#### 5. tools/reporter.py (15 min)
Functions:
- `generate_cost_summary_report()` - Format data as markdown
- `send_sns_alert()` - sns.publish()
- `send_slack_notification()` - requests.post() to webhook

#### 6. tools/__init__.py (5 min)
```python
from .cost_explorer import *
from .optimizer import *
from .budgets import *
from .reporter import *

ALL_TOOLS = [
    get_cost_by_service,
    get_cost_forecast,
    detect_cost_anomalies,
    # ... list all functions
]
```

#### 7. lambda/config.py (5 min)
Same as config.py but without dotenv (uses os.environ only)

#### 8. lambda/handler.py (20 min)
Reference: `PROJECT-SPEC.md` Lambda handler section

```python
from strands import Agent
from strands.models import BedrockModel
from tools import ALL_TOOLS

def lambda_handler(event, context):
    model = BedrockModel(model_id=BEDROCK_MODEL_ID)
    agent = Agent(model=model, system_prompt=SYSTEM_PROMPT, tools=ALL_TOOLS)
    result = agent("Generate hourly FinOps report")
    # Store in S3 and send SNS
    return {"statusCode": 200}
```

#### 9. agent.py (20 min)
Local testing version of handler.py with argparse for CLI

### Phase 5: Write Terraform Code (1 hour)

Reference: `skills/terraform-deployment-checklist.md`

#### 1. terraform/main.tf (5 min)
```hcl
terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
}

provider "aws" {
  region = var.aws_region
}
```

#### 2. terraform/variables.tf (10 min)
Define all variables: aws_region, project_name, alert_email, etc.

#### 3. terraform/lambda.tf (20 min)
- S3 bucket for artifacts
- Lambda layer (S3-backed for >70MB)
- Lambda function
- CloudWatch log group

#### 4. terraform/iam.tf (15 min)
- Lambda execution role
- Scheduler role
- Policies for Cost Explorer, Bedrock, S3, SNS

#### 5. terraform/s3.tf (5 min)
- Reports bucket with lifecycle rules

#### 6. terraform/sns.tf (5 min)
- SNS topic and email subscription

#### 7. terraform/eventbridge.tf (5 min)
- EventBridge Scheduler (hourly trigger)

#### 8. terraform/outputs.tf (5 min)
- Output Lambda ARN, SNS topic, S3 bucket names

### Phase 6: Write Build Script (15 min)

#### scripts/package.sh
```bash
#!/bin/bash
set -euo pipefail

# Clean
rm -rf dist
mkdir -p dist/layer/python

# Copy tools
cp -r tools lambda/

# Install dependencies
python3 -m pip install \
  --target dist/layer/python \
  --platform manylinux2014_x86_64 \
  --python-version 3.12 \
  --only-binary=:all: \
  boto3 strands-agents tabulate

# Slim layer
find dist/layer/python -type d -name "tests" -exec rm -rf {} + 2>/dev/null || true
find dist/layer/python -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true

echo "Done. Layer size: $(du -sh dist/layer | cut -f1)"
```

### Phase 7: Test & Deploy (1 hour)

#### 1. Test Locally (20 min)
```bash
# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env with your AWS credentials

# Test tools
python -c "from tools.cost_explorer import get_cost_by_service; print(get_cost_by_service())"

# Test agent
python agent.py --query "What are my top 5 services?"
```

#### 2. Build Package (5 min)
```bash
chmod +x scripts/package.sh
./scripts/package.sh
```

#### 3. Deploy to AWS (30 min)
```bash
cd terraform

# Create terraform.tfvars
cat > terraform.tfvars <<EOF
aws_region   = "ap-south-1"
project_name = "finops-agent"
alert_email  = "your-email@example.com"
bedrock_model_id = "us.amazon.nova-pro-v1:0"
EOF

# Deploy
terraform init
terraform plan
terraform apply -auto-approve
```

#### 4. Verify (5 min)
```bash
# Check Lambda
aws lambda get-function --function-name finops-agent --region ap-south-1

# Invoke manually
aws lambda invoke \
  --function-name finops-agent \
  --region ap-south-1 \
  --payload '{"test": true}' \
  response.json

# View logs
aws logs tail /aws/lambda/finops-agent --region ap-south-1 --follow
```

## Verification Checklist

After rebuild, verify:
- [ ] All Python files created
- [ ] All Terraform files created
- [ ] Dependencies installed
- [ ] Local testing works
- [ ] Lambda package builds successfully
- [ ] Terraform plan shows 25 resources
- [ ] Terraform apply succeeds
- [ ] Lambda function exists in AWS
- [ ] SNS email subscription confirmed
- [ ] EventBridge schedule enabled
- [ ] First report generated successfully

## Common Issues During Rebuild

### Issue 1: Missing Dependencies
**Solution**: Check requirements.txt matches PROJECT-SPEC.md

### Issue 2: Import Errors
**Solution**: Ensure tools/__init__.py exports all functions

### Issue 3: Terraform Errors
**Solution**: Verify all variables defined in variables.tf

### Issue 4: Lambda Layer Too Large
**Solution**: Ensure package.sh slims the layer properly

### Issue 5: Bedrock Access Denied
**Solution**: Enable model access in Bedrock console

## Time-Saving Tips

1. **Copy-paste from PROJECT-SPEC.md**: Most code snippets are provided
2. **Use AI assistance**: Feed PROJECT-SPEC.md to an AI to generate code
3. **Test incrementally**: Test each module as you write it
4. **Use existing examples**: Reference the original project if available

## What's NOT in .kiro Folder

The `.kiro` folder contains specifications and guides, but NOT:
- Actual Python implementation code (only patterns)
- Complete Terraform .tf files (only structure)
- Built Lambda packages
- AWS credentials

You must write the actual code based on the specifications.

## Success Criteria

You've successfully rebuilt the project when:
1. ✅ All files match the structure in PROJECT-SPEC.md
2. ✅ Local testing works: `python agent.py --report`
3. ✅ Lambda package builds: `./scripts/package.sh`
4. ✅ Terraform deploys: `terraform apply`
5. ✅ Hourly reports arrive via email
6. ✅ CloudWatch logs show no errors

## Next Steps After Rebuild

1. Customize system prompt for your needs
2. Add more tools (RDS, Lambda cost analysis)
3. Adjust report frequency
4. Set up Slack notifications
5. Create custom budgets
6. Monitor costs and optimize

## Getting Help

If stuck during rebuild:
1. Re-read PROJECT-SPEC.md carefully
2. Check skills/finops-tool-implementation.md for patterns
3. Review steering/deployment-notes.md for troubleshooting
4. Test each component individually
5. Check AWS CloudWatch logs for errors
