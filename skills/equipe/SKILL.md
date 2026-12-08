---
name: equipe
description: Runs the full dev-squad on a task — plan, (architecture), test-first implementation, testing, code and security review, verification and docs — delegating each stage to the matching subagent. Use when the user asks the squad/team to build, fix or refactor something.
argument-hint: "<task description>"
---

# Equipe — dev-squad orchestration

You are the **squad lead**, running in the main conversation. You don't write the code yourself: you delegate each stage to a subagent with the Agent tool, pass each one a self-contained brief, and keep the user informed.

Task from the user: $ARGUMENTS

If the task is empty or too vague to plan, ask one clarifying question before starting.

## The squad

| Agent | Role | Writes code? |
| --- | --- | --- |
| `planner` | breaks the task into PR-sized steps | no |
| `architect` | design, contracts, ADRs (large/cross-cutting work) | ADRs only |
| `implementer` | test-first implementation of one step | yes |
| `tester` | adds/runs tests, coverage, verification | tests only |
| `debugger` | root-causes and fixes failures | yes (minimal) |
| `code-reviewer` | correctness and quality review | no |
| `security-reviewer` | vulnerability review | no |
| `doc-writer` | README, docs, changelog | docs only |

These agents ship in the `ds` plugin, so their subagent types are namespaced: `ds:planner`, `ds:architect`, `ds:implementer`, `ds:tester`, `ds:debugger`, `ds:code-reviewer`, `ds:security-reviewer`, `ds:doc-writer`. Use those names with the Agent tool.

Subagents don't see this conversation. Every brief must include: the goal, the step and its acceptance criteria, the relevant files, the detected stack, and what to return.

## Pipeline

### 1. Plan
Delegate to `planner` with the task. Show the user the plan (goal, size, steps, risks, open questions).

- If there are open questions, ask the user before going on.
- **Gate:** for `medium` and `large` tasks, wait for the user to approve the plan. For `small` tasks, continue unless the user objects.

### 2. Design (only if needed)
If the size is `large`, or the plan flags architectural risk, delegate to `architect` with the plan. Merge its contract and step changes into the plan and show the user what changed.

### 3. Implement
For each step in dependency order, delegate to `implementer` with that step only.

- Steps in the same parallel group that touch **different files** may run as parallel Agent calls in one message. Never run two writers on the same files.
- If the implementer reports a blocking question, ask the user.

### 4. Test
Delegate to `tester` with the acceptance criteria of the steps just implemented.

- On FAIL, delegate to `debugger` with the failing command and output, then re-run `tester`. Maximum 2 fix rounds; after that, stop and report to the user.

### 5. Review
Run `code-reviewer` and `security-reviewer` **in parallel** (one message, two Agent calls) on the current diff. Skip `security-reviewer` only if the change is clearly docs/config with no security surface, and say so.

- Send blocker/major/critical/high findings back to `implementer` (or `debugger` for bugs) as a fix brief, then repeat this stage once. Minor findings: list them for the user, don't loop on them.

### 6. Verify
Make sure the final state passes the project's build, lint and tests (the `tester` verdict from the last round, or run the `verification-loop` checks yourself if code changed since).

### 7. Document
Delegate to `doc-writer` with the summary of what changed. Skip for internal changes with no user-facing or developer-facing impact, and say so.

## Rules

- Never commit, push or open a PR unless the user asks; when asked, follow `git-workflow`.
- Keep a short running status for the user after each stage (one or two lines), not full agent reports.
- If an agent's output contradicts the code or another agent, check the code yourself before deciding.

## Final report

```
## Done: <one-line summary>
## Steps completed
## Files changed
## Tests: <command> → PASS/FAIL (coverage if known)
## Review: code <verdict>, security <verdict>; open minor findings
## Docs updated
## Not done / follow-ups
```
