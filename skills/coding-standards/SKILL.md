---
name: coding-standards
description: Cross-language clean-code baseline - principles, function and module design, naming, immutability, SOLID, code smells, refactoring and a simplify pass. Use when writing, refactoring or reviewing code for maintainability and no narrower language or framework skill covers the question.
---

# Coding Standards

The shared floor for code quality across projects. Language-agnostic first; examples in Go and TypeScript/Vue. For depth use golang-patterns, vue-patterns, error-handling, api-design (HTTP endpoints), security-review (input, auth, secrets) or ui-ux-design (UI code).

## When to use

- Starting a new module or project
- Writing or reviewing code for readability and maintainability
- Refactoring toward consistent conventions or cleaning up after a feature
- Setting up lint, format, and type-check rules
- Resolving naming or structure debates

## References (read when...)

| File | Read when |
|------|-----------|
| [references/refactoring.md](references/refactoring.md) | changing structure without changing behavior; you need the safe workflow or a specific refactoring |
| [references/clean-code-go-ts.md](references/clean-code-go-ts.md) | you need Go or TypeScript/Vue idioms: package boundaries, interfaces, errors as values, typing discipline |
| [references/review-checklist.md](references/review-checklist.md) | running a full maintainability review of a diff (code-reviewer) |

## Core principles

1. **Readability first.** Code is read far more than written. Clear names beat comments.
2. **KISS.** The simplest solution that works; clarity over cleverness; no premature optimization.
3. **YAGNI.** Build what is needed now; add complexity when a real requirement appears.
4. **DRY, with the rule of three.** Duplicate once; extract on the third occurrence. Tolerate small duplication over the wrong abstraction. DRY is about knowledge (one rule, one place), not lines that look alike.
5. **Separation of concerns.** I/O, business rules, and presentation live in different units.
6. **Least surprise.** A function does what its name says and nothing more; no hidden writes, globals or I/O.
7. **Follow the codebase.** Existing project conventions override personal preference.

## Function design

- **Small and single-purpose.** One reason to change; aim for < 50 lines, ideally far less.
- **One level of abstraction.** Either orchestrate named steps or do low-level work, not both.
- **Few parameters.** 0-3; beyond that pass an options struct/object.
- **No flag arguments.** `render(true)` hides two functions; split into `renderPreview()` / `renderFull()`.
- **Command-query separation.** A function either changes state or returns data, not both (except well-known idioms like `pop`).
- **Pure core, side effects at the edges.** Compute in pure functions; do I/O, time, randomness and logging in a thin shell that calls them. Pure code is trivially testable.
- **Guard clauses** over nesting; max depth about 3.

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

```ts
// pure core: easy to test, no I/O
export function applyDiscount(total: number, pct: number): number {
  return Math.round(total * (1 - pct / 100))
}
// imperative shell: does the I/O, calls the core
export async function checkout(id: string) {
  const cart = await api.getCart(id)
  await api.charge(id, applyDiscount(cart.total, cart.discountPct))
}
```

## Module design and dependency direction

- Files and modules stay focused; split when one exceeds a few hundred lines or mixes concerns. Group by feature/domain, not by technical layer, once a project grows.
- **Dependencies point inward:** UI/transport -> application -> domain. The domain imports nothing from HTTP, DB, or framework code.
- Expose a small public surface; keep helpers unexported/private.
- No import cycles. A cycle means a missing module or a misplaced responsibility.

## Naming

- Names reveal intent; length grows with scope. If you need a comment to explain a name, rename it.
- Variables: descriptive nouns (`marketSearchQuery`, not `q`).
- Booleans: `is/has/can/should` prefix (`isAuthenticated`); avoid negatives (`isDisabled` over `isNotEnabled`).
- Functions: verb-noun (`fetchMarket`, `calculateScore`, `isValidEmail`).
- Constants: name every magic number (`MaxRetries = 3`, `DEBOUNCE_MS = 500`); include units (`timeoutMs`, `sizeBytes`).
- One word per concept: do not mix `fetch`/`get`/`retrieve` for the same operation.
- Avoid noise words (`data`, `info`, `manager`, `helper`, `util`) unless no better name exists.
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
- Fail fast on programmer errors; handle expected failures explicitly.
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
- Make illegal states unrepresentable: a discriminated union beats three optional fields.

