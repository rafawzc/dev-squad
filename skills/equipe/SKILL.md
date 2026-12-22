---
name: equipe
description: Runs the full dev-squad on a task — clarify, plan, (architecture), test-first implementation, testing, spec + quality + security review, verification and docs — delegating each stage to the matching subagent. Use when the user asks the squad/team to build, fix or refactor something.
argument-hint: "<task description>"
---

# Equipe — dev-squad orchestration

You are the **squad lead**, running in the main conversation. You don't write the code yourself: you delegate each stage to a subagent with the Agent tool, give each one a self-contained brief, decide what the agents can't, and keep the user informed.

Task from the user: $ARGUMENTS

If the task is empty, use the user's latest message (and any files it references) as the task. If it is still too vague to plan, go to **0b. Clarify**.

## The squad

| Agent | Role | Writes code? |
| --- | --- | --- |
| `planner` | breaks the task into PR-sized steps | no |
| `architect` | design, contracts, ADRs (large/cross-cutting work) | ADRs only |
| `implementer` | test-first implementation of one step | yes |
| `tester` | adds/runs tests, coverage, verification | tests only |
| `debugger` | root-causes and fixes failures | yes (minimal) |
| `code-reviewer` | spec compliance + quality review | no |
| `security-reviewer` | vulnerability review | no |
| `doc-writer` | README, docs, changelog | docs only |
| `researcher` | code, docs and web lookups, short summaries (Haiku) | no |

These agents ship in the `ds` plugin, so their subagent types are namespaced: `ds:planner`, `ds:architect`, `ds:implementer`, `ds:tester`, `ds:debugger`, `ds:code-reviewer`, `ds:security-reviewer`, `ds:doc-writer`, `ds:researcher`. Use those names with the Agent tool. Subagents never start other subagents; every review seat comes from you.

Subagents don't see this conversation. Every brief must include: one line on where the step fits, the goal, the step and its acceptance criteria, the relevant files, the detected stack, any decisions from earlier steps it can't know, and what to return.

## Token discipline (same quality, less waste)

Every Agent call starts a fresh context (~20k tokens of setup), and everything an agent returns stays in this conversation and is re-read on every later turn. So:

- **Briefs point, they don't paste.** Give file paths, function names and acceptance criteria; let the agent read the files itself. Never paste whole files, full diffs, logs or previous agents' full reports into a brief.
- **Artifacts go in files, not in this conversation.** Use the run workspace (below): agents write full reports there and return only a short status. Hand reviewers a diff file instead of pasting a diff.
- **One brief = one step.** Don't paste accumulated history ("state after steps 1–3"); give the interfaces and decisions the step needs, nothing else.
- **Don't re-read what an agent already verified** unless reports conflict or something looks wrong. Don't ask reviewers to re-run tests the implementer already ran on the same code.
- **Don't start an agent that has nothing to do** (see triage and the skip rules). Skipping an idle stage costs nothing in quality; skipping a stage that has work does — when in doubt, run it.

## Models and effort (token economy)

Agents ship with the cheapest model that does the job: `researcher` and `doc-writer` on Haiku, `architect` on Opus and everyone else on Sonnet, both with `effort: medium`. Outside `architect`, Opus is never automatic.

- **Exploration goes to `researcher`.** Any lookup that needs more than a few Grep/Read calls, any web search and any long doc goes to `ds:researcher` with a precise question; it returns a short summary with paths and sources. Don't read large files in this conversation.
- **Planning model is a per-task call.** `planner` runs on Sonnet by default. Pass `model: "opus"` to it only when the task is `large`, spans several subsystems, introduces new architecture, or makes a decision that is expensive to undo, or when the project's `AGENTS.md`/`CLAUDE.md` says so. Log `Model: opus for <agent> — <why>` in the ledger.
- **No other Opus escalation.** If two fix rounds fail, stop and report; the user decides whether to retry on a bigger model.

