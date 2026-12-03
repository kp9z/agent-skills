---
name: clean_up_chat
description: Remove finished Git worktrees and archive finished Claude Code chats for the current project, and shut down iOS simulators left booted, keeping anything active or holding unshipped work. Use only when the user explicitly invokes /clean_up_chat or $clean_up_chat.
disable-model-invocation: true
---

# Clean up chats, worktrees and simulators

Run only on explicit `/clean_up_chat` or `$clean_up_chat`. This authorizes the
inventory and a single scope prompt. Removal, archiving and simulator shutdown
start only after the user answers it. Never delete branches, never
`git worktree remove --force`, never delete sessions (archive only, since
archiving can be undone), never erase or delete simulators (shut down only).

## 1. Inventory

Work from the main checkout of the current repository (`git worktree list`, first
row). Gather all of these in parallel:

- **Worktrees**: for each `git worktree list --porcelain` entry other than the
  main checkout, record the path, branch (or detached), the number of
  uncommitted files (`git -C <path> status --porcelain`), commits not in main
  (`git -C <path> cherry main HEAD | grep -c '^+'`), and the last commit age.
- **Chats**: `list_sessions` with a high `limit` (load the ccd_session_mgmt
  tools via ToolSearch first). Note each chat's `cwd`, `branch`, `state`,
  `live`, `lastActivityAt`, `prState`, `pinned` and `startedBy`.
- **Ticket state**: a branch with unique commits is often squash-merged. Read the
  issue or PR number from the branch name (`ticket/302`, `issue-404`) or from its
  last commit subject (`(#302)`), and check it with `gh issue view` /
  `gh pr view`. Also list open PRs (`gh pr list --state open`).
- **Booted simulators**: `xcrun simctl list devices booted` (skip if `xcrun`
  is unavailable). They are machine-wide, survive quitting Xcode, and drain the
  battery when left on after a workflow. Record each name and UDID, and check
  for a running build or test (`pgrep -fl 'xcodebuild|xctest'`).

## 2. Classify

**Keep** a worktree or chat when any of these is true:

- It is this session or its worktree.
- It has uncommitted files.
- It has commits not in main **and** its issue/PR is open or unknown.
- It was active in the last ~2 hours, or it is `live` and was active today.
- It is `pinned`, `working`, or has an open PR.
- It belongs to another tool's run that is still active (for example a Codex
  marathon worktree under `~/.codex/worktrees/<id>` or `/private/tmp/*-marathon-*`
  with commits in the last few hours).

**Remove** the rest: clean worktrees whose work is in main or whose issue/PR is
closed or merged, old detached worktrees with no unique commits, and finished
chats (old marathon or quota-reset runs, ticket sub-sessions, Q&A chats, chats
whose PR merged). A chat whose state is `needs_input` or `unread` but is days
old and finished still counts as finished.

A booted simulator is **in use** when a running build or test targets it, or a
chat that is `working` or active in the last ~2 hours is using it. Every other
booted simulator is idle, whichever project it belongs to. If a build or test
is running and its simulator can't be told, treat all as in use.

## 3. Ask once

Ask one `AskUserQuestion` that stands on its own. It gives the counts, names
what is kept and why (one short clause each), says branches stay, and asks which
chats to archive:

1. **Current project only (Recommended)**: chats whose `cwd` is in this repo or
   its worktrees, or whose title names the project.
2. **Everything idle**: also idle chats in other projects, still excluding any
   with an open PR or unfinished work.
3. **Worktrees only**: archive only the chats tied to removed worktrees.

When any simulator is booted, add a second question to the same call: name the
idle and in-use ones, and offer **Shut down idle ones (Recommended)** or
**Leave them booted**. With no chats or worktrees to clean, ask only this one.

## 4. Act

1. **Archive chats first**: archiving also cleans up the chat's app-managed
   worktree. Send all `archive_session` calls in parallel. Archiving a parent
   also archives its finished side sessions, so a later "already archived"
   error for a child is fine. In auto mode, if a call comes back saying a hook
   changed its input, resend it once with exactly the quoted input (including
   the `session` field), alone with the other such retries in that response.
2. **Then remove the leftover worktrees** with plain `git worktree remove <path>`,
   skipping any path in the keep list. Re-check `git status --porcelain` just
   before each removal and skip it if it is dirty. Finish with `git worktree
   prune`.
3. Remove a parent folder of the ticket worktrees only if it is now empty
   (`rmdir`). If it still holds build or test output, leave it and offer to
   delete it in the report.
4. If chosen, run `xcrun simctl shutdown <udid>` for each idle simulator (not
   `shutdown all` while any is in use), then list booted devices again.

## 5. Report

Report how many chats you archived, worktrees you removed and simulators you
shut down. Always state the simulator check, even when none were booted. List
what remains and why each was kept, and say branches were left alone. Mention
any leftover non-worktree folders and offer to delete them.
