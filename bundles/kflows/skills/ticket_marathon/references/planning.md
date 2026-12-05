# Plan batches

`plan` groups open tickets into batches the user can run later. It ends once the
approved labels are on the tracker: no worker chats, worktrees, orchestration
state or title change.

A batch is the label `batch:<id>`, where `<id>` is a short kebab-case name for
its goal (`batch:care-compat`). It schedules a ticket; triage labels still decide
readiness. Each ticket carries at most one batch label.

## 1. Read the queue

Read the project's `AGENTS.md`, tracker conventions and triage mapping. Fetch all
pages of open issues. For every open implementation ticket, read the body and
comments, parent, and native and `Blocked by:` dependencies, including existing
batch labels. Done when every open issue is accounted for as a candidate, a
waiting ticket (name what it waits on) or excluded (name why: parent spec,
tracking-only, or its triage state). List open parent specs whose children are
all closed as possible cleanup, and leave them open.

## 2. Propose

Group `ready-for-agent` candidates into batches:

- one goal the user can test when the batch finishes;
- closed under blockers: each blocker is completed, in the same batch, or in an
  earlier one;
- about 4–8 tickets, adjusted to the work;
- tickets that touch the same code share a batch.

Keep existing batch assignments unless there is a reason to move one, and say so.
Show each batch with its id, goal, ticket numbers and titles, run order and
dependencies on other batches, followed by the waiting and excluded tickets.
Ask the user to approve or edit. Revise and show it again after each edit.

## 3. Label

After the user approves, create any missing labels with the batch goal as the
label description and apply them, removing a
ticket's previous `batch:*` label when it moves. Change batch labels only. Done
when a fresh read of each batch matches the approved list. Report the command to
run each one, `/ticket_marathon batch:<id>`, in the recommended order.

## List batches

`list` is read-only. The tracker's `batch:*` labels are the record of batches, so
read them live. For each batch with open tickets, show its id, goal (the label
description), open tickets with their triage state and open blockers, how many are
closed, and the command `/ticket_marathon batch:<id>`. Order batches so blockers
come first. Name batches with no open tickets in one line. With no batches, say so
and suggest `/ticket_marathon plan`.
