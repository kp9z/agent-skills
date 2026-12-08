# Running in Antigravity

Use this mapping when the orchestrator runs in Antigravity instead of Codex.
Every other marathon rule, including the [ownership contract](ownership.md),
applies unchanged.

## Tool mapping

| Codex | Antigravity |
|---|---|
| `set_thread_title` | `conversations` skill (`ConversationService/UpdateConversation` on `$ANTIGRAVITY_CONVERSATION_ID` with `annotations.title`) |
| `list_projects`, `create_thread` | `invoke_subagent` (`TypeName: "self"`, `Workspace: "inherit"`) |
| `wait_threads` | None. End the turn; Antigravity wakes the orchestrator when any subagent replies |
| follow-up to a worker chat | `send_message` with `Recipient` set to the worker's `conversationId` |
| immediate status snapshot | `manage_subagents` with `Action: "list"` |
| read a worker transcript | `read_file` on `<appDataDir>/brain/<conversationId>/.system_generated/logs/transcript.jsonl` |
| worker chat link | `[#<n> <title>](conversation://<conversationId>)` |
| `[$implement](path)` | The "Load implement" line below, with the absolute path to `implement/SKILL.md` |

Use `invoke_subagent` + `send_message` for workers rather than
`ConversationService/CreateConversation`. Top-level conversations created via
`ConversationService` have no follow-up messaging or reactive wakeup API.

### Load implement by path

`implement` sets `disable-model-invocation: true`, so it does not appear in a
subagent's model-invoked skill list. Start every worker prompt with this line,
filled in with the resolved absolute path:

```text
Load implement: Read <absolute path to implement/SKILL.md> now and follow it
for this ticket. Read the skills it names (tdd, code-review) from
~/.agents/skills/ before running those phases.
```

Confirm the resolved path exists before the first dispatch.

## Dispatch

1. Create the worker checkout before `prepare`, so the ownership request has
   its real path:
   `git worktree add -b ticket/<n> <repo>-worktrees/ticket-<n> <verified integration commit>`.
   Keep `Workspace: "inherit"` on `invoke_subagent` so `ticket_marathon` owns
   worktree creation, branch naming, and retention (avoiding automatic cleanup
   if a subagent is killed).
2. Call `invoke_subagent` once per prepared dispatch:
   - `TypeName: "self"`
   - `Role`: `"Ticket #<n> Worker"` (distinct 2–5 word role)
   - `Workspace`: `"inherit"`
   - `Prompt`: the worker prompt described in `SKILL.md` step 4, starting with
     the "Load implement" line. Specify the assigned worktree path explicitly
     and instruct the worker to run all edits, builds, and commits inside that
     worktree (leaving the integration worktree untouched) and to wait for
     attached ownership credentials before file or device operations.
3. For `attach`, use `worker: {chatId: <conversationId>, hostId: "local"}`.
   Antigravity subagents have no cursors; use `not-created` before the first
   report and `report-<k>` after the worker's k-th report, comparing against
   the previous value.
4. Deliver the attached ownership credentials and cursor to the worker via
   `send_message` (`Recipient: <conversationId>`).

## Waiting, blockers, and handoffs

- End the turn with no further tool calls to wait. Antigravity resumes the
  orchestrator reactively as each subagent sends a message, so integrate
  verified results and refill free slots immediately as workers finish.
- Use `manage_subagents` (`Action: "list"`) only for a user status request or
  recovery check, never in a polling loop.
- Keep completed and deferred subagents alive until the marathon finishes so
  merge handoffs and resolved blockers return to the original worker via
  `send_message`.
- When a worker blocks on user input, report the exact blocker with its
  `[#<n> <title>](conversation://<conversationId>)` link and defer it. Once
  the user answers, resume the same subagent via `send_message`.

## Sandbox and quota

- Commands that touch `~/.agents/skills/` (`runner.py`), GitHub (`gh`,
  `scripts/issues.py`), local `ConversationService`, or worktrees outside the
  workspace require `BypassSandbox: true`. Split those single commands from
  sandboxed git/build/test steps.
- Antigravity has no usage/quota inspection API. Skip automatic quota-pause
  checks unless the user sets an explicit ticket or time limit.

## Finishing

Workers commit locally on `ticket/<n>`. Push or open pull requests only with
separate user authorization. After all verified commits are integrated and no
deferred work or merge handoff remains, clean up idle worker subagents with
`manage_subagents` (`Action: "kill_all"`).
