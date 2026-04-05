# expose all tool functions for the agent
from tools.cost_explorer import (
    get_cost_by_service,
    get_cost_forecast,
    detect_cost_anomalies,
    get_cost_by_tag,
    get_month_over_month_comparison,
)
from tools.optimizer import (
    get_savings_plans_recommendations,
    get_reserved_instance_recommendations,
    get_rightsizing_recommendations,
    scan_idle_resources,
)
from tools.budgets import (
    list_budgets,
    create_budget,
    check_budget_alerts,
)
from tools.reporter import (
    generate_cost_summary_report,
    send_sns_alert,
    send_slack_notification,
)

__all__ = [
    "get_cost_by_service",
    "get_cost_forecast",
    "detect_cost_anomalies",
    "get_cost_by_tag",
    "get_month_over_month_comparison",
    "get_savings_plans_recommendations",
    "get_reserved_instance_recommendations",
    "get_rightsizing_recommendations",
    "scan_idle_resources",
    "list_budgets",
    "create_budget",
    "check_budget_alerts",
    "generate_cost_summary_report",
    "send_sns_alert",
    "send_slack_notification",
]
