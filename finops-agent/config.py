import os
import boto3
from dotenv import load_dotenv

load_dotenv()

# AWS region — Cost Explorer trying ap-south-1 per user request
CE_REGION = "ap-south-1"
DEFAULT_REGION = os.getenv("AWS_DEFAULT_REGION", "ap-south-1")

# Bedrock model for the agent
BEDROCK_MODEL_ID = os.getenv(
    "BEDROCK_MODEL_ID", "us.amazon.nova-pro-v1:0"
)

# Notification config (optional)
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")
ALERT_EMAIL = os.getenv("ALERT_EMAIL", "")
SNS_TOPIC_ARN = os.getenv("SNS_TOPIC_ARN", "")

# Cost thresholds
MONTHLY_BUDGET_THRESHOLD_USD = float(
    os.getenv("MONTHLY_BUDGET_THRESHOLD_USD", "1000")
)
ANOMALY_THRESHOLD_PERCENT = float(
    os.getenv("ANOMALY_THRESHOLD_PERCENT", "20")
)


def get_boto3_session() -> boto3.Session:
    """Return a boto3 session, respecting env-based credentials."""
    return boto3.Session(
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
        aws_session_token=os.getenv("AWS_SESSION_TOKEN"),
        region_name=DEFAULT_REGION,
    )


def get_ce_client():
    return get_boto3_session().client("ce", region_name=CE_REGION)


def get_budgets_client():
    return get_boto3_session().client("budgets", region_name=CE_REGION)


def get_sns_client():
    return get_boto3_session().client("sns", region_name=DEFAULT_REGION)


def get_account_id() -> str:
    sts = get_boto3_session().client("sts")
    return sts.get_caller_identity()["Account"]