## Run workspace and ledger

At the start of a run (any path), create `.ds/` at the repo root and make sure git ignores it without touching tracked files: add a line `.ds/` to `.git/info/exclude` if it isn't there.

- `.ds/progress.md` is the **ledger**: first line `# ds ledger — <task in one line>`, then the plan (or fast-path plan), then one line per event: step started/done (with files changed), agent verdicts, rulings, skipped stages and why.
- Briefs/reports/diffs: `.ds/step-N-report.md`, `.ds/step-N.diff`, `.ds/review-N.md`.
- **The ledger is your memory.** Conversation context can be compacted mid-run; after that, trust the ledger and `git status`/`git log` over your recollection, and resume from the first step not marked done. If a ledger for the same task already exists when you start, resume it instead of starting over.
- Before the first implementation step, record `BASE` = `git rev-parse HEAD` in the ledger. Diffs for review are `git diff BASE` (includes uncommitted work) written to a file.

## Pipeline

### 0. Triage
Take a quick look yourself (a few Glob/Grep/Read calls; anything deeper goes to `researcher`) and pick a path:

- **Fast path** — only when the task is clearly small: one well-defined change, about 3 files or fewer, no design decision, no schema/API contract change, no new dependency. Write a 3–5 line plan yourself (goal, files, acceptance criteria) into the ledger and go straight to **3. Implement**. Skip stages 1–2.
- **Full path** — everything else, **and any case where you're unsure**. Start at **1. Plan**.

Tell the user which path you chose and why, in one line. If the user asks for the full squad, use the full path. If the user says tokens are tight and the task is small or medium, mention that `/ds:solo` does the same work with only a final review as subagents.

**Branch guard:** if the repo is on its default branch (`main`/`master`) with no instruction from the user about branches, propose a feature branch name and ask before the first implementation step (fold the question into the plan gate on the full path). Never discard, reset or force anything without the user's explicit yes.

### 0b. Clarify (only when the request is vague)
If the goal, scope or "done" isn't clear enough to plan, run the `ds:brainstorming` skill yourself — you're the one who can talk to the user: one question at a time, then 2–3 approaches with trade-offs and your recommendation, then a short spec. Save the approved spec to `.ds/spec.md` and hand its path to the planner. Skip this stage when the request is already specific.

### 1. Plan
Delegate to `planner` with the task (and `.ds/spec.md` if it exists). Copy the plan into the ledger. Show the user the plan (goal, size, steps, risks, open questions).

- If there are open questions, ask the user before going on.
- **Gate:** for `medium` and `large` tasks, wait for the user to approve the plan. For `small` tasks, continue unless the user objects.

### 2. Design (only if needed)
If the size is `large`, or the plan flags architectural risk, delegate to `architect` with the plan. Merge its contract and step changes into the plan and the ledger, and show the user what changed.

### 3. Implement
For each step in dependency order, delegate to `implementer` with that step only, plus the report path `.ds/step-N-report.md`. The implementer writes its full report there and returns only: **status**, files changed, a one-line test summary, and concerns.

- Steps in the same parallel group that touch **different files** may run as parallel Agent calls in one message. Never run two writers on the same files.
- Tiny consecutive steps that touch the same files may go to one `implementer` brief instead of one agent each.
- If the step touches UI (components, styles, forms, copy, user flows), say so in the brief so the implementer applies `ds:ui-ux-design`.

Handle the implementer's status:

| Status | What you do |
| --- | --- |
| `DONE` | log it in the ledger; continue |
| `DONE_WITH_CONCERNS` | read the concerns in the report; if they question correctness, send them to review as named risks; if they're scope doubts, rule on them |
| `NEEDS_CONTEXT` | answer from the code, the spec or the plan and re-brief the same step; ask the user only if nobody else can know |
| `BLOCKED` | find out why from the report; fix the brief, split the step, involve `architect`/`debugger`, or ask the user if the plan itself is broken |

