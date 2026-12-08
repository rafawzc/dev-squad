---
name: codebase-onboarding
description: Analyze an unfamiliar codebase in any language and produce a concise onboarding guide plus a suggested CLAUDE.md. Use when joining a new repo, when asked to explain or walk through a codebase, or when asked to create or update CLAUDE.md.
---

# Codebase Onboarding

Map an unfamiliar repository quickly, then hand back a scannable guide and a short CLAUDE.md suggestion.

## When to use

- First session in a new or unfamiliar repository
- "Help me understand this codebase" / "onboard me" / "walk me through this repo"
- "Generate (or update) a CLAUDE.md for this project"
- Before planning work in an unknown area (pairs with `search-first` and the planner/architect agents)

## Principles

- **Sample, don't read everything.** Use Glob/Grep for signals; read files only to resolve ambiguity.
- **Trust code over config.** If config suggests one framework but the code uses another, report the code.
- **Flag unknowns.** "Could not determine test runner" beats a confident guess.
- **Be brief.** The guide should be readable in about two minutes.
- **Read-only until asked.** Do not install dependencies, run migrations, or modify files during analysis.

## Phase 1: Reconnaissance

Run these checks in parallel:

| Signal | Look for |
|--------|----------|
| Manifests | `package.json`, `go.mod`, `Cargo.toml`, `pyproject.toml`, `requirements*.txt`, `pom.xml`, `build.gradle*`, `Gemfile`, `composer.json`, `*.csproj`, `mix.exs`, `pubspec.yaml` |
| Frameworks | `vite.config.*`, `nuxt.config.*`, `next.config.*`, `angular.json`, Django `settings.py`, FastAPI/Flask app, Rails `config/` |
| Entry points | `main.*`, `index.*`, `app.*`, `server.*`, `cmd/`, `src/main/` |
| Structure | Top two directory levels, excluding `node_modules`, `vendor`, `.git`, `dist`, `build`, `target`, `__pycache__` |
| Tooling | Lint/format configs, `tsconfig.json`, `Makefile`, `Dockerfile`, `docker-compose*`, `.env.example`, CI workflows |
| Tests | `test/`, `tests/`, `__tests__/`, `*_test.go`, `*.spec.*`, `*.test.*`, test runner configs |
| Docs | `README*`, `CONTRIBUTING*`, `docs/`, ADRs, existing `CLAUDE.md` |

## Phase 2: Architecture

Identify:
- **Stack:** languages and versions, frameworks, key libraries, datastores, build tool, CI platform.
- **Shape:** monolith, monorepo (workspaces?), services, serverless; frontend/backend split; API style (REST, GraphQL, gRPC).
- **Key directories:** map each non-obvious top-level directory to its purpose.
- **One request traced end to end:** entry (router/handler) -> validation -> business logic -> data access -> response. Name the actual files.

## Phase 3: Conventions

- **Naming:** file case style, component/class naming, test file naming.
- **Code patterns:** error handling style, dependency injection vs direct imports, state management, async model.
- **Commands:** dev, build, test, lint, format, migrate, taken from scripts/Makefile/CI rather than guessed.
- **Git:** commit message style and branch naming from `git log --oneline -20` and recent branches. If history is missing or shallow, say so.

## Phase 4: Outputs

### 1. Onboarding guide (in the conversation)

```markdown
# Onboarding: <Project>

## Overview
<2-3 sentences: what it does, for whom>

## Stack
| Layer | Technology | Version |
|-------|------------|---------|

## Architecture
<short description or ASCII diagram of how parts connect>

## Key entry points
- <path> - <role>

## Request lifecycle
<one traced request, with file paths>

## Conventions
- Naming / error handling / testing / git

## Common tasks
- Dev: `<cmd>`  Test: `<cmd>`  Lint: `<cmd>`  Build: `<cmd>`

## Where to look
| I want to... | Look at... |
|--------------|------------|
| Add an endpoint | <path> |
| Add a page/screen | <path> |
| Change the data model | <path> |
| Add a test | <path> |

## Unknowns / risks
- <anything not determined, odd patterns, missing tests>
```

### 2. Suggested CLAUDE.md

Keep it under ~60 lines; include only what changes how code should be written or run.

```markdown
# Project Instructions

## Stack
<one-line summary>

## Commands
- Dev: `<cmd>`
- Test: `<cmd>` (single test: `<cmd>`)
- Lint/format: `<cmd>`
- Build: `<cmd>`

## Structure
- <dir> - <purpose>   (non-obvious directories only)

## Conventions
- <naming, error handling, patterns to follow>
- <test location and naming>
- <commit style, if detected>

## Gotchas
- <generated files not to edit, required env vars (names only), slow or flaky areas>
```

Rules for CLAUDE.md:
- If one exists, read it first, preserve its project-specific content, and show the proposed additions as a diff or clearly marked section.
- Present it as a suggestion; write the file only when the user asks.
- Never include secrets or real env values; list variable names only.
- Do not paste the README or list every dependency.

## Modes

| Request | Do |
|---------|----|
| "Onboard me" | Phases 1-4, both outputs |
| "Generate a CLAUDE.md" | Phases 1-3, CLAUDE.md only |
| "Update CLAUDE.md" | Read existing file, Phases 1-3, propose a merge |
| "How does X work here?" | Phase 1 briefly, then trace X specifically |

## Anti-patterns

- Reading every file before saying anything
- Explaining obvious directories (`src/`, `tests/`)
- Listing all dependencies instead of the few that shape the code
- Guessing commands instead of reading scripts, Makefile, or CI
- Overwriting an existing CLAUDE.md

_Adapted from [ECC](https://github.com/affaan-m/everything-claude-code) (MIT)._
