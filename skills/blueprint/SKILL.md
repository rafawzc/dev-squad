---
name: blueprint
description: Turn an objective or approved spec into an ordered plan of PR-sized steps, each broken into bite-sized tasks with exact files, signatures, test code, commands and expected output. Use when work spans multiple PRs or agents; not for single-PR tasks or when the user says "just do it".
---

# Blueprint

Turn a one-line objective (or an approved spec from brainstorming) into a construction plan: small, ordered, independently executable steps, each made of bite-sized tasks an agent can execute cold.

Write for an engineer who knows the language well but has never seen this codebase or the conversation. They will make reasonable choices wherever the plan leaves one open. What they cannot know is what you decided: which files, which names and signatures, which values, which tests prove each task. Document exactly those. DRY, YAGNI, test-first, frequent commits.

## When to use

- A feature, refactor, or migration needs more than one PR
- Work will be split across agents (implementer, tester, etc.) or across sessions
- Order matters and some steps can run in parallel
- Losing context between steps would cause rework

Do not use for work that fits in a single PR or when the user says "just do it". If the objective is still vague (unclear goal, users, or scope), run brainstorming first and plan from its spec. The planner agent uses this skill; the architect agent may be consulted for the Design phase.

## Phases

### 1. Research

- Read the project structure, README, existing plans, the spec if there is one, and relevant code (see codebase-onboarding, search-first).
- Identify conventions: language, test commands, build/lint commands, branch strategy (see git-workflow).
- Note constraints: public APIs that must not break, data that must be migrated, deadlines.
- Check whether git and a remote are available; if not, plan in direct mode (no branches/PRs, each step is a checkpoint).
- **Scope check**: if the objective covers several independent subsystems, propose one plan per subsystem. Each plan must produce working, testable software on its own.

### 2. Design

**Map the files first.** Before defining steps, list which files will be created or modified and what each is responsible for. This is where decomposition gets locked in.

- One clear responsibility per file; clear boundaries and interfaces between units.
- Prefer small, focused files: they are easier to hold in context and edit reliably.
- Files that change together live together. Split by responsibility, not by technical layer.
- In existing codebases follow established patterns; only plan a split of a file you are already modifying and that has become unwieldy.

Then break the objective into steps. Rules:

- **One step = one PR**: reviewable on its own, typically under ~400 changed lines.
- **3-12 steps** is typical. Fewer means steps are too big; more means split the objective into phases.
- **Each step leaves the system working**: builds, tests pass, no half-wired features exposed (use feature flags or unexported code if needed).
- **Order by dependency**: interfaces and contracts before implementations; schema before code that uses it; tests alongside code, not at the end.
- **Mark parallelism**: two steps are parallel if neither depends on the other's output and they don't edit the same files.
- **Give each step a rollback**: revert the PR, flag off, or down-migration.
- **Flag risky steps** (data migrations, auth changes, public API changes) for extra review by architect or security-reviewer.
- **Define invariants** that must hold after every step (e.g. "all existing tests pass", "no imports from core into plugins").

**Right-size the tasks inside a step.** A task is the smallest unit with its own test cycle that a reviewer could reject while approving its neighbor. Fold setup, config, scaffolding, and docs into the task whose deliverable needs them. Each task ends with an independently testable deliverable.

**Each task is a few bite-sized actions with a checkable result** (2-5 minutes each):

1. Write the failing test (code shown)
2. Run it; confirm it fails, with the expected failure message
3. Implement the minimal code (exact signature and file)
4. Run it; confirm it passes
5. Commit (only if the user wants commits; otherwise leave the change uncommitted for review)

### 3. Draft

