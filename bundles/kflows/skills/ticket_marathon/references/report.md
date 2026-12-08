# Run report

`report` is read-only. It summarizes what the current marathon run shipped and
the new behaviors it introduces, with no worker chats, worktrees, commits,
tracker edits, or title changes.

## 1. Locate the run

1. Read the current run's scope (or `batch:<id>`), base commit, integration
   branch and tip, and ticket statuses from this chat's orchestration state or
   the durable state file.
2. If no orchestration state exists in this chat, infer the run from the
   current branch's commits since `main` (or its merge-base) and the ticket
   numbers they reference. If nothing identifies a run, say so and ask for a
   branch, commit range, or `batch:<id>`.

## 2. Inspect shipped evidence

1. Read `git log --stat <base>..<tip>` on the integration branch (and focused
   diffs where behavior is unclear from commit messages).
2. Read each shipped ticket's issue body, acceptance criteria, and completion
   comment on the configured tracker.
3. Account for every integrated commit and every ticket in the run's scope
   (shipped, in progress, deferred, blocked, or remaining).

## 3. Present the report

- **Run summary:** scope/batch, branch, `<base>..<tip>`, and counts (shipped,
  in progress, deferred/blocked, remaining).
- **Shipped features & new behaviors:** group by feature or parent spec rather
  than listing raw commits. For each group, state in plain language:
  - what the product or system now does differently (concrete user-facing
    flows, UI, API, or behavior changes grounded in the diffs and acceptance
    criteria);
  - the tickets and commits that delivered it;
  - notable constraints, edge cases, or explicitly deferred follow-ups.
- **How to verify:** concrete flows or checks the user can run to see the new
  behaviors in action.
- **Not yet shipped:** any in-progress, deferred, blocked, or remaining tickets
  with their exact blocker or status (omit if the run is complete).

Done when every integrated commit and every ticket in scope is accounted for.
