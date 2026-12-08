# Running in Codex

Use this mapping when the orchestrator runs in Codex. Every other marathon
rule, including the [ownership contract](ownership.md), applies unchanged.

## Tool mapping

| Operation | Codex |
|---|---|
| Set orchestrator chat title | `set_thread_title` |
| Create a worker chat | Discover `list_projects` and `create_thread`, select the matching project, and call `create_thread` |
| Invoke `implement` | `[$implement](<absolute path to the installed implement/SKILL.md>)` (if a skill tool is unavailable, have the worker read the installed skill directly) |
| Wait for workers | `wait_threads` |
| Follow-up to a worker chat | Codex thread message / follow-up tool to the worker's `threadId` |
| Immediate status snapshot | `wait_threads` immediate snapshot |
| Read a worker transcript | Read the thread transcript only when a completion or attention result lacks information needed to act |

## Dispatch

1. Prepare ownership via `runner.py prepare` before calling `create_thread`.
   Never call bare `create_thread` before preparing ownership.
2. Call `create_thread` once per prepared dispatch, using the assigned checkout
   and branch and the [worker prompt](worker-prompt.md) starting with the
   `[$implement](...)` invocation.
3. Preserve the actual returned `threadId`, `hostId`, and cursor. If the create
   response supplies no cursor, use a known initial cursor sentinel (such as
   `not-created`), then advance it from the first bounded `wait_threads`
   result. Chat creation is not completion.
4. Call `runner.py attach` with `worker: {chatId: <threadId>, hostId: <hostId>}`
   and `workerCursor`, then deliver the attached ownership credentials and
   cursor to that existing worker via the authorized follow-up tool.

## Waiting

- Use `wait_threads` as a bounded completion wait for the active worker and
  resumable deferred workers. Pass each thread's `threadId`, `hostId`, and
  latest `afterCursor`.
- Use the supported timeout within runtime limits. On a timeout, save each
  returned cursor and renew the wait.
- Use an immediate snapshot only for a user status request or a targeted
  recovery check.

## Auto-review follow-up denials

If Auto-review denies a follow-up message solely because follow-up
authorization is unclear, preserve the exact worker and pending message. When
no explicit answer already covers it, ask once: "May I send assignment,
ownership, testing, and integration follow-up messages to the worker chats
created for this marathon?" Explain the actual rejection. Save the answer for
the whole run and carry it across resumes; do not ask again for each worker or
routine follow-up within that scope.

After approval, retry the pending message to the same worker through the normal
tool. If review still rejects it, report the remaining reason and defer that
message; do not repeat the same permission question, create a replacement chat,
or deliver the message through files or another tool to bypass review.
