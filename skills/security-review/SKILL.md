---
name: security-review
description: Security checklist and safe patterns for secrets, input validation, injection, auth, XSS/CSRF, rate limiting and data exposure. Use when adding auth, handling user input or uploads, creating endpoints, touching secrets or payments, or reviewing code before deploy.
---

# Security Review

Find and prevent common vulnerabilities before code ships.

## When to use

- Implementing authentication or authorization
- Handling user input, file uploads, or rendering user content
- Creating or changing API endpoints
- Working with secrets, credentials, or third-party API integrations
- Payment, PII, or other sensitive data flows
- Pre-deployment review (the security-reviewer agent should follow this checklist)
- Cloud, IAM, CI/CD or infrastructure changes: also see [references/cloud.md](references/cloud.md)

## Review process

1. Map the attack surface of the change: new inputs, endpoints, stored data, external calls, privilege changes.
2. Walk each section below that applies; mark items pass / fail / n/a.
3. For each failure, report: location, impact, concrete fix. Rank by severity (critical: exploitable now; high: exploitable with effort; medium: defense-in-depth gap).
4. Add or request tests for every fixed issue (see Security tests).

## 1. Secrets

```go
key := os.Getenv("PAYMENT_API_KEY")
if key == "" {
    log.Fatal("PAYMENT_API_KEY not configured") // fail fast at startup
}
```

- [ ] No hardcoded keys, tokens, passwords, or connection strings (code, tests, fixtures, docs)
- [ ] Secrets come from env vars or a secrets manager; validated at startup
- [ ] `.env*` files are gitignored; none in git history
- [ ] Production secrets live in the hosting platform, not in the repo
- [ ] Secrets never reach the frontend bundle (no secret in `VITE_*` vars)

## 2. Input validation

Validate at the trust boundary with an allowlist schema; reject, don't "clean".

```ts
const CreateUser = z.object({
  email: z.string().email(),
  name: z.string().min(1).max(100),
})
const parsed = CreateUser.safeParse(body)
if (!parsed.success) return badRequest(parsed.error.issues)
```

File uploads: check size limit, MIME type, and extension against allowlists; store outside the web root with generated names; never trust the client filename for paths.

- [ ] All external input validated (body, query, headers, path params, files)
- [ ] Allowlist, not denylist
- [ ] Size/length limits on strings, arrays, uploads, request bodies
- [ ] No user input in file paths, shell commands, or template names without strict validation
- [ ] Validation errors don't leak internals

## 3. Injection (SQL, command, path)

Never build queries by string concatenation. Pass values as parameters.

```go
// BAD
db.Query("SELECT * FROM users WHERE email = '" + email + "'")
// GOOD
db.QueryContext(ctx, "SELECT * FROM users WHERE email = ?", email) // Postgres drivers use numbered placeholders
```

- [ ] All queries parameterized or built via a query builder/ORM used correctly
- [ ] Dynamic identifiers (sort column, table) chosen from an allowlist
- [ ] No `exec`/shell with user input; use argument arrays, not shell strings
- [ ] Paths cleaned and confined to a base dir (`filepath.Clean` + prefix check)

## 4. Authentication and authorization

```ts
// BAD: token readable by any injected script
localStorage.setItem('token', token)
// GOOD: server sets an httpOnly cookie
// Set-Cookie: session=...; HttpOnly; Secure; SameSite=Lax; Max-Age=3600
```

Check authorization on the server for every request, at the resource level:

```go
order, err := svc.GetOrder(ctx, id)
if err != nil { /* 404 */ }
if order.UserID != currentUser(ctx).ID && !isAdmin(ctx) {
    writeError(w, http.StatusForbidden, "forbidden", "Access denied")
    return
}
```

- [ ] Session tokens in httpOnly, Secure cookies (not localStorage)
- [ ] Passwords hashed with bcrypt/argon2; never logged or returned
- [ ] Authorization checked server-side before every sensitive operation; UI hiding is not access control
- [ ] Ownership checks on object IDs (no IDOR)
- [ ] Database-level row security where the platform supports it
- [ ] Session expiry, logout invalidation, and rotation on privilege change
- [ ] Brute-force protection on login and reset flows

