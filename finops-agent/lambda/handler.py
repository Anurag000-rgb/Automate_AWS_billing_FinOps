"""
Lambda handler for hourly FinOps report.
Triggered by EventBridge Scheduler every hour.
Runs the full FinOps agent, stores report in S3, and publishes to SNS.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone

# Lambda layers unzip to /opt/python — ensure tools are importable
sys.path.insert(0, "/opt/python")
sys.path.insert(0, os.path.dirname(__file__))

import boto3
from strands import Agent
from strands.models import OpenAIModel, BedrockModel

from tools.cost_explorer import (
    get_cost_by_service,
    get_cost_forecast,
    detect_cost_anomalies,
    get_cost_by_tag,
    get_month_over_month_comparison,
)
from tools.optimizer import (
    get_savings_plans_recommendations,
    get_rightsizing_recommendations,
    scan_idle_resources,
)
from tools.budgets import list_budgets, check_budget_alerts
from tools.reporter import generate_cost_summary_report, send_sns_alert, send_slack_notification

# ── Config from environment variables (set by Terraform) ─────────────────────
BEDROCK_MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "us.amazon.nova-pro-v1:0")
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
SNS_TOPIC_ARN    = os.environ.get("SNS_TOPIC_ARN", "")
SLACK_WEBHOOK    = os.environ.get("SLACK_WEBHOOK_URL", "")
S3_BUCKET        = os.environ.get("REPORT_S3_BUCKET", "")
AWS_REGION       = os.environ.get("AWS_DEFAULT_REGION", "us-east-1")

SYSTEM_PROMPT = """You are an expert AWS FinOps agent running an automated hourly report.
Generate a comprehensive, concise cost report. Always use tools to fetch real data.
Format the final report in clean markdown with sections for:
1. Current Month Spend Summary
2. 30-Day Forecast
3. Cost Anomalies (flag anything unusual)
4. Top Optimization Opportunities (Savings Plans, rightsizing, idle resources)
5. Budget Status
6. Key Actions Required

Be data-driven. Include dollar amounts and % changes. Keep it scannable."""

ALL_TOOLS = [
    get_cost_by_service,
    get_cost_forecast,
    detect_cost_anomalies,
    get_cost_by_tag,
    get_month_over_month_comparison,
    get_savings_plans_recommendations,
    get_rightsizing_recommendations,
    scan_idle_resources,
    list_budgets,
    check_budget_alerts,
    generate_cost_summary_report,
    send_sns_alert,
    send_slack_notification,
]

REPORT_PROMPT = """Run a full hourly FinOps report:
1. Get current month costs by service (top 10)
2. Get month-over-month comparison
3. Get 30-day cost forecast
4. Detect any cost anomalies in the last 7 days
5. Get Savings Plans recommendations
6. Scan for idle/wasted resources
7. Check all budget alert statuses
8. Generate a markdown summary report using generate_cost_summary_report
9. Send the full report via SNS alert with subject "Hourly FinOps Report"
10. If Slack webhook is configured, send a brief summary there too

Return the complete markdown report as your final response."""


def _store_report_s3(report: str, timestamp: str) -> str | None:
    """Save the markdown report to S3 for historical tracking."""
    if not S3_BUCKET:
        return None
    s3 = boto3.client("s3", region_name=AWS_REGION)
    key = f"finops-reports/{timestamp[:7]}/{timestamp}.md"  # e.g. 2026-03/2026-03-23T08:00:00Z.md
    s3.put_object(
        Bucket=S3_BUCKET,
        Key=key,
        Body=report.encode("utf-8"),
        ContentType="text/markdown",
        ServerSideEncryption="AES256",
    )
    return f"s3://{S3_BUCKET}/{key}"


def lambda_handler(event: dict, context) -> dict:
    """Main Lambda entrypoint — called by EventBridge every hour."""
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"[FinOps Agent] Starting hourly report at {timestamp}")

    try:
        # Choose model based on availability and cost
        if DEEPSEEK_API_KEY:
            print("Using DeepSeek v3.2 (lowest cost)")
            model = OpenAIModel(
                api_key=DEEPSEEK_API_KEY,
                base_url="https://api.deepseek.com/v1",
                model="deepseek-chat",
                temperature=0.1,
                max_tokens=4000
            )
        else:
            print(f"Using Amazon Bedrock: {BEDROCK_MODEL_ID}")
            model = BedrockModel(model_id=BEDROCK_MODEL_ID)
        
        agent = Agent(
            model=model,
            system_prompt=SYSTEM_PROMPT,
            tools=ALL_TOOLS,
        )

        result = agent(REPORT_PROMPT)
        report_text = str(result)

        # Store in S3
        s3_path = _store_report_s3(report_text, timestamp)
        if s3_path:
            print(f"[FinOps Agent] Report saved to {s3_path}")

        print(f"[FinOps Agent] Report completed successfully at {timestamp}")
        return {
            "statusCode": 200,
            "timestamp": timestamp,
            "s3_path": s3_path,
            "report_length": len(report_text),
        }

    except Exception as e:
        error_msg = f"FinOps Agent failed at {timestamp}: {str(e)}"
        print(f"[ERROR] {error_msg}")

        # Still try to send an error alert
        if SNS_TOPIC_ARN:
            try:
                boto3.client("sns", region_name=AWS_REGION).publish(
                    TopicArn=SNS_TOPIC_ARN,
                    Subject="FinOps Agent ERROR",
                    Message=error_msg,
                )
            except Exception:
                pass

        raise
