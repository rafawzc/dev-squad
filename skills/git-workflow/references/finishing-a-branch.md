# Finishing a branch in detail

Read before merging, opening a PR from a worktree, cleaning up a worktree, or discarding work.

Order: verify tests, detect environment, confirm base, present options, execute, clean up.

## 1. Verify

Run the full suite on the exact tree you will integrate (see verification-loop). If anything fails:

```
Tests failing (<N> failures). Must fix before completing:
<failures>
```

Stop. The options come after a green suite.

## 2. Detect the environment

Capture these while still inside the workspace (cleanup runs from elsewhere):

```bash
git_dir=$(cd "$(git rev-parse --git-dir)" && pwd -P)
git_common=$(cd "$(git rev-parse --git-common-dir)" && pwd -P)
worktree_path=$(git rev-parse --show-toplevel)
git status --porcelain -uall      # files that exist only here
```

| State | Options | Cleanup |
|-------|---------|---------|
| Normal checkout | merge / PR / keep | none needed |
| Worktree on a named branch | merge / PR / keep | only if you created it |
| Worktree on detached HEAD | push as new branch + PR / keep | leave in place (externally managed) |

## 3. Confirm the base branch

Usually named in the plan, the conversation, or the upstream. If unknown, ask: "This branch split from `main`, correct?"

## 4. Present options

Show the menu exactly (see SKILL.md) and wait. Never assume "they obviously want it merged". Don't offer discard; it is only a response to an explicit request.

## 5. Execute

**Merge locally**

```bash
main_root=$(git -C "$(git rev-parse --git-common-dir)/.." rev-parse --show-toplevel)
cd "$main_root"
git switch <base> && git pull --ff-only
git merge <branch>
<full test command>
```

Merged tests fail: stop, leave branch and worktree untouched, investigate (nothing was pushed; it's recoverable). Green: clean up (step 6), then `git branch -d <branch>`.

**Push and open a PR**

```bash
git push -u origin <branch>
# detached HEAD: git push origin HEAD:refs/heads/<new-branch>
```

Open the PR against the base with the forge CLI (`gh pr create`, `glab mr create`) or the URL the push prints, using the repo's PR template. Report the URL. Copy any deferred minor findings into a "Deferred items" section. Keep the worktree: review fixes happen there.

A rejected push means the remote moved: fetch and investigate. Force-push only if the user explicitly asks, and then only `--force-with-lease`.

**Keep as-is**: "Keeping branch `<name>`. Worktree preserved at `<path>`."

**Discard (explicit request only)**

```
This will permanently delete:
- Branch <name>
- Commits: <list>
- Worktree at <path>
Confirm discard?
```

Proceed only on an unambiguous yes to that exact list. Then move to the main root, clean up (step 6), and `git branch -D <branch>`.

## 6. Clean up the worktree

Runs only after a successful merge or a confirmed discard, from outside the worktree.

- Normal checkout: nothing to do.
- Worktree you created (under the declared directory, `.worktrees/`, or `worktrees/`): re-run `git -C "$worktree_path" status --porcelain -uall`. If it prints nothing:

```bash
git worktree remove "$worktree_path"
git worktree prune
```

- Worktree created by someone or something else: leave it.

If files are listed, or removal is refused ("contains modified or untracked files"), stop and ask:

```
Merged and tested. I stopped before removing the worktree because these
files in <path> were never committed and exist nowhere else:
<file list>
a. Commit them to <branch>, then remove the worktree
b. Move them into <main root>, then remove the worktree
c. Delete them permanently
d. Leave the worktree as it is
```

Act only on the chosen option; no answer means (d). Never choose (c) for the user, and never call deleted files recoverable.

## Quick reference

| Option | Merge | Push | Keep worktree | Delete branch |
|--------|-------|------|---------------|---------------|
| Merge locally | yes | - | - | `-d` |
| PR | - | yes | yes | - |
| Keep | - | - | yes | - |
| Discard (confirmed) | - | - | - | `-D` |

## Rationalizations to resist

| Excuse | Reality |
|--------|---------|
| "Tests passed earlier this session" | Only a run on this tree counts. |
| "The base is obviously main" | Confirm it. |
| "PR is up, the worktree is clutter" | Review fixes happen there. It stays until the work lands. |
| "Removal refused, `--force` finishes the job" | The refusal means files exist only there. Ask. |
| "I'll clear untracked files so removal works" | Same loss as `--force`. Ask. |
| "They said clean up, that covers these files" | They haven't seen these files. Ask about them. |
| "They're just scratch notes / they're in git history" | You can't judge their value, and uncommitted files are not in history. |
| "The merged-result failure is probably flaky" | It stops everything until investigated. |
| "This other worktree looks stale, I'll remove it too" | Remove only worktrees you created. |
