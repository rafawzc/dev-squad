---
name: git-workflow
description: Branching strategy, Conventional Commits, PR structure, merge vs rebase, conflict resolution, history cleanup, and safe undo. Use when choosing a branching model, writing commits or PR descriptions, preparing a branch for review, or resolving conflicts.
---

# Git Workflow

Practical rules for branches, commits, PRs, and keeping history clean without breaking anyone else's work.

## When to use

- Choosing or documenting a branching strategy
- Writing commit messages and PR descriptions
- Cleaning up local commits before a PR
- Deciding merge vs rebase
- Resolving conflicts or undoing mistakes
- Tagging releases

## Branching strategy

| Strategy | Fits | Rules |
|----------|------|-------|
| **GitHub Flow** (default) | Continuous delivery, most teams | `main` always deployable; branch from `main`; PR + CI + review; merge; deploy |
| **Trunk-based** | Strong CI, feature flags | Branches live 1-2 days max; incomplete work behind flags |
| **GitFlow** | Scheduled/regulated releases | `develop` integration branch; `release/*` and `hotfix/*` merge to both `main` and `develop` |

Branch names: `feature/<short-desc>`, `fix/<issue>-<desc>`, `hotfix/<desc>`, `release/1.2.0`, `chore/<desc>`. Use lowercase and hyphens; include the issue key if the team uses one.

## Commit messages (Conventional Commits)

```
<type>(<scope>): <subject>

<body: why, not what>

<footer: BREAKING CHANGE: ..., Closes #123>
```

| Type | Use for |
|------|---------|
| `feat` | New feature |
| `fix` | Bug fix |
| `refactor` | Restructure without behavior change |
| `perf` | Performance improvement |
| `test` | Add/update tests |
| `docs` | Documentation |
| `style` | Formatting only |
| `chore` | Deps, tooling, maintenance |
| `ci` | CI/CD config |
| `revert` | Revert a commit |

Rules: imperative mood ("add", not "added"), subject <= 72 chars, no trailing period, one logical change per commit.

```
# bad
git commit -m "fixed stuff"

# good
fix(api): retry upstream calls on 503

The pricing API returns 503 under peak load. Add jittered
exponential backoff, max 3 attempts, honoring ctx cancellation.

Closes #123
```

## Daily flow

```bash
git switch main && git pull --ff-only
git switch -c feature/user-auth
# ...work...
git add -p                       # stage hunks deliberately, not `git add .`
git commit
git fetch origin && git rebase origin/main
git push -u origin feature/user-auth
```

Before each commit: review `git diff --staged`; never commit secrets, `.env`, build output, or `node_modules/`.

## Tidying before a PR

Clean up local, unshared commits so each one is a coherent, reviewable step:

```bash
git commit --fixup=<sha>                 # mark a fix for an earlier commit
git rebase --autosquash origin/main      # fold fixups in (non-interactive)
git reset --soft origin/main && git commit   # or squash everything into one
```

Run tests after rewriting. Push rewritten branches only with `git push --force-with-lease`, and only when you are the sole contributor.

## Merge vs rebase

| Situation | Use |
|-----------|-----|
| Update your local/solo feature branch with `main` | `rebase` |
| Integrate a feature into `main` | merge via PR (merge commit or squash per team policy) |
| Branch shared with others | `merge` - never rebase |
| Protected branches (`main`, `develop`) | never rebase or force-push |

Never rewrite history that others have pulled. For public mistakes, use `git revert`.

## Pull requests

Title: same format as a commit subject, e.g. `feat(auth): add SSO for enterprise users`.

```markdown
## What
One-paragraph summary.

## Why
Motivation, linked issue.

## How
Key implementation decisions worth reviewer attention.

## Testing
- [ ] Unit / integration tests added or updated
- [ ] Manual check: <steps>

Closes #123
```

**Author checklist:** self-reviewed diff; verification-loop passes; < ~400 changed lines where possible; one feature or fix; screenshots for UI changes.

**Reviewer checklist:** solves the stated problem; edge cases and errors handled; tests sufficient; security concerns (see security-review); readable and consistent with coding-standards. The code-reviewer agent can do a first pass.

## Conflict resolution

```bash
git fetch origin && git rebase origin/main   # or: git merge origin/main
git status                                   # list conflicted files
# edit files: keep the correct combination, remove <<<<<<< ======= >>>>>>> markers
git add <file>
git rebase --continue                        # or: git commit (for merge)
git rebase --abort                           # bail out if it goes wrong
```

- Understand both sides before choosing; don't blindly take `--ours`/`--theirs` (note they swap meaning during a rebase).
- Regenerate lockfiles and generated code rather than hand-merging them.
- Rerun build and tests after resolving.

Prevention: small, short-lived branches; rebase often; coordinate on shared hot files; prefer feature flags over long-lived branches.

## Undoing mistakes

| Goal | Command |
|------|---------|
| Undo last commit, keep changes staged | `git reset --soft HEAD~1` |
| Fix last commit message / add forgotten file | `git commit --amend` (unpushed only) |
| Unstage a file | `git restore --staged <file>` |
| Discard local edits to a file | `git restore <file>` |
| Undo a pushed commit | `git revert <sha>` |
| Recover "lost" commits | `git reflog`, then `git switch -c rescue <sha>` |
| Park work in progress | `git stash push -m "wip: ..."` / `git stash pop` |

`git reset --hard` and `git branch -D` discard work; check `git status` and `git stash list` first.

## Releases

- Semantic versioning: MAJOR (breaking), MINOR (feature), PATCH (fix).
- Annotated tags: `git tag -a v1.2.0 -m "Release v1.2.0"` then `git push origin v1.2.0`.
- Changelog source: `git log v1.1.0..v1.2.0 --oneline --no-merges`; Conventional Commits make grouping by type easy.
- Go modules: tags must be `vX.Y.Z`; v2+ requires `/v2` in the module path.

## Anti-patterns

- Committing directly to `main`
- `git push --force` to shared branches (use `--force-with-lease` on your own branch only)
- Vague messages: "update", "fix", "WIP" on shared history
- Giant PRs mixing refactors with features
- Long-lived branches drifting for weeks
- Committing secrets, `.env`, `dist/`, `node_modules/`, coverage output

_Adapted from [ECC](https://github.com/affaan-m/everything-claude-code) (MIT)._
