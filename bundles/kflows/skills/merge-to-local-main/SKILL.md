---
name: merge-to-local-main
description: Ship the current chat's work to main through a pull request. Opens the PR, has a subagent run and fix tests, updates the PR, merges once green, then syncs local main. Use only when the user explicitly invokes /merge-to-local-main or $merge-to-local-main. Do not activate from a natural-language request alone.
disable-model-invocation: true
---

# Merge to Main via Pull Request

Include only this chat's work; leave unrelated changes untouched. Follow the repository's required checks and merge rules (`AGENTS.md`, branch protections).

1. **Sync.** Commit this chat's remaining work. Fetch `origin` and rebase the chat's branch onto `origin/main`, resolving conflicts so both sides keep their intended behavior. Done when the rebase is complete and the tree is clean.
2. **Open the PR.** Push the branch (`--force-with-lease` after a rebase) and open a PR against `main` with `gh pr create`, or reuse the branch's open PR. Give it a draft description: the problem, what changed and why.
3. **Test and fix with a subagent.** Dispatch one subagent on the PR's local branch. Brief it with the changed files, any conflict resolutions, and this job:
   - Map the changes to affected tests and required checks, including direct callers and shared flows; widen coverage when impact is uncertain. Run those first and fix failures with focused reruns.
   - Then run the full routine suite and required checks on the final code.
   - Track long runs by runner progress and completion receipts; open detailed logs on a failure or a stall.
   - Commit each fix as a small, focused commit with a descriptive message.
   - Report: commands run, pass/fail counts proving the selected tests executed, each fix and why, and anything unresolved.

   Done when affected checks and the full suite pass on the branch's final commit, or the subagent reports a blocker. Review the subagent's commits before pushing them.
4. **Update the PR.** Push the fixes. Rewrite the description (`gh pr edit --body-file`) with:
   - **Summary**: the problem and the outcome.
   - **Changes**: what changed and why, including conflict resolutions and every fix made during testing.
   - **Verification**: commands run and their pass counts.
5. **Get to green.** Wait for the PR's required CI checks to finish, using the host's PR monitoring when it has one, otherwise `gh pr checks --watch`. On a CI failure, send it to the same subagent to fix, then repeat step 4. If `main` advanced and the PR is behind or conflicting, return to step 1.
6. **Merge.** When local verification and all required checks are green and the PR is mergeable, merge with `gh pr merge` using the repository's allowed merge method, and delete the remote branch.
7. **Sync local `main`.** Fast-forward local `main` to `origin/main`: where `main` is checked out in another worktree, run `git -C <that worktree> pull --ff-only`; otherwise `git fetch origin main:main`. If local `main` has diverged, stop and report it.
8. **Confirm.** Verify the merge commit is on `origin/main` and local `main` matches it. Report the PR link, the merge commit, and the test summary, and keep the chat open.

When any step hits a blocker it cannot resolve, leave the PR open, report the blocker with its evidence, and keep the chat open.
