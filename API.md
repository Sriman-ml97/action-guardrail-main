# API Documentation

## Authentication

All protected endpoints require a JWT Bearer token in the `Authorization` header:

```
Authorization: Bearer <token>
```

### POST /auth/token

Obtain a JWT token. Uses OAuth2 password flow.

**Request body:**
```
username=user1&password=Pass123
```

**Response:**
```json
{
  "access_token": "eyJ...",
  "token_type": "bearer"
}
```

### POST /auth/refresh

Refresh an existing token.

**Request body:** `{ "refresh_token": "..." }`

---

## Roles

| Role       | Description                     |
|------------|---------------------------------|
| `admin`    | Full access to all endpoints    |
| `reviewer` | Can review and approve/reject   |
| `auditor`  | Read-only access to audit logs  |
| `user`     | Basic action execution access   |

Test accounts: see `seed.py`.

---

## Endpoints

| Method | Path                              | Auth   | Roles              | Description                         |
|--------|-----------------------------------|--------|--------------------|-------------------------------------|
| GET    | `/health`                         | No     | —                  | Health check                        |
| GET    | `/ready`                          | No     | —                  | Readiness probe                     |
| GET    | `/ping`                           | No     | —                  | Liveness check                      |
| GET    | `/metrics`                        | No     | —                  | Prometheus metrics                  |
| POST   | `/auth/token`                     | No     | —                  | Login                               |
| POST   | `/auth/refresh`                   | No     | —                  | Refresh token                       |
| POST   | `/actions/execute`                | Yes    | user,admin         | Execute an action with guardrails   |
| POST   | `/actions/evaluate`               | Yes    | all                | Evaluate action without executing   |
| GET    | `/actions/models`                 | No     | —                  | List available models               |
| POST   | `/policies`                       | Yes    | admin              | Create policy                       |
| GET    | `/policies`                       | Yes    | all                | List policies                       |
| GET    | `/policies/{id}`                  | Yes    | all                | Get policy by ID                    |
| PUT    | `/policies/{id}`                  | Yes    | admin              | Update policy                       |
| DELETE | `/policies/{id}`                  | Yes    | admin              | Delete policy                       |
| POST   | `/policies/reload`                | Yes    | admin              | Reload policies from YAML           |
| GET    | `/audit/logs`                     | Yes    | admin,auditor      | Query audit logs (paginated)        |
| GET    | `/audit/logs/summary`             | Yes    | admin,auditor      | Summary statistics                  |
| GET    | `/audit/logs/{id}`                | Yes    | admin,auditor      | Get audit log detail                |
| GET    | `/hitl/pending`                   | Yes    | reviewer,admin     | List pending HITL items             |
| POST   | `/hitl/{id}/approve`              | Yes    | reviewer,admin     | Approve a HITL item                 |
| POST   | `/hitl/{id}/reject`               | Yes    | reviewer,admin     | Reject a HITL item                  |
| POST   | `/agent/execute`                  | Yes    | user,admin         | Execute agent with LLM + tools      |
| GET    | `/agent/tools`                    | Yes    | all                | List available agent tools          |

---

## Action Execution

### POST /actions/execute

```json
{
  "action": "list_s3_buckets",
  "parameters": {},
  "user": "user1"
}
```

### POST /actions/evaluate

Same payload as execute but only returns guardrail evaluation without running the action.

---

## Agent Execution

### POST /agent/execute

```json
{
  "prompt": "List my S3 buckets and their sizes"
}
```

### GET /agent/tools

Returns list of registered agent tools with their schemas.
