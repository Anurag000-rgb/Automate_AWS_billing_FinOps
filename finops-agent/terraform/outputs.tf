output "lambda_function_name" {
  description = "FinOps agent Lambda function name"
  value       = aws_lambda_function.finops_agent.function_name
}

output "lambda_function_arn" {
  description = "FinOps agent Lambda function ARN"
  value       = aws_lambda_function.finops_agent.arn
}

output "sns_topic_arn" {
  description = "SNS topic ARN for FinOps reports"
  value       = aws_sns_topic.finops_reports.arn
}

output "s3_reports_bucket" {
  description = "S3 bucket where hourly reports are stored"
  value       = aws_s3_bucket.reports.bucket
}

output "s3_reports_bucket_arn" {
  description = "S3 bucket ARN"
  value       = aws_s3_bucket.reports.arn
}

output "scheduler_arn" {
  description = "EventBridge Scheduler ARN"
  value       = aws_scheduler_schedule.hourly_finops.arn
}

output "cloudwatch_log_group" {
  description = "CloudWatch log group for Lambda logs"
  value       = aws_cloudwatch_log_group.lambda_logs.name
}

output "report_s3_prefix" {
  description = "S3 prefix pattern for stored reports"
  value       = "s3://${aws_s3_bucket.reports.bucket}/finops-reports/YYYY-MM/YYYY-MM-DDTHH:MM:SSZ.md"
}
