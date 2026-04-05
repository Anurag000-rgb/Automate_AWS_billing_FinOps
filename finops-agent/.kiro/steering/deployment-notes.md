---
inclusion: always
---

# Deployment Notes - Lessons Learned

## Network Issues Encountered (April 4, 2026)

### Problem
Deployment to ap-south-1 (Mumbai) experienced severe network latency issues:
- S3 bucket creation stuck for 5+ minutes
- Average latency: 73ms to AWS endpoints
- Terraform apply timed out multiple times

### Root Cause
1. High network latency from user's location to ap-south-1
2. Terraform makes sequential API calls (not parallel)
3. Each S3 configuration (encryption, versioning, lifecycle) = separate API call
4. AWS rate limiting + retry backoff = exponential delays

## Recommendations for Tomorrow

### Option 1: Use us-east-1 (Recommended)
```hcl
# terraform.tfvars
aws_region = "us-east-1"
```

**Pros:**
- Better network connectivity from most locations
- Cost Explorer naturally uses us-east-1
- Faster deployment (typically 2-3 minutes)

**Cons:**
- Data stored in US region (compliance consideration)

### Option 2: Retry ap-south-1 with Better Network
- Use wired connection instead of WiFi
- Try during off-peak hours (early morning)
- Use VPN with better routing to AWS

### Option 3: Hybrid Approach
- Deploy infrastructure to us-east-1
- Cost data is global anyway (Cost Explorer)
- Can always migrate later if needed

## Pre-Deployment Checklist

### 1. Test Network Connectivity
```bash
# Test latency to target region
ping -c 5 s3.ap-south-1.amazonaws.com
ping -c 5 s3.us-east-1.amazonaws.com

# Test S3 bucket creation speed
time aws s3api create-bucket --bucket test-$(date +%s) --region ap-south-1 --create-bucket-configuration LocationConstraint=ap-south-1
```

### 2. Verify AWS Credentials
```bash
aws sts get-caller-identity
aws iam get-user
```

### 3. Check Cost Explorer Access
```bash
# Cost Explorer MUST use us-east-1 endpoint
aws ce get-cost-and-usage \
  --time-period Start=2026-04-01,End=2026-04-04 \
  --granularity MONTHLY \
  --metrics UnblendedCost \
  --region us-east-1
```

### 4. Build Lambda Package
```bash
cd finops-agent
./scripts/package.sh
# Should complete in ~30 seconds
# Layer size should be ~213M
```

### 5. Deploy with Terraform
```bash
cd terraform
terraform init
terraform plan  # Review changes
terraform apply -auto-approve
```

## Configuration Updates Made

### Region Configuration
- **All services**: ap-south-1 (Mumbai)
- **Cost Explorer**: ap-south-1 (per user request)
- **Budgets API**: ap-south-1 (per user request)
- **Lambda, S3, SNS**: ap-south-1

### Files Configured for ap-south-1
- `terraform/terraform.tfvars` - Region set to ap-south-1
- `lambda/config.py` - CE_REGION and DEFAULT_REGION = ap-south-1
- `config.py` - All regions set to ap-south-1

## Known Issues

### Issue 1: Cost Explorer Region
**Status**: All services configured for ap-south-1 (Mumbai)
**Note**: Cost Explorer API calls will use ap-south-1 endpoint

### Issue 2: S3 Bucket Creation Timeout
**Status**: Network latency causes terraform to hang
**Resolution**: Either improve network or switch to us-east-1

### Issue 3: Terraform State Lock
**Status**: Killing terraform leaves lock files
**Resolution**: Remove lock files manually:
```bash
cd terraform
rm -f .terraform.lock.info terraform.tfstate.lock.info
```

## Deployment Time Estimates

| Region | Network Quality | Expected Time |
|--------|----------------|---------------|
| us-east-1 | Good | 2-3 minutes |
| us-east-1 | Poor | 5-8 minutes |
| ap-south-1 | Good | 3-5 minutes |
| ap-south-1 | Poor | 10-20 minutes (may timeout) |

## Success Criteria

After deployment completes, verify:
1. ✅ Lambda function exists: `aws lambda get-function --function-name finops-agent --region <region>`
2. ✅ SNS topic exists and email confirmed
3. ✅ S3 buckets created (2 buckets)
4. ✅ EventBridge schedule enabled
5. ✅ CloudWatch logs show no errors

## Quick Deploy Command (Tomorrow)

```bash
# From finops-agent directory
./scripts/package.sh && \
cd terraform && \
terraform init && \
terraform apply -auto-approve && \
cd ..

# Then test
aws lambda invoke \
  --function-name finops-agent \
  --region ap-south-1 \
  --payload '{"test": true}' \
  response.json && \
cat response.json
```

## Rollback Command

```bash
cd terraform
terraform destroy -auto-approve
```

## Cost Estimate

If deployment succeeds:
- **First month**: ~$15-20 (includes Cost Explorer API calls)
- **Ongoing**: ~$10-15/month
- **Per hour**: ~$0.02

If using DeepSeek API instead of Bedrock: ~$5-10/month savings
