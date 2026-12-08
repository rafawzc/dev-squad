---
name: coding-standards
description: Cross-language baseline for naming, readability, immutability, error handling, comments, and code-smell review. Use when writing or reviewing code for quality and no narrower language or framework skill covers the question.
---

# Coding Standards

The shared floor for code quality across projects. For framework-specific depth use golang-patterns, vue-patterns, api-design, or error-handling.

## When to use

- Starting a new module or project
- Reviewing code for readability and maintainability
- Refactoring toward consistent conventions
- Setting up lint, format, and type-check rules
- Resolving naming or structure debates

## Principles

1. **Readability first.** Code is read far more than written. Clear names beat comments.
2. **KISS.** The simplest solution that works; clarity over cleverness; no premature optimization.
3. **DRY.** Extract genuinely repeated logic, but tolerate small duplication over the wrong abstraction.
4. **YAGNI.** Build what is needed now; add complexity when a real requirement appears.
5. **Follow the codebase.** Existing project conventions override personal preference.

## Naming

- Variables: descriptive nouns (`marketSearchQuery`, not `q`).
- Booleans: `is/has/can/should` prefix (`isAuthenticated`).
- Functions: verb-noun (`fetchMarket`, `calculateScore`, `isValidEmail`).
- Constants: name every magic number (`MaxRetries = 3`, `DEBOUNCE_MS = 500`).
- Go: short names for short scopes (`i`, `r`, `ctx`), `MixedCaps`, no stutter (`market.Service`, not `market.MarketService`).
- TS/Vue: PascalCase components (`MarketCard.vue`), `useX` composables, camelCase utilities.

## Immutability by default

Prefer producing new values over mutating shared ones. Mutate only locally owned data, and say why when it matters for performance.

```ts
// good
const updated = { ...user, name: 'New' }
const next = [...items, item]
const sorted = [...markets].sort((a, b) => b.volume - a.volume)

// bad: mutates shared state
user.name = 'New'
items.push(item)
markets.sort(...)  // sort mutates in place
```

```go
// return a new slice instead of appending into a caller's backing array
func withItem(items []Item, it Item) []Item {
    out := make([]Item, len(items), len(items)+1)
    copy(out, items)
    return append(out, it)
}
```

## Error handling

- Never swallow errors. Handle, wrap with context, or return.
- Validate input at boundaries; trust internal invariants.
- Errors should say what failed and with which key inputs, without leaking secrets.
- See error-handling for the full playbook.

```go
m, err := repo.Get(ctx, id)
if err != nil {
    return nil, fmt.Errorf("get market %s: %w", id, err)
}
```

```ts
const res = await fetch(url)
if (!res.ok) throw new Error(`fetch ${url}: HTTP ${res.status}`)
return res.json()
```

## Types

- No `any` in TS; use precise types, unions for finite states (`'active' | 'closed'`), and `unknown` plus narrowing for untrusted data.
- Go: concrete types, small interfaces defined by the consumer, accept interfaces and return structs.
- Validate external data with a schema (e.g. zod in TS) before use.

## Async and concurrency

- Run independent work in parallel: `Promise.all([...])` in TS; `errgroup` in Go.
- Always propagate cancellation (`context.Context` first param in Go; `AbortController` in TS).
- Never start a goroutine without knowing how it ends.

## Structure

- Functions do one thing; aim for < 50 lines.
- Files stay focused; split when a file exceeds a few hundred lines or mixes concerns.
- Max nesting depth of about 3; use early returns / guard clauses.

```go
// bad: deep nesting
if user != nil {
    if user.IsAdmin {
        if market != nil && market.Active {
            doWork()
        }
    }
}

// good: guard clauses
if user == nil || !user.IsAdmin { return ErrForbidden }
if market == nil || !market.Active { return ErrInactive }
doWork()
```

## Comments and docs

- Explain **why**, not what. Delete comments that restate the code.
- Document public APIs: purpose, params, return, errors. Go doc comments start with the identifier name; TS uses JSDoc/TSDoc.
- Keep TODOs actionable and tied to an issue where possible.

```ts
// good: explains a non-obvious decision
// Exponential backoff so we don't hammer the API during outages
const delay = Math.min(1000 * 2 ** retry, 30_000)

// bad: restates the code
// increment counter
count++
```

## Performance hygiene

- Measure before optimizing.
- Select only the columns you need; paginate list queries; avoid N+1 queries.
- Lazy-load heavy frontend components (`defineAsyncComponent` in Vue).
- Memoize expensive derived values (`computed` in Vue), not cheap ones.

## Tests as code

- Arrange-Act-Assert; one behavior per test.
- Names describe behavior: `returns empty list when nothing matches`.
- See tdd-workflow, golang-testing, and e2e-testing.

## Code smells checklist

Flag these during review:

- [ ] Functions > 50 lines or doing several things
- [ ] Nesting deeper than 3 levels
- [ ] Magic numbers or strings
- [ ] Unclear names (`data`, `tmp`, `flag`, `x`)
- [ ] Mutation of shared or input data
- [ ] Swallowed or contextless errors
- [ ] `any` / untyped boundaries
- [ ] Copy-pasted blocks
- [ ] Dead code, commented-out code, stray debug logging
- [ ] Speculative abstractions with a single implementation
- [ ] Comments that describe what instead of why

The code-reviewer agent applies this checklist; pair it with security-review for anything touching auth, input, or secrets.

_Adapted from [ECC](https://github.com/affaan-m/everything-claude-code) (MIT)._
