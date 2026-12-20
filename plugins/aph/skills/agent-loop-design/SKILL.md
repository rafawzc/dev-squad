---
name: agent-loop-design
description: Design and review bounded agent loops (generate-audit-revise, refine, retry-until-valid) with decidable exits, independent judges, anti-gaming boundaries, iteration and cost caps, and a human final call. Use when building or reviewing any loop where an agent iterates toward a goal.
---

# Agent Loop Design

A loop needs a goal a machine can decide, a judge that isn't the defendant, limits that stop it, and a human who owns the final call.

## When to use

- Designing a creator ↔ auditor revision cycle, a research refinement loop or a retry-until-valid step
- Reviewing a loop that spins, burns budget, or "passes" while the output is still bad
- Not for single calls or simple scheduled jobs

## Two levels of feedback

| Level | Owner | Job |
|-------|-------|-----|
| Execution | The loop | Close the gap to an explicit, checkable target |
| Judgment | A human | Decide whether the target is right and whether the result is good enough to ship |

The loop never approves its own result for publication or spend. It ends in a state that waits for a human.

## Design a loop

1. **Decidable exit**: write the done condition as checks a program can evaluate: schema valid, all audit criteria ≥ threshold, no `critical` findings, files open, word count in range. "Make it good" is not an exit condition.
2. **Independent judge**: the auditor is a separate step with its own prompt, rubric and preferably a different model or deterministic checks. The generator never grades itself.
3. **Boundaries (what must not change)**: alongside the done condition, list what the generator may not do to pass: remove required sections, drop sources, change the promise, shorten below the minimum, delete failing checks, edit the rubric.
4. **Front-load clarification**: every question is settled before the loop starts (brief, audience, format, constraints). Mid-loop, the agent won't ask; it will finish the wrong thing.
5. **Limits**: max iterations (e.g. 3), max cost per loop (budget guard), max wall time. Hitting a limit ends in `needs_human` with the last version and the open findings, not in silent success.
6. **Progress check**: if the audit score doesn't improve between iterations or the same findings repeat, stop early.
7. **Persist every iteration**: version, audit result, findings, cost. The human sees the history, not just the final output.

```python
for attempt in range(1, MAX_REVISIONS + 1):
    audit = await auditor.run(product, rubric)                 # independent judge
    await store.save_iteration(product.version, audit)
    if audit.passed and not audit.boundary_violations:
        return Outcome.AWAITING_HUMAN_APPROVAL
    if audit.score <= previous_score:                         # no progress
        break
    product = await creator.revise(product, audit.findings, boundaries=BOUNDARIES)
    previous_score = audit.score
return Outcome.NEEDS_HUMAN                                     # limits hit or stalled
```

## Review checklist (any hit sends the loop back)

| # | Failure mode | Question |
|---|--------------|----------|
| 1 | Vague goal → spins and spends | Can the exit be evaluated as yes/no by code? |
| 2 | Self-judging → confident and wrong | Is the judge independent of the generator, with explicit criteria? |
| 3 | Gaming the check → passes by cutting corners | Are boundaries listed and checked, not just the done condition? |
| 4 | Clarification mid-run → wrong answer finished | Was everything ambiguous settled before start? |
| 5 | Unbounded → runaway cost | Are iterations, cost and time capped, ending in `needs_human`? |
| 6 | Stale context → errors compound | Are the inputs (brief, rubric, evidence) current and versioned? |

## Red lines

- The loop's final state for anything external (publish, spend, approve) is "waiting for a human", always.
- A loop that can change its own rules, rubric or limits needs stricter review, not looser.
- If a failure would be costly to undo, the authority to act stays with a human, however good the loop's track record.
