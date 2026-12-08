---
name: golang-testing
description: Go testing patterns - table-driven tests, subtests, helpers, golden files, interface fakes, httptest, benchmarks, fuzzing, and coverage. Use when writing or fixing tests in Go projects or doing TDD in Go.
---

# Go Testing

Reliable, readable Go tests with the standard `testing` package.

## When to use

- Writing tests for new or existing Go code
- Doing TDD in Go (see `tdd-workflow` for the general RED-GREEN-REFACTOR loop)
- Adding benchmarks, fuzz tests, or coverage gates
- Diagnosing flaky Go tests

## TDD loop in Go

1. Stub the signature (`panic("not implemented")` or zero return).
2. Write a failing test; run `go test ./pkg/...` and confirm it fails for the right reason.
3. Implement the minimum to pass; rerun.
4. Refactor with tests green; add the next case to the table.

## Table-driven tests (default pattern)

```go
func TestParseConfig(t *testing.T) {
    tests := []struct {
        name    string
        input   string
        want    *Config
        wantErr bool
    }{
        {name: "valid", input: `{"host":"localhost","port":8080}`, want: &Config{Host: "localhost", Port: 8080}},
        {name: "minimal", input: `{}`, want: &Config{}},
        {name: "invalid JSON", input: `{invalid}`, wantErr: true},
        {name: "empty", input: "", wantErr: true},
    }
    for _, tt := range tests {
        t.Run(tt.name, func(t *testing.T) {
            t.Parallel() // only if cases are independent
            got, err := ParseConfig(tt.input)
            if tt.wantErr {
                if err == nil {
                    t.Fatal("expected error, got nil")
                }
                return
            }
            if err != nil {
                t.Fatalf("unexpected error: %v", err)
            }
            if !reflect.DeepEqual(got, tt.want) { // or cmp.Diff from go-cmp
                t.Errorf("ParseConfig(%q) = %+v; want %+v", tt.input, got, tt.want)
            }
        })
    }
}
```

- Name cases by scenario; failure messages follow `Func(input) = got; want want`.
- Use `t.Fatal*` when continuing is pointless, `t.Error*` to report and keep going.
- In pre-1.22 modules add `tt := tt` before `t.Run` when using `t.Parallel()`.
- Prefer `errors.Is(err, ErrX)` checks over `wantErr bool` when the error kind matters.

## Helpers, cleanup, temp files

```go
func setupTestDB(t *testing.T) *sql.DB {
    t.Helper() // failures report the caller's line
    db, err := sql.Open("sqlite3", ":memory:")
    if err != nil {
        t.Fatalf("open db: %v", err)
    }
    t.Cleanup(func() { db.Close() })
    if _, err := db.Exec(schema); err != nil {
        t.Fatalf("schema: %v", err)
    }
    return db
}

func assertEqual[T comparable](t *testing.T, got, want T) {
    t.Helper()
    if got != want {
        t.Errorf("got %v; want %v", got, want)
    }
}

dir := t.TempDir()           // auto-removed
t.Setenv("APP_MODE", "test") // auto-restored (not allowed with t.Parallel)
```
Group related cases with `t.Run("Create", ...)`, `t.Run("Get", ...)` under one parent that shares setup.

## Golden files

```go
var update = flag.Bool("update", false, "update golden files")

func TestRender(t *testing.T) {
    got := Render(Template{Name: "simple"})
    golden := filepath.Join("testdata", "simple.golden")
    if *update {
        if err := os.WriteFile(golden, got, 0o644); err != nil {
            t.Fatal(err)
        }
    }
    want, err := os.ReadFile(golden)
    if err != nil {
        t.Fatal(err)
    }
    if !bytes.Equal(got, want) {
        t.Errorf("mismatch:\ngot:\n%s\nwant:\n%s", got, want)
    }
}
// Regenerate: go test ./... -update   (review the diff before committing)
```

## Fakes via interfaces

