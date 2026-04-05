variable "aws_region" {
  description = "AWS region to deploy resources"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Deployment environment (dev, staging, prod)"
  type        = string
  default     = "prod"
}

variable "project_name" {
  description = "Project name prefix for all resources"
  type        = string
  default     = "finops-agent"
}

variable "bedrock_model_id" {
  description = "Amazon Bedrock model ID for the FinOps agent"
  type        = string
  default     = "us.amazon.nova-pro-v1:0"
}

variable "alert_email" {
  description = "Email address to receive hourly FinOps reports"
  type        = string
}

variable "slack_webhook_url" {
  description = "Slack incoming webhook URL for notifications (optional)"
  type        = string
  default     = ""
  sensitive   = true
}

variable "deepseek_api_key" {
  description = "DeepSeek API key for lower-cost AI inference (optional)"
  type        = string
  default     = ""
  sensitive   = true
}

variable "monthly_budget_threshold_usd" {
  description = "Monthly budget threshold in USD for alerts"
  type        = number
  default     = 1000
}

variable "anomaly_threshold_percent" {
  description = "Cost anomaly threshold percentage to trigger alerts"
  type        = number
  default     = 20
}

variable "lambda_timeout_seconds" {
  description = "Lambda function timeout — agent needs time to call multiple APIs"
  type        = number
  default     = 600  # 10 minutes
}

variable "lambda_memory_mb" {
  description = "Lambda memory in MB"
  type        = number
  default     = 512
}

variable "report_retention_days" {
  description = "Days to retain FinOps reports in S3"
  type        = number
  default     = 90
}

variable "schedule_expression" {
  description = "EventBridge schedule expression for report frequency"
  type        = string
  default     = "rate(1 hour)"
}
