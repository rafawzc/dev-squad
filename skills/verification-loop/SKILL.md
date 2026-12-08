---
name: verification-loop
description: Run build, type check, lint, tests with coverage, a secrets/debug scan, and a diff review, then produce a PASS/FAIL report. Use after finishing a feature or refactor, before opening a PR, or whenever quality gates must be confirmed.
---

# Verification Loop

A fixed sequence of quality gates that turns "I think it works" into evidence.

## When to use

- After completing a feature or significant change
- After a refactor
- Before creating a PR or handing work back
- Periodically during long sessions (after each major component)

## Rules

- Run phases in order. If the build fails, stop and fix before continuing.
- Use the project's own commands (check `Makefile`, `package.json` scripts, CI config) before falling back to defaults below.
- Report real output. Never mark a phase PASS without running it; mark it SKIPPED with a reason if it cannot run.
- When piping output through `tail`/`head`, use `set -o pipefail` so the tool's exit status is kept.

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

Record: total, passed, failed, skipped, coverage %. Target 80%+ on changed code.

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

Overall:   READY / NOT READY for PR
Target:    VERIFIED / FAILED / NOT PERFORMED / NOT APPLICABLE (env, evidence)
Next step: <what remains, or none>

Issues to fix:
1. ...
```

## Looping

1. Run all phases.
2. Fix the highest-severity failure first (build > types > tests > lint > scan).
3. Rerun from the earliest affected phase.
4. Repeat until READY or a blocker needs the user's input.

Hand failing tests to the debugger agent if root cause is unclear; ask the code-reviewer agent for a second read on the final diff.

_Adapted from [ECC](https://github.com/affaan-m/everything-claude-code) (MIT)._
