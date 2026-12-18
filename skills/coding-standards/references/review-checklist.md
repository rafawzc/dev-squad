# Maintainability Review Checklist

For the code-reviewer. Run it on the diff plus the immediate context of each change. Correctness and security come first; this checklist covers how easy the code is to read, change and test.

## How to run it

1. Read the task/plan and the tests first, so you know what the change is meant to do.
2. Walk the diff file by file; tick or flag each section below.
3. Rate each finding:
   - **Blocker** - wrong behavior, data loss, swallowed error, missing test for new behavior.
   - **Major** - design problem that will make the next change hard (wrong dependency direction, god function, leaky abstraction).
   - **Minor** - naming, small duplication, local readability.
   - **Nit** - taste; prefix with "nit:" and never block on it.
4. For each finding give file:line, the problem, and a concrete suggestion (ideally the refactoring name from refactoring.md).
5. Praise what is good; it tells the author what to keep doing.

## 1. Scope and intent
- [ ] The change does what the task asks and nothing unrelated (no drive-by rewrites).
- [ ] Refactoring and behavior changes are in separate commits.
- [ ] No speculative features, options or abstractions (YAGNI).

## 2. Naming
- [ ] Names reveal intent; no `data`, `tmp`, `info`, `x`, `flag`, `handle2`.
- [ ] One word per concept, consistent with the codebase.
- [ ] Booleans read as questions (`isReady`, `hasAccess`); no negated names.
- [ ] Units in names where relevant (`timeoutMs`, `sizeBytes`).

## 3. Functions
- [ ] Each function does one thing at one level of abstraction.
- [ ] Length < 50 lines; nesting <= 3; guard clauses used.
- [ ] <= 3 parameters or an options object; no boolean flag arguments.
- [ ] Commands and queries are separated; no hidden side effects.
- [ ] Pure logic is separated from I/O, time, randomness and logging.

## 4. Modules and dependencies
- [ ] New code lives in the right module/package by domain.
- [ ] Dependencies point inward; domain code imports no HTTP/DB/framework code.
- [ ] No new import cycles; no `util`/`common` dumping grounds.
- [ ] Public surface is minimal; internals stay unexported/private.
- [ ] Interfaces are small and defined by the consumer (Go).

## 5. Data and state
- [ ] No mutation of inputs, props, or shared state; new values returned instead.
- [ ] Illegal states unrepresentable (unions/enums over loose optionals).
- [ ] No magic numbers/strings; named constants.
- [ ] No new global mutable state.

## 6. Types (TS) / type safety
- [ ] No `any`, unchecked `as` casts, or `!` assertions without a reason.
- [ ] External data validated at the boundary with a schema.
- [ ] Exported functions have explicit return types.

## 7. Errors
- [ ] No swallowed errors (empty `catch`, `_ = err`, ignored promise).
- [ ] Errors wrapped with context and checked with `errors.Is/As` (Go) or typed (TS).
- [ ] Each error is handled once (not logged and returned).
- [ ] User-facing messages are helpful and leak no internals. See error-handling.

## 8. Duplication and abstraction
- [ ] No copy-pasted blocks (third occurrence extracted).
- [ ] No abstraction with a single implementation and no test seam.
- [ ] No pass-through wrappers or single-use helpers that add only indirection.
- [ ] Composition used over inheritance.

## 9. Comments and docs
- [ ] Comments explain why, not what; none restate the code.
- [ ] Public APIs documented (Go doc comments, TSDoc).
- [ ] No commented-out code; TODOs reference an issue.
- [ ] README/CHANGELOG updated if behavior or setup changed.

## 10. Tests
- [ ] New behavior has tests that would fail without the change.
- [ ] Tests target public behavior, not private implementation.
- [ ] One behavior per test, AAA layout, descriptive names.
- [ ] No sleeps, order dependence, or shared mutable fixtures.
- [ ] Heavy mocking flagged as a design smell, not just a test smell.

## 11. Async and concurrency
- [ ] Every goroutine/promise has a defined end; no floating promises.
- [ ] Cancellation propagated (`context.Context`, `AbortSignal`).
- [ ] Shared state guarded; independent work parallelized.

## 12. Frontend (Vue)
- [ ] Props not mutated; events typed; logic out of templates into `computed`.
- [ ] Side effects in composables with cleanup.
- [ ] Loading, empty and error states handled; accessible markup. See ui-ux-design.

## 13. Performance hygiene
- [ ] No N+1 queries; lists paginated; only needed columns selected.
- [ ] No premature optimization that hurts readability without a measurement.

## 14. Hygiene
- [ ] No debug logging (`console.log`, `fmt.Println`), dead code, or unused imports.
- [ ] Formatter, linter and type check pass; no lint/type rules loosened or blanket-disabled to get there.
- [ ] Style matches the surrounding code; untouched code not reformatted.

## Report template

```
Verdict: APPROVE | REQUEST CHANGES
Blockers: <n>  Major: <n>  Minor: <n>  Nits: <n>

[Blocker] path/file.go:42 - error from repo.Save ignored. Return it wrapped: fmt.Errorf("save order %s: %w", id, err).
[Major]   src/pages/Orders.vue:10-180 - page fetches, filters and renders. Extract useOrders() and useFilter().
[Minor]   src/lib/price.ts:7 - magic 0.15; name it VAT_RATE.
[Nit]     nit: "fetchOrders" vs "getOrders" both used; pick one.

Good: clear guard clauses in validateCart; tests cover the empty-cart edge.
```

The author responds to findings using receiving-code-review; fixes are re-verified with verification-loop.
