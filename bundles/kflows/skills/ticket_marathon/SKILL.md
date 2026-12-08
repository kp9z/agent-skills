---
name: ticket_marathon
description: Run dependency-ready tickets one at a time in worker chats (Codex, Claude Code, or Antigravity) with isolated worktrees and verified integration.
disable-model-invocation: true
---

# Ticket marathon

The main chat is an **orchestrator only** (queue selection, dispatch, waiting,
integration). Run **one active ticket at a time**: dispatch an eligible ticket
to its own worker chat, wait for completion and verified integration (or
deferral on a blocker), then dispatch the next. Each worker runs the installed
`implement` skill and owns implementation, fixes, checks, review, local
commits, and tracker completion.

Explicit invocation authorizes creating worker chats, sending assignment,
ownership, testing, and integration follow-ups, and archiving completed
dispatch records. Record the user's invocation reference and scope in durable
state and include it on dispatch and follow-up prompts. Workers commit locally;
pushing, opening PRs, or messaging unrelated chats requires separate user
authorization.

Follow your platform reference for chat tools, dispatch, waiting, follow-ups,
and lifecycle:

- Codex: [references/codex.md](references/codex.md)
- Claude Code desktop: [references/claude-code.md](references/claude-code.md)
- Antigravity: [references/antigravity.md](references/antigravity.md)

## Arguments

- `plan`: follow [batch planning](references/planning.md) instead of below.
- `list`: follow [listing batches](references/planning.md#list-batches) instead
  of below.
- `report`: follow [run report](references/report.md) instead of below.
- `batch:<id>`: scope to open tickets carrying both `batch:<id>` and
  `ready-for-agent` (with the usual exclusions) and append `<id>` to the chat
  title. If none match, report that, list existing `batch:*` labels, and stop.

## 1. Establish the queue

Name the orchestrator chat `{repo_name}-{YYYY-MM-DD} Ticket Marathon` (using
the user's local date at run start) with your platform's title tool; keep it
across resumes while worker chats keep ticket titles.

1. Read the project's `AGENTS.md`, tracker conventions, and triage mapping.
   Verify `implement` and its required testing/review skills are installed.
2. Honor any user-given ticket list, parent spec, or filter; otherwise fetch
   all pages of open implementation tickets labeled `ready-for-agent`,
   excluding parent specs, tracking-only issues, and `needs-triage`,
   `needs-info`, `ready-for-human`, or `wontfix`. Preserve this scope across
   resumes; out-of-scope blockers still constrain eligibility.
3. Record durable orchestration state: repository, scope, exclusive integration
   worktree/branch, latest verified integration commit, and each **worker
   record** (`chatId`, `hostId`, cursor, base commit, checkout, branch, phase,
   pending action, reserved resources). Preserve unrelated changes; on resume,
   reconcile unexpected branch changes or an existing orchestrator before
   dispatching.

## 2. Select and dispatch

At 120 active dispatch records, archive eligible completed records per
[completed-dispatch archival](references/ownership.md#completed-dispatch-archival)
before dispatching.

1. Refresh the queue and read each candidate's full issue and comments. Resolve
   native `blocked_by` and explicit `Blocked by:` links (including cross-repo).
   Require completed blockers with verified integration; ambiguous, cyclic,
   unreadable, or closed-as-not-planned blockers leave a ticket ineligible.
2. Screen candidates for foreseeable overlap with any **deferred worker** that
   may resume (acceptance criteria, quick source search, known changed paths).
   Skip overlapping candidates until deferred work lands. Order remaining
   eligible tickets by dependencies, explicit user priority, then ascending
   ticket number.
3. Give the worker its own worktree and branch from the latest verified
   integration commit, plus separate build/evidence paths and exclusive
   Simulator, device, or backend resources (carrying forward authorized Device
   Hub use). Prepare, attach, and confirm ownership via the
   [ownership contract](references/ownership.md) before worker file or device
   operations.
4. State the issue and title, create the worker chat per your platform
   reference using the [worker prompt](references/worker-prompt.md), and record
   its worker record. On dispatch or attachment failure, reconcile through the
   ownership contract.

## 3. Wait, handle blockers, and integrate

Wait for the active worker (and any resumable deferred workers) per your
platform reference.

- **On a blocker:** report the exact action needed with the worker chat link,
  defer the ticket with its worker record, and keep its worktree and claims
  reserved until explicit release. Dispatch the next non-overlapping eligible
  ticket. Resume the deferred worker in place once the block clears and no
  other worker is active.
- **On completion:** verify the live issue is closed as completed, the worker
  branch holds the exact clean commit, and required tests and reviews passed.
  Preview the merge against the verified integration tip without changing
  either branch or checkout:
  - **Fast-forward** when the worker commit contains the tip, confirm the
    resulting revision, and release claims after preservation.
  - **Divergent or conflicting merge** (e.g. a resumed deferred worker): follow
    [merge handoff](references/merge-handoff.md). Keep the integration tip
    stable during conflict resolution; re-preview if the tip advances.

## 4. Finish or resume

Refresh eligibility after each integration or deferral and dispatch the next
eligible ticket while none is active. Before finishing, re-fetch all pages of
the live queue under the original scope to pick up newly created or unblocked
tickets; repeat until a full refresh confirms no eligible work remains and no
worker is active.

Report whether the queue is complete or blocked, with completed issue links,
worker chat links, commit references, and any outstanding blockers or
unfinished phases.
