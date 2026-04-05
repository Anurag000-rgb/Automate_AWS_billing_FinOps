# Agentic AI Architecture in FinOps Project

## How Agentic AI Works in This Project

### Core Concept: AI as an Orchestrator
The FinOps agent uses AI not just as a chatbot, but as an **intelligent orchestrator** that:
1. **Understands** natural language queries about AWS costs
2. **Plans** which tools to call and in what sequence
3. **Executes** API calls to AWS services
4. **Analyzes** results to generate insights
5. **Reports** findings in human-readable format

### Architecture Layers

```
┌─────────────────────────────────────────────────────────────┐
│                    User / EventBridge                       │
│                    "Generate hourly report"                 │
└───────────────────────────┬─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│                    Agentic AI Layer                         │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  DeepSeek v3.2 / Bedrock                            │    │
│  │  • Understands intent                               │    │
│  │  • Plans tool sequence                              │    │
│  │  • Calls tools with correct parameters              │    │
│  └─────────────────────────────────────────────────────┘    │
└───────────────────────────┬─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│                    Tool Layer (skills/)                     │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐            │
│  │ Cost    │ │Optimize │ │Budgets  │ │Report   │            │
│  │ Explorer│ │         │ │         │ │         │            │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘            │
└───────────────────────────┬─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│                    AWS API Layer                            │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐            │
│  │Cost     │ │EC2      │ │Budgets  │ │S3/SNS   │            │
│  │Explorer │ │         │ │         │ │         │            │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘            │
└─────────────────────────────────────────────────────────────┘
```

## How Kiro Uses Skills & Steering Folders

### 1. **Steering Folder** (`/.kiro/steering/`)
**Purpose**: Always-included context that guides Kiro's behavior

```
finops-agentic-ai.md              → Project overview, architecture, workflow
deepseek-v3-2-cost-optimization.md → Why use DeepSeek, cost comparison, integration
kiro-instructions.md              → Direct commands for Kiro when working on project
```

**How it works**:
- When you ask Kiro about the project, it automatically reads these files
- Provides consistent understanding of project goals and constraints
- Ensures Kiro follows best practices (cost optimization, security, etc.)

**Example**: When you say "fix the layer size issue", Kiro knows:
- From `finops-agentic-ai.md`: Layer >70MB needs S3-backed upload
- From `terraform-deployment-checklist.md`: Exact error and fix
- From `kiro-instructions.md`: How to test and redeploy

### 2. **Skills Folder** (`/.kiro/skills/`)
**Purpose**: Implementation patterns and reusable knowledge

```
finops-tool-implementation.md     → How tools work, calling patterns, error handling
terraform-deployment-checklist.md → Step-by-step deployment with troubleshooting
deepseek-integration-example.py   → Working code for DeepSeek integration
```

**How it works**:
- When Kiro needs to implement something, it references these patterns
- Provides concrete examples and best practices
- Reduces errors by following proven approaches

**Example**: When adding a new tool:
1. Kiro checks `finops-tool-implementation.md` for structure patterns
2. Follows the "Adding New Tools" section
3. Uses error handling patterns from examples
4. Updates `__init__.py` and `ALL_TOOLS` as shown

## Agentic Workflow Example

### Scenario: "Generate hourly report"

**Step 1 — AI Planning** (Agent decides what to do)
```
User: "Generate hourly report"
AI thinks: "I need to:
1. Get current month costs
2. Get 30-day forecast  
3. Check for anomalies
4. Find optimization opportunities
5. Check budget alerts
6. Generate markdown report
7. Send to SNS"
```

**Step 2 — Tool Execution** (AI calls tools in sequence)
```python
# AI calls tools with correct parameters
costs = get_cost_by_service(start=first_of_month(), end=today())
forecast = get_cost_forecast(days=30)
anomalies = detect_cost_anomalies(lookback_days=7)
savings = get_savings_plans_recommendations()
idle = scan_idle_resources()
budgets = check_budget_alerts()
```

**Step 3 — Analysis & Reporting** (AI synthesizes results)
```python
# AI analyzes tool outputs
report = generate_cost_summary_report(costs, forecast, anomalies)
# AI decides if alerts needed
if anomalies or budgets["alerts"]:
    send_sns_alert(report)
```

