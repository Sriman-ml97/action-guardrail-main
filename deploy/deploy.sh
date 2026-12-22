#!/usr/bin/env bash
set -e

# Change directory to deploy/
cd "$(dirname "$0")"

# Use local standalone binaries
export PATH="$(pwd)/bin:$PATH"

echo "=================================================="
echo "🚀 Starting Serverless AWS Lambda Deployment"
echo "=================================================="

# Check if AWS CLI is authenticated
if ! aws sts get-caller-identity &> /dev/null; then
  echo "❌ Error: AWS CLI is not authenticated or credentials are invalid."
  exit 1
fi

# Ensure docker is running
if ! docker info &> /dev/null; then
  echo "❌ Error: Docker daemon is not running."
  exit 1
fi

# 1. Initialize Terraform
echo "1. Initializing Terraform..."
terraform init

# 2. Provision ECR Repository first
echo "2. Provisioning ECR Repository..."
terraform apply -target=aws_ecr_repository.backend -auto-approve

# 3. Retrieve ECR details
ECR_URL=$(terraform output -raw ecr_repository_url)
AWS_REGION=$(terraform state show aws_ecr_repository.backend | grep "repository_url" | cut -d'.' -f4)
if [ -z "$AWS_REGION" ]; then
  AWS_REGION="us-east-1"
fi

echo "ECR Repository: $ECR_URL"
echo "Region detected: $AWS_REGION"

# 4. Authenticate Docker with ECR
echo "3. Authenticating Docker with Amazon ECR..."
aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$ECR_URL"

# 5. Build the backend docker image
echo "4. Building Lambda-compatible Docker image..."
cd ..

# Build actual runner image using Lambda base
docker build -t action-guardrail-backend:latest -f Dockerfile.backend --build-arg MANGUM_SUPPORT=true .

# 6. Tag and Push to ECR
echo "5. Tagging and pushing Docker image to ECR..."
docker tag action-guardrail-backend:latest "$ECR_URL:latest"
docker push "$ECR_URL:latest"

# 7. Complete the rest of the Terraform deployment (Lambda, RDS DB, API Gateway, S3)
echo "6. Deploying full stack (RDS Database, Lambda, API Gateway, S3) via Terraform..."
cd deploy
terraform apply -auto-approve

# 8. Force Lambda code deployment to reload the newly pushed image
echo "7. Forcing AWS Lambda function code update to reload image..."
aws lambda update-function-code --function-name action-guardrail-backend --image-uri "$ECR_URL:latest" > /dev/null

# 9. Build and upload frontend SPA to S3
echo "8. Building React Frontend dashboard..."
API_URL=$(terraform output -raw api_endpoint)
S3_BUCKET=$(terraform output -raw frontend_bucket_name)
WEBSITE_URL=$(terraform output -raw frontend_website_endpoint)

cd ../frontend
# Compile React application using local Node/npm, passing the backend URL as an environment variable
VITE_API_URL="$API_URL" npm run build

echo "9. Syncing Frontend static files to AWS S3 Website bucket..."
# Sync dist folder contents to S3 website bucket
aws s3 sync dist/ "s3://$S3_BUCKET" --delete

echo "=================================================="
echo "🎉 Deployment Completed Successfully!"
echo "Your API Gateway Backend URL: $API_URL"
echo "Your Live Frontend Dashboard URL: $WEBSITE_URL"
echo "=================================================="