Write the plan as markdown (e.g. `docs/plans/YYYY-MM-DD-<slug>.md`, or wherever the project keeps plans; the user's preference wins). Use the format below. Every step brief must be **self-contained**: an agent reading only that step can execute it without reading earlier steps or the conversation.

### 4. Review

Run the self-review below, then review the plan adversarially (ideally have the architect or code-reviewer agent do it) against the checklist. Fix every critical finding.

### 5. Present

Show the user: plan path, step count, dependency graph, which steps can run in parallel, risky steps, and open questions. Get approval before execution starts.

## Plan format

```markdown
# Plan: <objective>

**Goal**: <one sentence, observable outcome>
**Architecture**: <2-3 sentences on the approach>
**Tech stack**: <key languages, frameworks, libraries>
**Spec**: <path to the spec/design doc, if any; executors read both>
**Non-goals**: <explicitly out of scope>
**Invariants** (checked after every step):
- Build and full test suite pass
- <project-specific invariant>

## Global constraints
<Project-wide requirements copied verbatim from the spec: version floors,
dependency limits, naming and copy rules, platforms. One line each.
Every task implicitly includes these.>

## Review focus
<Up to five inputs or failure modes the spec implies but no test covers yet,
most likely first (empty input, concurrent edits, timezone, huge payload...).
Each line gets a test added to the task that owns the code.>

## File map
- Create `internal/search/index.go` - SearchIndex interface + in-memory fake
- Modify `internal/user/service.go` - call index on write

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

**Interfaces**
- Consumes: <exact signatures from earlier steps>
- Produces: <exact names, params, return types later steps rely on>

### Task 1.1: <component>
**Files**: Create `exact/path`, Modify `exact/path`, Test `exact/path_test`
- [ ] Write failing test `TestX` (code block with exact assertions)
- [ ] Run `go test ./internal/x -run TestX` - expect FAIL: "undefined: X"
- [ ] Implement `func X(ctx context.Context, in Input) (Output, error)` in `exact/path`
- [ ] Run the same command - expect PASS
- [ ] Commit (if the user wants commits): `feat(x): add X`

**Verification**
- `go test ./...`
- `npm run test && npm run lint`

**Exit criteria**
- <observable condition that proves the step is done>

**Rollback**: <revert PR / disable flag / down migration>
```

A fully worked step in Go and TypeScript/Vue: read `references/task-template.md` when drafting your first step or when unsure how much detail a task needs.

## What a task line must contain

A task line is done when the implementer can write exactly one reasonable thing from it: unambiguous, not exhaustive.

- **Test**: the test name and its assertions as code, with the spec's exact values.
- **Code**: exact signature (name, params, return type), the file, and any values the spec pins. The body only when the signature and tests don't determine the algorithm, or for exact copy (messages, labels) the spec fixes.
- **Verification**: the exact command and the output that means it passed or failed as expected.
- **Reference to another step**: point to its Interfaces block; don't repeat its code.

**No placeholders.** These are plan failures: "TBD", "TODO", "implement later", "handle edge cases", "add appropriate validation/error handling", "write tests for the above" (without the tests), "similar to Task N" (repeat what is needed), or a type or function no task defines.

**No transcripts either.** A plan longer than the code it describes has written the code instead. If code blocks are most of the document, replace bodies with signatures, test names and assertions.

## Example

Objective: "Move user search from SQL LIKE to a search index."

1. Define `SearchIndex` interface and in-memory fake; tests use the fake. (no deps)
2. Implement index-backed adapter with integration tests. (depends on 1)
3. Backfill job to index existing users, idempotent and resumable. (depends on 2)
4. Write-path: index on user create/update/delete. (depends on 2; parallel with 3)
5. Switch search endpoint behind a feature flag; compare results in logs. (depends on 3, 4)
6. Enable flag, remove LIKE query and flag. (depends on 5)

## Self-review (run it yourself after drafting)

1. **Spec coverage**: for each requirement in the spec or goal, point to the task that implements it. Add a task for any gap.
2. **Placeholder scan**: search for the red-flag phrases above; fix each.
3. **Type consistency**: names, signatures and fields used in later steps match earlier definitions (`clearLayers()` in step 3 vs `clearFullLayers()` in step 7 is a bug).
4. **Review focus**: each listed input or failure mode has a test in its owning task. An empty section means you checked, not that you skipped.
5. **Proportion**: the plan is not several times longer than the spec or the expected code.

Fix issues inline and move on.

## Plan review checklist

- [ ] Every step is one reviewable PR and leaves the system working
- [ ] Dependencies are correct and acyclic; no step uses something built later
- [ ] Parallel steps truly share no files or outputs
- [ ] Each brief is self-contained (file paths, conventions, decisions included)
- [ ] Every task names exact files, signatures, test code, commands and expected output
- [ ] Each step has concrete verification commands and exit criteria
- [ ] Tests are written in the same step as the code (see tdd-workflow)
- [ ] Risky steps identified with rollback paths
- [ ] Data migrations are reversible or have a backup/restore plan
- [ ] Invariants listed and checkable
- [ ] Nothing in the goal is left unassigned; nothing in non-goals sneaks in

Anti-patterns: a final "add tests" step; a "cleanup" step that is really unplanned work; steps defined by layer ("all models", "all handlers") instead of vertical slices; briefs that say "see above"; big-bang switchover with no flag or fallback; placeholder lines; plans that contain the whole program.

## Changing the plan during execution

Plans change; record changes instead of silently drifting.

- **Split** a step that grew too big into Na/Nb; update dependents.
- **Insert** a newly discovered step; place it in the graph and note why.
- **Skip** a step made unnecessary; record the reason.
- **Reorder** only if dependencies still hold.
- **Abandon** the plan if the goal changed; summarize what was completed.

Keep a short changelog at the bottom of the plan (date, change, reason). Significant design changes deserve an ADR (see architecture-decision-records).

## Executing a step

1. Optionally isolate the work in a worktree (see git-workflow) and confirm the baseline tests pass.
2. Hand the step's brief to the implementer (with tester for tests). The implementer works task by task, checking each box.
3. Run the step's verification commands and the plan invariants (see verification-loop).
4. Have code-reviewer review the PR; security-reviewer for steps flagged as risky in auth/data/secrets. Act on findings per receiving-code-review.
5. Mark the step done in the plan; unblock dependents.
6. When all steps are done, finish the branch per git-workflow (verify, then merge / PR / keep, as the user chooses).

_Adapted from [ECC](https://github.com/affaan-m/everything-claude-code) and [Superpowers](https://github.com/obra/superpowers) (MIT)._
