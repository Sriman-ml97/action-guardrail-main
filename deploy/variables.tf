variable "aws_region" {
  type        = string
  default     = "us-east-1"
  description = "AWS region for deployment"
}

variable "app_name" {
  type        = string
  default     = "action-guardrail"
  description = "Name of the application"
}

variable "ecr_repo_name" {
  type        = string
  default     = "action-guardrail-backend"
  description = "ECR repository name"
}

variable "image_tag" {
  type        = string
  default     = "latest"
  description = "Docker image tag to deploy"
}

variable "lambda_timeout" {
  type        = number
  default     = 30
  description = "Timeout for Lambda in seconds"
}

variable "lambda_memory" {
  type        = number
  default     = 1024
  description = "Memory size for Lambda function"
}

variable "log_retention_days" {
  type        = number
  default     = 7
  description = "Number of days to retain logs in CloudWatch"
}

# --- Application Environment Variables ---

variable "app_env" {
  type        = string
  default     = "production"
  description = "Application deployment environment"
}

variable "jwt_secret" {
  type        = string
  sensitive   = true
  description = "Secret key for signing JWT auth tokens"
}

variable "openai_api_key" {
  type        = string
  default     = ""
  sensitive   = true
  description = "OpenAI API Key (Optional)"
}

variable "groq_api_key" {
  type        = string
  default     = ""
  sensitive   = true
  description = "Groq API Key (Optional)"
}

variable "anthropic_api_key" {
  type        = string
  default     = ""
  sensitive   = true
  description = "Anthropic API Key (Optional)"
}

variable "rate_limit_enabled" {
  type        = string
  default     = "true"
  description = "Whether rate limiting is enabled (true/false)"
}

variable "log_level" {
  type        = string
  default     = "INFO"
  description = "Log level for the application"
}
