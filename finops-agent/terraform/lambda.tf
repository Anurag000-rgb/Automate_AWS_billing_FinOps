# ── S3 bucket for Lambda artifacts (layer + code zip) ────────────────────────
# Layer zips >50MB must go via S3 — direct upload limit is 50MB unzipped / 70MB zipped

resource "aws_s3_bucket" "lambda_artifacts" {
  bucket = "${var.project_name}-artifacts-${data.aws_caller_identity.current.account_id}"
}

resource "aws_s3_bucket_server_side_encryption_configuration" "artifacts" {
  bucket = aws_s3_bucket.lambda_artifacts.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "artifacts" {
  bucket                  = aws_s3_bucket.lambda_artifacts.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# ── Slim the layer before zipping — strip tests, __pycache__, *.dist-info ─────

resource "null_resource" "slim_layer" {
  triggers = {
    # Re-run whenever layer contents change
    layer_hash = filemd5("${path.module}/../dist/layer/python/boto3/__init__.py")
  }

  provisioner "local-exec" {
    command = <<-EOT
      find ${path.module}/../dist/layer/python -type d -name "tests"       -exec rm -rf {} + 2>/dev/null || true
      find ${path.module}/../dist/layer/python -type d -name "test"        -exec rm -rf {} + 2>/dev/null || true
      find ${path.module}/../dist/layer/python -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
      find ${path.module}/../dist/layer/python -type d -name "*.dist-info" -exec rm -rf {} + 2>/dev/null || true
      find ${path.module}/../dist/layer/python -type d -name "*.egg-info"  -exec rm -rf {} + 2>/dev/null || true
      find ${path.module}/../dist/layer/python -name "*.pyc" -delete 2>/dev/null || true
      # Remove heavy unused packages not needed at runtime
      rm -rf ${path.module}/../dist/layer/python/pandas
      rm -rf ${path.module}/../dist/layer/python/numpy
      rm -rf ${path.module}/../dist/layer/python/uvicorn
      rm -rf ${path.module}/../dist/layer/python/starlette
      rm -rf ${path.module}/../dist/layer/python/watchdog
    EOT
  }
}

# ── Zip the slimmed layer ─────────────────────────────────────────────────────

data "archive_file" "deps_layer_zip" {
  type        = "zip"
  output_path = "${path.module}/../dist/finops_deps_layer.zip"
  source_dir  = "${path.module}/../dist/layer"

  depends_on = [null_resource.slim_layer]
}

# ── Upload layer zip to S3 (bypasses the 70MB direct-upload limit) ────────────

resource "aws_s3_object" "layer_zip" {
  bucket = aws_s3_bucket.lambda_artifacts.bucket
  key    = "layers/finops_deps_layer.zip"
  source = data.archive_file.deps_layer_zip.output_path
  etag   = data.archive_file.deps_layer_zip.output_md5

  depends_on = [
    aws_s3_bucket.lambda_artifacts,
    data.archive_file.deps_layer_zip,
  ]
}

resource "aws_lambda_layer_version" "deps" {
  layer_name               = "${var.project_name}-deps"
  s3_bucket                = aws_s3_bucket.lambda_artifacts.bucket
  s3_key                   = aws_s3_object.layer_zip.key
  source_code_hash         = data.archive_file.deps_layer_zip.output_base64sha256
  compatible_runtimes      = ["python3.12"]
  compatible_architectures = ["x86_64"]
  description              = "FinOps agent Python dependencies"

  depends_on = [aws_s3_object.layer_zip]
}

# ── Package Lambda source code ────────────────────────────────────────────────

data "archive_file" "lambda_zip" {
  type        = "zip"
  output_path = "${path.module}/../dist/finops_agent.zip"
  source_dir  = "${path.module}/../lambda"
}

resource "aws_s3_object" "lambda_zip" {
  bucket = aws_s3_bucket.lambda_artifacts.bucket
  key    = "functions/finops_agent.zip"
  source = data.archive_file.lambda_zip.output_path
  etag   = data.archive_file.lambda_zip.output_md5

  depends_on = [aws_s3_bucket.lambda_artifacts]
}

# ── Lambda function ───────────────────────────────────────────────────────────

resource "aws_lambda_function" "finops_agent" {
  function_name    = var.project_name
  description      = "Hourly AWS FinOps report agent powered by Amazon Bedrock"
  role             = aws_iam_role.lambda_exec.arn
  runtime          = "python3.12"
  handler          = "handler.lambda_handler"
  s3_bucket        = aws_s3_bucket.lambda_artifacts.bucket
  s3_key           = aws_s3_object.lambda_zip.key
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256
  timeout          = var.lambda_timeout_seconds
  memory_size      = var.lambda_memory_mb
  architectures    = ["x86_64"]
  layers           = [aws_lambda_layer_version.deps.arn]

  environment {
    variables = {
      BEDROCK_MODEL_ID             = var.bedrock_model_id
      DEEPSEEK_API_KEY             = var.deepseek_api_key
      SNS_TOPIC_ARN                = aws_sns_topic.finops_reports.arn
      SLACK_WEBHOOK_URL            = var.slack_webhook_url
      REPORT_S3_BUCKET             = aws_s3_bucket.reports.bucket
      AWS_DEFAULT_REGION           = var.aws_region
      MONTHLY_BUDGET_THRESHOLD_USD = tostring(var.monthly_budget_threshold_usd)
      ANOMALY_THRESHOLD_PERCENT    = tostring(var.anomaly_threshold_percent)
    }
  }

  depends_on = [
    aws_iam_role_policy_attachment.lambda_basic,
    aws_iam_role_policy.finops_policy,
    aws_cloudwatch_log_group.lambda_logs,
    aws_s3_object.lambda_zip,
  ]
}

# ── CloudWatch Logs ───────────────────────────────────────────────────────────

resource "aws_cloudwatch_log_group" "lambda_logs" {
  name              = "/aws/lambda/${var.project_name}"
  retention_in_days = 30
}

# ── CloudWatch alarm: Lambda errors ──────────────────────────────────────────

resource "aws_cloudwatch_metric_alarm" "lambda_errors" {
  alarm_name          = "${var.project_name}-lambda-errors"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "Errors"
  namespace           = "AWS/Lambda"
  period              = 3600
  statistic           = "Sum"
  threshold           = 0
  alarm_description   = "FinOps agent Lambda function errored"
  alarm_actions       = [aws_sns_topic.finops_reports.arn]

  dimensions = {
    FunctionName = aws_lambda_function.finops_agent.function_name
  }
}
