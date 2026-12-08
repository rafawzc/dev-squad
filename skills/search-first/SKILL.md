---
name: search-first
description: Research before coding - check the repo, package registries, and maintained open source for an existing solution, then decide to adopt, extend, compose, or build. Use when starting a feature, adding a dependency or integration, or about to write a utility that may already exist.
---

# Search First

Look for an existing solution before writing new code, and record what was searched.

## When to use

- Starting a feature that likely has known solutions
- Adding a dependency or third-party integration
- About to write a helper, utility, or abstraction
- The user asks to "add X" and you are about to start typing code

## Workflow

1. **Define the need.** One sentence of required behavior plus constraints: language, framework, license, size, runtime (browser/server), performance.
2. **Search the repo first.** The best dependency is code you already have.
3. **Search externally.** Package registries, official docs, maintained OSS.
4. **Evaluate** candidates against the criteria below.
5. **Decide**: adopt, extend, compose, or build.
6. **Implement** the decision with the smallest footprint.

## Step 0: Check search channels

Only rely on channels you can actually use, and say which ones you skipped.

| Channel | How to check | If unavailable |
|---------|--------------|----------------|
| Repository | `rg --files`, targeted `rg` queries | State that only visible files were inspected |
| Go modules | `go list -m all`, pkg.go.dev | Use docs/web search; don't claim registry coverage |
| npm | project package manager, npmjs.com | Same |
| GitHub | `gh search code` / `gh search repos` (needs auth) | Use public web or local history |
| Web/docs | available web search/fetch tools | Note that external search was not done |

## Quick mode (inline, most cases)

Before writing a utility:

1. Does this already exist in the repo? `rg` modules, `internal/`, `utils/`, `composables/`, and tests.
2. Does the standard library cover it? (Go stdlib is broad: `slices`, `maps`, `errors`, `context`, `net/http`, `encoding/*`.)
3. Is there a widely used, maintained package?
4. Is there an existing project dependency that already does it?

## Full mode (non-trivial needs)

For larger choices (frameworks, auth, queues, data stores, complex parsing), do a structured comparison yourself or have the planner agent fold it into the plan. Produce:

```
Need:        <one sentence>
Constraints: <lang, license, runtime, size>
Searched:    repo, stdlib, pkg.go.dev, npm, GitHub  (note any skipped)
Candidates:
  - <name>: fit, last release, maintainers, license, deps, notes
Decision:    ADOPT / EXTEND / COMPOSE / BUILD - <why>
```

Architecture-level choices should go to the architect agent and be captured with architecture-decision-records.

## Evaluation criteria

- **Fit:** covers the actual need without heavy adaptation
- **Maintenance:** recent releases, responsive issues, not archived
- **Adoption:** real-world usage, dependents
- **Docs:** clear API docs and examples
- **License:** compatible (MIT/Apache/BSD usually safe; check copyleft)
- **Footprint:** transitive dependencies, bundle size for frontend
- **Security:** known advisories (`govulncheck`, `npm audit`)

## Decision matrix

| Signal | Action |
|--------|--------|
| Exact match, maintained, permissive license | **Adopt** - use directly |
| Partial match, solid foundation | **Extend** - thin wrapper or adapter |
| Several small partial matches | **Compose** - combine 2-3 focused packages |
| Nothing suitable, or dependency cost too high | **Build** - write it, informed by what you found |

Prefer building when the need is a few lines, the package is huge for one function, or it would add risky transitive dependencies.

## Common shortcuts

- **Go:** HTTP routing `net/http` (1.22+ patterns) or `chi`; config `envconfig`/`koanf`; validation `go-playground/validator`; testing `testify`/`go-cmp`; DB `pgx`, `sqlc`; logging `log/slog`; lint `golangci-lint`.
- **Vue/TS:** state `pinia`; composables `@vueuse/core`; validation `zod`; HTTP `ofetch`/`ky`; dates `date-fns`/`dayjs`; testing `vitest`, `@vue/test-utils`, `playwright`; lint/format `eslint`, `prettier`.
- **Docs/markdown:** `markdown-it`, `remark`; link checking via an existing linter rule.

## Examples

```
Need:     Retry HTTP calls with backoff in Go
Found:    hashicorp/go-retryablehttp (maintained, MPL-2.0) vs ~20-line custom loop
Decision: BUILD - small loop with context + jittered backoff; avoids dependency for one use
```

```
Need:     Debounced search input in Vue
Found:    @vueuse/core useDebounceFn (already a dependency)
Decision: ADOPT - zero new code
```

```
Need:     Validate config files against a schema
Found:    JSON Schema validator library
Decision: ADOPT + EXTEND - library plus a project-specific schema
```

## Anti-patterns

- **Jumping to code** without checking the repo or stdlib
- **Silent skipping** - reporting "nothing found" when a channel was never searched
- **Dependency bloat** - a large package for one small function
- **Over-wrapping** - abstracting a library until its benefits are lost
- **Stale picks** - adopting archived or unmaintained packages

_Adapted from [ECC](https://github.com/affaan-m/everything-claude-code) (MIT)._
