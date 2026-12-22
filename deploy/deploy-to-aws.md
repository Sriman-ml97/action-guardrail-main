# Deploying to AWS ECS Fargate

## Prerequisites

- AWS CLI installed and configured
- Docker
- GitHub Container Registry (or ECR) access
- Domain name (optional, for production)

## 1. Build and Push Images

```bash
# Tag with your registry
export REGISTRY=ghcr.io/your-org/action-guardrail
docker build -f Dockerfile.backend -t $REGISTRY/backend:latest .
docker build -f Dockerfile.frontend -t $REGISTRY/frontend:latest .

# Push to registry
docker push $REGISTRY/backend:latest
docker push $REGISTRY/frontend:latest
```

## 2. Set Up Infrastructure

### 2a. Create RDS PostgreSQL instance

```bash
aws rds create-db-instance \
  --db-instance-identifier guardrail-db \
  --db-instance-class db.t3.micro \
  --engine postgres \
  --master-username guardrail \
  --master-user-password <your-password> \
  --allocated-storage 20 \
  --publicly-accessible
```

### 2b. Create ECS Cluster

```bash
aws ecs create-cluster --cluster-name action-guardrail
```

### 2c. Create Log Group

```bash
aws logs create-log-group --log-group-name /ecs/action-guardrail
```

## 3. Register Task Definitions

```bash
aws ecs register-task-definition --cli-input-json file://deploy/ecs-task-def-backend.json
aws ecs register-task-definition --cli-input-json file://deploy/ecs-task-def-frontend.json
```

## 4. Create ECS Services

```bash
# Backend service
aws ecs create-service \
  --cluster action-guardrail \
  --service-name backend \
  --task-definition action-guardrail-backend \
  --desired-count 2 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx],securityGroups=[sg-xxx],assignPublicIp=ENABLED}" \
  --load-balancers "targetGroupArn=arn:aws:elasticloadbalancing:...:targetgroup/backend-tg/xxx,containerName=backend,containerPort=8000"

# Frontend service
aws ecs create-service \
  --cluster action-guardrail \
  --service-name frontend \
  --task-definition action-guardrail-frontend \
  --desired-count 2 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx],securityGroups=[sg-xxx],assignPublicIp=ENABLED}" \
  --load-balancers "targetGroupArn=arn:aws:elasticloadbalancing:...:targetgroup/frontend-tg/xxx,containerName=frontend,containerPort=80"
```

## 5. Application Load Balancer

Create an ALB with two target groups:

1. **Frontend TG** → port 80, path pattern `/*`
2. **Backend TG** → port 8000, path pattern `/api/*`

Attach rules so `/api/*` routes to backend, all else to frontend.

## 6. Environment Variables in Production

Never hardcode secrets. Use AWS Secrets Manager or Parameter Store:

```bash
aws ssm put-parameter --name "/guardrail/JWT_SECRET" --type SecureString --value "<secret>"
```

Reference in task definition:

```json
"secrets": [
  {"name": "JWT_SECRET", "valueFrom": "arn:aws:ssm:us-east-1:ACCOUNT_ID:parameter/guardrail/JWT_SECRET"}
]
```

## 7. Auto-scaling

```bash
aws application-autoscaling register-scalable-target \
  --service-namespace ecs \
  --resource-id service/action-guardrail/backend \
  --scalable-dimension ecs:service:DesiredCount \
  --min-capacity 2 \
  --max-capacity 10

aws application-autoscaling put-scaling-policy \
  --service-namespace ecs \
  --resource-id service/action-guardrail/backend \
  --scalable-dimension ecs:service:DesiredCount \
  --policy-name cpu-scaling \
  --policy-type TargetTrackingScaling \
  --target-tracking-scaling-policy-configuration '{
    "TargetValue": 70.0,
    "PredefinedMetricSpecification": {"PredefinedMetricType": "ECSServiceAverageCPUUtilization"},
    "ScaleInCooldown": 60,
    "ScaleOutCooldown": 60
  }'
```

## 8. CI/CD Pipeline

The `.github/workflows/ci.yml` workflow automatically:

1. Lints and tests on every PR/push
2. Builds and pushes Docker images to GHCR on main
3. To add auto-deploy, add a step to update ECS service:

```yaml
- name: Deploy to ECS
  run: |
    aws ecs update-service \
      --cluster action-guardrail \
      --service backend \
      --force-new-deployment \
      --task-definition action-guardrail-backend
```




