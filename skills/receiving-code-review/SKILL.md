---
name: receiving-code-review
description: Act on code review findings rigorously - verify each one against the code, clarify unclear items before changing anything, push back with evidence when a finding is wrong, and fix one at a time with a re-test. Use when the implementer or debugger receives reviewer, security, or user feedback.
---

# Receiving Code Review

Review feedback is a claim about the code, not an order. Verify it, then act.

**Core rule:** verify before implementing, ask before assuming, technical correctness over social comfort.

Used by the implementer and debugger when acting on findings from code-reviewer, security-reviewer, tester, an external reviewer, or the user. The same rules apply to findings from a review you requested (see "Requesting a review" below).

## The response pattern

1. **Read** all the feedback before touching anything.
2. **Understand**: restate each item as a technical requirement in your own words. If you can't, it's unclear.
3. **Verify**: check it against the actual code, tests, and call sites. Is the problem real here?
4. **Evaluate**: is the suggested fix right for this codebase, stack, and its constraints?
5. **Respond**: technical acknowledgment, a clarifying question, or reasoned pushback.
6. **Implement**: one item at a time, re-test after each.

## Clarify first

If any item is unclear, **stop: change nothing yet**. Items are often related; a partial understanding produces a wrong partial fix.

```
Findings 1-6. Items 1, 2, 3, 6 are clear. 4 and 5 are not.
Wrong: fix 1, 2, 3, 6 now and ask about 4 and 5 later.
Right: "1, 2, 3 and 6 are clear. Before changing anything: in 4, does
'validate the payload' mean schema validation at the handler or the
domain check in Order.Validate? In 5, which call is the N+1 - the
list query or the per-row price lookup?"
```

As a subagent without a way to ask, report the unclear items back to the caller with your question instead of guessing.

## Verify each finding

For every finding, before changing code:

- **Is it real?** Reproduce it: read the code path, write a failing test, or run the scenario. A finding you can't reproduce is a question, not a fix.
- **Does the fix break something?** Check callers, other platforms and versions, public contracts.
- **Is there a reason for the current code?** Check `git log -L` / `git blame`, comments, ADRs (see architecture-decision-records), and tests that pin the current behavior.
- **Does the reviewer have full context?** Reviewers see a diff; they may miss a guard upstream or a constraint elsewhere.
- **Does it conflict with a decision the user made?** Then stop and raise it with the user; don't silently pick a side.
- **Can't verify?** Say so: "I can't confirm this without a production trace of the timeout. Investigate, ask, or proceed?"

### YAGNI check

When a reviewer asks to "implement it properly" (more options, metrics, export, config), check whether anyone uses the thing:

```
grep -rn "ExportOrdersCSV\|exportOrdersCsv" .
-> no callers: "Nothing calls this endpoint. Remove it instead (YAGNI)? Or is there usage I'm missing?"
-> callers exist: implement it properly.
```

## Order of work

1. Clarify every unclear item first.
2. **blocker**: wrong behavior, data loss, crash, security, broken build/tests. Fix now.
3. **major**: likely bugs, missing tests for important paths, maintainability problems. Fix before the step is done.
4. **minor / nit**: style, naming, polish. Fix if cheap and in scope; otherwise record as a deferred item (in the plan or the PR description), never silently drop.

Reviewers using Critical / Important / Minor map to blocker / major / minor. Judge severity by the actual effect, not the label: re-rank if a "nit" hides a bug or a "blocker" is cosmetic, and say so.

For each fix: write or adjust a test that fails without the fix (see tdd-workflow), make the smallest change, run the related tests, then move on. After the last item run the full suite and verification-loop to catch regressions. If you are committing (only when the user wants commits), commit fixes separately or with `--fixup` (see git-workflow) so the reviewer can check each one.

## Pushing back

Push back when the suggestion:

- breaks existing behavior or a public contract
- is based on missing context (a guard, an invariant, a caller the diff didn't show)
- adds unused features (YAGNI)
- is technically wrong for this language, framework, or version
- ignores legacy or compatibility constraints
- conflicts with an architectural decision the user or an ADR made

How: state the evidence, not an opinion. Point to code, tests, docs, or a command output. Ask a specific question if you might be wrong. Escalate to the user (or architect) if it's architectural.

```
Reviewer: "Use errors.Is instead of comparing err == sql.ErrNoRows."
Check: repository.go:42 already wraps with %w, so == would fail on wrapped
errors. The finding is correct. -> Fix it.

Reviewer: "Remove the legacy v1 date parser."
Check: go.mod targets clients pinned to API v1; contract test
TestV1DateFormat (api/v1_test.go:88) depends on it. -> Push back:
"v1 clients still send DD/MM/YYYY (TestV1DateFormat). Removing the parser
breaks them. Drop v1 support, or keep the parser and fix the timezone bug
you spotted in it?"
```

If you pushed back and were wrong, say so plainly and move on: "Checked: `useCart` is also used by the checkout page, so the reactivity bug is real. Fixing." No long apology, no defending the pushback.

## Responding

When a finding is correct, act and state what changed:

- "Fixed: `parseAmount` now rejects negative values (money.go:31), test added."
- "Good catch: the watcher didn't clean up the AbortController on unmount. Fixed in useUserSearch.ts:40."

Avoid performative agreement ("You're absolutely right!", "Great point!") and announcing work before verifying ("Let me implement that now"). The code and the test show you heard the feedback.

On a hosted PR, reply in the inline comment thread for that finding, not as a top-level comment.

## Output to the caller

```
## Review response
- [blocker] api/orders.go:88 nil deref on empty cart - FIXED (test TestCreateOrder_EmptyCart)
- [major] OrderList.vue:52 missing error state - FIXED
- [major] repo.go:40 "use a transaction" - PUSHED BACK: single statement, already atomic (see test X)
- [minor] rename tmp -> pending - DEFERRED (out of scope, noted in plan)
- [?] item 5 - NEEDS CLARIFICATION: <question>
Tests: go test ./... PASS; npm run test PASS
```

## Requesting a review

Request a review after each plan step, after a complex bug fix, before merging, or when stuck. Give the reviewer crafted context, not your session history:

- **What was built**: one or two sentences.
- **Requirements**: the plan step, spec, or issue it implements.
- **Range**: base and head commits (`git merge-base origin/main HEAD`, `git rev-parse HEAD`).
- **Focus**: risky areas, deviations from the plan and why, what you're unsure about.

The full request template, reviewer checklist, severity calibration, and an example review: read `references/requesting-review.md` when asking a reviewer for a review or judging whether a review you received is well-formed.

## Common mistakes

| Mistake | Fix |
|---------|-----|
| Performative agreement | State the requirement or just fix it |
| Blind implementation | Verify against the code first |
| Batching many fixes, testing once | One at a time, test each |
| Assuming the reviewer is right | Check whether it breaks something |
| Avoiding pushback | Correctness beats comfort; bring evidence |
| Implementing the clear half | Clarify all items first |
| Can't verify, proceed anyway | State the limitation, ask for direction |
| Dropping minor findings silently | Fix or record as deferred |

_Adapted from [Superpowers](https://github.com/obra/superpowers) (MIT)._
