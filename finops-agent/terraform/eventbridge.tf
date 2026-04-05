# ── EventBridge Scheduler — runs the FinOps agent every hour ─────────────────

resource "aws_scheduler_schedule" "hourly_finops" {
  name                         = "${var.project_name}-hourly"
  description                  = "Trigger FinOps agent every hour to generate cost report"
  schedule_expression          = var.schedule_expression          # "rate(1 hour)"
  schedule_expression_timezone = "UTC"

  flexible_time_window {
    # Allow up to 5 min flexibility to avoid thundering herd
    mode                      = "FLEXIBLE"
    maximum_window_in_minutes = 5
  }

  target {
    arn      = aws_lambda_function.finops_agent.arn
    role_arn = aws_iam_role.scheduler.arn

    input = jsonencode({
      source    = "eventbridge-scheduler"
      detail    = "hourly-finops-report"
    })

    retry_policy {
      maximum_retry_attempts       = 2
      maximum_event_age_in_seconds = 3600
    }
  }
}

# Allow EventBridge Scheduler to invoke Lambda
resource "aws_lambda_permission" "allow_scheduler" {
  statement_id  = "AllowEventBridgeScheduler"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.finops_agent.function_name
  principal     = "scheduler.amazonaws.com"
  source_arn    = aws_scheduler_schedule.hourly_finops.arn
}
