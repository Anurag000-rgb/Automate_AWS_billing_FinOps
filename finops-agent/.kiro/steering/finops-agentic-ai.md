---
inclusion: always
---

# FinOps Agentic AI Project Guide

## Project Overview
This is an AWS FinOps automation agent built with agentic AI patterns. The system:
- Runs hourly cost reports via EventBridge Scheduler
- Uses Amazon Bedrock (or DeepSeek v3.2) for natural language reasoning
- Integrates with AWS Cost Explorer, Budgets, EC2 APIs
- Stores reports in S3 and sends alerts via SNS/Slack

## Architecture
```
EventBridge (hourly) → Lambda → Bedrock/DeepSeek → Cost APIs → S3 + SNS
```

## Key Files
- `lambda/handler.py` — Lambda entrypoint for hourly reports
- `tools/` — Python modules for cost queries, optimization, budgets, reporting
- `terraform/` — Infrastructure as Code (Lambda, S3, SNS, EventBridge, IAM)
- `agent.py` — Local interactive agent for testing

## Development Workflow
1. **Local testing**: `python agent.py --query "top 5 services"`
2. **Build layer**: `./scripts/package.sh` (installs deps for Lambda)
3. **Deploy**: `cd terraform && terraform apply`
4. **Monitor**: CloudWatch logs at `/aws/lambda/finops-agent`

## Cost Optimization Notes
- Use DeepSeek v3.2 instead of Claude/LLama for lower inference costs
- Cost Explorer API charges $0.01 per call — limit queries to essential data
- Lambda timeout: 600s (10 min) to allow for multiple API calls
- S3 lifecycle: 90-day retention for reports

## AWS Permissions Required
The Lambda role needs:
- `ce:*` (Cost Explorer read)
- `budgets:*` (Budgets read/write)
- `ec2:Describe*` (idle resource scanning)
- `bedrock:InvokeModel` (or DeepSeek API access)
- `sns:Publish`, `s3:PutObject`

## Testing Commands
```bash
# Local agent
python agent.py --query "What are my top 5 services this month?"

# Full report
python agent.py --report

# Deploy
cd terraform && terraform apply
```

## Troubleshooting
- **Layer too large**: Use S3-backed layers (>70MB)
- **SNS policy errors**: Use explicit SNS actions, not `SNS:*`
- **Bedrock model access**: Enable model in Bedrock console
- **Cost Explorer region**: Always `us-east-1`