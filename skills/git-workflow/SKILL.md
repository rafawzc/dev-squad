---
name: git-workflow
description: Branching, worktree isolation, Conventional Commits, PRs, merge vs rebase, conflicts, safe undo, and finishing a branch (verify, then merge/PR/keep/discard). Use when starting isolated work, writing commits or PRs, resolving conflicts, or integrating a finished branch.
---

# Git Workflow

Practical rules for branches, commits, PRs, and keeping history clean without breaking anyone else's work.

## When to use

- Choosing or documenting a branching strategy
- Writing commit messages and PR descriptions
- Cleaning up local commits before a PR
- Deciding merge vs rebase
- Isolating feature work in a git worktree
- Resolving conflicts or undoing mistakes
- Finishing a branch: deciding merge, PR, keep, or discard
- Tagging releases

## Branching strategy

| Strategy | Fits | Rules |
|----------|------|-------|
| **GitHub Flow** (default) | Continuous delivery, most teams | `main` always deployable; branch from `main`; PR + CI + review; merge; deploy |
| **Trunk-based** | Strong CI, feature flags | Branches live 1-2 days max; incomplete work behind flags |
| **GitFlow** | Scheduled/regulated releases | `develop` integration branch; `release/*` and `hotfix/*` merge to both `main` and `develop` |

Branch names: `feature/<short-desc>`, `fix/<issue>-<desc>`, `hotfix/<desc>`, `release/1.2.0`, `chore/<desc>`. Use lowercase and hyphens; include the issue key if the team uses one.

## Isolated workspaces (worktrees)

A worktree is a second checkout of the same repo on its own branch, in its own directory. Use one to keep feature work from disturbing the current branch, or to run parallel plan steps.

1. **Check first.** If `git rev-parse --git-dir` differs from `git rev-parse --git-common-dir`, you are already in a linked worktree (unless `git rev-parse --show-superproject-working-tree` prints a path: that's a submodule). Don't nest another.
2. **Ask** before creating one unless the user already stated a preference. If the environment provides its own worktree tool, use it instead of raw git.
3. **Pick the directory**: the user's declared location, else an existing `.worktrees/` (preferred) or `worktrees/`, else create `.worktrees/`. A project-local directory **must be git-ignored**: if `git check-ignore -q .worktrees/` fails, add it to `.gitignore` and commit that first.
4. **Create**: `git worktree add .worktrees/user-auth -b feature/user-auth`, then work only inside it.
5. **Set up and baseline**: run the project's setup (`go mod download`, `npm ci`), then the full test suite. If the baseline fails, report it and ask before proceeding; a dirty baseline makes every later failure ambiguous.

Detection script, directory rules, sandbox fallback, and pitfalls: read `references/worktrees.md` when creating or debugging a worktree.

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

## Finishing a branch

When implementation is done, integrate deliberately: verify, then let the user choose.

1. **Verify the tree you will integrate.** Run the full suite (see verification-loop). Failures stop here; report them. "It passed earlier" doesn't count.
2. **Confirm the base branch** this work forked from. Merging into the wrong base is expensive to undo.
3. **Present the options and wait.** The decision is the user's:

```
Implementation complete. What would you like to do?
1. Merge back to <base> locally
2. Push and open a Pull Request
3. Keep the branch as-is (handle it later)
```

4. **Execute the choice.**
   - *Merge*: `git switch <base> && git pull --ff-only && git merge <branch>`; re-run tests on the merged result; then remove the worktree and `git branch -d <branch>`. If merged tests fail, stop and leave everything in place.
   - *PR*: push, open the PR with the template above, report the URL, list deferred review findings in it. Keep the worktree for review fixes.
   - *Keep*: report the branch name and worktree path.
5. **Discard only on explicit request, after explicit confirmation.** List exactly what will be lost (branch, commits, worktree path) and wait for an unambiguous "yes, discard" before `git branch -D`.

**Never delete never-committed files** (anything `git status --porcelain` lists): they exist nowhere else. No `rm`, `git clean`, `git stash`, `git restore`, or `git worktree remove --force` on them without the user's answer about those specific files. No answer means keep them.

Per-option commands, worktree cleanup rules, and rationalizations to resist: read `references/finishing-a-branch.md` before merging, cleaning up a worktree, or discarding.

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
- Creating a worktree in a directory that isn't git-ignored
- Merging or opening a PR without running tests on that exact tree
- Deleting branches, worktrees, or untracked files the user hasn't confirmed

_Adapted from [ECC](https://github.com/affaan-m/everything-claude-code) and [Superpowers](https://github.com/obra/superpowers) (MIT)._
