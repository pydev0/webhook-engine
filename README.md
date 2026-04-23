# Webhook Engine

Production-grade Webhook Delivery Service built with FastAPI, PostgreSQL, Redis, and Celery.

## Architecture

```
┌──────────┐     ┌──────────┐     ┌──────────┐
│  Client   │────▶│ FastAPI  │────▶│ Postgres │
└──────────┘     │   API    │     │          │
                 └────┬─────┘     └──────────┘
                      │
                      │ Celery task
                      ▼
                 ┌──────────┐     ┌──────────┐
                 │  Redis   │◀───▶│  Celery  │──▶ HTTP POST to endpoints
                 │ (broker) │     │ Worker   │
                 └──────────┘     └──────────┘
```

### Core Flow

1. **Receive** — `POST /api/v1/messages/` accepts an event with type + payload
2. **Fan-out** — Finds all matching active endpoints and creates delivery attempts
3. **Deliver** — Celery worker POSTs to each endpoint with HMAC-SHA256 signature
4. **Retry** — Failed deliveries retry with exponential backoff (30s → 2min → 8min → 30min → 1hr)
5. **Dead letter** — After 5 failed attempts, the attempt is marked `dead_letter`
6. **Circuit breaker** — Endpoints auto-disable after 5 consecutive failures

### Key Features

- **HMAC Signatures** — Stripe-style `Webhook-Signature` header (SHA-256)
- **Idempotent Submission** — Duplicate messages with the same `idempotency_key` return the original
- **At-least-once Delivery** — Celery `acks_late=True` ensures tasks survive worker crashes
- **Replay** — Re-deliver any historical message to all matching endpoints
- **API Key Auth** — SHA-256 hashed keys with prefix-based lookup and Redis caching

## Quick Start

```bash
# Clone and configure
cp .env.example .env

# Start all services
make up

# Check logs
make logs
```

## API

All endpoints are under `/api/v1`. Auth via `Authorization: Bearer <api_key>`.

| Resource | Endpoints |
|----------|-----------|
| Applications | `POST/GET/PATCH/DELETE /applications/` |
| API Keys | `POST/GET /api-keys/`, `DELETE /api-keys/{id}` |
| Event Types | `POST/GET/PATCH/DELETE /event-types/` |
| Endpoints | `POST/GET/PATCH/DELETE /endpoints/`, `POST /endpoints/{id}/recover`, `GET /endpoints/{id}/stats` |
| Messages | `POST/GET /messages/`, `GET /messages/{id}`, `POST /messages/{id}/replay` |
| Delivery Attempts | `GET /delivery-attempts/by-message/{id}`, `GET /delivery-attempts/by-endpoint/{id}`, `GET /delivery-attempts/{id}` |

### Example: Send a Webhook

```bash
# 1. Create an application
curl -X POST http://localhost:8000/api/v1/applications/ \
  -H "Content-Type: application/json" \
  -d '{"name": "My App"}'

# 2. Create an API key (use the app's first key via bootstrap, or seed one)
# 3. Register an endpoint
curl -X POST http://localhost:8000/api/v1/endpoints/ \
  -H "Authorization: Bearer <api_key>" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://your-server.com/webhook"}'

# 4. Send an event
curl -X POST http://localhost:8000/api/v1/messages/ \
  -H "Authorization: Bearer <api_key>" \
  -H "Content-Type: application/json" \
  -d '{"event_type": "order.created", "payload": {"order_id": "ord_123", "amount": 99.99}}'
```

## Development

```bash
# Run tests
make test

# Create a migration
make migration msg="add new table"

# Format code
make fmt
```

## Tech Stack

- **FastAPI** — async REST API
- **PostgreSQL 16** — primary datastore
- **Redis 7** — Celery broker + API key cache
- **Celery** — distributed task queue for webhook delivery
- **SQLAlchemy 2.0** — async ORM with Alembic migrations
- **Docker Compose** — local development orchestration
