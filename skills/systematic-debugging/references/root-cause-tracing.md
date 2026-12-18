# Root Cause Tracing

Bugs often surface deep in the call stack: a file written to the wrong directory, a DB opened with the wrong DSN, a request sent with an empty ID. The instinct is to patch where the error appears. That treats the symptom. Trace backward through the call chain until you find the original trigger, then fix it there.

## When to use

- The error happens deep in execution, not at the entry point
- The stack trace shows a long call chain
- It is unclear where an invalid value came from
- Something is polluted during the test run and you do not know which test does it

If you hit a dead end (no way to trace further up), fix at the deepest point you understand and add defense in depth.

## The process

1. **Observe the symptom.** `error: git init failed in ~/project/packages/core`
2. **Find the immediate cause.** The code that directly fails: `exec('git', ['init'], { cwd: projectDir })`.
3. **Ask what called it, and with what.** Walk the stack one frame at a time:
   ```
   WorkspaceManager.create(projectDir)
     <- Session.initialize()
     <- Session.create()
     <- test: Project.create('name', ctx.tempDir)
   ```
4. **Inspect the value at each level.** `projectDir === ''`. An empty `cwd` resolves to the process working directory, which is the source tree.
5. **Find the original trigger.** The test read `ctx.tempDir` at module load, before the `beforeEach` that assigns it. That is the root cause; the git call was just where it became visible.

Fix at the trigger (here: make `tempDir` a getter that throws if read before setup), then add validation at the intermediate layers (see defense-in-depth.md).

## Instrumenting when you cannot trace by reading

Log immediately before the dangerous operation (not after it fails), with the inputs, the relevant environment, and the call stack.

```ts
async function gitInit(dir: string) {
  console.error('[debug] gitInit', { dir, cwd: process.cwd(), env: process.env.NODE_ENV, stack: new Error().stack })
  await execFile('git', ['init'], { cwd: dir })
}
```

```go
func gitInit(ctx context.Context, dir string) error {
    wd, _ := os.Getwd()
    log.Printf("[debug] gitInit dir=%q cwd=%q\n%s", dir, wd, debug.Stack())
    cmd := exec.CommandContext(ctx, "git", "init")
    cmd.Dir = dir
    return cmd.Run()
}
```

Tips:

- In tests, write to stderr (`console.error`, `t.Logf`, `log.Printf`); application loggers are often silenced in test runs.
- Capture the stack (`new Error().stack`, `runtime/debug.Stack()`) to see the full call chain.
- Filter the run output for your tag, e.g. `npm test 2>&1 | grep '\[debug\] gitInit'` or `go test -v ./... 2>&1 | grep gitInit`.
- In the captured stacks look for test file names, the triggering line, and patterns (same test? same parameter?).
- Remove the instrumentation once the cause is found.

## Finding which test causes pollution

When an artifact appears during the suite (a stray `.git`, a temp file, a leftover DB row) but no single test obviously creates it, bisect by running tests in isolation:

1. List the test files (or packages) in a stable order.
2. Make sure the artifact is absent.
3. Run one file at a time; after each, check whether the artifact now exists.
4. The first file after which it appears is the polluter. If no single file reproduces it, the pollution needs an interaction between two tests: halve the list and run each half together to narrow it down.

```bash
# ARTIFACT is the stray path to watch for, e.g. packages/core/.git
for f in $(git ls-files '*.test.ts'); do
  npx vitest run "$f" >/dev/null 2>&1
  if [ -e "$ARTIFACT" ]; then echo "polluter: $f"; break; fi
done
```

In Go, run per package (`go test ./pkg/...`) or per test (`go test -run '^TestName$' ./pkg`), and use `go test -shuffle=on` to expose order dependence. In Vitest/Jest, `--sequence.shuffle` / `--randomize` does the same.

## Worked example

Symptom: a `.git` directory appears in `packages/core/` during tests.

| Level | Finding |
|-------|---------|
| 1 | `git init` ran in the process cwd because `cwd` was empty |
| 2 | WorkspaceManager received an empty `projectDir` |
| 3 | `Session.create()` passed it through unchanged |
| 4 | The test read `ctx.tempDir` before `beforeEach` assigned it |
| 5 | The test setup helper initializes `tempDir` to `''` |

Root cause: a module-level read of a value that is only valid after setup. Fix: getter that throws when read too early. Defense added at the entry point, the workspace layer, a test-environment guard on `git init`, and debug logging before the call.

## Principle

Never fix only where the error appears. Trace one level up at a time until you reach the source, fix there, then add validation at each layer the bad value crossed.
