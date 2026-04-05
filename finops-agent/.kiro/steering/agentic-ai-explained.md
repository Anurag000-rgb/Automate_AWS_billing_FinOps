---
inclusion: always
---

# How Agentic AI Works in This FinOps Project

## Quick Analogy: AI as a Senior FinOps Engineer

Think of the agent as a **senior FinOps engineer** who:
- **Listens** to your questions ("What's costing me the most?")
- **Knows** which AWS APIs to call (Cost Explorer, EC2, Budgets)
- **Analyzes** the data (finds patterns, anomalies, opportunities)
- **Reports** findings clearly (markdown, alerts, summaries)
- **Learns** over time (gets better at spotting issues)

## The Magic: AI Orchestration

### Traditional Script vs Agentic AI

**Traditional Script (Fixed Logic):**
```python
# Always runs same steps
get_costs()
get_forecast()
send_report()
```

**Agentic AI (Intelligent Orchestration):**
```python
# AI decides based on context
if user_asks == "anomalies":
    get_costs()
    check_anomalies()
    if anomalies_found:
        investigate_deeply()
elif user_asks == "optimization":
    get_costs()
    find_savings_opportunities()
    prioritize_by_roi()
```

## Real Example: Hourly Report Workflow

### 1. **EventBridge triggers Lambda** every hour
```
Event: "time_to_run_report"
→ Lambda: handler.lambda_handler()
```

### 2. **AI Agent wakes up** with system prompt
```python
agent = Agent(
    system_prompt="You are an expert AWS FinOps agent...",
    tools=[get_cost_by_service, get_forecast, ...]
)
```

### 3. **AI plans the report**
```
AI thinks: "For a comprehensive hourly report, I should:
1. Get current month costs (top 10 services)
2. Check month-over-month trends
3. Forecast next 30 days
4. Look for anomalies
5. Find optimization opportunities
6. Check budget alerts
7. Generate markdown report
8. Store in S3
9. Send email alert"
```

### 4. **AI executes tools** in intelligent sequence
```python
# Not random order - AI chooses optimal sequence
costs = agent.call_tool("get_cost_by_service", {"granularity": "MONTHLY"})
forecast = agent.call_tool("get_cost_forecast", {"days": 30})

# Only check anomalies if costs seem unusual
if costs["total"] > expected_threshold:
    anomalies = agent.call_tool("detect_cost_anomalies")
```

### 5. **AI analyzes results** and generates insights
```python
# AI doesn't just repeat data - it analyzes:
# "EC2 costs increased 15% vs last month"
# "Anomaly detected: S3 costs spiked at 2 AM"
# "Savings Plan could save $120/month"
```

### 6. **AI formats report** for humans
```markdown
# AWS FinOps Report - 2026-03-23 08:00 UTC

## 🔴 Action Required
- Budget "prod-monthly" at 92% ($920/$1000)
- Unattached EBS volume: vol-abc costing $4.20/month

## 📊 Current Spend
- EC2: $420 (42%)
- S3: $180 (18%)
- RDS: $150 (15%)

## 💡 Optimization Opportunities
- Savings Plan: Save $120/month (20% reduction)
- Rightsize t3.xlarge → t3.large: Save $45/month
```

## Why This is Better Than a Simple Script

| Simple Script | Agentic AI |
|---------------|------------|
| Runs same steps every time | Adapts based on data findings |
| Can't answer questions | You can ask "Why are EC2 costs up?" |
| Brittle error handling | Retries, fallbacks, graceful degradation |
| Static output format | Tailors reports to what's important |
| No learning | Improves over time (future enhancement) |

## Cost Efficiency: DeepSeek v3.2

The agent uses **DeepSeek v3.2** instead of expensive models:
- **Cost**: $0.14 per 1M input tokens (vs Claude's $3.00)
- **Performance**: Still excellent at tool calling and analysis
- **Savings**: ~90% cheaper than Claude/GPT-4

**Monthly cost breakdown:**
- DeepSeek API: ~$5-10 (50 reports/day)
- AWS infrastructure: ~$5-10
- **Total**: ~$15-20/month for automated FinOps

## Extensibility: The Tool System

Want to add new capabilities? Just add a tool:

```python
# 1. Create tool in tools/
def get_rds_recommendations():
    """Get RDS optimization recommendations"""
    # Call AWS APIs
    return json.dumps(recommendations)

# 2. Add to tools/__init__.py
__all__ = [..., "get_rds_recommendations"]

# 3. AI automatically knows how to use it
# User: "How can I optimize my databases?"
# AI: "I'll check RDS recommendations" → calls get_rds_recommendations()
```

## The .kiro Folder: Making It Maintainable

The `.kiro` folder ensures **anyone** (or any AI assistant) can work on this project:

### **Steering Files** → Project Context
- What this project does
- Why we use DeepSeek
- How to deploy
- Common issues & fixes

### **Skills Files** → Implementation Patterns
- How tools should be structured
- Terraform deployment checklist
- DeepSeek integration examples

**Result**: Kiro (or any future maintainer) has all the context needed to:
- Fix bugs
- Add features
- Deploy updates
- Optimize costs

## Try It Yourself

### Local Testing:
```bash
python agent.py --query "What are my top 3 services this month?"
```

### See the AI in Action:
```python
# Watch the AI think through the problem
agent = build_agent()
result = agent("Find cost anomalies and optimization opportunities")
# AI will:
# 1. Get costs
# 2. Check anomalies  
# 3. Find savings opportunities
# 4. Generate recommendations
```

## Summary

This isn't just automation - it's **intelligent automation**:
- **AI as orchestrator** not just executor
- **Adapts** to data and context
- **Cost-optimized** with DeepSeek
- **Maintainable** via .kiro documentation
- **Scalable** serverless architecture

The result: **Enterprise-grade FinOps for $15/month** instead of $15,000/month for a human analyst.