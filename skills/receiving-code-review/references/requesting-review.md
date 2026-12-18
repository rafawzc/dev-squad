# Requesting a code review

Read when asking the code-reviewer (or a human) for a review, or when judging whether a review you received is complete and well-calibrated.

## When

- **Required**: after each plan step or major feature; before merging to the main branch.
- **Valuable**: when stuck (fresh eyes), before a large refactor (baseline), after fixing a complex bug.

Never skip it because the change "is simple".

## What a good request contains

Give the reviewer precisely the context it needs, never your whole session:

```
## What was implemented
<1-3 sentences: the behavior added or changed>

## Requirements / plan
<plan path + step number, spec path, or issue text>

## Range
Base: <sha>   (git merge-base origin/main HEAD)
Head: <sha>   (git rev-parse HEAD)
git diff --stat <base>..<head>
git diff <base>..<head>

## Focus
- <risky area, e.g. concurrency in internal/sync/worker.go>
- <deviation from the plan and why>
- <anything you're unsure about>

## Verification already run
- go test ./... PASS (142 tests)
- npm run test && npm run lint PASS
```

Keep the review read-only: the reviewer inspects with `git diff`, `git show`, `git log`, and must not change the working tree, index, or branch. To look at another revision, it uses a separate temporary worktree.

## What the reviewer should check

- **Plan alignment**: matches the plan/spec; deviations justified or flagged; nothing planned is missing.
- **Correctness**: logic, nil/null handling, off-by-one, races, resource leaks, error paths.
- **Tests**: verify real behavior (not just mocks); edge cases; integration tests where they matter; all green.
- **Design**: separation of concerns, fits existing patterns, DRY without premature abstraction, types.
- **Security**: briefly; depth belongs to security-reviewer.
- **Production readiness**: migrations, backward compatibility, docs.

The spec says what the software must do, not every input it will meet. For behavior the spec is silent on, the reviewer judges by what a reasonable user would expect; silence is not permission to crash on empty input.

## Severity calibration

| Plugin severity | Also called | Meaning | Action |
|-----------------|-------------|---------|--------|
| blocker | Critical | Wrong behavior, data loss, crash, security hole, broken build/tests | Fix immediately |
| major | Important | Likely bug, architecture problem, missing tests for important paths, poor error handling | Fix before proceeding |
| minor / nit | Minor | Style, naming, small optimizations, doc polish | Fix if cheap, else record as deferred |

Not everything is a blocker. A well-formed review:

- gives `file:line`, what is wrong, why it matters, and how to fix it if not obvious
- lists what was done well (specific), so the rest is trusted
- lists anything it deliberately set aside as out of scope, with a reason
- flags problems in the plan itself separately from implementation problems
- ends with a clear verdict (APPROVE / CHANGES REQUESTED, or ready / with fixes / no)

Red flags in a review: "looks good" with no evidence of reading; nitpicks marked blocker; vague items ("improve error handling"); no verdict.

## Example review

```
## Verdict: CHANGES REQUESTED

## Findings
- [blocker] internal/orders/service.go:88 - Create dereferences cart.Items
  when the cart is empty -> panic. Return ErrEmptyCart before the loop.
- [major] src/components/OrderList.vue:52 - no error state; a failed fetch
  leaves the spinner forever. Render the error from useOrders().error.
- [major] internal/orders/service_test.go - no test for the empty-cart path.
- [minor] internal/orders/service.go:23 - `tmp` -> `pending` for clarity.

## What's good
- Repository interface keeps the service testable with a fake (repo.go:10-30)
- Table-driven tests cover all discount rules (service_test.go:40-120)

## Set aside
- Pagination of /orders: not in this step's plan (step 5).
```

## Acting on the result

Follow the main skill: clarify unclear items first, verify each finding, fix blockers then majors one at a time with a re-test, record deferred minors, and push back with evidence where a finding is wrong.
