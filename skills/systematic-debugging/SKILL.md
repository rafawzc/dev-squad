---
name: systematic-debugging
description: Four-phase root-cause debugging - investigate, compare against working code, test one hypothesis at a time, then fix with a failing test. Use for any bug, failing or flaky test, build failure, crash, or unexpected behavior, before proposing a fix.
---

# Systematic Debugging

Find the root cause before changing code. A fix applied to a symptom moves the bug; guess-and-check thrashing is slower than investigation, even under time pressure.

## The rule

```
NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST
```

Until Phase 1 is done, do not propose a fix.

## When to use

Any technical issue: test failures, production bugs, unexpected behavior, performance problems, build failures, integration issues. Especially when:

- Under time pressure, or a "quick fix" seems obvious
- A previous fix did not work, or several have been tried
- You do not fully understand why it fails

Simple bugs have root causes too; the process is fast when the bug is simple.

## Phase 1: Root cause investigation

1. **Read the error completely.** Full message, full stack trace, line numbers, file paths, error codes, warnings above the failure. The answer is often already there.
2. **Reproduce reliably.** Exact steps, inputs, environment. Does it happen every time? If not reproducible, gather more data; do not guess.
3. **Check recent changes.** `git log`, `git diff`, dependency bumps, config and environment differences. `git bisect` when a known-good commit exists.
4. **Instrument component boundaries** in multi-layer systems (CI -> build -> deploy, handler -> service -> DB, component -> store -> API). For each boundary, log what enters, what exits, and the config/env each layer actually sees. Run once, find the layer where good data turns bad, then investigate only that layer.
5. **Trace data flow backward.** When the error surfaces deep in a call stack, ask what called this with the bad value, and keep going up until you find where it originated. Fix at the source.

Read [references/root-cause-tracing.md](references/root-cause-tracing.md) when the failure is deep in a call chain, the origin of a bad value is unclear, or a test leaves pollution and you do not know which one.

Boundary instrumentation example:

```go
slog.Debug("repo.Save in", "order_id", o.ID, "status", o.Status, "dsn_set", cfg.DSN != "")
```

```ts
console.error('[debug] api.createOrder out', { status: res.status, body: await res.clone().text() })
```

Remove temporary instrumentation before finishing (verification-loop scans for it).

## Phase 2: Pattern analysis

1. **Find a working example** of similar code in the same codebase.
2. **Read the reference completely** if you are implementing a known pattern (docs, library example, sibling module). Do not skim and adapt.
3. **List every difference** between working and broken, however small. Do not assume "that can't matter".
4. **Map dependencies**: required config, environment, initialization order, assumptions about inputs.

## Phase 3: Hypothesis and testing

1. **State one hypothesis**, written down: "X is the root cause because Y."
2. **Test it minimally**: the smallest change or probe that would confirm or refute it. One variable at a time.
3. **Evaluate**: confirmed -> Phase 4. Refuted -> revert the probe and form a new hypothesis. Never stack another change on a failed one.
4. **When you don't know**, say "I don't understand X" and gather more data or ask. Do not pretend.

## Phase 4: Implementation

1. **Write a failing test** that reproduces the bug: the simplest reproduction, automated if at all possible (a one-off script if there is no framework). Follow tdd-workflow: watch it fail for the reason you diagnosed.
2. **Apply one fix** that addresses the root cause. No "while I'm here" improvements, no bundled refactoring.
3. **Verify**: the new test passes, the full suite passes, and the original symptom is gone. Follow verification-loop before claiming it is fixed.
4. **Consider defense in depth**: after fixing at the source, add validation at the other layers the bad data passed through so the bug becomes structurally impossible. Read [references/defense-in-depth.md](references/defense-in-depth.md) when the bug came from invalid data crossing several layers.

### If the fix does not work

- Count the attempts. Fewer than 3: return to Phase 1 with what you just learned.
- **3 or more failed fixes: stop fixing.** This usually signals a design problem, not a bad hypothesis. Signs: each fix reveals new shared state or coupling elsewhere; each fix creates new symptoms; the "real" fix needs a large refactor.
- Question the fundamentals: is this pattern sound, or are we continuing out of inertia? Bring it to the user (or the architect agent) with the evidence before attempting another fix.

## Flaky and timing-dependent failures

Tests that pass alone and fail in CI or in parallel usually guess at timing (`sleep`, `setTimeout`, fixed waits) or share state between tests. Wait for the actual condition, not a duration, and give each test its own state.

Read [references/condition-based-waiting.md](references/condition-based-waiting.md) when a test uses sleeps or fixed timeouts, is flaky under load, or waits on async work.

## When there is no root cause

If investigation shows the cause is truly environmental, external, or timing-dependent:

1. Document what you investigated and ruled out.
2. Implement explicit handling (retry with backoff, timeout, clear error message; see error-handling).
3. Add logging or metrics so the next occurrence leaves evidence.

Most "no root cause" conclusions are incomplete investigations; be sure before choosing this path.

## Red flags - stop and return to Phase 1

- "Quick fix for now, investigate later"
- "Just try changing X and see"
- Several changes at once, then rerun the tests
- "Skip the test, I'll check it manually"
- "It's probably X" without evidence
- "I don't fully understand, but this might work"
- "The pattern says X, but I'll adapt it"
- A list of fixes proposed before any data flow was traced
- "One more attempt" after two or more failures
- Each fix reveals a new problem in a different place

Signals from the user that you are off track: "is that actually happening?", "will that show us...?", "stop guessing", "we're stuck". Each means: stop proposing, gather evidence.

## Rationalizations to reject

| Excuse | Reality |
|--------|---------|
| "It's simple, no process needed" | Simple bugs have root causes; the process is quick for them. |
| "Emergency, no time" | Systematic debugging is faster than thrashing. |
| "Try this first, investigate after" | The first fix sets the pattern; untested guesses pile up. |
| "I'll write the test once the fix works" | Untested fixes do not stick. |
| "Several fixes at once saves time" | You cannot tell which one worked, and new bugs hide. |
| "I see the problem" | Seeing a symptom is not understanding the cause. |

## Quick reference

| Phase | Activities | Exit criterion |
|-------|-----------|----------------|
| 1. Root cause | Read errors, reproduce, check changes, instrument, trace | You know what fails and why |
| 2. Pattern | Working example, read reference, list differences | Differences identified |
| 3. Hypothesis | One theory, minimal probe | Confirmed, or new hypothesis |
| 4. Implementation | Failing test, single fix, verify | Bug gone, full suite green |

## Reporting

State the symptom, the root cause (file:line and why), the evidence that confirmed it, the fix, and the test that now guards it. If you stopped after 3 failed fixes, report the attempts and the suspected design issue instead of a fix.

_Adapted from [Superpowers](https://github.com/obra/superpowers) (MIT)._