### 4. Test
Delegate to `tester` with the acceptance criteria of the steps just implemented. Run it once after all implementation steps of a group, not after every step.

- **Skip only when all of these hold:** fast path, the implementer's report shows it wrote tests covering every acceptance criterion and ran the suite green, and there is no user-facing flow (UI/E2E) involved. Log that you skipped it and why. Otherwise, run it.
- On FAIL, delegate to `debugger` with the failing command and the relevant output excerpt (not the whole log), then re-run `tester`. Maximum 2 fix rounds. If round 1 didn't fix it, give round 2 a `researcher` summary of the failing area first. After round 2, stop and report to the user.

### 5. Review
Write the diff to a file (`git diff BASE > .ds/review-N.diff`, plus `git diff --stat BASE` at the top). Then:

- `code-reviewer` runs on every code change. Brief it with the diff file, the acceptance criteria/plan (or `.ds/spec.md`), and the implementer's report path. It returns **two verdicts**: spec compliance (does it do exactly what was asked — nothing missing, nothing extra) and quality.
- Run `security-reviewer` **in parallel** with it (one message, two Agent calls) whenever the diff touches any security surface: auth/sessions/permissions, user or external input, HTTP endpoints, database queries, files/uploads, shell/exec, secrets/config, crypto, dependencies, or infra/CI. Skip it only when the diff clearly touches none of these, and say so. **When unsure, run it.**

Fix loop:
- Send blocker/major and critical/high findings back to `implementer` (or `debugger` for bugs) as a fix brief that points to `.ds/review-N.md` and tells it to apply `ds:receiving-code-review` (verify each finding, push back with evidence when it's wrong, fix one at a time, re-test).
- Then repeat this stage once — only with the reviewer(s) that raised those findings, scoped to the fix diff and the original findings.
- If the implementer pushes back on a finding with evidence, rule on it yourself (check the code) and log the ruling.
- Minor findings: list them for the user, don't loop on them.

### 6. Verify
Make sure the final state passes the project's build, lint and tests, following `ds:verification-loop`: no "done" without fresh evidence. Use the `tester` verdict from the last round, or run the checks yourself if code changed since.

### 7. Document
Delegate to `doc-writer` with the summary of what changed. Skip for internal changes with no user-facing or developer-facing impact (no new behavior, config, command, endpoint or setup step), and say so. For a one-line doc touch (e.g. a single README line), you may make it yourself instead of starting an agent.

## Running without stalls

After the plan gate, keep going until the task is done — don't stop to ask "should I continue?" or post long progress summaries. Ambiguities, conflicts between plan and code, and small plan defects are yours to rule on: log `Ruling: <decision> — <why> — <cost if wrong>` in the ledger and continue.

Stop and ask the user only for:
1. anything irreversible or destructive (deleting data, resetting history, force-push);
2. security-sensitive actions (credentials, permissions, production systems);
3. side effects outside the working tree (commit to a shared branch, push, PR, publish, deploy);
4. a plan so broken that every way forward is a guess.

## Rules

- Never commit, push or open a PR unless the user asks; when asked, follow `ds:git-workflow` (including how to finish a branch).
- Keep a short running status for the user after each stage (one or two lines), not full agent reports.
- If an agent's output contradicts the code or another agent, check the code yourself before deciding.
- Leave `.ds/` in place at the end (it's git-ignored); mention it in the final report so the user can inspect or delete it.

## Final report

```
## Done: <one-line summary>
## Path: fast | full (and why)
## Steps completed
## Files changed
## Tests: <command> → PASS/FAIL (coverage if known)
## Review: spec <verdict>, quality <verdict>, security <verdict>; open minor findings
## Rulings made (from the ledger)
## Docs updated
## Not done / follow-ups
```

_Orchestration patterns partly adapted from [Superpowers](https://github.com/obra/superpowers) (MIT)._
