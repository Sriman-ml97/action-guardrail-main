# Serverless AWS Lambda Deployment using Terraform

This directory contains the Terraform configuration to deploy the FastAPI backend serverlessly to AWS Lambda as a Docker container, running behind an HTTP API Gateway.

---

## Architecture Overview

```
┌──────────────┐      ┌───────────────┐      ┌────────────────┐      ┌──────────────┐
│  Client /    │ ───▶ │ API Gateway   │ ───▶ │ AWS Lambda     │ ───▶ │ PostgreSQL   │
│  Frontend    │      │ (HTTP API)    │      │ (FastAPI app)  │      │ (RDS / Cloud)│
└──────────────┘      └───────────────┘      └────────────────┘      └──────────────┘
```

- **ECR Repository:** Hosts the Lambda-compatible backend Docker image.
- **AWS Lambda:** Ephemeral serverless runtime wrapping the application via the `Mangum` ASGI adapter.
- **API Gateway v2:** Exposes a public API Gateway endpoints routing requests directly to Lambda.

---

## Deployment Steps

### 1. Build and Push the ECR Image

Since the Lambda function runs from a Docker container, you must build and push the container image to Amazon ECR first.

1.  **Initialize Terraform to create the ECR repository:**
    ```bash
    cd deploy
    terraform init
    terraform apply -target=aws_ecr_repository.backend
    ```

2.  **Retrieve the ECR repository URL from Terraform outputs:**
    ```bash
    export ECR_URL=$(terraform output -raw ecr_repository_url)
    ```

3.  **Authenticate Docker with your AWS Registry:**
    Ensure you have configured your local AWS CLI credentials, then run:
    ```bash
    aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin $ECR_URL
    ```
    *(Note: Replace `us-east-1` with your target region if different).*

4.  **Build and tag the Lambda-compatible container image:**
    Build using the dedicated Lambda-compatible Dockerfile:
    ```bash
    cd ..
    docker build -t action-guardrail-backend:latest -f Dockerfile.backend --target builder .
    # Build actual runner image using Lambda base
    docker build -t action-guardrail-backend:latest -f Dockerfile.backend .
    ```

5.  **Tag and push the image to ECR:**
    ```bash
    docker tag action-guardrail-backend:latest $ECR_URL:latest
    docker push $ECR_URL:latest
    ```

---

### 2. Apply Terraform to Deploy the Stack

1.  **Create a `terraform.tfvars` file inside the `deploy/` directory:**
    Configure your environment variables and database links:
    ```hcl
    aws_region   = "us-east-1"
    app_env      = "production"
    database_url = "postgresql://your_db_user:your_db_password@your_rds_endpoint:5432/your_database"
    jwt_secret   = "your_secure_random_signing_key_here"

    # Optional Keys
    openai_api_key    = "sk-..."
    groq_api_key      = "gsk_..."
    anthropic_api_key = "sk-ant-..."
    ```

2.  **Run Terraform apply to deploy Lambda and API Gateway:**
    ```bash
    cd deploy
    terraform apply
    ```

3.  **Retrieve your Live Endpoint URL:**
    Once complete, Terraform will output the gateway invocation link:
    ```bash
    terraform output api_endpoint
    ```

---

## Database Migrations in Production

Because AWS Lambda is a serverless, ephemeral runtime, **you should not run database migrations automatically on application startup**. 

Before running `terraform apply`, run migrations manually from your local machine:
```bash
# Set your production database URL on your host environment
export DATABASE_URL="postgresql://your_db_user:your_db_password@your_rds_endpoint:5432/your_database"

# Execute Alembic migration upgrade
uv run alembic upgrade head
```
