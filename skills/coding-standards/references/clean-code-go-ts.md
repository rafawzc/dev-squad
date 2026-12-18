# Clean Code in Go and TypeScript/Vue

Language-specific clean-code rules. Deeper idioms live in golang-patterns and vue-patterns; error design in error-handling.

## Go

### Packages and boundaries
- Name packages by what they provide (`market`, `billing`), never `util`, `common`, `helpers`, `models`.
- Short, lowercase, singular package names; no stutter (`market.Service`, not `market.MarketService`).
- Keep `main` thin: parse config, wire dependencies, start. Logic lives in packages.
- Use `internal/` to stop other modules importing implementation details.
- Domain packages import no HTTP, SQL or framework packages; adapters import the domain.
- Avoid package-level mutable state and `init()` side effects; pass dependencies explicitly.

### Interfaces at the consumer
- Define interfaces where they are used, with only the methods that consumer calls.
- Accept interfaces, return concrete structs.
- Do not create an interface until there are two implementations or a test needs a seam.

```go
// in package checkout (the consumer), not in package payments
type charger interface {
    Charge(ctx context.Context, id string, cents int64) error
}

type Service struct{ pay charger }

func NewService(p charger) *Service { return &Service{pay: p} }
```

### Errors as values
- Return errors; do not panic for expected failures. `panic` only for programmer bugs at startup.
- Wrap with context using `%w`: `fmt.Errorf("load user %s: %w", id, err)`.
- Check with `errors.Is` / `errors.As`, never by comparing strings.
- Sentinel errors for conditions callers branch on (`var ErrNotFound = errors.New("not found")`).
- Handle an error once: either log it or return it, not both.

### Functions and types
- `ctx context.Context` is the first parameter of anything that does I/O or may block.
- Make the zero value useful; constructors only when invariants need them.
- Prefer early returns; keep the happy path at the left margin.
- Functional options or an options struct beat long parameter lists.
- Small structs by value, large or mutable ones by pointer; be consistent per type.
- Embed for composition, not to fake inheritance.
- Copy slices/maps received from or returned to callers when you keep or expose them.

```go
func (s *Store) Snapshot() map[string]int {
    out := make(map[string]int, len(s.counts))
    for k, v := range s.counts { out[k] = v }
    return out // caller cannot mutate our internal map
}
```

### Concurrency hygiene
- The goroutine's owner knows how it stops (context, channel close, `WaitGroup`/`errgroup`).
- Share memory by communicating; when you do use a mutex, keep it next to the data it guards.
- Run `go vet`, `staticcheck` and the race detector (`go test -race`) in CI.

## TypeScript

### Typing discipline
- `strict: true` in tsconfig; `noUncheckedIndexedAccess` where feasible.
- No `any`. For unknown input use `unknown` and narrow; for generic code use type parameters.
- No non-null assertions (`!`) or `as` casts to silence the compiler; narrow or fix the type.
- Validate data at the boundary (HTTP, storage, `postMessage`) with a schema and derive the type from it.

```ts
const Market = z.object({ id: z.string(), status: z.enum(['active', 'closed']), volume: z.number() })
type Market = z.infer<typeof Market>
const market = Market.parse(await res.json())  // typed and checked
```

- Model finite states with discriminated unions and exhaustive `switch`:

```ts
type Load<T> =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'ok'; data: T }
  | { status: 'error'; error: Error }

function assertNever(x: never): never { throw new Error(`unexpected ${JSON.stringify(x)}`) }
```

- Prefer `type`/`interface` for shapes, `as const` objects or unions over `enum`.
- Explicit return types on exported functions; let inference work inside.

### Immutability
- `const` by default; `let` only when reassigned.
- `readonly` fields and `ReadonlyArray<T>` / `readonly T[]` on public APIs.
- Non-mutating array methods: `toSorted`, `toReversed`, `with`, spread, `map`, `filter`.
- Never mutate function arguments or props.

### Modules
- One concept per module; named exports over default exports (better rename and search).
- No barrel files that create cycles or pull whole libraries into bundles.
- Keep framework-free logic in plain `.ts` modules so it can be tested without mounting.
- Import direction: `components -> composables -> services -> domain`; never the reverse.

### Async
- `async/await` over `.then` chains; never leave a floating promise (lint: `no-floating-promises`).
- `Promise.all` for independent work; `Promise.allSettled` when partial failure is acceptable.
- Pass `AbortSignal` through to `fetch` and cancel on unmount or new query.

## Vue (clean-code specifics)

- Components: one responsibility; split when the template or script grows past what fits on a screen or two.
- Props down, events up; never mutate props. Type them with `defineProps<{...}>()` and `defineEmits<{...}>()`.
- Move logic out of templates: complex expressions become `computed`.
- Side effects (fetch, timers, listeners) live in composables that clean up in `onUnmounted` / `onScopeDispose`.
- Composables return a small, named API (`{ items, loading, error, reload }`), not the whole internal state.
- Presentational components receive data; container pages/composables fetch it.
- Pinia stores hold shared state only; keep component-local state local.
- No `v-if` with `v-for` on the same element; always use a stable `:key`.
- For visual hierarchy, accessibility and states (empty, loading, error) see ui-ux-design.

## Shared lint baseline

| Concern | Go | TypeScript/Vue |
|---------|----|----------------|
| Format | `gofmt` / `goimports` | Prettier |
| Lint | `go vet`, `staticcheck`, `golangci-lint` | ESLint with `@typescript-eslint`, `eslint-plugin-vue` |
| Types | compiler | `vue-tsc --noEmit` / `tsc --noEmit` |
| Complexity | `gocyclo` / `gocognit` via golangci-lint | ESLint `complexity`, `max-depth`, `max-params` |
