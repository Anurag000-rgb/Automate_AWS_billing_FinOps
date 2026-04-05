---
inclusion: always
---

# ap-south-1 (Mumbai) Configuration

## Overview
This project is configured to deploy **entirely in ap-south-1 (Mumbai)** region.

## Region Configuration

### All Services Use ap-south-1
- ✅ **Lambda Function**: ap-south-1
- ✅ **S3 Buckets**: ap-south-1
- ✅ **SNS Topic**: ap-south-1
- ✅ **EventBridge Scheduler**: ap-south-1
- ✅ **CloudWatch Logs**: ap-south-1
- ✅ **IAM Roles**: Global (but used by ap-south-1 resources)
- ✅ **Cost Explorer API**: ap-south-1 endpoint
- ✅ **Budgets API**: ap-south-1 endpoint
- ✅ **Bedrock**: ap-south-1

## Configuration Files

### 1. terraform/terraform.tfvars
```hcl
aws_region = "ap-south-1"
```

### 2. lambda/config.py
```python
CE_REGION      = "ap-south-1"
DEFAULT_REGION = os.environ.get("AWS_REGION", "ap-south-1")
```

### 3. config.py (for local testing)
```python
CE_REGION = "ap-south-1"
DEFAULT_REGION = os.getenv("AWS_DEFAULT_REGION", "ap-south-1")
```

## Bedrock in ap-south-1

### Model Availability
Amazon Bedrock Nova Pro is available in ap-south-1:
- **Model ID**: `us.amazon.nova-pro-v1:0`
- **Region**: ap-south-1
- **Endpoint**: `bedrock-runtime.ap-south-1.amazonaws.com`

### Enable Model Access
Before deploying:
1. Go to AWS Bedrock console in **ap-south-1** region
2. Navigate to "Model access"
3. Enable "Amazon Nova Pro"
4. Wait 2-3 minutes for activation

### Test Bedrock Access
```bash
aws bedrock-runtime invoke-model \
  --region ap-south-1 \
  --model-id us.amazon.nova-pro-v1:0 \
  --body '{"messages":[{"role":"user","content":[{"text":"Hello"}]}],"inferenceConfig":{"maxTokens":100}}' \
  --cli-binary-format raw-in-base64-out \
  output.json
```

## Cost Explorer in ap-south-1

### API Endpoint
Cost Explorer API calls will use the ap-south-1 endpoint:
```python
ce_client = boto3.client('ce', region_name='ap-south-1')
```

### Important Notes
- Cost data is **global** - you'll see costs from all regions
- The API endpoint region doesn't limit which costs you can query
- Billing data is the same regardless of which regional endpoint you use

### Test Cost Explorer Access
```bash
aws ce get-cost-and-usage \
  --time-period Start=2026-04-01,End=2026-04-05 \
  --granularity MONTHLY \
  --metrics UnblendedCost \
  --region ap-south-1
```

## Network Considerations

### Latency from India
If deploying from India or nearby regions:
- **ap-south-1**: 10-30ms latency (excellent)
- **us-east-1**: 200-300ms latency (poor)

### Deployment Speed
- **ap-south-1 from India**: 2-5 minutes
- **ap-south-1 from US/Europe**: 5-10 minutes

### Test Your Network
```bash
# Test latency to Mumbai
ping -c 5 s3.ap-south-1.amazonaws.com

# Test S3 bucket creation speed
time aws s3api create-bucket \
  --bucket test-$(date +%s) \
  --region ap-south-1 \
  --create-bucket-configuration LocationConstraint=ap-south-1
```

## Deployment Checklist

### 1. Verify Region Configuration
```bash
# Check terraform.tfvars
grep aws_region finops-agent/terraform/terraform.tfvars
# Should show: aws_region = "ap-south-1"

# Check lambda config
grep CE_REGION finops-agent/lambda/config.py
# Should show: CE_REGION = "ap-south-1"
```

### 2. Enable Bedrock in ap-south-1
- AWS Console → Bedrock → Model access
- Select **ap-south-1** region in top-right
- Enable Amazon Nova Pro

### 3. Test AWS CLI Region
```bash
# Set default region
export AWS_DEFAULT_REGION=ap-south-1

# Verify
aws configure get region
# Should show: ap-south-1
```

### 4. Deploy
```bash
cd finops-agent
./scripts/package.sh
cd terraform
terraform init
terraform apply -auto-approve
```

## Verification After Deployment

### Check Lambda Region
```bash
aws lambda get-function \
  --function-name finops-agent \
  --region ap-south-1 \
  --query 'Configuration.[FunctionName,Runtime,Timeout]'
```

### Check S3 Buckets Region
```bash
aws s3api get-bucket-location \
  --bucket finops-agent-reports-966042699595 \
  --region ap-south-1
# Should show: "LocationConstraint": "ap-south-1"
```

### Check SNS Topic Region
```bash
aws sns list-topics --region ap-south-1 | grep finops
# Should show: arn:aws:sns:ap-south-1:...:finops-agent-reports
```

### Check EventBridge Schedule
```bash
aws scheduler get-schedule \
  --name finops-agent-hourly \
  --region ap-south-1
```

## Cost Estimate (ap-south-1)

### Monthly Costs
| Service | Cost in ap-south-1 |
|---------|-------------------|
| Bedrock Nova Pro | ~$15-25/month |
| Cost Explorer API | ~$7/month (global pricing) |
| Lambda | ~$2/month |
| S3 | ~$0.50/month |
| SNS | ~$0.50/month |
| Data Transfer | ~$1/month |
| **Total** | **~$26-36/month** |

### Regional Pricing Notes
- Bedrock pricing is the same across regions
- Cost Explorer API has global pricing
- S3 and Lambda are slightly cheaper in ap-south-1 vs us-east-1

## Troubleshooting

### Error: "Could not connect to endpoint"
**Solution**: Verify you're using ap-south-1 in all configs

### Error: "InvalidClientTokenId"
**Solution**: Check AWS credentials have access to ap-south-1

### Error: "Model not found"
**Solution**: Enable Bedrock model access in ap-south-1 region

### Slow Deployment
**Solution**: Check network latency to ap-south-1:
```bash
ping s3.ap-south-1.amazonaws.com
# Should be <100ms from India
```

## Benefits of ap-south-1

### For Indian Users
- ✅ Lower latency (10-30ms vs 200-300ms)
- ✅ Faster deployments
- ✅ Data residency in India
- ✅ Better compliance with local regulations

### For Global Users
- ⚠️ Higher latency from US/Europe
- ⚠️ Slower deployments
- ✅ Same functionality
- ✅ Same costs

## Migration to Other Regions

If you need to move to another region later:

```bash
# 1. Update terraform.tfvars
sed -i 's/ap-south-1/us-east-1/g' terraform/terraform.tfvars

# 2. Update lambda config
sed -i 's/ap-south-1/us-east-1/g' lambda/config.py

# 3. Update local config
sed -i 's/ap-south-1/us-east-1/g' config.py

# 4. Destroy old resources
cd terraform
terraform destroy -auto-approve

# 5. Deploy to new region
terraform apply -auto-approve
```
