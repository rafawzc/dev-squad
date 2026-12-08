---
name: error-handling
description: Patterns for typed errors, wrapping, boundary translation, retries with backoff, and user-facing messages in Go and TypeScript/Vue. Use when designing error types, handling failures at API or UI boundaries, adding retries, or reviewing code for swallowed errors.
---

# Error Handling

Make failures visible, typed, and translated correctly at each boundary.

## When to use

- Designing error types for a new module or service
- Translating domain errors into HTTP responses or UI messages
- Adding retries, timeouts, or fallbacks around unreliable dependencies
- Reviewing code for swallowed errors or leaked internals
- Debugging cascading or silent failures

## Core principles

1. **Fail fast and loudly**: surface errors where they occur; don't bury them.
2. **Typed errors over strings**: callers branch on kind/code, never on message text.
3. **Add context when propagating**: wrap with what you were doing, keep the original cause.
4. **Handle once**: at each level either handle, wrap-and-return, or log-and-stop. Don't log and rethrow at every layer.
5. **Never swallow silently**: an empty `catch` or ignored `err` needs an explicit, commented reason.
6. **User messages are not developer messages**: users get friendly text and a code; logs get full context.
7. **Errors are part of the API contract**: document the codes a client can receive.

## Where errors get translated

| Layer | Responsibility |
|---|---|
| Repository / client | Map driver/transport errors to domain errors (`sql.ErrNoRows` -> `ErrNotFound`) |
| Service / domain | Return domain errors with context; enforce invariants |
| HTTP handler | Map domain errors to status + error code; log unexpected ones |
| Frontend API module | Turn error envelopes into typed errors |
| UI | Show user message; offer retry where it makes sense |

## Go

Sentinel errors and wrapping:

```go
package domain

var (
    ErrNotFound     = errors.New("not found")
    ErrUnauthorized = errors.New("unauthorized")
    ErrConflict     = errors.New("conflict")
)

func (r *UserRepo) FindByID(ctx context.Context, id string) (*User, error) {
    u, err := r.query(ctx, id)
    if errors.Is(err, sql.ErrNoRows) {
        return nil, fmt.Errorf("user %s: %w", id, ErrNotFound)
    }
    if err != nil {
        return nil, fmt.Errorf("query user %s: %w", id, err)
    }
    return u, nil
}
```

Typed errors when callers need data:

```go
type ValidationError struct{ Fields map[string]string }
func (e *ValidationError) Error() string { return "validation failed" }

var ve *ValidationError
if errors.As(err, &ve) { /* use ve.Fields */ }
```

Translate once at the handler:

```go
func (h *Handler) GetUser(w http.ResponseWriter, r *http.Request) {
    user, err := h.svc.GetUser(r.Context(), r.PathValue("id"))
    switch {
    case errors.Is(err, domain.ErrNotFound):
        writeError(w, http.StatusNotFound, "not_found", "User not found")
    case errors.Is(err, domain.ErrUnauthorized):
        writeError(w, http.StatusForbidden, "forbidden", "Access denied")
    case err != nil:
        slog.Error("get user", "err", err)
        writeError(w, http.StatusInternalServerError, "internal_error", "An unexpected error occurred")
    default:
        writeJSON(w, http.StatusOK, map[string]any{"data": user})
    }
}
```

Go rules: always check `err`; wrap with `%w` (not `%v`) to keep the chain; never `panic` for expected failures; respect `ctx` cancellation; don't return an error *and* log it.

## TypeScript

Error hierarchy:

```ts
export class AppError extends Error {
  constructor(
    message: string,
    public readonly code: string,
    public readonly status = 500,
    public readonly details?: unknown,
  ) {
    super(message)
    this.name = new.target.name
    Object.setPrototypeOf(this, new.target.prototype) // keeps instanceof working
  }
}
export class NotFoundError extends AppError {
  constructor(resource: string, id: string) { super(`${resource} not found: ${id}`, 'NOT_FOUND', 404) }
}
export class ValidationError extends AppError {
  constructor(details: { field: string; message: string }[]) {
    super('Validation failed', 'VALIDATION_ERROR', 422, details)
  }
}
```

