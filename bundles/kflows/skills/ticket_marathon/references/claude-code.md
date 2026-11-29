# Running in the Claude Code desktop app

Use this mapping when the orchestrator runs in the Claude Code desktop app
(Code tab) instead of Codex. Every other marathon rule, including the
[ownership contract](ownership.md), applies unchanged.

## Tool mapping

| Codex | Claude Code desktop |
|---|---|
| `list_projects`, `create_thread` | `mcp__ccd_session__start_session` (load it with `ToolSearch` first) |
| `wait_threads` | None. End the turn; the app resumes the orchestrator with a `<side-sessions-event>` message |
| follow-up to a worker chat | `SendMessage` with `to` set to the worker's `local_…` session id |
| immediate status snapshot | `mcp__ccd_session_mgmt__list_sessions` with `{"linked": true}` |
| read a worker transcript | `mcp__ccd_session_mgmt__get_session` or `list_events` |
| `[$implement](path)` | `/implement` in the worker prompt, plus the absolute path to `implement/SKILL.md` |

## Dispatch

Invoking this skill authorizes the orchestrator and its workers, for the whole
run, to dispatch without asking, post completion comments, and close issues on
the configured tracker. Prefer standby workers (below) so dispatch works in
automated turns.

1. Create the worker checkout yourself before `prepare`, so the ownership
   request has its real path:
   `git worktree add -b ticket/<n> <repo>-worktrees/ticket-<n> <verified integration commit>`.
2. Call `start_session` once per prepared dispatch:
   - `initiation: "user_asked"` (invoking this skill is the user's request for
     parallel worker sessions and for integrating their branches)
   - `context: "fresh"`, `cwd: <worker worktree path>`, `use_worktree: false`
   - `title: "#<n> <issue title>"`, `name: "t<n>"`
   - `prompt`: the worker prompt described in SKILL.md step 4
   - `background`: the repository, marathon scope, integration branch and the
     fact that this worker owns only its ticket
   The app may ask the user to trust a new folder once; wait for that instead
   of retrying.
3. For `attach`, use `worker: {chatId: <local_… id>, hostId: "local"}`. There
   are no cursors, so use `not-created` before the first report and
   `report-<k>` after the worker's k-th report, comparing against the previous
   value.

## Waiting

- Never poll or sleep. After dispatch, end the turn with a short status line.
- The app's automatic `<side-sessions-event>` reaches only the session that
  **started** the worker, and only for the worker's first turn or a turn that
  session's own follow-up began. A DISPATCH sent to a standby worker begins a
  later turn, so its finish wakes nobody. Standby workers must therefore report
  by `SendMessage` to the orchestrator (see Standby workers); that message
  arrives as a new turn and wakes the orchestrator.
- The app resumes the orchestrator only when **no** worker is still running,
  so a fast worker's slot stays empty until the slower ones finish their turn.
  Prefer worker pairs of similar size, and refill every free slot at once when
  you wake.
- A report quotes only the start of the worker's summary. Verify the branch,
  commit, checks and issue state yourself before integrating.
- After many reports in a row with no user message, further reports wait for
  the user's next message. Before stopping, record each worker's state and
  ask the user to reply "continue".
- A worker that is waiting for the user's answer is not complete. Report it
  with its session link (`[title](#local_…)`) and defer it as SKILL.md describes.

## Quota pause and resume

Plan limits reset every five hours, and extra usage may bill past the limit,
so pause on purpose instead of running into it.

1. **Check after each ticket.** After every worker report, and before filling
   any slot, call `mcp__ccd_session_mgmt__get_usage`. Read the `5-hour limit`
   and `Weekly` windows in `plan.windows`. A user-given threshold wins;
   otherwise pause when any window is at **80% used or more** (20% left).
   If `plan.status` is not `ok`, keep running and say usage is unknown.
2. **Pause.** Dispatch nothing new. Let running workers finish their current
   ticket, then integrate their verified results as usual. Then write the
   state file `<git common dir>/ticket-marathon/state.json` with the scope and
   filters, integration worktree, branch and verified commit, ownership
   registry path, and for each worker its id, dispatch id, checkout, branch,
   phase, pending action and cursor.
3. **Schedule the wake-up.** Take `resetsAt` of the window that triggered the
   pause and create a one-time task with
   `mcp__scheduled-tasks__create_scheduled_task`: `fireAt` five minutes after
   that time, `notifyOnCompletion: true` and a prompt that only replies
   `ticket_marathon quota reset`. Its completion notification resumes this
   orchestrator session. Then end the turn, reporting the pause, the state
   file, completed tickets and the wake-up time in the user's local time.
   The task runs only while the desktop app is open; otherwise at next launch.
4. **Resume.** When woken, call `get_usage` again. If the window has not reset,
   schedule another wake-up and stop. Otherwise read the state file, reconcile
   it with the registry, branches and issues as on any resume, and continue by
   sending DISPATCH to standby workers (see below). The wake-up turn needs no
   new sessions.

## Standby workers (automated turns cannot start sessions)

The app refuses `start_session` in any turn the user did not type (worker
reports, cross-session messages, scheduled wake-ups), and auto mode may block
a background `Agent` worker that posts to the tracker. `SendMessage` to an
existing session works in every turn. So:

1. In the first user-typed turn, after building the queue, start one session
   per scoped ticket: fill every slot, then add the next tickets in dependency
   order, up to the whole scope. The orchestrator session itself must call
   `start_session`; standby workers started from any other session (a side
   chat, a fork) are not linked to the orchestrator. First get the
   orchestrator's own id with `mcp__ccd_session_mgmt__get_session` `"self"`.
   Use the normal worker prompt without a base commit or credentials, and tell
   the worker: "Stand by. Do nothing until the orchestrator
   (`<orchestrator local_… id>`) sends DISPATCH with your base commit, worktree
   and ownership credentials." Record each standby session id and the
   orchestrator id in the state file.
2. When a ticket becomes eligible, in any turn: create its worktree at the
   verified integration commit, `prepare` and `attach` ownership to the
   standby session's id, then `SendMessage` DISPATCH with the exact base,
   worktree, branch, resources, credentials and dependency evidence. End every
   DISPATCH with: "When the ticket is done, deferred, blocked, or waiting for
   the user, `SendMessage` the orchestrator (`to`: `<orchestrator local_… id>`)
   with the commit, branch, issue state and any blocker, then end your turn."
   Without that message the orchestrator is never woken.
3. On every wake, before refilling slots, reconcile: list linked sessions and
   each standby worker that holds a dispatch; a worker that is idle with a
   finished commit or a closed issue but sent no report is complete. Verify
   and integrate it like any other report.
4. Never stop to ask the user to reply "continue". If no standby session is
   left for an eligible ticket in an automated turn, keep the dispatch
   prepared, keep integrating and dispatching the rest, and start the next
   batch the next time the user types. Report which tickets are waiting.
5. On a user-typed turn, top up standby sessions for any new or remaining
   tickets in scope.

## Finishing

Workers commit locally on `ticket/<n>`. Never push those branches or open pull
requests without separate authorization. After the queue finishes, offer to
archive the worker sessions; archive them only if the user agrees.
