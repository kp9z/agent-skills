# Running in the Claude Code desktop app

Use this mapping when the orchestrator runs in the Claude Code desktop app
(Code tab). Every other marathon rule, including the
[ownership contract](ownership.md), applies unchanged.

## Tool mapping

| Operation | Claude Code desktop |
|---|---|
| Create a worker chat | `mcp__ccd_session__start_session` (load via `ToolSearch` first) |
| Wait for workers | End the turn; the app resumes the orchestrator with `<side-sessions-event>` |
| Follow-up to a worker chat | `SendMessage` with `to` set to the worker's `local_…` session id |
| Immediate status snapshot | `mcp__ccd_session_mgmt__list_sessions` with `{"linked": true}` |
| Read a worker transcript | `mcp__ccd_session_mgmt__get_session` or `list_events` |
| Invoke `implement` | The "Load implement" line below with the absolute path to `implement/SKILL.md` |

### Load implement by path

`implement` sets `disable-model-invocation: true`, so the Skill tool refuses it
and `/implement` in `SendMessage` is plain text. Resolve the absolute path once
before first dispatch and start every worker prompt and DISPATCH with:

```text
Load implement: Read <absolute path to implement/SKILL.md> now and follow it
for this ticket. Do not use /implement or the Skill tool for it. Load the
skills it names (tdd, code-review) with the Skill tool as it says.
```

## Dispatch

Prefer standby workers (below) so dispatch works in automated turns.

1. Create the worker checkout before `prepare`:
   `git worktree add -b ticket/<n> <repo>-worktrees/ticket-<n> <verified integration commit>`.
2. Call `start_session` once per prepared dispatch:
   - `initiation: "user_asked"`, `context: "fresh"`, `cwd: <worker worktree path>`, `use_worktree: false`
   - `title: "#<n> <issue title>"`, `name: "t<n>"`
   - `prompt`: the [worker prompt](worker-prompt.md) starting with the "Load implement" line
   - `background`: repository, marathon scope, integration branch, and single-ticket ownership
   If the app prompts the user to trust a new folder, wait instead of retrying.
3. For `attach`, use `worker: {chatId: <local_… id>, hostId: "local"}`, cursor
   `not-created` before the first report, and `report-<k>` after the k-th report.

## Waiting and quota checks

- Never poll or sleep; end the turn with a short status line.
- Automatic `<side-sessions-event>` wakes only the session that started the
  worker for its first turn or a turn started by that session's follow-up;
  standby workers woken by DISPATCH must report back via `SendMessage` (below).
- Reports quote only the start of the worker's summary—verify branch, commit,
  checks, and issue state yourself before integrating.
- After many consecutive automated turns, further reports wait for user input:
  record state and arm the background wall-clock timer from
  [claude-code-quota.md](claude-code-quota.md) set ~10 minutes out, then
  reconcile on wake. Never ask the user to reply "continue".
- Report a worker waiting for user input with `[title](#local_…)` and defer it.
- **Quota check:** After every worker report and before dispatching the next
  ticket, call `mcp__ccd_session_mgmt__get_usage`. If `5-hour limit` or
  `Weekly` is ≥80% used (or a user-given threshold), follow
  [claude-code-quota.md](claude-code-quota.md).

## Standby workers

Automated turns cannot call `start_session`, while `SendMessage` to an existing
session works in every turn.

1. **Pre-create in the first user-typed turn.** Get the orchestrator's own id
   via `mcp__ccd_session_mgmt__get_session` `"self"`. From the orchestrator
   session itself (so sessions stay linked), call `start_session` for each
   scoped ticket in dependency order with no base commit or credentials,
   telling it: `"Stand by. Do nothing until the orchestrator (<orchestrator local_… id>) sends DISPATCH with your base commit, worktree and ownership credentials."`
   Save all standby ids and the orchestrator id in the state file, and tell the
   user not to archive marathon sessions until the final report.
2. **Dispatch in any turn.** Create the worktree at the verified integration
   commit, `prepare` and `attach` ownership to the standby id, then
   `SendMessage` DISPATCH starting with "Load implement", the
   [worker prompt](worker-prompt.md) fields, and ending with:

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

3. **Reconcile on every wake** before dispatching: list linked sessions; an
   idle dispatched standby worker with a finished commit or closed issue is
   complete—verify and integrate it.
4. **Top up and unarchive.** On user-typed turns, top up standby sessions for
   new/remaining tickets. If no standby session remains during an automated
   turn, report which tickets are waiting and create them on the next
   user-typed turn. If a needed session was archived, restore it with
   `mcp__ccd_session_mgmt__unarchive_session` (or replace on the next
   user-typed turn if refused).

## Finishing

After the queue finishes, offer to archive the worker sessions; archive them
only if the user agrees.