Result type for expected, frequent failures (parsing, optional lookups):

```ts
type Result<T, E = AppError> = { ok: true; value: T } | { ok: false; error: E }

const r = parseConfig(raw)
if (!r.ok) return showError(r.error)
use(r.value)
```

Use exceptions for unexpected failures, `Result` where failure is a normal outcome. Don't mix both styles in one function.

Frontend API module (unwrap the envelope into typed errors):

```ts
export async function api<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init)
  const body = await res.json().catch(() => ({}))
  if (!res.ok) {
    const e = body.error ?? {}
    throw new AppError(e.message ?? res.statusText, e.code ?? 'INTERNAL_ERROR', res.status, e.details)
  }
  return body.data as T
}
```

Vue: catch render/lifecycle errors in a boundary component and report them globally.

```ts
// ErrorBoundary.vue (script setup)
const error = ref<Error | null>(null)
onErrorCaptured((err) => { error.value = err as Error; return false }) // stop propagation
// template: <slot v-if="!error" /> <ErrorFallback v-else :error="error" @retry="error = null" />

// main.ts
app.config.errorHandler = (err, _instance, info) => reportError(err, { info })
```

Handle async errors in composables explicitly (expose `error` and `loading` refs); unhandled promise rejections bypass component boundaries.

## Retries with backoff

Retry only transient failures: network errors, timeouts, 429, 502/503/504. Never retry 4xx validation/auth errors or non-idempotent operations without an idempotency key.

```ts
async function withRetry<T>(fn: () => Promise<T>, { attempts = 3, baseMs = 500, maxMs = 10_000,
  retryIf = (_e: unknown) => true } = {}): Promise<T> {
  for (let i = 1; ; i++) {
    try { return await fn() }
    catch (e) {
      if (i >= attempts || !retryIf(e)) throw e
      const delay = Math.min(baseMs * 2 ** (i - 1) + Math.random() * baseMs, maxMs) // jitter
      await new Promise(r => setTimeout(r, delay))
    }
  }
}

await withRetry(() => api('/api/data'), {
  retryIf: e => !(e instanceof AppError && e.status < 500 && e.status !== 429),
})
```

Also: set timeouts on every outbound call; honor `Retry-After`; for a dependency that keeps failing, use a circuit breaker (open after N failures, fail fast for a cooldown, then probe) instead of hammering it.

## User-facing messages

```ts
const USER_MESSAGES: Record<string, string> = {
  NOT_FOUND: 'The requested item could not be found.',
  UNAUTHORIZED: 'Please sign in to continue.',
  FORBIDDEN: "You don't have permission to do that.",
  VALIDATION_ERROR: 'Please check your input and try again.',
  RATE_LIMITED: 'Too many requests. Please wait a moment.',
  INTERNAL_ERROR: 'Something went wrong on our end. Please try again later.',
}
export const userMessage = (code: string) => USER_MESSAGES[code] ?? USER_MESSAGES.INTERNAL_ERROR
```

Show field-level validation details next to the fields. Never show stack traces, SQL, or raw upstream messages.

## Checklist

- [ ] No ignored `err` or empty `catch` without a documented reason
- [ ] Errors wrapped with context; original cause preserved (`%w`, `cause`)
- [ ] Callers branch on error kind/code, not message strings
- [ ] Each error handled or logged once, at the right layer
- [ ] API errors use the standard envelope `{ error: { code, message } }` (see api-design)
- [ ] Users see friendly messages; full context logged server-side
- [ ] Async errors surfaced to callers; no fire-and-forget without handling
- [ ] Retries only for transient errors, with backoff, jitter, and a cap
- [ ] Timeouts on outbound calls
- [ ] UI has an error boundary and global error handler
- [ ] Error paths covered by tests (see tdd-workflow, golang-testing)

_Adapted from [ECC](https://github.com/affaan-m/everything-claude-code) (MIT)._
