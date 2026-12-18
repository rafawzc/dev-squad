# Worktrees in detail

Read when creating, detecting, or debugging a git worktree.

## Detect existing isolation

```bash
git_dir=$(cd "$(git rev-parse --git-dir)" && pwd -P)
git_common=$(cd "$(git rev-parse --git-common-dir)" && pwd -P)
branch=$(git branch --show-current)          # empty on detached HEAD
start_head=$(git rev-parse --verify HEAD 2>/dev/null || echo unborn)
git rev-parse --show-superproject-working-tree   # prints a path only in a submodule
```

| Result | Meaning | Action |
|--------|---------|--------|
| `git_dir != git_common`, not a submodule | Already in a linked worktree | Don't create another; go to setup |
| Same, detached HEAD | Worktree managed by something else | Work here; a branch is needed at finish time |
| `git_dir == git_common`, or submodule | Normal checkout | Ask whether to create a worktree |

Keep `start_head`: it is the commit the new worktree must start from.

## Choose the location

Priority, highest first:

1. A location the user or project instructions declare (CLAUDE.md, CONTRIBUTING).
2. An existing `.worktrees/` (preferred) or `worktrees/` at the repo root. If both exist, `.worktrees/` wins.
3. Default: create `.worktrees/` at the repo root.

For a project-local directory, verify it is ignored before creating anything:

```bash
git check-ignore -q .worktrees/ || {
  echo ".worktrees/" >> .gitignore
  git add .gitignore && git commit -m "chore: ignore .worktrees"
}
```

An unignored worktree directory gets committed into the repo. Skip the check for directories outside the repo (`git check-ignore` exits 128 there).

## Create

```bash
git worktree add .worktrees/user-auth -b feature/user-auth "$start_head"
cd .worktrees/user-auth
```

- If the environment has its own worktree tool, prefer it: raw `git worktree add` creates state the tool can't see or clean up. After using such a tool, check the new worktree starts at `start_head` (it may branch from the remote default and miss unpushed local commits, such as a just-written plan): if `HEAD` is an ancestor of `start_head`, `git merge --ff-only "$start_head"`; if they diverged, stop and ask which commit to build on.
- If creation fails with a permission error (sandbox), say so and work in the current checkout instead.
- A plan that touches several repos gets a worktree in each, with the same branch name.

## Set up and verify the baseline

Run the project's own setup and test commands (from README, Makefile, package.json, CI config):

| Stack | Setup | Tests |
|-------|-------|-------|
| Go | `go mod download` | `go test ./...` |
| Node/Vue | `npm ci` (or pnpm/yarn equivalent) | `npm test` |
| Other | per project docs | per project docs |

Report:

```
Worktree ready at <full path> on <branch>
Baseline: <N> tests passing, 0 failures
```

If the baseline fails, report the failures and ask whether to investigate or proceed. Proceeding past a red baseline is the user's call.

## Useful commands

```bash
git worktree list                    # all worktrees and their branches
git worktree remove <path>           # refuses if there are uncommitted/untracked files
git worktree prune                   # drop registrations of deleted directories
```

A branch can be checked out in only one worktree at a time; `git switch` to it elsewhere will fail until that worktree is removed.

## Pitfalls

| Thought | Reality |
|---------|---------|
| "I'm obviously not in a worktree" | Run the detection. Harness-created worktrees and submodules both fool eyeballing. |
| "The directory is surely ignored" | Run `git check-ignore`. |
| "Any directory name works" | Declared location beats existing directory beats the default. |
| "Fresh workspace, baseline can wait" | A red baseline makes every later failure ambiguous. Run it now. |
| "I'll `git worktree remove --force` this stale one" | Only remove worktrees you created, and never with `--force` without asking (see finishing-a-branch.md). |
