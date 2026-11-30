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
| `[$implement](path)` | The "Load implement" line below, with the absolute path to `implement/SKILL.md` |

### Load implement by path

`implement` sets `disable-model-invocation: true`, so the Skill tool refuses
it, and a `/implement` inside a `SendMessage` DISPATCH is plain text, not a
command. Start every worker prompt and every DISPATCH with this line, filled
in with the resolved absolute path:

```text
Load implement: Read <absolute path to implement/SKILL.md> now and follow it
for this ticket. Do not use /implement or the Skill tool for it. Load the
skills it names (tdd, code-review) with the Skill tool as it says.
```

Resolve the path once (for example `~/.agents/skills/implement/SKILL.md`
expanded to an absolute path) and confirm it exists before the first dispatch.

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
   - `prompt`: the worker prompt described in SKILL.md step 4, starting with
     the "Load implement" line instead of `[$implement](path)`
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
  the user's next message. Record each worker's state, then arm the same
  background timer as a quota pause, set about 10 minutes out. Its exit
  resumes the orchestrator, which reconciles idle workers (Standby workers
  step 3). Never ask the user to reply "continue".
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
3. **Arm the wake-up in this session.** Never wait for the user to type
   "continue". Take `resetsAt` of the window that triggered the pause, then:
   - **Timer (primary).** Run a `Bash` command with `run_in_background: true`
     that waits until five minutes after `resetsAt` by polling the wall
     clock, then prints `ticket_marathon quota reset`:
     `T=$(( $(date -j -u -f %Y-%m-%dT%H:%M:%S <resetsAt without Z or ms> +%s) + 300 )); while [ $(date +%s) -lt $T ]; do sleep 60; done; echo ticket_marathon quota reset`.
     Never use one long `sleep $((T - now))`: macOS `sleep` counts only
     awake time, so it fires hours late after the Mac sleeps overnight.
     When it exits, the app resumes **this** orchestrator session.
   - **Scheduled task (backup).** Create a one-time task with
     `mcp__scheduled-tasks__create_scheduled_task`, with `fireAt` ten minutes
     after `resetsAt` and a unique title, such as
     `Ticket marathon #<spec> quota reset <k>`. A scheduled task runs as a
     **separate** session, so a prompt that only replies never reaches the
     orchestrator. Use this prompt, with the real orchestrator id filled in:

     ```text
     Your only job is to wake a paused ticket marathon. Load the SendMessage
     tool with ToolSearch ("select:SendMessage") if it is not loaded, then
     make exactly one call:
       SendMessage
         to: "<orchestrator local_… id>"
         message: "ticket_marathon quota reset: resume the marathon now."
     Use that exact id as `to`; do not look up sessions or use a display
     name. If the call fails, retry once, then reply with the error. Do
     nothing else: no other tools, no repository work.
     ```

     The task keeps Auto mode only when it is created in a turn the user
     typed; otherwise it starts in the default mode and may stop for
     approval. Tell the user, so they can set its mode in the app.

   Then end the turn, reporting the pause, the state file, completed tickets
   and the wake-up time in the user's local time. Both wake-ups need the Mac
   and the desktop app to stay awake; the user manages that.
4. **Resume.** The timer's exit or the backup's message wakes the
   orchestrator; ignore the second one if the run has already resumed. Call
   `get_usage` again. If the window has not reset, arm another wake-up and
   stop. Otherwise read the state file, reconcile it with the registry,
   branches and issues as on any resume, and continue by sending DISPATCH to
   standby workers (see below). A wake-up turn cannot start sessions, so it
   relies on standby workers that already exist and are not archived.

## Standby workers (automated turns cannot start sessions)

The app refuses `start_session` in any turn the user did not type (worker
reports, cross-session messages, scheduled wake-ups), and auto mode may block
a background `Agent` worker that posts to the tracker. `SendMessage` to an
existing session works in every turn. So:

1. In the first user-typed turn, after building the queue, start one session
   per scoped ticket: fill every slot, then add the next tickets in dependency
   order, up to the whole scope. The orchestrator session itself must call
   `start_session`. Standby workers started from any other session (a side
   chat, a fork) are not linked to the orchestrator: their turn-end notes go
   elsewhere, archiving that other session can take them with it, and the
   app asks the user before the orchestrator may restore them. First get the
   orchestrator's own id with `mcp__ccd_session_mgmt__get_session` `"self"`.
   Use the normal worker prompt without a base commit or credentials, and tell
   the worker: "Stand by. Do nothing until the orchestrator
   (`<orchestrator local_… id>`) sends DISPATCH with your base commit, worktree
   and ownership credentials." Record each standby session id and the
   orchestrator id in the state file.
2. When a ticket becomes eligible, in any turn: create its worktree at the
   verified integration commit, `prepare` and `attach` ownership to the
   standby session's id, then `SendMessage` DISPATCH. Start it with the
   "Load implement" line, then give the exact base, worktree, branch,
   resources, credentials and dependency evidence. End every
   DISPATCH with this block, with the real orchestrator id filled in:

   ```text
   REPORTING (required): when this ticket is done, deferred, blocked, or
   waiting for the user, your last action before ending the turn must be one
   SendMessage call:
     to: "<orchestrator local_… id>"   (this exact id, not a display name)
     message, first line: "REPORT #<n>: <DONE|DEFERRED|BLOCKED|WAITING>"
     then: commit SHA, branch, issue state (readback), check and review
     receipts, whether claims are released, and the exact blocker if any.
   If SendMessage fails, retry once, then state the failure in your final
   message. A turn-end summary alone does not reach the orchestrator.
   ```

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
6. Keep every marathon session unarchived until the final report, including
   workers whose tickets are integrated, since a merge handoff returns to the
   original worker. An archived session cannot receive `SendMessage`. Tell
   the user this when you start the standby sessions. If a needed session
   is archived anyway, restore it with
   `mcp__ccd_session_mgmt__unarchive_session` (normally no prompt for a
   session the orchestrator started). If that is refused, keep its dispatch
   prepared or release it as the ownership contract allows. In a user-typed
   turn, start a replacement session and attach the dispatch to it; in an
   automated turn, wait for the next user-typed turn.

## Finishing

Workers commit locally on `ticket/<n>`. Never push those branches or open pull
requests without separate authorization. After the queue finishes, offer to
archive the worker sessions; archive them only if the user agrees.
