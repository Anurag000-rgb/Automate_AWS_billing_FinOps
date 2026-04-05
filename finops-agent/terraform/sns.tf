# ── SNS topic for FinOps reports & alerts ─────────────────────────────────────

resource "aws_sns_topic" "finops_reports" {
  name              = "${var.project_name}-reports"
  kms_master_key_id = "alias/aws/sns"
}

# Email subscription for hourly reports
resource "aws_sns_topic_subscription" "email" {
  topic_arn = aws_sns_topic.finops_reports.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

# Optional: Slack via Lambda forwarder
# If you prefer direct Slack, the agent calls send_slack_notification() directly
# using the SLACK_WEBHOOK_URL env var — no extra infra needed.

# SNS topic policy — allow Lambda and EventBridge to publish
# Simplified policy to avoid creation delays
resource "aws_sns_topic_policy" "finops_reports" {
  arn = aws_sns_topic.finops_reports.arn

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "AllowAccountAccess"
        Effect = "Allow"
        Principal = {
          AWS = "*"
        }
        Action = [
          "SNS:Publish",
          "SNS:Subscribe"
        ]
        Resource = aws_sns_topic.finops_reports.arn
        Condition = {
          StringEquals = {
            "AWS:SourceOwner" = data.aws_caller_identity.current.account_id
          }
        }
      }
    ]
  })
}
