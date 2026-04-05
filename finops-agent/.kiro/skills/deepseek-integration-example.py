"""
Example: Integrating DeepSeek v3.2 into the FinOps agent for lower cost.
Replace Bedrock with this in lambda/handler.py and agent.py.
"""

import os
import json
from typing import List, Dict, Any

# Option 1: Direct HTTP requests (simplest)
import requests

def query_deepseek_direct(prompt: str, tools: List[Dict] = None) -> str:
    """Call DeepSeek API directly."""
    api_key = os.environ.get("DEEPSEEK_API_KEY")
    if not api_key:
        raise ValueError("DEEPSEEK_API_KEY environment variable not set")
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "deepseek-chat",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1,  # Low for deterministic FinOps analysis
        "max_tokens": 4000,
        "stream": False
    }
    
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    
    response = requests.post(
        "https://api.deepseek.com/v1/chat/completions",
        headers=headers,
        json=payload,
        timeout=60
    )
    
    if response.status_code != 200:
        raise Exception(f"DeepSeek API error: {response.status_code} - {response.text}")
    
    result = response.json()
    return result["choices"][0]["message"]["content"]

# Option 2: Using Strands Agents with DeepSeek (recommended)
from strands import Agent
from strands.models import OpenAIModel

def create_deepseek_agent(tools: List) -> Agent:
    """Create a Strands Agent using DeepSeek v3.2."""
    api_key = os.environ.get("DEEPSEEK_API_KEY")
    if not api_key:
        # Fallback to Bedrock if DeepSeek key not available
        from strands.models import BedrockModel
        model = BedrockModel(model_id="us.amazon.nova-pro-v1:0")
    else:
        model = OpenAIModel(
            api_key=api_key,
            base_url="https://api.deepseek.com/v1",
            model="deepseek-chat",
            temperature=0.1,
            max_tokens=4000
        )
    
    system_prompt = """You are an expert AWS FinOps agent. Analyze costs, 
    detect anomalies, recommend optimizations, and generate reports. 
    Always use the provided tools for real AWS data."""
    
    return Agent(
        model=model,
        system_prompt=system_prompt,
        tools=tools
    )

# Option 3: Hybrid approach - choose model based on cost/availability
def get_cost_effective_agent(tools: List) -> Agent:
    """Choose the most cost-effective model available."""
    # Priority: DeepSeek > Bedrock Nova Pro > Claude
    deepseek_key = os.environ.get("DEEPSEEK_API_KEY")
    if deepseek_key:
        print("Using DeepSeek v3.2 (lowest cost)")
        model = OpenAIModel(
            api_key=deepseek_key,
            base_url="https://api.deepseek.com/v1",
            model="deepseek-chat"
        )
    else:
        # Fallback to Bedrock
        print("Using Amazon Bedrock Nova Pro")
        from strands.models import BedrockModel
        model = BedrockModel(model_id="us.amazon.nova-pro-v1:0")
    
    return Agent(
        model=model,
        system_prompt="AWS FinOps agent",
        tools=tools
    )

# Example usage in Lambda handler
def lambda_handler_example(event, context):
    """Example Lambda handler using DeepSeek."""
    from tools import get_cost_by_service, get_cost_forecast
    
    tools = [get_cost_by_service, get_cost_forecast]
    agent = create_deepseek_agent(tools)
    
    result = agent("Get current month costs and 30-day forecast")
    return {
        "statusCode": 200,
        "body": json.dumps({"report": str(result)})
    }

# Cost comparison helper
def estimate_cost(tokens_input: int, tokens_output: int, model: str = "deepseek") -> float:
    """Estimate cost in USD for a query."""
    pricing = {
        "deepseek": {"input": 0.14 / 1_000_000, "output": 0.28 / 1_000_000},
        "bedrock_nova": {"input": 0.80 / 1_000_000, "output": 3.20 / 1_000_000},
        "claude_3_5_sonnet": {"input": 3.00 / 1_000_000, "output": 15.00 / 1_000_000}
    }
    
    if model not in pricing:
        model = "deepseek"
    
    cost = (tokens_input * pricing[model]["input"]) + (tokens_output * pricing[model]["output"])
    return round(cost, 6)

# Test
if __name__ == "__main__":
    # Set your API key for testing
    os.environ["DEEPSEEK_API_KEY"] = "your-key-here"
    
    # Estimate cost for a typical FinOps query
    print(f"DeepSeek cost: ${estimate_cost(2000, 1000, 'deepseek'):.6f}")
    print(f"Bedrock Nova cost: ${estimate_cost(2000, 1000, 'bedrock_nova'):.6f}")
    print(f"Claude 3.5 cost: ${estimate_cost(2000, 1000, 'claude_3_5_sonnet'):.6f}")