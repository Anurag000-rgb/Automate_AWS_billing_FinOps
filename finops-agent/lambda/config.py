"""
Lambda-compatible config — reads from environment variables only (no dotenv).
This file is copied into the Lambda package by scripts/package.sh.
"""
import os
import boto3

# Cost Explorer API endpoint - trying ap-south-1 per user request
# Note: AWS Cost Explorer is typically a global service accessed via us-east-1
CE_REGION      = "ap-south-1"
DEFAULT_REGION = os.environ.get("AWS_REGION", "ap-south-1")

BEDROCK_MODEL_ID             = os.environ.get("BEDROCK_MODEL_ID", "us.amazon.nova-pro-v1:0")
SLACK_WEBHOOK_URL            = os.environ.get("SLACK_WEBHOOK_URL", "")
ALERT_EMAIL                  = os.environ.get("ALERT_EMAIL", "")
SNS_TOPIC_ARN                = os.environ.get("SNS_TOPIC_ARN", "")
MONTHLY_BUDGET_THRESHOLD_USD = float(os.environ.get("MONTHLY_BUDGET_THRESHOLD_USD", "1000"))
ANOMALY_THRESHOLD_PERCENT    = float(os.environ.get("ANOMALY_THRESHOLD_PERCENT", "20"))


def get_boto3_session() -> boto3.Session:
    # In Lambda, credentials come from the execution role — no keys needed
    return boto3.Session(region_name=DEFAULT_REGION)


def get_ce_client():
    return get_boto3_session().client("ce", region_name=CE_REGION)


def get_budgets_client():
    return get_boto3_session().client("budgets", region_name=CE_REGION)


def get_sns_client():
    return get_boto3_session().client("sns", region_name=DEFAULT_REGION)


def get_account_id() -> str:
    return get_boto3_session().client("sts").get_caller_identity()["Account"]
