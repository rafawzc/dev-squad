# Worked task examples

Two fully written tasks showing the expected level of detail: exact files, exact signatures, real test code, exact commands, and the output that means pass or fail. The implementer writes the function bodies; the plan fixes everything they could not decide alone.

## Go: Task 1.1 - SearchIndex interface and in-memory fake

**Files**
- Create: `internal/search/index.go`
- Create: `internal/search/memory.go`
- Test: `internal/search/memory_test.go`

**Interfaces**
- Produces:
  - `type Doc struct { ID string; Text string }`
  - `type SearchIndex interface { Put(ctx context.Context, d Doc) error; Delete(ctx context.Context, id string) error; Query(ctx context.Context, q string, limit int) ([]string, error) }`
  - `func NewMemory() *Memory` (implements `SearchIndex`)

- [ ] **Write the failing test**

```go
func TestMemory_QueryMatchesCaseInsensitive(t *testing.T) {
    ctx := context.Background()
    idx := NewMemory()
    _ = idx.Put(ctx, Doc{ID: "u1", Text: "Ada Lovelace"})
    _ = idx.Put(ctx, Doc{ID: "u2", Text: "Alan Turing"})

    got, err := idx.Query(ctx, "ada", 10)
    if err != nil {
        t.Fatalf("Query: %v", err)
    }
    if want := []string{"u1"}; !slices.Equal(got, want) {
        t.Fatalf("got %v, want %v", got, want)
    }
}

func TestMemory_QueryRejectsNonPositiveLimit(t *testing.T) {
    _, err := NewMemory().Query(context.Background(), "x", 0)
    if !errors.Is(err, ErrInvalidLimit) {
        t.Fatalf("got %v, want ErrInvalidLimit", err)
    }
}
```

- [ ] **Run it and confirm it fails**
  Run: `go test ./internal/search -run TestMemory -v`
  Expected: build failure `undefined: NewMemory`

- [ ] **Implement** `SearchIndex`, `Doc`, `var ErrInvalidLimit = errors.New("search: limit must be > 0")` in `index.go`, and `Memory` in `memory.go`. Guard the map with `sync.RWMutex`; match with `strings.Contains(strings.ToLower(text), strings.ToLower(q))`; return IDs sorted for determinism.

- [ ] **Run it and confirm it passes**
  Run: `go test ./internal/search -run TestMemory -v`
  Expected: `PASS` for both tests

- [ ] **Commit** (only if the user wants commits)

```bash
git add internal/search/
git commit -m "feat(search): add SearchIndex interface and in-memory fake"
```

## TypeScript/Vue: Task 4.2 - useUserSearch composable

**Files**
- Create: `src/composables/useUserSearch.ts`
- Test: `src/composables/useUserSearch.spec.ts`

**Interfaces**
- Consumes: `searchUsers(q: string, signal?: AbortSignal): Promise<UserSummary[]>` from `src/api/users.ts` (step 3)
- Produces: `useUserSearch(debounceMs = 300): { query: Ref<string>; results: Ref<UserSummary[]>; loading: Ref<boolean>; error: Ref<string | null> }`

- [ ] **Write the failing test**

```ts
import { describe, it, expect, vi } from 'vitest'
import { nextTick } from 'vue'
import { useUserSearch } from './useUserSearch'
import * as api from '@/api/users'

describe('useUserSearch', () => {
  it('debounces and returns results', async () => {
    vi.useFakeTimers()
    const spy = vi.spyOn(api, 'searchUsers').mockResolvedValue([{ id: 'u1', name: 'Ada' }])
    const { query, results } = useUserSearch(300)

    query.value = 'ad'
    query.value = 'ada'
    await vi.advanceTimersByTimeAsync(300)
    await nextTick()

    expect(spy).toHaveBeenCalledTimes(1)
    expect(spy).toHaveBeenCalledWith('ada', expect.any(AbortSignal))
    expect(results.value).toEqual([{ id: 'u1', name: 'Ada' }])
  })

  it('sets a user-facing error on failure', async () => {
    vi.useFakeTimers()
    vi.spyOn(api, 'searchUsers').mockRejectedValue(new Error('boom'))
    const { query, error } = useUserSearch(0)
    query.value = 'x'
    await vi.runAllTimersAsync()
    expect(error.value).toBe('Search is unavailable. Try again.')
  })
})
```

- [ ] **Run it and confirm it fails**
  Run: `npx vitest run src/composables/useUserSearch.spec.ts`
  Expected: FAIL `Failed to resolve import "./useUserSearch"`

- [ ] **Implement** `useUserSearch` with a `watch` on `query`, a debounce timer, and an `AbortController` that cancels the previous request. Empty query clears `results` without calling the API. Error copy is exactly `Search is unavailable. Try again.`

- [ ] **Run it and confirm it passes**
  Run: `npx vitest run src/composables/useUserSearch.spec.ts`
  Expected: `2 passed`

- [ ] **Commit** (only if the user wants commits): `git commit -m "feat(users): add debounced useUserSearch composable"`

## Why this level of detail

- The test code pins behavior and exact values; the implementer cannot misread it.
- The expected failure message proves the test fails for the right reason (see tdd-workflow).
- The Interfaces block lets a step be executed without reading other steps.
- Bodies are left out because the signature plus tests determine them; only the non-obvious choices (locking, sorting, abort handling, exact error copy) are spelled out.
