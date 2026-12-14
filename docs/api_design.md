# API Design Guidelines

## REST Conventions
Resources are plural nouns (/documents, /chunks), not verbs. Use standard status codes: 200 for success, 201 for creation, 400 for malformed requests, 401/403 for auth failures, 404 for missing resources, 422 for validation errors, and 429 for rate limits. Never return 200 with an error body.

## Rate Limiting
The public API allows 100 requests per minute per key; enterprise keys allow 1000. Rate limit headers (X-RateLimit-Limit, X-RateLimit-Remaining, Retry-After) accompany every response. Clients should implement exponential backoff with jitter when they receive a 429.

## Versioning & Pagination
Breaking changes ship under a new path version (/v2/...) with the old version deprecated for 90 days. List endpoints use cursor-based pagination with a limit parameter capped at 100 items per page. All write endpoints accept an Idempotency-Key header so retried requests do not create duplicate records.