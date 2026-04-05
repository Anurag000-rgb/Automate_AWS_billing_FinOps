# FinOps Tool Implementation Skill

## Tool Categories

### 1. Cost Explorer Tools (`tools/cost_explorer.py`)
- `get_cost_by_service()` — Top N services for date range
- `get_cost_forecast()` — ML-based 30/60/90 day forecast
- `detect_cost_anomalies()` — AWS Cost Anomaly Detection integration
- `get_cost_by_tag()` — Breakdown by Environment, Team, Project tags
- `get_month_over_month_comparison()` — % change analysis

**Key patterns:**
- Always use `us-east-1` for Cost Explorer client
- Filter zero-cost services to reduce noise
- Sort descending by cost for readability
- Return JSON with consistent structure: `{"period": {...}, "data": [...]}`

### 2. Optimization Tools (`tools/optimizer.py`)
- `get_savings_plans_recommendations()` — Compute SP purchase advice
- `get_reserved_instance_recommendations()` — EC2/RDS RI recommendations
- `get_rightsizing_recommendations()` — Over-provisioned EC2 instances
- `scan_idle_resources()` — Unattached EBS, unused EIPs, stopped instances

**Implementation notes:**
- Use `THIRTY_DAYS` lookback for recommendations
- Filter to top 10 results to keep reports concise
- Include estimated monthly savings in USD
- Flag "TERMINATE" recommendations for idle resources

### 3. Budget Tools (`tools/budgets.py`)
- `list_budgets()` — Show all budgets with current vs limit
- `create_budget()` — Create monthly cost budget with alerts
- `check_budget_alerts()` — Flag budgets >80% utilization

**Best practices:**
- Use `MONTHLY` time unit for consistency
- Set alert threshold at 80% (warning) and 100% (alarm)
- Support both SNS and email notifications
- Handle `DuplicateRecordException` gracefully

### 4. Reporting Tools (`tools/reporter.py`)
- `generate_cost_summary_report()` — Combine data into markdown
- `send_sns_alert()` — Publish to SNS topic
- `send_slack_notification()` — Webhook to Slack channel

**Report structure:**
```
# AWS FinOps Report — YYYY-MM-DD
## Current Month Spend (Top 10)
- Service: $X (Y%)
## 30-Day Forecast
- Predicted: $Z
## Anomalies Detected
- Service (Region): $A actual vs $B expected
## Optimization Opportunities
- Savings Plans: $C monthly savings
- Idle resources: D found
## Budget Status
- Budget X: $E/$F (G%)
```

## Tool Calling Patterns for Agent

### Single Query
```python
# Agent receives: "What are my top 5 services this month?"
result = agent("Get current month costs by service, return top 5")
```

### Multi-Step Analysis
```python
# Agent workflow for full report:
1. costs = get_cost_by_service()
2. forecast = get_cost_forecast(days=30)
3. anomalies = detect_cost_anomalies(lookback_days=7)
4. savings = get_savings_plans_recommendations()
5. idle = scan_idle_resources()
6. budgets = check_budget_alerts()
7. report = generate_cost_summary_report(costs, forecast, anomalies)
8. send_sns_alert(report)
```

### Error Handling
```python
try:
    data = get_cost_by_service(start, end)
except Exception as e:
    return json.dumps({"error": str(e), "note": "Check Cost Explorer permissions"})
```

## Testing Tools Locally
```bash
# In Python shell
from tools.cost_explorer import get_cost_by_service
print(get_cost_by_service(start="2025-01-01", end="2025-01-31"))

# With agent
python agent.py --query "Find idle resources"
```

## Adding New Tools
1. Add function to appropriate `tools/*.py` file
2. Update `tools/__init__.py` exports
3. Add to `ALL_TOOLS` list in `agent.py` and `lambda/handler.py`
4. Test locally: `python -c "from tools.new_tool import new_func; print(new_func())"`
5. Rebuild layer: `./scripts/package.sh`
6. Redeploy: `cd terraform && terraform apply -target=aws_lambda_function.finops_agent`