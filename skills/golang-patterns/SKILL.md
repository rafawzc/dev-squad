---
name: golang-patterns
description: Idiomatic Go idioms, error handling, concurrency, interface and package design for Go projects. Use when writing, reviewing, or refactoring Go code, or designing Go packages and modules.
---

# Go Patterns

Idiomatic, boring-in-the-best-way Go: clear over clever, errors as values, small interfaces.

## When to use

- Writing new Go code or designing packages/modules
- Reviewing or refactoring Go code
- Deciding on error handling, concurrency, or API shape in Go
- For tests, see `golang-testing`; for cross-language rules, see `coding-standards` and `error-handling`

## Core principles

| Idiom | Meaning |
|-------|---------|
| Clear is better than clever | Obvious code beats compact tricks |
| Make the zero value useful | `var buf bytes.Buffer` works without init; avoid nil maps in structs |
| Accept interfaces, return structs | Params are interfaces, results are concrete types |
| Errors are values | Return and wrap them; never use panic for control flow |
| Return early | Handle errors first; keep the happy path unindented |
| Context first | `ctx context.Context` is the first param, never a struct field |
| A little copying beats a little dependency | Avoid deps for trivial helpers |
| Always gofmt/goimports | Not negotiable |

## Error handling

```go
func LoadConfig(path string) (*Config, error) {
    data, err := os.ReadFile(path)
    if err != nil {
        return nil, fmt.Errorf("load config %s: %w", path, err) // wrap with %w + context
    }
    var cfg Config
    if err := json.Unmarshal(data, &cfg); err != nil {
        return nil, fmt.Errorf("parse config %s: %w", path, err)
    }
    return &cfg, nil
}

// Sentinel errors and typed errors
var ErrNotFound = errors.New("resource not found")

type ValidationError struct{ Field, Message string }
func (e *ValidationError) Error() string { return e.Field + ": " + e.Message }

// Inspect with errors.Is / errors.As, never string matching
if errors.Is(err, ErrNotFound) { /* ... */ }
var ve *ValidationError
if errors.As(err, &ve) { /* use ve.Field */ }
```

Rules:
- Never `result, _ := f()` for an error you could handle. `_ = w.Close()` only for documented best-effort cleanup.
- Wrap once per layer with a lowercase context prefix; do not log and return the same error.
- `panic` only for programmer errors / impossible states, not for I/O or validation.

## Concurrency

```go
// Bounded fan-out with errgroup (golang.org/x/sync/errgroup)
func FetchAll(ctx context.Context, urls []string) ([][]byte, error) {
    g, ctx := errgroup.WithContext(ctx)
    g.SetLimit(8)
    results := make([][]byte, len(urls))
    for i, url := range urls { // Go 1.22+: loop vars are per-iteration
        g.Go(func() error {
            data, err := fetch(ctx, url)
            if err != nil {
                return err
            }
            results[i] = data // each goroutine writes its own index
            return nil
        })
    }
    return results, g.Wait()
}

// Timeouts via context
ctx, cancel := context.WithTimeout(ctx, 5*time.Second)
defer cancel()
req, err := http.NewRequestWithContext(ctx, http.MethodGet, url, nil)

// Avoid goroutine leaks: buffered channel or select on ctx.Done()
func asyncFetch(ctx context.Context, url string) <-chan []byte {
    ch := make(chan []byte, 1)
    go func() {
        data, err := fetch(ctx, url)
        if err != nil {
            return
        }
        select {
        case ch <- data:
        case <-ctx.Done():
        }
    }()
    return ch
}
```

Graceful shutdown: `signal.NotifyContext(ctx, os.Interrupt, syscall.SIGTERM)`, then `server.Shutdown(ctxWithTimeout)`.

Checklist:
- Every goroutine has a clear exit path (ctx cancel, closed channel, or finite work).
- The sender closes channels, never the receiver.
- Protect shared state with `sync.Mutex` or confine it to one goroutine; run `go test -race`.
- `sync.WaitGroup.Add` before starting the goroutine.
- In pre-1.22 modules, capture loop vars (`i, url := i, url`).

## Interfaces

```go
// Define interfaces in the consumer package, sized to what it needs
package service

type UserStore interface {
    GetUser(ctx context.Context, id string) (*User, error)
    SaveUser(ctx context.Context, u *User) error
}

type Service struct{ store UserStore }

// Optional behavior via type assertion
if f, ok := w.(interface{ Flush() error }); ok {
    return f.Flush()
}
```

- Prefer 1-3 method interfaces; compose (`io.ReadWriteCloser`) when needed.
- Do not create an interface until there are two implementations or a test seam needs it.
- Do not return interfaces from constructors unless hiding implementation is the point.

## Package layout

```text
cmd/myapp/main.go     # entry point, wiring only
internal/             # private: handler/, service/, repository/, config/
pkg/                  # only for code meant to be imported by others
api/                  # proto / OpenAPI definitions
testdata/             # fixtures
```

- Package names: short, lowercase, no underscores, no `util`/`common`/`Service` suffix (`user`, not `userService`).
- No mutable package-level state or `init()` side effects (DB connections etc.); inject dependencies via constructors.
- Avoid stutter: `user.User` is fine, `user.UserService` is not.

## Struct design

```go
// Functional options for optional config with defaults
type Option func(*Server)

func WithTimeout(d time.Duration) Option { return func(s *Server) { s.timeout = d } }

func NewServer(addr string, opts ...Option) *Server {
    s := &Server{addr: addr, timeout: 30 * time.Second, logger: slog.Default()}
    for _, opt := range opts {
        opt(s)
    }
    return s
}
```

- Use embedding for composition, not to fake inheritance; embedded methods become public API.
- Be consistent with receivers: if any method needs a pointer receiver, use pointers for all.
- Avoid naked returns except in very short functions.

## Performance

- Preallocate when size is known: `make([]T, 0, len(items))`.
- Build strings with `strings.Builder` or `strings.Join`, not `+=` in loops.
- `sync.Pool` for hot, short-lived buffers; never return `buf.Bytes()` after `Put` (copy with `bytes.Clone`).
- Measure first (`go test -bench . -benchmem`, `pprof`) before optimizing.

## Tooling

```bash
go build ./... && go vet ./...
go test -race -cover ./...
gofmt -w . && goimports -w .
staticcheck ./...        # or: golangci-lint run
go mod tidy && go mod verify
```

Suggested golangci-lint linters: `errcheck` (with `check-type-assertions`), `govet` (with `shadow`), `staticcheck`, `unused`, `ineffassign`, `misspell`, `unconvert`, `unparam`, `gofmt`, `goimports`.

## Review checklist

- [ ] Errors wrapped with context, checked with `errors.Is/As`, none silently dropped
- [ ] `context.Context` threaded through I/O as first param
- [ ] No goroutine leaks; race detector clean
- [ ] Interfaces small and consumer-defined
- [ ] No global mutable state; deps injected
- [ ] gofmt, vet, and linter clean

_Adapted from [ECC](https://github.com/affaan-m/everything-claude-code) (MIT)._