## 5. XSS

- [ ] Rely on framework escaping (Vue `{{ }}`); avoid `v-html` / `innerHTML` with user data
- [ ] If rich HTML is required, sanitize with an allowlist (e.g. DOMPurify) before rendering
- [ ] User-controlled URLs restricted to `http(s):` (block `javascript:`)
- [ ] Content-Security-Policy set; start strict and do not default to `'unsafe-inline'`/`'unsafe-eval'`

```
Content-Security-Policy: default-src 'self'; base-uri 'self'; object-src 'none';
  frame-ancestors 'none'; script-src 'self'; style-src 'self';
  img-src 'self' data: https:; connect-src 'self' https://api.example.com
```

## 6. CSRF

- [ ] State-changing requests use non-GET methods
- [ ] Cookie-authenticated endpoints verify a CSRF token (synchronizer or double-submit) or rely on `SameSite` plus origin checks
- [ ] Cookies set with `SameSite=Lax` or `Strict`
- [ ] CORS allowlists specific origins; never `*` with credentials

## 7. Rate limiting and abuse

- [ ] Rate limits on all public endpoints (per IP and per user)
- [ ] Stricter limits on expensive or sensitive operations (search, login, OTP, exports)
- [ ] Pagination caps and request timeouts to prevent resource exhaustion
- [ ] 429 with `Retry-After` when exceeded

## 8. Sensitive data exposure

```ts
// BAD
logger.info('login', { email, password })
// GOOD
logger.info('login', { userId })
```

- [ ] No passwords, tokens, card data, or secrets in logs
- [ ] Users get generic error messages; details and stack traces stay in server logs
- [ ] Responses return only needed fields (no password hashes, internal flags)
- [ ] HTTPS enforced; HSTS set; sensitive data encrypted at rest

## 9. Payments and value transfer

- [ ] Amounts, recipients, and prices computed or verified server-side, never trusted from the client
- [ ] Webhooks verified by signature; handlers idempotent
- [ ] Balance/limit checks inside the same transaction as the debit
- [ ] Signatures and ownership proofs verified before acting

## 10. Dependencies

```bash
npm audit --audit-level=high      # JS
govulncheck ./...                 # Go
```

- [ ] Lock files committed (`package-lock.json`, `go.sum`); CI uses `npm ci`
- [ ] No known high/critical vulnerabilities
- [ ] Automated dependency update PRs enabled
- [ ] New dependencies are maintained and justified

## Security tests

Write tests that prove the controls work:

```ts
test('requires auth', async () => {
  expect((await fetch('/api/protected')).status).toBe(401)
})
test('forbids other users\' resources', async () => {
  const r = await fetch(`/api/orders/${otherUsersOrder}`, { headers: authAs(user) })
  expect(r.status).toBe(403)
})
test('rejects invalid input', async () => {
  const r = await post('/api/users', { email: 'not-an-email' })
  expect(r.status).toBe(400)
})
```

Also cover: rate limit returns 429, CSRF-less requests rejected, oversized uploads rejected.

## Pre-deployment checklist

- [ ] Secrets: none hardcoded; all from env/secrets manager
- [ ] Input: validated at every boundary
- [ ] Injection: queries parameterized; no shell with user input
- [ ] XSS: user content escaped/sanitized; CSP set
- [ ] CSRF: protection on state-changing endpoints
- [ ] Auth: secure token storage; server-side authorization; ownership checks
- [ ] Rate limiting: enabled, stricter on sensitive endpoints
- [ ] Transport: HTTPS, HSTS, security headers (CSP, X-Content-Type-Options, frame-ancestors)
- [ ] Errors and logs: no sensitive data
- [ ] Dependencies: audited, lock files committed
- [ ] CORS: specific origins
- [ ] Uploads: size/type/extension validated
- [ ] Infrastructure: [references/cloud.md](references/cloud.md) checklist reviewed

Related skills: error-handling (safe error responses), api-design (auth and status codes), verification-loop.

References: OWASP Top 10, PortSwigger Web Security Academy.

_Adapted from [ECC](https://github.com/affaan-m/everything-claude-code) (MIT)._
