---
name: blueprint
description: Turn an objective into an ordered plan of one-PR-sized steps with dependencies, parallelism, and self-contained briefs any agent can execute cold. Use when a feature, refactor, or migration spans multiple PRs; not for single-PR tasks or when the user says "just do it".
---

# Blueprint

Turn a one-line objective into a construction plan: small, ordered, independently executable steps.

## When to use

- A feature, refactor, or migration needs more than one PR
- Work will be split across agents (implementer, tester, etc.) or across sessions
- Order matters and some steps can run in parallel
- Losing context between steps would cause rework

Do not use for work that fits in a single PR or when the user says "just do it". The planner agent uses this skill; the architect agent may be consulted for the Design phase.

## Phases

### 1. Research

- Read the project structure, README, existing plans, and relevant code (see codebase-onboarding, search-first).
- Identify conventions: language, test commands, build/lint commands, branch strategy (see git-workflow).
- Note constraints: public APIs that must not break, data that must be migrated, deadlines.
- Check whether git and a remote are available; if not, plan in direct mode (no branches/PRs, each step is a checkpoint).

### 2. Design

Break the objective into steps. Rules:

- **One step = one PR**: reviewable on its own, typically under ~400 changed lines.
- **3-12 steps** is typical. Fewer means steps are too big; more means split the objective into phases.
- **Each step leaves the system working**: builds, tests pass, no half-wired features exposed (use feature flags or unexported code if needed).
- **Order by dependency**: interfaces and contracts before implementations; schema before code that uses it; tests alongside code, not at the end.
- **Mark parallelism**: two steps are parallel if neither depends on the other's output and they don't edit the same files.
- **Give each step a rollback**: revert the PR, flag off, or down-migration.
- **Flag risky steps** (data migrations, auth changes, public API changes) for extra review by architect or security-reviewer.
- **Define invariants** that must hold after every step (e.g. "all existing tests pass", "no imports from core into plugins").

### 3. Draft

Write the plan as markdown (e.g. `plans/<slug>.md`, or wherever the project keeps plans). Use the format below. Every step brief must be **self-contained**: an agent reading only that step can execute it without reading earlier steps or the conversation.

### 4. Review

Before presenting, review the plan adversarially (ideally have the architect or code-reviewer agent do it) against the checklist below. Fix every critical finding.

### 5. Present

Show the user: step count, dependency graph, which steps can run in parallel, risky steps, and open questions. Get approval before execution starts.

## Plan format

```markdown
# Plan: <objective>

**Goal**: <one sentence, observable outcome>
**Non-goals**: <explicitly out of scope>
**Invariants** (checked after every step):
- Build and full test suite pass
- <project-specific invariant>

## Dependency graph
1 -> 2 -> 4
1 -> 3 -> 4
(2 and 3 can run in parallel)

## Step 1: <title>
**Depends on**: none
**Parallel with**: none
**Agent**: implementer (+ tester)
**Risk**: low | medium | high

**Context brief**
<What exists today, which files/modules matter, relevant conventions,
decisions already made. Enough for a cold start.>

**Tasks**
- [ ] <concrete change, with file paths>
- [ ] <tests to add>

**Verification**
- `go test ./...`
- `npm run test && npm run lint`

**Exit criteria**
- <observable condition that proves the step is done>

**Rollback**: <revert PR / disable flag / down migration>
```

## Example

Objective: "Move user search from SQL LIKE to a search index."

1. Define `SearchIndex` interface and in-memory fake; tests use the fake. (no deps)
2. Implement index-backed adapter with integration tests. (depends on 1)
3. Backfill job to index existing users, idempotent and resumable. (depends on 2)
4. Write-path: index on user create/update/delete. (depends on 2; parallel with 3)
5. Switch search endpoint behind a feature flag; compare results in logs. (depends on 3, 4)
6. Enable flag, remove LIKE query and flag. (depends on 5)

## Plan review checklist

- [ ] Every step is one reviewable PR and leaves the system working
- [ ] Dependencies are correct and acyclic; no step uses something built later
- [ ] Parallel steps truly share no files or outputs
- [ ] Each brief is self-contained (file paths, conventions, decisions included)
- [ ] Each step has concrete verification commands and exit criteria
- [ ] Tests are written in the same step as the code (see tdd-workflow)
- [ ] Risky steps identified with rollback paths
- [ ] Data migrations are reversible or have a backup/restore plan
- [ ] Invariants listed and checkable
- [ ] Nothing in the goal is left unassigned; nothing in non-goals sneaks in

Anti-patterns: a final "add tests" step; a "cleanup" step that is really unplanned work; steps defined by layer ("all models", "all handlers") instead of vertical slices; briefs that say "see above"; big-bang switchover with no flag or fallback.

## Changing the plan during execution

Plans change; record changes instead of silently drifting.

- **Split** a step that grew too big into Na/Nb; update dependents.
- **Insert** a newly discovered step; place it in the graph and note why.
- **Skip** a step made unnecessary; record the reason.
- **Reorder** only if dependencies still hold.
- **Abandon** the plan if the goal changed; summarize what was completed.

Keep a short changelog at the bottom of the plan (date, change, reason). Significant design changes deserve an ADR (see architecture-decision-records).

## Executing a step

1. Hand the step's brief to the implementer (with tester for tests).
2. Run the step's verification commands and the plan invariants (see verification-loop).
3. Have code-reviewer review the PR; security-reviewer for steps flagged as risky in auth/data/secrets.
4. Mark the step done in the plan; unblock dependents.

_Adapted from [ECC](https://github.com/affaan-m/everything-claude-code) (MIT)._
