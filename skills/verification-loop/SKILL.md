---
name: verification-loop
description: Evidence before claims - run build, type check, lint, tests with coverage, a secrets/debug scan, and a diff review, then report PASS/FAIL. Use before saying work is done, fixed, or passing; before commit or PR; after a feature or refactor; and after any delegated agent reports success.
---

# Verification Loop

A fixed sequence of quality gates that turns "I think it works" into evidence.

## The rule

```
NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE
```

If the command that proves a claim has not been run since the last change, the claim cannot be made. Confidence is not evidence; an earlier run is not evidence; another agent's "success" is not evidence.

## When to use

- After completing a feature or significant change
- After a refactor
- Before creating a commit or PR, or handing work back
- Before moving to the next task in a plan
- After a subagent reports it is done (check the diff yourself)
- Periodically during long sessions (after each major component)

## The gate (before any status claim)

1. **Identify** the command that proves the claim.
2. **Run** it fully and freshly (not a subset, not a cached result).
3. **Read** the whole output: exit code, failure count, warnings.
4. **Compare**: does the output confirm the claim?
   - No: report the actual status with the evidence.
   - Yes: make the claim and cite the evidence (command + key result).

Skipping a step means the claim is a guess, not a verification.

### What counts as evidence

| Claim | Requires | Not sufficient |
|-------|----------|----------------|
| Tests pass | Test command output: 0 failures | A previous run, "should pass" |
| Linter clean | Linter output: 0 errors | Partial check, extrapolation |
| Build succeeds | Build command: exit 0 | Linter passing, logs look fine |
| Bug fixed | Original symptom reproduced, now passes | Code changed, assumed fixed |
| Regression test works | Red-green verified: revert fix, test fails; restore, test passes | Test passes once |
| Agent completed task | VCS diff shows the expected changes, checks rerun | Agent says "success" |
| Requirements met | Line-by-line checklist against the plan/acceptance criteria | Tests passing |

### Phrases that signal an unverified claim

Stop and run the gate when about to write:

- "should work now", "probably", "seems to", "looks correct"
- "Done!", "Fixed!", "All good" with no command output behind it
- "the linter passed, so it builds"
- "the agent reports success"
- "a quick partial check is enough", "just this once"

This applies to paraphrases too: any wording that implies success needs evidence.

## Rules

- Run phases in order. If the build fails, stop and fix before continuing.
- Use the project's own commands (check `Makefile`, `package.json` scripts, CI config) before falling back to defaults below.
- Report real output. Never mark a phase PASS without running it; mark it SKIPPED with a reason if it cannot run.
- When piping output through `tail`/`head`, use `set -o pipefail` so the tool's exit status is kept.
- Rerun after every fix; evidence from before the last edit is stale.

## Phase 1: Build

```bash
go build ./...                 # Go
<pm> run build                 # Vue/TS (vite build, etc.)
```

Build failure = stop.

## Phase 2: Type check

```bash
go vet ./...                   # Go (compile already type-checks)
npx vue-tsc --noEmit           # Vue
npx tsc --noEmit               # plain TS
```

Report all errors; fix blocking ones before continuing.

## Phase 3: Lint

```bash
golangci-lint run              # Go
gofmt -l .                     # Go formatting (should print nothing)
<pm> run lint                  # ESLint / project lint script
```

## Phase 4: Tests and coverage

```bash
go test -race -cover ./...
npx vitest run --coverage
```

Run the full suite, not only the files you touched. Record: total, passed, failed, skipped, coverage %. Target 80%+ on changed code. Name every failure in the report, including ones you did not cause.

## Phase 5: Secrets and debug scan

Scan changed files (not the whole tree) for leftovers:

```bash
git diff --name-only HEAD | xargs grep -nE \
  '(api[_-]?key|secret|password|token)\s*[:=]|sk-[A-Za-z0-9]{10,}|BEGIN (RSA|EC|OPENSSH) PRIVATE KEY' 2>/dev/null
git diff --name-only HEAD | xargs grep -nE \
  'console\.log|debugger;|fmt\.Println\(|TODO\(remove\)' 2>/dev/null
```

Any hit needs a decision: remove, move to env/config, or justify. For deeper review use security-review or the security-reviewer agent.

## Phase 6: Diff review

```bash
git status
git diff --stat
git diff
```

For each changed file check:

- [ ] No unintended or unrelated changes
- [ ] Errors handled, not swallowed
- [ ] Edge cases covered by tests
- [ ] No generated files, build output, or local config committed
- [ ] Naming and structure follow coding-standards

## Phase 7: Requirements check

Re-read the plan, issue, or acceptance criteria. Build a checklist and mark each item met (with the test or evidence) or not met. Passing tests do not prove the requirements were met; report gaps explicitly.

## Target environment

If the task requires deployed or environment-level verification, report it separately from local checks. Local PASS, review, or merge does not prove the target works. Record environment, version, and evidence when a target check was actually run. Do not access production or make external changes without explicit authorization. For local-only tasks, mark it NOT APPLICABLE.

## Report format

```
VERIFICATION REPORT
===================
Build:     PASS/FAIL
Types:     PASS/FAIL (N errors)
Lint:      PASS/FAIL (N warnings)
Tests:     PASS/FAIL (X/Y passed, Z% coverage)
Scan:      PASS/FAIL (N findings)
Diff:      N files changed
Reqs:      N/M acceptance criteria met

Overall:   READY / NOT READY for PR
Target:    VERIFIED / FAILED / NOT PERFORMED / NOT APPLICABLE (env, evidence)
Next step: <what remains, or none>

Issues to fix:
1. ...
```

Each PASS line should be traceable to a command actually run in this loop.

## Looping

1. Run all phases.
2. Fix the highest-severity failure first (build > types > tests > lint > scan).
3. Rerun from the earliest affected phase.
4. Repeat until READY or a blocker needs the user's input.

Hand failing tests to the debugger agent (or use systematic-debugging) if the root cause is unclear; ask the code-reviewer agent for a second read on the final diff.

## Rationalizations to reject

| Excuse | Reality |
|--------|---------|
| "Should work now" | Run the check. |
| "I'm confident" | Confidence is not evidence. |
| "Linter passed" | The linter does not compile or run the code. |
| "The agent said it succeeded" | Inspect the diff and rerun the checks. |
| "A partial check is enough" | A partial check proves only the part checked. |
| "I wrote a regression test" | Only if it was seen failing without the fix. |

_Adapted from [ECC](https://github.com/affaan-m/everything-claude-code) and [Superpowers](https://github.com/obra/superpowers) (MIT)._
