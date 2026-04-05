"""
Reporting tools — generate cost summaries and send notifications.
"""
from __future__ import annotations

import json
from datetime import date
from config import get_sns_client, SNS_TOPIC_ARN, SLACK_WEBHOOK_URL

try:
    import urllib.request
except ImportError:
    pass


def generate_cost_summary_report(cost_data: str, forecast_data: str, anomaly_data: str) -> str:
    """
    Combine cost, forecast, and anomaly data into a human-readable markdown report.
    Pass the JSON strings returned by the other tools.
    """
    costs = json.loads(cost_data) if isinstance(cost_data, str) else cost_data
    forecast = json.loads(forecast_data) if isinstance(forecast_data, str) else forecast_data
    anomalies = json.loads(anomaly_data) if isinstance(anomaly_data, str) else anomaly_data

    today = date.today().isoformat()
    lines = [
        f"# AWS FinOps Report — {today}",
        "",
        "## Current Month Spend (Top 10 Services)",
    ]

    services = costs.get("costs_by_service", [])[:10]
    total = sum(s["cost"] for s in services)
    for s in services:
        pct = (s["cost"] / total * 100) if total > 0 else 0
        lines.append(f"- {s['service']}: ${s['cost']:.2f} ({pct:.1f}%)")

    lines += [
        "",
        f"**Total (top 10): ${total:.2f}**",
        "",
        "## 30-Day Forecast",
        f"- Predicted spend: **${forecast.get('predicted_total_usd', 'N/A')}**",
        "",
        "## Anomalies Detected",
    ]

    anomaly_list = anomalies.get("anomalies", [])
    if anomaly_list:
        for a in anomaly_list:
            lines.append(
                f"- {a['service']} ({a['region']}): "
                f"${a['actual_spend_usd']} actual vs ${a['expected_spend_usd']} expected "
                f"(+${a['total_impact_usd']})"
            )
    else:
        lines.append("- No anomalies detected.")

    report = "\n".join(lines)
    return report


def send_sns_alert(message: str, subject: str = "AWS FinOps Alert", topic_arn: str = "") -> str:
    """
    Send a cost alert via AWS SNS. Uses SNS_TOPIC_ARN from config if topic_arn not provided.
    """
    arn = topic_arn or SNS_TOPIC_ARN
    if not arn:
        return json.dumps({"status": "skipped", "reason": "No SNS_TOPIC_ARN configured"})

    sns = get_sns_client()
    try:
        resp = sns.publish(TopicArn=arn, Message=message, Subject=subject)
        return json.dumps({"status": "sent", "message_id": resp["MessageId"]})
    except Exception as e:
        return json.dumps({"status": "error", "error": str(e)})


def send_slack_notification(message: str, webhook_url: str = "") -> str:
    """
    Send a cost alert to a Slack channel via incoming webhook.
    Uses SLACK_WEBHOOK_URL from config if webhook_url not provided.
    """
    url = webhook_url or SLACK_WEBHOOK_URL
    if not url:
        return json.dumps({"status": "skipped", "reason": "No SLACK_WEBHOOK_URL configured"})

    payload = json.dumps({"text": message}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.dumps({"status": "sent", "http_status": resp.status})
    except Exception as e:
        return json.dumps({"status": "error", "error": str(e)})
