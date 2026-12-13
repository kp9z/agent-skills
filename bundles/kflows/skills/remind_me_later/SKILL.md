---
name: remind_me_later
description: Create GitHub ticket(s) via to-tickets labeled ready-for-human for later human review or action. Use only when the user explicitly invokes /remind_me_later or $remind_me_later. Do not activate from a natural-language request alone.
disable-model-invocation: true
---

# Remind Me Later

Create GitHub ticket(s) from the current conversation, plan, or supplied reference using the installed `to-tickets` workflow, tagged with the project's canonical `ready-for-human` label so they stay queued for you to review later instead of autonomous agents.

## Steps

1. Read the installed `to-tickets` skill (`~/.agents/skills/to-tickets/SKILL.md`) along with the project's issue tracker conventions and triage label mapping (e.g. `docs/agents/issue-tracker.md`, `docs/agents/triage-labels.md`).
2. Follow `to-tickets` Steps 1–4 (gather context, explore codebase if needed, draft vertical slice ticket(s) with blocking edges, and confirm the breakdown with the user). For a single small follow-up or deferred item, a single ticket is fine—keep the breakdown concise.
3. Publish each approved ticket per `to-tickets` Step 5, with this label override:
   - Apply the project's mapped **`ready-for-human`** triage label (in place of `ready-for-agent`), plus the appropriate type label (`bug` or `enhancement`) if the project's triage mapping uses one.
   - Reuse a matching existing issue if one already tracks the same work; preserve any parent issue's body and open status.
4. Verify each published issue has the `ready-for-human` label and its parent/blocking links intact, then report the issue URL(s) and any blockers to the user.
