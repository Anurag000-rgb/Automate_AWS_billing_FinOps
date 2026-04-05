---
inclusion: always
---

# Using DeepSeek v3.2 for Low-Cost FinOps Agent

## Why DeepSeek v3.2?
- **Cost**: ~$0.14 per 1M input tokens, $0.28 per 1M output tokens (vs Claude 3.5 Sonnet at $3.00/$15.00)
- **Performance**: Strong reasoning for agentic workflows, good at tool calling
- **Context**: 128K tokens — sufficient for multi-step FinOps analysis
- **Availability**: Accessible via API (not Bedrock-native, but can be integrated via Lambda layer)

## Integration Options

### Option 1: Direct API (Recommended for lowest cost)
```python
# In lambda/config.py
import os
import requests

DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY")
DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"

def query_deepseek(prompt: str, tools: list = None) -> str:
    headers = {"Authorization": f"Bearer {DEEPSEEK_API_KEY}"}
    payload = {
        "model": "deepseek-chat",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1,
        "max_tokens": 4000,
    }
    if tools:
        payload["tools"] = tools
    resp = requests.post(DEEPSEEK_API_URL, json=payload, headers=headers)
    return resp.json()["choices"][0]["message"]["content"]
```

### Option 2: Bedrock via Model Access (if available)
```python
# Use model ID if DeepSeek is available in your Bedrock region
BEDROCK_MODEL_ID = "deepseek.deepseek-chat-v1"  # if available
```

### Option 3: Strands Agents with DeepSeek
```python
from strands import Agent
from strands.models import OpenAIModel  # Use OpenAI-compatible endpoint

model = OpenAIModel(
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url="https://api.deepseek.com/v1",
    model="deepseek-chat",
)
agent = Agent(model=model, tools=ALL_TOOLS)
```

## Cost Comparison (per 1M tokens)
| Model | Input | Output | Monthly (est)* |
|-------|-------|--------|----------------|
| DeepSeek v3.2 | $0.14 | $0.28 | ~$5-10 |
| Claude 3.5 Sonnet | $3.00 | $15.00 | ~$100-200 |
| GPT-4o | $2.50 | $10.00 | ~$80-150 |

*Assuming 50 queries/day, 2K tokens per query

## Implementation Steps

1. **Get API key**: Sign up at [deepseek.com](https://platform.deepseek.com/)
2. **Update config**: Set `DEEPSEEK_API_KEY` in Lambda environment
3. **Modify handler**: Replace Bedrock with DeepSeek API calls
4. **Update Terraform**: Add API key as secure environment variable
5. **Test**: Run agent with `--query` to verify responses

## Sample Lambda Environment
```hcl
# In terraform/lambda.tf
environment {
  variables = {
    DEEPSEEK_API_KEY = var.deepseek_api_key  # Mark as sensitive
    # Keep other AWS-specific vars
    REPORT_S3_BUCKET = aws_s3_bucket.reports.bucket
    SNS_TOPIC_ARN    = aws_sns_topic.finops_reports.arn
  }
}
```

## Fallback Strategy
If DeepSeek API is unavailable, fall back to Bedrock Nova Pro:
```python
def get_agent_model():
    if os.getenv("DEEPSEEK_API_KEY"):
        return OpenAIModel(api_key=..., base_url="https://api.deepseek.com/v1", model="deepseek-chat")
    else:
        return BedrockModel(model_id="us.amazon.nova-pro-v1:0")
```

## Monitoring Costs
- Track DeepSeek usage via API dashboard
- Set CloudWatch alarms for unexpected token spikes
- Use Cost Explorer to monitor overall AWS + AI costs