"""
Budget management tools — create, list, and check AWS Budgets.
"""
from __future__ import annotations

import json
from config import get_budgets_client, get_account_id, MONTHLY_BUDGET_THRESHOLD_USD


# ── Tool 1: List existing budgets ────────────────────────────────────────────

def list_budgets() -> str:
    """List all AWS Budgets and their current vs limit spend."""
    client = get_budgets_client()
    account_id = get_account_id()
    try:
        resp = client.describe_budgets(AccountId=account_id)
        budgets = []
        for b in resp.get("Budgets", []):
            calc = b.get("CalculatedSpend", {})
            budgets.append(
                {
                    "name": b["BudgetName"],
                    "type": b["BudgetType"],
                    "limit_usd": b["BudgetLimit"]["Amount"],
                    "actual_spend_usd": calc.get("ActualSpend", {}).get("Amount", "N/A"),
                    "forecasted_spend_usd": calc.get("ForecastedSpend", {}).get("Amount", "N/A"),
                    "time_unit": b["TimeUnit"],
                }
            )
        return json.dumps({"budgets": budgets, "total": len(budgets)}, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


# ── Tool 2: Create a cost budget with SNS alert ───────────────────────────────

def create_budget(
    budget_name: str,
    limit_usd: float,
    alert_threshold_pct: float = 80.0,
    sns_topic_arn: str = "",
    alert_email: str = "",
) -> str:
    """
    Create a monthly cost budget with an alert at the given threshold percentage.
    Optionally notify via SNS topic ARN or email.
    """
    client = get_budgets_client()
    account_id = get_account_id()

    subscribers = []
    if sns_topic_arn:
        subscribers.append({"SubscriptionType": "SNS", "Address": sns_topic_arn})
    if alert_email:
        subscribers.append({"SubscriptionType": "EMAIL", "Address": alert_email})

    notifications = []
    if subscribers:
        notifications.append(
            {
                "Notification": {
                    "NotificationType": "ACTUAL",
                    "ComparisonOperator": "GREATER_THAN",
                    "Threshold": alert_threshold_pct,
                    "ThresholdType": "PERCENTAGE",
                    "NotificationState": "ALARM",
                },
                "Subscribers": subscribers,
            }
        )

    try:
        params = {
            "AccountId": account_id,
            "Budget": {
                "BudgetName": budget_name,
                "BudgetLimit": {"Amount": str(limit_usd), "Unit": "USD"},
                "TimeUnit": "MONTHLY",
                "BudgetType": "COST",
            },
        }
        if notifications:
            params["NotificationsWithSubscribers"] = notifications

        client.create_budget(**params)
        return json.dumps(
            {
                "status": "created",
                "budget_name": budget_name,
                "limit_usd": limit_usd,
                "alert_at_pct": alert_threshold_pct,
                "subscribers": len(subscribers),
            },
            indent=2,
        )
    except client.exceptions.DuplicateRecordException:
        return json.dumps({"status": "already_exists", "budget_name": budget_name})
    except Exception as e:
        return json.dumps({"error": str(e)})


# ── Tool 3: Check budget status ───────────────────────────────────────────────

def check_budget_alerts() -> str:
    """
    Check all budgets and flag any that have exceeded 80% of their limit.
    Returns a list of budgets in warning or alarm state.
    """
    client = get_budgets_client()
    account_id = get_account_id()
    try:
        resp = client.describe_budgets(AccountId=account_id)
        alerts = []
        for b in resp.get("Budgets", []):
            limit = float(b["BudgetLimit"]["Amount"])
            calc = b.get("CalculatedSpend", {})
            actual_str = calc.get("ActualSpend", {}).get("Amount", "0")
            actual = float(actual_str)
            pct = (actual / limit * 100) if limit > 0 else 0

            if pct >= 80:
                alerts.append(
                    {
                        "budget_name": b["BudgetName"],
                        "limit_usd": limit,
                        "actual_spend_usd": round(actual, 2),
                        "utilization_pct": round(pct, 1),
                        "status": "ALARM" if pct >= 100 else "WARNING",
                    }
                )
        return json.dumps(
            {"alerts": alerts, "budgets_in_alert": len(alerts)}, indent=2
        )
    except Exception as e:
        return json.dumps({"error": str(e)})
