# Worker prompt

Include these items in every worker chat prompt:

1. The platform's `implement` invocation (from your platform reference) and the
   issue URL.
2. Assigned worktree path, branch, exact base commit, dependency evidence,
   reserved resources, registry path, preparation identity, phase, pending
   action, and recorded user authorization reference/scope.
3. Instruction to wait for attached ownership credentials before any file or
   device operations.
4. **Worker testing authorization** verbatim (below).
5. Required completion output: post a completion comment with the verified
   commit, read back issue closure, and return the skill path, acceptance
   results, test and review receipts, exact commit, closure state, and any
   unfinished phase.

## Worker testing authorization

> The ticket's acceptance criteria and testing requirements establish the agreed testing scope. Treat the public testing boundaries (seams) specified there as pre-agreed for `implement` and `tdd`. State the seams you will use, then proceed with routine tests within that scope without requesting another confirmation. Choose ordinary test cases and implementation details autonomously, following project conventions. Preserve TDD, required checks and independent review. Ask only when a material testing-scope decision remains unresolved by the ticket, project instructions or existing user authorization, or when an actual environment permission is required; explain the exact missing decision or permission.

If an existing worker asks for confirmation already covered by this
authorization, reply to that same chat and resume through the
[ownership contract](ownership.md). Defer genuinely unresolved decisions or
permissions.
