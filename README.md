# Action Guardrails

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-green.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-cyan.svg)](https://react.dev/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A robust, pre-execution interception and policy-enforcement engine for AI agents and automated tools. By intercepting tool call parameters **before** execution, Action Guardrails gates sensitive operations based on declarative YAML policy rulesets, resolving actions to `block`, `require_hitl` (human-in-the-loop approval), `log_and_allow` (audited bypass), or `allow` (implicit execution).

---

## ⚡ Core Interception Flow

The system operates on a critical pre-execution safety invariant: **no requested tool parameter ever touches a dispatch routine without passing policy evaluation.**

```mermaid
sequenceDiagram
    autonumber
    actor User as Agent/Operator
    participant Engine as Policy Interceptor
    participant Evaluator as PolicyEvaluator
    participant DB as Audit Repository
    participant HITL as HITL Queue
    participant Dispatcher as ToolDispatcher

    User->>Engine: Request Execution (Action + Parameters)
    activate Engine
    Engine->>Evaluator: evaluate(action, policies)
    activate Evaluator
    Evaluator-->>Engine: EvaluationResult(outcome, matched_rule, explanation)
    deactivate Evaluator

    Engine->>DB: log_action(action, result)
    
    alt outcome == "block"
        Engine-->>User: 403 Forbidden (Blocked by Rule)
    else outcome == "require_hitl"
        Engine->>HITL: create_pending_request(action)
        HITL-->>Engine: request_id
        Engine-->>User: 202 Accepted (Pending Operator Review)
    else outcome == "log_and_allow" or "allow"
        Engine->>Dispatcher: dispatch(action)
        activate Dispatcher
        Dispatcher-->>Engine: ToolResult
        deactivate Dispatcher
        Engine-->>User: 200 OK (Executed + Tool Result)
    end
    deactivate Engine
```

---

## 🏗️ Architecture & Component Overview

```
action-guardrail/
├── models/               # Core dataclasses: Action, Policy, EvaluationResult
├── policies/             # Ruleset YAML definition and Loader utility
├── evaluator/            # In-memory policy rule processing engine
├── tools/                # Integrations (filesystem, database, email, registry)
├── audit/                # Logging utilities (plain file and db repositories)
├── hitl/                 # Standalone simulation console UI for approvals
├── simulator/            # Execution engine simulation harness
├── app/                  # FastAPI Web Backend
│   ├── api/routes/       # REST Endpoints (Auth, Policies, HITL, Audits, Agent)
│   ├── agent/            # LLM provider wrapper (OpenAI, Anthropic, Bedrock, Mock)
│   ├── services/         # LRU-cached Guardrail and Policy evaluation services
│   └── repositories/     # SQLAlchemy Database repositories
└── frontend/             # React Admin dashboard (Vite + TS + Tailwind v4)
```

### Key Policy Decisions & Outlines
- **`allow`**: The action matches no restrictive rules; it is logged and executed immediately.
- **`log_and_allow`**: Allowed to run, but explicitly flagged as monitored in audit reports.
- **`require_hitl`**: Suspends action execution and pushes a task to the HITL dashboard queue, waiting for manual approval.
- **`block`**: Halts execution, returning a 403 HTTP error and blocking tool dispatching completely.

---

## 📑 Declarative Policy Ruleset

Policies are configured in [policies.yaml](file:///Thilaga/Projects/action_guardrails/policies/policies.yaml). Rules are evaluated **sequentially in the order they are listed**. The first matching rule wins; hence, blocker rules should be placed at the top of the file to prioritize them.

### YAML Schema Reference

```yaml
- id: delete_limit        # Unique identifier
  tool: database.delete   # Gated tool name
  condition:
    count: ">100"         # Tool condition parameter
  action: block           # Decision outcome

- id: block_love_message
  tool: email.send
  condition:
    message: "*i love you*"
  action: block

- id: external_email
  tool: email.send
  condition:
    recipient: "external"
  action: require_hitl

- id: confidential_read
  tool: filesystem.read
  condition:
    path: "*confidential*"
  action: log_and_allow
```

### Supported Condition Semantics

| Gated Tool | Condition Parameter | Match Behavior |
|---|---|---|
| `database.delete` | `count: ">100"` | Numeric comparisons (`>`, `<`, `<=`, etc.) checking integer inputs. |
| `email.send` | `recipient: "external"` | Matches any domain not defined in `INTERNAL_EMAIL_DOMAINS` config. |
| `email.send` | `message: "*keyword*"` | Strips wildcards and does a case-insensitive check against the message content. |
| `filesystem.read` | `path: "*keyword*"` | Case-insensitive substring matching on path routes. |

---

## 🚀 Getting Started

### Prerequisites
- Docker & Docker Compose
- *Or locally:* Python 3.10+, Node.js 18+

---

### Run with Docker Compose (Recommended)

1. **Configure Environment:**
   Copy the example environment file and customize database secrets and API keys:
   ```bash
   cp .env.example .env
   # Edit .env to set JWT_SECRET, POSTGRES_PASSWORD, and OpenAI/Groq keys
   ```

2. **Spin Up Containers:**
   Start the Postgres database, FastAPI backend, React frontend, and PgAdmin:
   ```bash
   docker compose up -d
   ```

3. **Verify Health:**
   Once running, you can probe the API server health check:
   ```bash
   curl http://localhost:8000/health
   # {"status":"healthy","version":"0.1.0"}
   ```

---

### Local Development Setup

If you prefer running services directly on your host machine:

#### 1. Backend Server Setup
Ensure [uv](https://github.com/astral-sh/uv) or a standard python virtual environment is initialized:

```bash
# Set up virtual environment and install dependencies
uv sync

# Apply database migrations
uv run alembic upgrade head

# Start FastAPI development backend
uv run uvicorn app.main:app --reload --port 8000
```

#### 2. Frontend Panel Setup
```bash
cd frontend

# Install package dependencies
npm install

# Run Vite dev server (runs on http://localhost:5173 by default)
npm run dev
```

---

## ☁️ Serverless AWS Deployment

The project is structured to deploy serverlessly on AWS using Terraform.

### Live Deployment Link
* **Production Dashboard URL:** [http://action-guardrail-frontend-6wonfuoz6s4bmssx.s3-website-us-east-1.amazonaws.com/login](http://action-guardrail-frontend-6wonfuoz6s4bmssx.s3-website-us-east-1.amazonaws.com/login)

### Architecture
- **Frontend:** Single Page Application (SPA) compiled and hosted on **Amazon S3** as a website.
- **Backend:** FastAPI container image running on **AWS Lambda** (via the `Mangum` ASGI adapter) behind **Amazon API Gateway (v2 HTTP API)**.
- **Database:** Serverless/managed relational database using **Amazon RDS PostgreSQL**.

### Deployment Steps (Automated Script)

An automated deployment script is located at [deploy/deploy.sh](file:///Thilaga/Projects/action_guardrails/deploy/deploy.sh). To use it:

1. **Verify Prerequisites:** Ensure you have the AWS CLI configured with admin permissions, Docker running, and Terraform installed.
2. **Execute Deployment:**
   ```bash
   ./deploy/deploy.sh
   ```

The script will automatically initialize Terraform, provision ECR, compile the Docker container, push to ECR, deploy the AWS resources (RDS, Lambda, API Gateway, S3), compile the frontend with the API Gateway endpoint, and sync static assets to the S3 bucket.

For more details on manual or custom Terraform parameters, see [deploy/deploy-lambda-readme.md](file:///Thilaga/Projects/action_guardrails/deploy/deploy-lambda-readme.md) and [deploy/deploy-to-aws.md](file:///Thilaga/Projects/action_guardrails/deploy/deploy-to-aws.md).

---

## 📡 REST API Reference

All protected endpoints require a JWT token in the header: `Authorization: Bearer <token>`.

| Route | Method | Access Role | Description |
|---|---|---|---|
| `/health` | `GET` | Public | Liveness status check |
| `/ready` | `GET` | Public | Readiness indicators for DB and YAML loader |
| `/metrics` | `GET` | Public | Prometheus service metrics |
| `/auth/token` | `POST` | Public | OAuth2 password flow authentication |
| `/actions/execute` | `POST` | `user`, `admin` | Gated tool execution endpoint |
| `/actions/evaluate` | `POST` | All | Guardrail policy pre-flight check |
| `/policies` | `GET` | All | Retrieve listed policy rules |
| `/policies` | `POST` | `admin` | Add a new policy |
| `/policies/reload` | `POST` | `admin` | Re-sync local DB policy registry with policies.yaml |
| `/audit/logs` | `GET` | `admin`, `auditor` | Query recorded audit trails (paginated) |
| `/hitl/pending` | `GET` | `admin`, `reviewer` | Fetch pending HITL operator approvals |
| `/hitl/{id}/approve` | `POST` | `admin`, `reviewer` | Dispatch approval for suspended action |
| `/hitl/{id}/reject` | `POST` | `admin`, `reviewer` | Refuse execution for suspended action |

---

## 🧪 Testing & Validation

Run the pytest suite to verify all backend rule execution configurations and API integrations:

```bash
# Execute unit and integration tests
uv run pytest
```

Frontend UI checks can be compiled and validated using TypeScript & Vite:
```bash
cd frontend
npm run build
```

---

## 👥 Seed User Registry Reference

Use these accounts to test the dashboard Role-Based Access Control (RBAC):

| Username | Password | Role | Access Scope |
|---|---|---|---|
| `admin` | `password` | `admin` | Full read, write, toggle, delete, execute, and database access. |
| `user1` | `Pass123` | `user` | Execute actions and check dry runs. |
| `reviewer1` | `Pass123` | `reviewer` | Access the HITL queue to approve/reject suspended actions. |
| `auditor1` | `Pass123` | `auditor` | Read-only access to policies, logs, and system metrics. |