**Step 4 — Storage** (AI stores for history)
```python
# AI stores report in S3
s3.put_object(Bucket=REPORT_BUCKET, Key=f"reports/{timestamp}.md", Body=report)
```

## Why This is Agentic (Not Just Automated)

| Traditional Automation | Agentic AI in This Project |
|------------------------|----------------------------|
| Fixed script runs same steps every time | AI decides which tools to call based on context |
| Can't handle unexpected data | AI analyzes results and adapts reporting |
| No natural language interface | Users can ask "What's my biggest cost driver?" |
| Brittle error handling | AI can retry, skip, or use alternative tools |
| Static reports | AI tailors reports based on findings |

## Key Agentic Capabilities

### 1. **Tool Calling with Reasoning**
```python
# Not just: call_tool("get_cost")
# But: "Based on user asking about anomalies, I should:
#      1. Get costs to establish baseline
#      2. Check anomaly detection
#      3. If anomalies found, get detailed breakdown"
```

### 2. **Multi-Step Planning**
```python
# AI plans sequence:
plan = [
    ("get_cost_by_service", {"granularity": "MONTHLY"}),
    ("get_cost_forecast", {"days": 30}),
    ("detect_cost_anomalies", {"lookback_days": 7}),
    # Only if anomalies found:
    ("get_cost_by_tag", {"tag_key": "Environment"}),
]
```

### 3. **Context-Aware Execution**
```python
# AI considers:
# - Time of month (beginning vs end affects forecast accuracy)
# - Previous reports (compare to last hour's data)
# - Budget status (if near limit, emphasize alerts)
# - Cost trends (rising/falling changes recommendations)
```

### 4. **Adaptive Error Handling**
```python
try:
    data = get_cost_by_service()
except CostExplorerError:
    # AI decides: fall back to alternative
    data = get_cost_from_s3_last_report()
    report_note = "Using cached data due to API issue"
```

## Integration with Kiro's Capabilities

### When You Work with Kiro:
1. **Kiro reads steering files** → Understands project context
2. **Kiro references skills** → Knows implementation patterns
3. **Kiro helps you** → Modifies code, tests, deploys
4. **Kiro learns** → Updates skills/steering with new patterns

### Example Interaction:
```
You: "The agent is timing out after 5 minutes"
Kiro: (checks terraform-deployment-checklist.md)
      "Increase lambda_timeout_seconds to 900 in terraform.tfvars"
      (knows from kiro-instructions.md to test locally first)
      
You: "Add a new tool for RDS recommendations"
Kiro: (checks finops-tool-implementation.md)
      "Follow the pattern in optimizer.py"
      "Add to tools/__init__.py and ALL_TOOLS"
      "Test with python agent.py --query 'RDS recommendations'"
```

## Cost of Agentic AI vs Traditional

| Approach | Monthly Cost | Flexibility |
|----------|--------------|-------------|
| **Agentic AI (DeepSeek)** | ~$5-10 | High - adapts to new queries |
| **Agentic AI (Bedrock)** | ~$50-100 | High - adapts to new queries |
| **Fixed Lambda Script** | ~$5 | None - only does predefined tasks |
| **Manual Analysis** | ~$500+ (human time) | High but expensive |

## Evolution Path

### Phase 1: Current (Basic Agentic)
- AI orchestrates predefined tools
- Hourly scheduled reports
- Email/S3 output

### Phase 2: Enhanced (Adaptive Agentic)
- AI learns from past reports
- Proactive anomaly alerts
- Multi-account support
- Predictive optimization

### Phase 3: Advanced (Autonomous Agentic)
- AI negotiates with AWS support for credits
- Auto-implements optimization recommendations
- Real-time cost control
- Cross-cloud (AWS + Azure + GCP) analysis

## Summary

This project implements **practical agentic AI**:
- **AI as orchestrator** not just chatbot
- **Cost-optimized** with DeepSeek v3.2
- **Serverless infrastructure** for scalability
- **Steering/skills system** for maintainability
- **Real business value** - automated FinOps at ~$15/month

The `.kiro` folder ensures Kiro understands and can effectively work on this agentic system, making it maintainable and extensible over time.