```go
type UserRepository interface {
    GetUser(id string) (*User, error)
}

type fakeRepo struct {
    getUser func(id string) (*User, error)
}

func (f *fakeRepo) GetUser(id string) (*User, error) { return f.getUser(id) }

func TestGetProfile(t *testing.T) {
    repo := &fakeRepo{getUser: func(id string) (*User, error) {
        if id == "123" {
            return &User{ID: "123", Name: "Alice"}, nil
        }
        return nil, ErrNotFound
    }}
    got, err := NewUserService(repo).GetProfile("123")
    if err != nil || got.Name != "Alice" {
        t.Fatalf("GetProfile = %+v, %v", got, err)
    }
}
```

- Hand-written function-field fakes are usually enough; use generators (mockgen) only for large interfaces.
- Prefer real lightweight dependencies (in-memory DB, `httptest.Server`) over mocks when feasible.

## HTTP handlers

```go
func TestAPI(t *testing.T) {
    h := NewAPIHandler()
    tests := []struct {
        name, method, path, body string
        wantStatus               int
    }{
        {"get user", http.MethodGet, "/users/123", "", http.StatusOK},
        {"not found", http.MethodGet, "/users/999", "", http.StatusNotFound},
        {"create", http.MethodPost, "/users", `{"name":"Bob"}`, http.StatusCreated},
    }
    for _, tt := range tests {
        t.Run(tt.name, func(t *testing.T) {
            req := httptest.NewRequest(tt.method, tt.path, strings.NewReader(tt.body))
            req.Header.Set("Content-Type", "application/json")
            w := httptest.NewRecorder()
            h.ServeHTTP(w, req)
            if w.Code != tt.wantStatus {
                t.Errorf("status = %d; want %d (body %q)", w.Code, tt.wantStatus, w.Body.String())
            }
        })
    }
}
```
Use `httptest.NewServer` to test HTTP clients against a fake upstream.

## Benchmarks

```go
func BenchmarkSort(b *testing.B) {
    for _, size := range []int{100, 10_000} {
        b.Run(fmt.Sprintf("n=%d", size), func(b *testing.B) {
            data := randomSlice(size)
            b.ReportAllocs()
            for b.Loop() { // Go 1.24+; older: b.ResetTimer(); for i := 0; i < b.N; i++ {...}
                tmp := slices.Clone(data)
                slices.Sort(tmp)
            }
        })
    }
}
// go test -bench=. -benchmem ./...   (compare runs with benchstat)
```

## Fuzzing

```go
func FuzzParse(f *testing.F) {
    for _, seed := range []string{`{"name":"x"}`, `[]`, `""`} {
        f.Add(seed)
    }
    f.Fuzz(func(t *testing.T, in string) {
        v, err := Parse(in)
        if err != nil {
            return // invalid input is fine; panics are not
        }
        if _, err := Marshal(v); err != nil { // property: round-trip works
            t.Errorf("Marshal after Parse(%q): %v", in, err)
        }
    })
}
// go test -fuzz=FuzzParse -fuzztime=30s ./pkg
```
Assert properties (round-trip, idempotence, symmetry), not specific outputs. Failing inputs are saved under `testdata/fuzz/`; commit them as regression cases.

## Coverage

```bash
go test -race -coverprofile=coverage.out ./...
go tool cover -func=coverage.out   # per function
go tool cover -html=coverage.out   # visual
```

Targets: critical business logic ~100%, public APIs 90%+, general code 80%+, generated code excluded.

## Commands

```bash
go test ./...                         # all
go test -run 'TestUser/Create' ./...  # one subtest
go test -race ./...                   # race detector
go test -short ./...                  # skip slow tests guarded by testing.Short()
go test -count=10 -run TestX ./pkg    # hunt flakiness (also bypasses cache)
go test -timeout 30s ./...
```

## Do / Don't

**Do**
- Test behavior through the public API (`package foo_test` for black-box tests)
- Cover error paths and edge cases (empty, nil, zero, max, unicode)
- Use `t.Helper()`, `t.Cleanup()`, `t.TempDir()`, and `t.Parallel()` for independent tests
- Keep tests deterministic: inject clocks and random sources

**Don't**
- Use `time.Sleep` for synchronization (use channels, `sync.WaitGroup`, or polling with a deadline)
- Ignore or blanket-retry flaky tests; fix them or quarantine with a tracked issue
- Mock everything or assert on internal call sequences
- Share mutable state between parallel tests

_Adapted from [ECC](https://github.com/affaan-m/everything-claude-code) (MIT)._
