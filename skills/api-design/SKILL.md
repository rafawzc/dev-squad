---
name: api-design
description: REST API conventions for resource naming, methods, status codes, response/error envelopes, pagination, filtering, auth, rate limiting and versioning. Use when designing, implementing, or reviewing HTTP endpoints or API contracts.
---

# API Design

Conventions for consistent, predictable REST APIs.

## When to use

- Designing new endpoints or reviewing an API contract
- Adding pagination, filtering, sorting, or search to list endpoints
- Defining error responses and status codes
- Planning versioning or a breaking change
- Building public or partner-facing APIs

First rule: match the conventions already used in the codebase (casing, envelope, pagination style). Consistency beats any individual rule below.

## Resources and URLs

```
GET    /api/v1/users              list
POST   /api/v1/users              create
GET    /api/v1/users/:id          read
PUT    /api/v1/users/:id          replace
PATCH  /api/v1/users/:id          partial update
DELETE /api/v1/users/:id          delete
GET    /api/v1/users/:id/orders   sub-resource (ownership)
POST   /api/v1/orders/:id/cancel  action that doesn't map to CRUD (use sparingly)
```

- Nouns, plural, lowercase, kebab-case: `/team-members`, not `/getUsers`, `/user`, `/team_members`
- Filtering goes in query params, not the path: `/orders?status=active`
- Nest at most one level deep for ownership

## Methods

| Method | Safe | Idempotent | Use for |
|---|---|---|---|
| GET | yes | yes | Retrieve |
| POST | no | no | Create, trigger action |
| PUT | no | yes | Full replacement |
| PATCH | no | no* | Partial update |
| DELETE | no | yes | Remove |

*PATCH can be made idempotent. For retried POSTs (payments, orders), accept an `Idempotency-Key` header.

## Status codes

| Code | When |
|---|---|
| 200 OK | GET/PUT/PATCH with body |
| 201 Created | POST created a resource; include `Location` header |
| 204 No Content | DELETE or update with no body |
| 400 Bad Request | Malformed JSON, invalid params |
| 401 Unauthorized | Missing/invalid authentication |
| 403 Forbidden | Authenticated but not allowed |
| 404 Not Found | Resource doesn't exist (or is hidden from this user) |
| 409 Conflict | Duplicate, state conflict, version mismatch |
| 422 Unprocessable Entity | Well-formed but semantically invalid data |
| 429 Too Many Requests | Rate limited; include `Retry-After` |
| 500 Internal Server Error | Unexpected; never expose details |
| 502 / 503 | Upstream failure / temporarily unavailable (`Retry-After`) |

Anti-patterns: `200` with `"success": false`; `500` for validation errors; `200` for creation.

## Response format

```json
// single
{ "data": { "id": "abc-123", "email": "alice@example.com", "created_at": "2025-01-15T10:30:00Z" } }

// collection
{ "data": [ ... ], "meta": { "has_next": true, "next_cursor": "eyJpZCI6MTQzfQ" } }

// error
{
  "error": {
    "code": "validation_error",
    "message": "Request validation failed",
    "details": [{ "field": "email", "code": "invalid_format", "message": "Must be a valid email" }]
  }
}
```

- Envelope (`data`/`error`) is recommended for public APIs; flat responses are fine internally if consistent.
- Error `code` is a stable machine-readable string; `message` is for humans and may change.
- Timestamps in ISO 8601 UTC. IDs as strings. Pick one field casing and keep it.

TypeScript types for a client:

```ts
interface ApiResponse<T> { data: T; meta?: { has_next: boolean; next_cursor?: string } }
interface ApiError { error: { code: string; message: string; details?: FieldError[] } }
```

## Pagination

| Style | Request | Good for | Trade-off |
|---|---|---|---|
| Offset | `?page=2&per_page=20` | Admin tables, small sets, search with page numbers | Slow at large offsets; drifts with inserts |
| Cursor | `?cursor=...&limit=20` | Feeds, infinite scroll, large or public APIs | No jump-to-page; cursor is opaque |

Cursor implementation: `WHERE id > :cursor ORDER BY id LIMIT :limit + 1` (the extra row tells you `has_next`). Always enforce a maximum page size.

## Filtering, sorting, search

```
GET /products?status=active&category=books,music      equality, multiple values
GET /products?price[gte]=10&price[lte]=100            ranges
GET /products?sort=-created_at,price                  '-' = descending
GET /products?q=wireless+headphones                   full-text search
GET /users?fields=id,name,email                       sparse fieldsets
```

Validate filter and sort fields against an allowlist; never pass them raw into SQL.

## Authentication and authorization

- `Authorization: Bearer <token>` for users; API keys in a header (`X-API-Key`) for server-to-server, never in the URL.
- Every endpoint is authenticated unless explicitly marked public.
- Check authorization per resource (ownership) and per action (role). Return 404 instead of 403 when existence itself is sensitive.

## Rate limiting

Return `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`; on excess, `429` with `Retry-After` and a `rate_limit_exceeded` error code. Use tiers (anonymous per IP < authenticated per user < service-to-service).

## Versioning

- URL path versioning (`/api/v1/`) is the default: explicit, easy to route and cache. Header versioning keeps URLs clean but is easy to forget.
- Keep at most two active versions. Deprecate with notice, a `Sunset` header, then `410 Gone`.
- Non-breaking (no new version): adding response fields, optional params, new endpoints.
- Breaking (new version): removing/renaming fields, changing types, URL structure, or auth method.
- Clients must ignore unknown fields so additive changes stay safe.

## Implementation example (Go)

```go
func (h *UserHandler) Create(w http.ResponseWriter, r *http.Request) {
    var req CreateUserRequest
    if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
        writeError(w, http.StatusBadRequest, "invalid_json", "Invalid request body")
        return
    }
    if err := req.Validate(); err != nil {
        writeError(w, http.StatusUnprocessableEntity, "validation_error", err.Error())
        return
    }
    user, err := h.svc.Create(r.Context(), req)
    switch {
    case errors.Is(err, domain.ErrEmailTaken):
        writeError(w, http.StatusConflict, "email_taken", "Email already registered")
        return
    case err != nil:
        slog.Error("create user", "err", err)
        writeError(w, http.StatusInternalServerError, "internal_error", "Internal error")
        return
    }
    w.Header().Set("Location", "/api/v1/users/"+user.ID)
    writeJSON(w, http.StatusCreated, map[string]any{"data": user})
}
```

Client side (TypeScript/Vue): centralize fetch in one API module that unwraps `data`, turns error envelopes into typed errors, and maps codes to user messages (see error-handling).

## Checklist

- [ ] URLs plural, kebab-case, no verbs (except explicit actions)
- [ ] Correct method and status codes; `201` + `Location` on create
- [ ] Input validated with a schema; field-level error details
- [ ] Standard error envelope with stable codes
- [ ] List endpoints paginated with a max page size
- [ ] Authenticated (or explicitly public) and authorized per resource
- [ ] Rate limited
- [ ] No internal details (stack traces, SQL) in responses
- [ ] Consistent with existing endpoints (casing, envelope, pagination)
- [ ] OpenAPI spec / docs updated

Related skills: error-handling, security-review, golang-patterns, vue-patterns.

_Adapted from [ECC](https://github.com/affaan-m/everything-claude-code) (MIT)._
