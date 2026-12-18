# Refactoring

Refactoring changes structure without changing behavior. If behavior changes, it is a feature or a fix - do it in a separate step.

## Safe workflow

1. **Green first.** Run the tests. If the code is not covered, add characterization tests that pin current behavior (including odd behavior) before touching it. See tdd-workflow.
2. **One small step.** Apply a single refactoring from the catalog below.
3. **Run tests** after every step. Red means undo, not debug forward.
4. **Commit** at each green point, separate from feature commits ("refactor: extract parseHeader").
5. **Repeat** until the code reads well, then stop.
6. **Verify** with build, type check, lint and tests (verification-loop).

Rules:
- Never mix refactoring and behavior change in one commit.
- Let the compiler/type checker find call sites; use IDE rename/move over manual edits.
- Before deleting "unused" code, search for dynamic references (reflection, string-built imports, templates, routes, config) and check whether it is public API.
- Remove dead code in batches by category (imports -> exports -> files -> dependencies), testing after each.
- Do not refactor during an incident fix or right before a release; schedule it.
- Do not refactor code you do not understand yet - read it, test it, then change it.

## Catalog

### 1. Extract function
```ts
// before
function printOwing(inv: Invoice) {
  let total = 0
  for (const o of inv.orders) total += o.amount
  console.log(`${inv.customer}: ${total}`)
}
// after
const totalOf = (inv: Invoice) => inv.orders.reduce((s, o) => s + o.amount, 0)
function printOwing(inv: Invoice) { console.log(`${inv.customer}: ${totalOf(inv)}`) }
```

### 2. Inline function / variable
When the body is as clear as the name, or a helper has one caller and adds only indirection, inline it.

### 3. Rename (variable, function, type, file)
The cheapest high-value refactoring. Rename until no comment is needed.

### 4. Replace nested conditional with guard clauses
```go
// before
func pay(e Employee) Money {
    var r Money
    if e.Dead { r = deadAmount() } else { if e.Retired { r = retiredAmount() } else { r = normalAmount() } }
    return r
}
// after
func pay(e Employee) Money {
    if e.Dead { return deadAmount() }
    if e.Retired { return retiredAmount() }
    return normalAmount()
}
```

### 5. Decompose conditional
Move a complex condition into a named predicate: `if isSummer(date)` instead of `if date.After(start) && date.Before(end)`.

### 6. Introduce parameter object
```go
// before
func Search(q string, page, size int, sort string, asc bool) ([]Market, error)
// after
type SearchOpts struct { Query string; Page, Size int; Sort string; Asc bool }
func Search(ctx context.Context, o SearchOpts) ([]Market, error)
```

### 7. Remove flag argument
```ts
// before
function book(c: Customer, isPremium: boolean) { /* two branches */ }
// after
function bookRegular(c: Customer) { /* ... */ }
function bookPremium(c: Customer) { /* ... */ }
```

### 8. Replace magic literal with named constant
`if (retries > 3)` -> `if (retries > MAX_RETRIES)`.

### 9. Replace primitive with value type
```go
type Email string
func ParseEmail(s string) (Email, error) { /* validate once, trust everywhere */ }
```

### 10. Replace type switch with polymorphism or a map
```ts
// before
function icon(kind: string) { switch (kind) { case 'pdf': return PdfIcon; case 'img': return ImgIcon } }
// after
const ICONS: Record<FileKind, Component> = { pdf: PdfIcon, img: ImgIcon }
const icon = (kind: FileKind) => ICONS[kind]
```

### 11. Split phase
Separate parsing from computing from rendering: `parse(input) -> compute(model) -> render(result)`. Each phase becomes testable alone.

### 12. Separate query from modifier
```go
// before: returns and mutates
func (s *Store) NextID() int { s.counter++; return s.counter }
// after (when callers need both separately)
func (s *Store) PeekID() int { return s.counter + 1 }
func (s *Store) AdvanceID()  { s.counter++ }
```

### 13. Move function
When a function uses another module's data more than its own (feature envy), move it there.

### 14. Extract component / composable (Vue)
```vue
<!-- before: 300-line page with inline fetch, filter state and table -->
<!-- after -->
<script setup lang="ts">
const { items, loading, error } = useMarkets()      // data + side effects
const { query, filtered } = useFilter(items)        // pure derived state
</script>
<template><MarketTable :rows="filtered" :loading="loading" /></template>
```

### 15. Remove dead code / speculative generality
Delete unused functions, params, exports, feature flags that are always on, and interfaces with one implementation and no test seam. Version control keeps history.

### 16. Replace loop with pipeline (TS)
`for` + `push` + `if` -> `items.filter(isActive).map(toRow)` when it reads more clearly. Keep the loop when it is clearer or hot.

## When to stop

- The next change is taste, not clarity.
- Tests or review cost exceed the benefit.
- You are about to change behavior - stop, commit, and start a feature step.
