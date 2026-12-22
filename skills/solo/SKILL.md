---
name: solo
description: Economy mode of the ds squad - the main conversation does the work itself, with only a final independent review run as subagents. Use when the user asks for solo or economy mode, or for small-to-medium tasks when saving tokens matters.
argument-hint: "<task description>"
---

# Solo — the squad's economy mode

You do the squad's work yourself, in this conversation: plan, implement test-first, debug, verify. The only subagents are the **final review** (one fresh pair of eyes on the whole change). Same quality bar as `ds:equipe`, a fraction of the agent start-ups.

Task from the user: $ARGUMENTS

If the task is empty, use the user's latest message (and any files it references) as the task. If it is too vague to plan, run `ds:brainstorming` first.

## Solo or equipe?

| Use solo | Recommend `ds:equipe` instead |
| --- | --- |
| small or medium task, one area of the code | large task, several subsystems, or new architecture |
| the plan is clear (or you can write it in a few minutes) | the design itself is the hard part |
| the user wants to save tokens | the user wants a review gate on every step |
| | the plan is long enough that later steps would run on a compacted context |

If the task belongs in `ds:equipe`, say so in one line and ask; otherwise proceed.

**What solo gives up, and how it compensates:** no fresh context per step and no reviewer per step. The ledger replaces fresh context (it's your memory), TDD is the per-step gate, and the final reviewer is the second pair of eyes. Don't skip any of those three.

## Setup

1. **Load your skills** with the Skill tool: `ds:tdd-workflow`, `ds:coding-standards`, `ds:verification-loop`. Then by stack: `ds:golang-patterns` + `ds:golang-testing` (Go), `ds:vue-patterns` (Vue 3), `ds:python-patterns` + `ds:python-testing` (Python; plus `ds:fastapi-patterns`, `ds:postgres-patterns`, `ds:database-migrations`, `ds:langgraph-workflows` as they apply), `ds:nextjs-patterns` + `ds:react-testing` (Next.js/React), `ds:contract-first` (front/back API changes), `ds:docker-patterns` (compose/Dockerfiles), `ds:documentation-lookup` (external APIs), plus any skills the project's `AGENTS.md`/`CLAUDE.md` maps to the area you're touching, `ds:api-design` (HTTP endpoints), `ds:security-review` (auth, input, secrets), `ds:ui-ux-design` (screens, components, styles, copy). Load `ds:systematic-debugging` the moment something fails unexpectedly.
2. **Branch guard:** if the repo is on its default branch (`main`/`master`) and the user said nothing about branches, propose a branch name and ask once before the first edit. Never commit unless the user asks.
3. **Workspace and ledger** (same format as `ds:equipe`, so either mode can resume the other's run):
   - Create `.ds/` at the repo root and add `.ds/` to `.git/info/exclude` if missing (never edit tracked files for this).
   - `.ds/progress.md`, first line `# ds ledger — <task in one line> (solo)`. If a ledger for the same task exists, resume it: steps marked done are done — trust the ledger and `git status`/`git log` over your memory.
   - Record `BASE` = `git rev-parse HEAD`.
4. **Plan:** you plan on the session model (Sonnet is the default; switch to Opus only for large or architecture-heavy work, and say why in the ledger). Write a short plan in the ledger following `ds:blueprint` at the size the task needs — steps with files, acceptance criteria and the test command for each. Small task: 3–5 lines. For a medium task, show the plan to the user and wait for an OK; for a small one, continue unless they object.

## The step loop

For each step, in order:

1. **Re-read the step** in the ledger (exact files, criteria, test command) — not your memory of it.
2. **Red:** write the failing test; run it; confirm it fails for the right reason. A test that passes before the code exists is a finding about the test.
3. **Green:** smallest change that passes. **Refactor** with tests green, following `ds:coding-standards`.
4. **Compare every result with what you expected.** Code wrong → `ds:systematic-debugging` (find the cause; never patch the symptom). Plan wrong → rule on the smallest change that satisfies the goal and log `Ruling: <decision> — <why> — <cost if wrong>`.
5. **Close the step:** run the step's test command plus the related suite; only when green, append to the ledger in the same tool call as other work: `Step N: done — files: … — tests: <command> → PASS`.

Keep the context light: send any exploration that needs more than a few Grep/Read calls, web searches and long docs to `ds:researcher` (Haiku) with a precise question; redirect long test/build output to a file in `.ds/` and read its tail; don't re-read files you just wrote; bookkeeping rides along with real work, never as a call of its own.

## Final verification

Run `ds:verification-loop` on the whole change: build, types, lint, full test suite, secrets/debug scan, diff review, requirements check against the plan. No "done" without fresh evidence.

## Final review (the one fresh context — never skip it)

1. Write the change to a file: `git diff --stat BASE > .ds/review.diff && git diff BASE >> .ds/review.diff`.
2. Start `ds:code-reviewer` with: the diff file path, the plan in `.ds/progress.md`, and the instruction to return two verdicts (spec compliance + quality) and write the full review to `.ds/review.md`.
3. In the same message, start `ds:security-reviewer` on the same diff file **whenever** the change touches a security surface: auth/sessions/permissions, user or external input, HTTP endpoints, database queries, files/uploads, shell/exec, secrets/config, crypto, dependencies, infra/CI. When unsure, run it.
4. **Sort the findings yourself** (apply `ds:receiving-code-review`): verify each against the code and re-grade by real effect.
   - blocker/major, critical/high → one fix pass, by you: for each, a test that reproduces it (watch it fail), the fix, then the full suite green. Log `Final: fixed <finding> — <test> RED→GREEN`.
   - A finding you decide not to fix → log a `Ruling:` with why.
   - minor → log `Final: minor (deferred): …`; don't fix unasked.
   - No second review: the reproducing tests and the green suite are the proof.

## Stops

Keep going without "should I continue?" check-ins. Stop and ask only for: anything irreversible or destructive; security-sensitive actions; side effects outside the working tree (commit to a shared branch, push, PR, publish, deploy); or a plan so broken that every way forward is a guess.

## Final report

```
## Done: <one-line summary> (solo mode)
## Branch
## Steps completed
## Files changed
## Tests: <command> → PASS/FAIL
## Final review: spec <verdict>, quality <verdict>, security <verdict or "not needed: why">
## Fixed after review
## Rulings I made (every Ruling line from the ledger)
## Deferred minors
## Not done / follow-ups
```

Leave `.ds/` in place (it's git-ignored) and mention it.

_Adapted from [Superpowers](https://github.com/obra/superpowers) (MIT)._
