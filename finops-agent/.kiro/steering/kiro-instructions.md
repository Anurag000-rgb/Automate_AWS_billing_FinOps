---
inclusion: always
---

# Kiro Instructions for FinOps Agentic AI Project

## Project Context
You're working on an AWS FinOps automation agent that:
- Runs hourly cost reports via EventBridge Scheduler
- Uses AI (DeepSeek v3.2 preferred for cost, Bedrock fallback) for natural language reasoning
- Integrates with AWS Cost Explorer, Budgets, EC2 APIs
- Stores reports in S3 and sends alerts via SNS/Slack

## When Working on This Project

### 1. Always Check These Files First
- `.kiro/steering/finops-agentic-ai.md` — Project overview & architecture
- `.kiro/steering/deepseek-v3-2-cost-optimization.md` — Cost optimization guidance
- `.kiro/skills/finops-tool-implementation.md` — Tool patterns & implementation
- `.kiro/skills/terraform-deployment-checklist.md` — Deployment steps & troubleshooting

### 2. Cost Optimization Priority
**Use DeepSeek v3.2 whenever possible:**
- Cost: $0.14/$0.28 per 1M tokens (vs $3.00/$15.00 for Claude 3.5)
- Set `DEEPSEEK_API_KEY` in environment variables
- Agent automatically falls back to Bedrock if DeepSeek key not available

### 3. Development Workflow
```bash
# Local testing
python agent.py --query "top 5 services this month"

# Build for Lambda
./scripts/package.sh  # Installs deps, slims layer

# Deploy
cd terraform
terraform init -upgrade
terraform apply
```

### 4. Common Terraform Issues & Fixes
- **Layer too large**: Use S3-backed layers (already implemented)
- **SNS policy error**: Use explicit SNS actions, not `SNS:*` (fixed)
- **Bedrock access**: Enable model in Bedrock console → Model access
- **Cost Explorer region**: Always `us-east-1`

### 5. Testing Commands for Kiro
```bash
# Test agent locally
python agent.py --report

# Check AWS permissions
aws sts get-caller-identity

# View CloudWatch logs (after deployment)
aws logs tail /aws/lambda/finops-agent --follow
```

### 6. File Structure Reference
```
finops-agent/
├── lambda/                    # Lambda handler & config
├── tools/                    # Cost Explorer, optimizer, budgets, reporter
├── terraform/               # Infrastructure as Code
├── .kiro/                   # Kiro skills & steering
│   ├── steering/           # Always-included guidance
│   └── skills/            # Implementation patterns
├── agent.py                # Local interactive agent
└── scripts/package.sh      # Build Lambda layer
```

### 7. When Making Changes
1. **Update tools**: Add to `tools/__init__.py` and `ALL_TOOLS` in both `agent.py` and `lambda/handler.py`
2. **Test locally**: `python agent.py --query "test new tool"`
3. **Rebuild layer**: `./scripts/package.sh`
4. **Redeploy**: `cd terraform && terraform apply -target=aws_lambda_function.finops_agent`

### 8. Cost Monitoring
- **DeepSeek API**: ~$5-10/month (50 queries/day, 2K tokens each)
- **Cost Explorer API**: $0.01/call (~$5/month)
- **AWS infra**: ~$5/month (Lambda, S3, SNS, EventBridge)
- **Total**: $15-20/month

### 9. Security Notes
- API keys marked `sensitive = true` in Terraform
- S3 buckets encrypted with AES256
- IAM role uses least-privilege policies
- CloudWatch logs encrypted
- SNS topics use AWS-managed KMS key

## Quick Reference
- **Goal**: Hourly FinOps reports via AI agent
- **AI Model**: DeepSeek v3.2 (cost-optimized) → Bedrock fallback
- **Infra**: Serverless (Lambda, EventBridge, S3, SNS)
- **Cost**: ~$15-20/month total
- **Deploy**: `terraform apply` after `./scripts/package.sh`