# Defense in Depth

After fixing a bug caused by invalid data, one validation check feels sufficient. But a single check can be bypassed by another code path, a refactor, or a mock. Validate at every layer the data passes through, so the bug becomes structurally impossible rather than merely fixed.

Different layers catch different cases:

- Entry validation catches most bad input
- Business-logic checks catch values that are valid in general but wrong for this operation
- Environment guards block operations that are dangerous in a specific context
- Debug instrumentation leaves evidence when everything else is bypassed

## Layer 1: entry point

Reject obviously invalid input at the API or public-function boundary.

```go
func CreateProject(name, workDir string) (*Project, error) {
    if strings.TrimSpace(workDir) == "" {
        return nil, errors.New("workDir cannot be empty")
    }
    info, err := os.Stat(workDir)
    if err != nil {
        return nil, fmt.Errorf("workDir %q: %w", workDir, err)
    }
    if !info.IsDir() {
        return nil, fmt.Errorf("workDir %q is not a directory", workDir)
    }
    // ...
}
```

## Layer 2: business logic

Ensure the data makes sense for this specific operation, even if callers were supposed to validate.

```ts
function initializeWorkspace(projectDir: string, sessionId: string) {
  if (!projectDir) throw new Error('projectDir required for workspace initialization')
  // ...
}
```

## Layer 3: environment guard

Refuse operations that are dangerous in a particular context, such as touching real paths during tests or writing to production from a dev build.

```ts
import { tmpdir } from 'node:os'
import { resolve, sep } from 'node:path'

function assertInsideTmpDuringTests(dir: string) {
  if (process.env.NODE_ENV !== 'test') return
  const target = resolve(dir)
  const tmp = resolve(tmpdir())
  if (target !== tmp && !target.startsWith(tmp + sep)) {
    throw new Error(`refusing to write outside temp dir during tests: ${dir}`)
  }
}
```

```go
func guardTestPath(dir string) error {
    if !testing.Testing() { // Go 1.21+
        return nil
    }
    abs, _ := filepath.Abs(dir)
    tmp, _ := filepath.Abs(os.TempDir())
    if abs != tmp && !strings.HasPrefix(abs, tmp+string(filepath.Separator)) {
        return fmt.Errorf("refusing to write outside temp dir during tests: %s", dir)
    }
    return nil
}
```

## Layer 4: debug instrumentation

Capture context right before the risky operation, at debug level, so a future occurrence is diagnosable.

```go
slog.Debug("about to git init", "dir", dir, "stack", string(debug.Stack()))
```

## Applying the pattern

1. **Trace the data flow**: where the bad value originates and where it is used (see root-cause-tracing.md).
2. **Map the checkpoints**: every function or layer the value passes through.
3. **Add validation at each layer**: entry, business, environment, instrumentation, as relevant.
4. **Test each layer**: bypass layer 1 (call layer 2 directly, or through a mock) and confirm layer 2 still catches it. Each layer gets its own test.

## Worked example

Bug: an empty `projectDir` caused `git init` to run in the source tree.

| Layer | Check added |
|-------|-------------|
| Entry | `CreateProject` rejects empty, missing, or non-directory paths |
| Business | Workspace manager rejects empty `projectDir` |
| Environment | `git init` refuses any path outside the temp dir during tests |
| Instrumentation | Stack logged before `git init` |

During verification each layer caught cases the others missed: other code paths skipped entry validation, mocks skipped the business check, platform path differences needed the environment guard, and logging exposed a structural misuse.

## Keep it proportionate

Defense in depth is for data that can do real damage when wrong (filesystem paths, money, auth, destructive operations, external calls). For ordinary values, a single validation at the boundary plus typed internals is usually enough; see error-handling and security-review for boundary validation patterns.
