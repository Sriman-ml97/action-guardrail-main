output "ecr_repository_url" {
  value       = aws_ecr_repository.backend.repository_url
  description = "ECR repository URL to push the Lambda Docker image to"
}

output "api_endpoint" {
  value       = aws_apigatewayv2_stage.default_stage.invoke_url
  description = "HTTP API Gateway URL to invoke the serverless FastAPI backend"
}

output "lambda_arn" {
  value       = aws_lambda_function.backend.arn
  description = "ARN of the deployed Lambda function"
}

output "frontend_bucket_name" {
  value       = aws_s3_bucket.frontend.id
  description = "Name of the S3 bucket hosting the frontend SPA"
}

output "frontend_website_endpoint" {
  value       = "http://${aws_s3_bucket_website_configuration.frontend.website_endpoint}"
  description = "URL of the static React dashboard website"
}
