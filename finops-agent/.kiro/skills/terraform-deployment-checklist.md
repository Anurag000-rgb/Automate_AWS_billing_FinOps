# Terraform Deployment Checklist

## Pre-flight Checks
- [ ] AWS CLI configured: `aws sts get-caller-identity`
- [ ] Terraform >=1.5: `terraform version`
- [ ] Python 3.12+: `python3 --version`
- [ ] Bedrock model access enabled (if using Bedrock)
- [ ] DeepSeek API key (if using DeepSeek)
- [ ] Email for SNS alerts configured

## Layer Packaging
```bash
# 1. Install dependencies for Lambda (Linux x86_64)
pip3 install boto3 strands-agents tabulate pandas \
  --target dist/layer/python \
  --platform manylinux2014_x86_64 \
  --implementation cp \
  --python-version 3.12 \
  --only-binary=:all:

# 2. Slim the layer (removes ~80MB)
find dist/layer/python -type d -name "tests" -exec rm -rf {} + 2>/dev/null || true
find dist/layer/python -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find dist/layer/python -name "*.pyc" -delete 2>/dev/null || true
rm -rf dist/layer/python/pandas dist/layer/python/numpy
```

## Terraform Variables
Create `terraform.tfvars` with:
```hcl
aws_region   = "us-east-1"
environment  = "prod"
project_name = "finops-agent"
alert_email  = "your-email@example.com"  # REQUIRED

# Optional: DeepSeek for lower cost
deepseek_api_key = "sk-..."  # Mark as sensitive

# Optional: Slack
slack_webhook_url = "https://hooks.slack.com/services/..."

# Budget thresholds
monthly_budget_threshold_usd = 1000
anomaly_threshold_percent    = 20

# Lambda config
lambda_timeout_seconds = 600  # 10 minutes for multiple API calls
lambda_memory_mb       = 512
```

## Deployment Commands
```bash
cd finops-agent/terraform

# Initialize
terraform init -upgrade

# Plan (review changes)
terraform plan

# Apply (deploy)
terraform apply

# Outputs will show:
# - Lambda function ARN
# - SNS topic ARN (confirm subscription email)
# - S3 bucket for reports
# - EventBridge scheduler ARN
```

## Post-deployment Verification
1. **Check SNS subscription**: AWS sends confirmation email — click link
2. **Test Lambda manually**:
   ```bash
   aws lambda invoke \
     --function-name finops-agent \
     --payload '{"test": true}' \
     response.json
   ```
3. **View CloudWatch logs**:
   ```bash
   aws logs tail /aws/lambda/finops-agent --follow
   ```
4. **Verify EventBridge schedule**:
   ```bash
   aws scheduler get-schedule --name finops-agent-hourly
   ```
5. **Check S3 bucket** (after first run):
   ```bash
   aws s3 ls s3://finops-agent-reports-966042699595/finops-reports/
   ```

## Common Errors & Fixes

### 1. Layer Too Large (>70MB)
**Error**: `RequestEntityTooLargeException`
**Fix**: Use S3-backed layer (already implemented in `lambda.tf`)

### 2. SNS Policy Invalid
**Error**: `Invalid parameter: Policy statement action out of service scope!`
**Fix**: Use explicit SNS actions list, not `SNS:*` (fixed in `sns.tf`)

### 3. Bedrock Model Not Accessible
**Error**: `AccessDeniedException` on `bedrock:InvokeModel`
**Fix**: Enable model in Bedrock console → Model access

### 4. Cost Explorer Permissions
**Error**: `AccessDenied` calling `ce:GetCostAndUsage`
**Fix**: Ensure IAM role has `ce:*` permissions (in `iam.tf`)

### 5. Lambda Timeout
**Error**: `Task timed out after 600 seconds`
**Fix**: Increase timeout to 900s or optimize tool calls

## Cost Monitoring
- **Cost Explorer API**: $0.01 per call (~$5/month for hourly reports)
- **Lambda**: $0.0000166667 per GB-second (~$0.50/month)
- **S3**: $0.023 per GB/month (~$0.10/month)
- **SNS**: $0.50 per 1M notifications (~$0.50/month)
- **DeepSeek API**: ~$0.14/$0.28 per 1M tokens (~$5-10/month)
- **Total estimated**: $10-20/month

## Updates & Maintenance
```bash
# Update Lambda code only
terraform apply -target=aws_lambda_function.finops_agent

# Update layer only
terraform apply -target=aws_lambda_layer_version.deps

# Destroy everything
terraform destroy

# Keep S3 bucket (reports)
terraform state rm aws_s3_bucket.reports
```

## Security Notes
- API keys in `terraform.tfvars` marked `sensitive = true`
- S3 buckets have encryption and public access blocked
- IAM role uses least-privilege policies
- CloudWatch logs encrypted
- SNS topics use AWS-managed KMS key