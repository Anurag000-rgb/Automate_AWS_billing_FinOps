---
inclusion: always
---

# Bedrock-Only Configuration

## Overview
This project is configured to use **Amazon Bedrock only** for AI inference. DeepSeek integration has been removed.

## Bedrock Model
- **Model**: `us.amazon.nova-pro-v1:0` (Amazon Nova Pro)
- **Region**: Available in us-east-1, us-west-2, and other regions
- **Cost**: ~$0.80 per 1M input tokens, ~$3.20 per 1M output tokens

## Prerequisites

### 1. Enable Bedrock Model Access
Before deployment, you MUST enable model access in AWS Console:

```bash
# Open AWS Console
1. Go to Amazon Bedrock console
2. Navigate to "Model access" in left sidebar
3. Click "Manage model access"
4. Enable "Amazon Nova Pro"
5. Click "Save changes"
6. Wait 2-3 minutes for access to be granted
```

Or via AWS CLI:
```bash
aws bedrock put-model-invocation-logging-configuration \
  --region us-east-1 \
  --logging-config '{}'
```

### 2. Verify IAM Permissions
The Lambda role needs:
```json
{
  "Effect": "Allow",
  "Action": [
    "bedrock:InvokeModel",
    "bedrock:InvokeModelWithResponseStream"
  ],
  "Resource": "arn:aws:bedrock:*::foundation-model/*"
}
```

This is already configured in `terraform/iam.tf`.

## Configuration Files Updated

### Lambda Handler
- **File**: `lambda/handler.py`
- **Change**: Removed DeepSeek fallback logic
- **Now**: Always uses Bedrock

### Terraform Variables
- **File**: `terraform/variables.tf`
- **Change**: Removed `deepseek_api_key` variable
- **Now**: Only `bedrock_model_id` variable

### Environment Variables
- **File**: `terraform/lambda.tf`
- **Removed**: `DEEPSEEK_API_KEY`
- **Kept**: `BEDROCK_MODEL_ID`

## Cost Estimate (Bedrock Only)

### Monthly Costs
| Service | Usage | Cost |
|---------|-------|------|
| **Bedrock Nova Pro** | 24 reports/day × 30 days × 2K tokens | ~$15-25/month |
| **Cost Explorer API** | 24 calls/day × 30 days × $0.01 | ~$7/month |
| **Lambda** | 24 runs/day × 600s × 512MB | ~$2/month |
| **S3** | 720 reports × 50KB | ~$0.50/month |
| **SNS** | 720 emails | ~$0.50/month |
| **Total** | | **~$25-35/month** |

### Cost Breakdown by Token Usage
- **Input tokens**: ~1,000 per report (system prompt + tool results)
- **Output tokens**: ~1,000 per report (markdown report)
- **Per report**: ~$0.004 ($0.0008 input + $0.0032 output)
- **Per day**: ~$0.10 (24 reports)
- **Per month**: ~$3.00 (720 reports)

## Alternative Bedrock Models

If cost is a concern, consider these alternatives:

### 1. Amazon Nova Lite (Cheaper)
```hcl
bedrock_model_id = "us.amazon.nova-lite-v1:0"
```
- **Cost**: ~$0.06 input / $0.24 output per 1M tokens
- **Savings**: ~75% cheaper than Nova Pro
- **Trade-off**: Less capable for complex reasoning

### 2. Claude 3 Haiku (Fast & Cheap)
```hcl
bedrock_model_id = "anthropic.claude-3-haiku-20240307-v1:0"
```
- **Cost**: ~$0.25 input / $1.25 output per 1M tokens
- **Savings**: ~60% cheaper than Nova Pro
- **Trade-off**: Smaller context window

### 3. Claude 3.5 Sonnet (Most Capable)
```hcl
bedrock_model_id = "anthropic.claude-3-5-sonnet-20241022-v2:0"
```
- **Cost**: ~$3.00 input / $15.00 output per 1M tokens
- **Savings**: None (more expensive)
- **Benefit**: Best reasoning for complex FinOps analysis

## Testing Bedrock Access

Before deploying, test Bedrock access:

```bash
aws bedrock-runtime invoke-model \
  --region us-east-1 \
  --model-id us.amazon.nova-pro-v1:0 \
  --body '{"messages":[{"role":"user","content":[{"text":"Hello"}]}],"inferenceConfig":{"maxTokens":100}}' \
  --cli-binary-format raw-in-base64-out \
  output.json

cat output.json
```

If you get an error:
- `AccessDeniedException`: Enable model access in Bedrock console
- `ValidationException`: Check model ID spelling
- `ResourceNotFoundException`: Model not available in your region

## Deployment Command

```bash
cd finops-agent
./scripts/package.sh
cd terraform
terraform init
terraform apply -auto-approve
```

## Monitoring Bedrock Usage

After deployment, monitor costs:

```bash
# View Bedrock invocations
aws cloudwatch get-metric-statistics \
  --namespace AWS/Bedrock \
  --metric-name Invocations \
  --dimensions Name=ModelId,Value=us.amazon.nova-pro-v1:0 \
  --start-time $(date -u -d '1 day ago' +%Y-%m-%dT%H:%M:%S) \
  --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
  --period 3600 \
  --statistics Sum \
  --region us-east-1
```

## Troubleshooting

### Error: "Could not resolve the foundation model"
**Solution**: Enable model access in Bedrock console

### Error: "AccessDeniedException"
**Solution**: Check IAM role has `bedrock:InvokeModel` permission

### Error: "ThrottlingException"
**Solution**: Bedrock has rate limits. Reduce report frequency or request quota increase

### High Costs
**Solution**: 
1. Switch to Nova Lite model
2. Reduce report frequency (every 2-4 hours instead of hourly)
3. Optimize system prompt to reduce token usage
