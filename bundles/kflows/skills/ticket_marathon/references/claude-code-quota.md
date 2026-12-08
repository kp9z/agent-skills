# Claude Code quota pause and resume

Plan limits reset every five hours, and extra usage may bill past the limit.
Pause on purpose when `mcp__ccd_session_mgmt__get_usage` shows `5-hour limit`
or `Weekly` at **80% used or more** (or a user-given threshold). If
`plan.status` is not `ok`, keep running and report usage as unknown.

1. **Pause.** Dispatch nothing new. Let the active worker finish its current
   ticket and integrate its verified result as usual. Write
   `<git common dir>/ticket-marathon/state.json` with the scope, filters,
   integration worktree/branch/verified commit, ownership registry path,
   orchestrator id, and every worker record.
2. **Arm wake-up in this session.** Never wait for the user to type "continue".
   Using `resetsAt` of the triggering window:
   - **Timer (primary).** Run a background `Bash` command (`run_in_background: true`)
     polling wall-clock time until 5 minutes after `resetsAt` (avoid a single
     long `sleep`, which pauses during macOS sleep):
     `T=$(( $(date -j -u -f %Y-%m-%dT%H:%M:%S <resetsAt without Z or ms> +%s) + 300 )); while [ $(date +%s) -lt $T ]; do sleep 60; done; echo ticket_marathon quota reset`
   - **Scheduled task (backup).** Call `mcp__scheduled-tasks__create_scheduled_task`
     with `fireAt` 10 minutes after `resetsAt`, a unique title (e.g.
     `Ticket marathon #<spec> quota reset <k>`), and this prompt with the real
     orchestrator id filled in:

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

     If created in an automated turn, tell the user the task may start in
     default mode so they can set Auto mode in the app.

   End the turn reporting the pause, state file, completed tickets, and local
   wake-up time. Both wake-ups require the Mac and desktop app to stay awake.
3. **Resume.** On wake, ignore the duplicate trigger if already resumed. Call
   `get_usage` again; if not reset, re-arm and stop. Otherwise read the state
   file, reconcile with the registry/branches/issues, and continue via
   `SendMessage` DISPATCH to existing unarchived standby workers.