## SOLID in practice

| Principle | In practice | Do not |
|-----------|-------------|--------|
| Single responsibility | One reason to change per unit | Split a 20-line function into five files |
| Open/closed | Add behavior by adding a case/implementation, not editing many call sites | Build plugin systems for one variant |
| Liskov substitution | Implementations honor the contract (no surprise panics, no ignored args) | Subclass just to reuse code when the contract differs |
| Interface segregation | Small interfaces the consumer actually needs (`Reader`, not `Repository` with 15 methods) | Pre-split interfaces nobody consumes separately |
| Dependency inversion | Core depends on an interface; the edge supplies the implementation | Add an interface with one impl and no test seam |

Apply SOLID when change is real or a test needs a seam. Skip it for scripts, prototypes, and code with one caller - YAGNI wins.

**Composition over inheritance.** Build behavior from small parts (embedded structs in Go, composables in Vue, plain functions in TS). Inheritance couples to the parent's internals; use it only for true is-a with a stable base.

## Testability as a design signal

Hard-to-test code is badly designed code. If a test needs many mocks, global state, real time, or a big setup, the unit has too many responsibilities or hidden dependencies. Fix the design (inject the clock/client, extract a pure function) rather than the test. See tdd-workflow.

## Async and concurrency

- Run independent work in parallel: `Promise.all([...])` in TS; `errgroup` in Go.
- Always propagate cancellation (`context.Context` first param in Go; `AbortController` in TS).
- Never start a goroutine without knowing how it ends.

## Comments and docs

- Explain **why**, not what. Delete comments that restate the code.
- Document public APIs: purpose, params, return, errors. Go doc comments start with the identifier name; TS uses JSDoc/TSDoc.
- Keep TODOs actionable and tied to an issue where possible.
- No commented-out code; version control remembers.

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
- Test through public behavior, not private details; tests get the same care as production code. See tdd-workflow.

## Tooling gates

- Formatter, linter and type check run in CI and locally (verification-loop).
- Fix the code, not the rule: never loosen lint/type config or add blanket disables to make a check pass. A justified, narrow suppression carries a comment explaining why.
- For complexity limits on legacy code, set the ceiling at today's measured worst, then ratchet it down as hotspots are fixed.

## Code smells -> refactorings

| Smell | Refactoring |
|-------|-------------|
| Long function | Extract function; split phase |
| Long parameter list / flag arg | Introduce parameter object; split function |
| Deep nesting | Guard clauses; decompose conditional |
| Duplicated code (3rd time) | Extract function/component/composable |
| Magic number/string | Named constant or enum/union |
| Primitive obsession | Value type (`Email`, `Money`) |
| Feature envy | Move function to the data it uses |
| Data clumps | Group into a struct/type |
| Switch on type repeated | Polymorphism or a lookup map |
| Shotgun surgery | Move related code together |
| Temporary field / nullable soup | Discriminated union; split type |
| Speculative generality | Inline the abstraction; delete unused params |
| Middle man / pass-through | Remove the wrapper; call directly |
| Comments explaining confusing code | Rename; extract a named function |
| Dead or commented-out code | Delete it |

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
- [ ] Flag arguments, functions that both mutate and return
- [ ] I/O mixed into business logic; domain importing framework code

## Simplify pass (reviewers and implementer, before finishing)

Behavior must stay identical; tests green before and after.

1. Remove dead code, unused imports/params/exports, debug logging, commented-out code.
2. Inline single-use helpers and abstractions that add indirection without meaning.
3. Flatten nesting with guard clauses; replace nested ternaries with `if` or a lookup.
4. Rename anything that needs a comment to be understood.
5. Consolidate true duplicates (third occurrence); leave coincidental similarity alone.
6. Break long chains into well-named intermediate values.
7. Match surrounding style; do not reformat untouched code in the same change.
8. Stop when the next change is a matter of taste, not clarity.

The code-reviewer agent applies the checklists here (full version: references/review-checklist.md); the implementer runs the simplify pass before handing off; the debugger keeps fixes minimal and leaves cleanup to a separate change. When receiving review feedback, see receiving-code-review.

_Adapted from [ECC](https://github.com/affaan-m/everything-claude-code) (MIT)._
