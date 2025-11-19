# API Reference

## Authentication

All protected endpoints require **either**:

**Option 1: JWT Token**

```
Authorization: Bearer <your-jwt-token>
```

**Option 2: API Key**

```
X-API-Key: <your-api-key>
```

## Base URL

- Development: `http://localhost:8000`
- Production: Configure via environment

---

## Authentication Endpoints

### Register User

```http
POST /api/v1/auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "securepass123"
}
```

**Response:**

```json
{
  "id": "uuid",
  "email": "user@example.com",
  "is_active": true,
  "created_at": "2025-01-08T10:00:00Z"
}
```

### Login

```http
POST /api/v1/auth/login
Content-Type: application/x-www-form-urlencoded

username=user@example.com&password=securepass123
```

**Response:**

```json
{
  "access_token": "eyJ0eXAi...",
  "token_type": "bearer"
}
```

### Create API Key

```http
POST /api/v1/auth/api-keys
Authorization: Bearer <jwt-token>
Content-Type: application/json

{
  "name": "Production Service Key",
  "expires_in_days": 90
}
```

**Response:**

```json
{
  "id": "uuid",
  "key": "sk_live_abc123...",
  "name": "Production Service Key",
  "prefix": "sk_live",
  "expires_at": "2025-04-08T10:00:00Z",
  "created_at": "2025-01-08T10:00:00Z"
}
```

**⚠️ Important**: Save the `key` value - it's only shown once!

### List API Keys

```http
GET /api/v1/auth/api-keys
Authorization: Bearer <jwt-token>
```

**Response:**

```json
{
  "keys": [
    {
      "id": "uuid",
      "name": "Production Service Key",
      "prefix": "sk_live",
      "last_used_at": "2025-01-08T12:30:00Z",
      "expires_at": "2025-04-08T10:00:00Z",
      "created_at": "2025-01-08T10:00:00Z"
    }
  ]
}
```

### Revoke API Key

```http
DELETE /api/v1/auth/api-keys/{key_id}
Authorization: Bearer <jwt-token>
```

---

## Agent Endpoints

All agent endpoints require authentication (JWT or API Key).

### Create Agent

```http
POST /api/v1/agents
Authorization: Bearer <token>
# OR
X-API-Key: <api-key>
Content-Type: application/json

{
  "name": "Customer Support Agent",
  "description": "Handles customer inquiries",
  "type": "conversational",
  "config": {
    "model": "gpt-4",
    "temperature": 0.7
  }
}
```

### List Agents

```http
GET /api/v1/agents?skip=0&limit=10
Authorization: Bearer <token>
# OR
X-API-Key: <api-key>
```

### Get Agent

```http
GET /api/v1/agents/{agent_id}
Authorization: Bearer <token>
# OR
X-API-Key: <api-key>
```

### Update Agent

```http
PUT /api/v1/agents/{agent_id}
Authorization: Bearer <token>
# OR
X-API-Key: <api-key>
Content-Type: application/json

{
  "name": "Updated Agent Name",
  "config": {
    "temperature": 0.8
  }
}
```

### Delete Agent

```http
DELETE /api/v1/agents/{agent_id}
Authorization: Bearer <token>
# OR
X-API-Key: <api-key>
```

### Chat with Agent

```http
POST /api/v1/agents/{agent_id}/chat
Authorization: Bearer <token>
# OR
X-API-Key: <api-key>
Content-Type: application/json

{
  "message": "Hello, how can you help me?",
  "session_id": "optional-session-id"
}
```

---

## Task Endpoints

All task endpoints require authentication (JWT or API Key).

### Create Task

```http
POST /api/v1/tasks
Authorization: Bearer <token>
# OR
X-API-Key: <api-key>
Content-Type: application/json

{
  "title": "Data Processing Task",
  "description": "Process user data",
  "agent_id": "agent-uuid",
  "config": {},
  "priority": "NORMAL"
}
```

**Priority Values**: `LOW`, `NORMAL`, `HIGH`, `URGENT`, `CRITICAL`

### List Tasks

```http
GET /api/v1/tasks?skip=0&limit=10
Authorization: Bearer <token>
# OR
X-API-Key: <api-key>
```

### Get Task

```http
GET /api/v1/tasks/{task_id}
Authorization: Bearer <token>
# OR
X-API-Key: <api-key>
```

### Update Task

```http
PUT /api/v1/tasks/{task_id}
Authorization: Bearer <token>
# OR
X-API-Key: <api-key>
Content-Type: application/json

{
  "status": "completed"
}
```

### Delete Task

```http
DELETE /api/v1/tasks/{task_id}
Authorization: Bearer <token>
# OR
X-API-Key: <api-key>
```

### Execute Task

```http
POST /api/v1/tasks/{task_id}/execute
Authorization: Bearer <token>
# OR
X-API-Key: <api-key>
```

---

## Health Endpoints

Public endpoints (no authentication required).

### Basic Health Check

```http
GET /api/v1/health
```

**Response:**

```json
{
  "status": "healthy",
  "timestamp": "2025-01-08T10:00:00Z",
  "version": "1.0.0"
}
```

### Database Health

```http
GET /api/v1/health/db
```

**Response:**

```json
{
  "status": "healthy",
  "database": "connected",
  "latency_ms": 5.2
}
```

### Redis Health

```http
GET /api/v1/health/redis
```

**Response:**

```json
{
  "status": "healthy",
  "redis": "connected",
  "latency_ms": 1.8
}
```

---

## Rate Limits

- **General endpoints**: 100 requests/minute per user
- **Auth endpoints**: 10 requests/minute per IP
- **Agent chat**: 20 requests/minute per user

**Headers:**

- `X-RateLimit-Limit` - Max requests allowed
- `X-RateLimit-Remaining` - Remaining requests
- `X-RateLimit-Reset` - Reset timestamp

---

## Error Responses

### 401 Unauthorized

```json
{
  "detail": "Could not validate credentials"
}
```

### 403 Forbidden

```json
{
  "detail": "Not enough permissions"
}
```

### 404 Not Found

```json
{
  "detail": "Resource not found"
}
```

### 422 Validation Error

```json
{
  "detail": [
    {
      "loc": ["body", "email"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

### 429 Too Many Requests

```json
{
  "detail": "Rate limit exceeded"
}
```

### 500 Internal Server Error

```json
{
  "detail": "Internal server error",
  "request_id": "req_123abc"
}
```

---

## Interactive Documentation

For detailed interactive documentation with request/response examples:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
