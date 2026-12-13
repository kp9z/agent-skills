# kFlows

Reusable agent skills, engineering workflows, and lifecycle hooks. Every
installable package has a manifest and an agent-facing installation
instruction. A package can own its payload or compose another package.

## Start here

Choose the bundle that matches the job, then give its `INSTALL.md` to the agent
performing the installation.

| Bundle | Purpose | Install instruction |
| --- | --- | --- |
| `build-ios-apps` | Nine OpenAI iOS skills, testing, design review, and TestFlight upload | [`bundles/build-ios-apps/INSTALL.md`](bundles/build-ios-apps/INSTALL.md) |
| `kflows` | GitHub setup, triage, planning, implementation, review, and personal workflows | [`bundles/kflows/INSTALL.md`](bundles/kflows/INSTALL.md) |
| `destructive-command-hooks` | A shared destructive-command blocker with Codex and Claude Code adapters | [`bundles/destructive-command-hooks/INSTALL.md`](bundles/destructive-command-hooks/INSTALL.md) |
| `misc` | Local utilities for macOS disk cleanup | [`bundles/misc/INSTALL.md`](bundles/misc/INSTALL.md) |

## How bundles work

Each bundle separates reusable source from the harness-specific destination:

```text
bundles/<bundle-name>/
├── INSTALL.md       # instructions for the installing agent
├── SETUP.md         # optional default setup profile
├── manifest.json    # identity, version, contents, and source metadata
└── ...              # skills, included bundles, hooks, tests, or licenses
```

`INSTALL.md` is not copied into the target project. The installing agent reads
the manifest, determines the active harness, inspects existing configuration,
asks before replacing conflicts, and copies only the bundle payload to the
appropriate destination.

## Bundle details

### Build iOS Apps

The complete OpenAI plugin snapshot includes nine skills for App Intents,
SwiftUI, Simulator debugging and browser mirroring, performance profiling,
and memory leak investigation. The local `ios-testing` skill adds Swift Testing,
XCTest, and XCUITest workflows. `ios-test-planner` inspects the codebase and
available APIs, proposes scenarios and setup for user approval, then hands
approved scenarios to `ios-testing` for implementation and the first run. Both
local skills remain included when upstream is refreshed. The bundled
`apple-design` skill adds HIG-based design review and is also preserved on refresh.
Installation and source details are in
[`bundles/build-ios-apps/INSTALL.md`](bundles/build-ios-apps/INSTALL.md) and
[`bundles/build-ios-apps/UPSTREAM.md`](bundles/build-ios-apps/UPSTREAM.md).

- `push_to_testflight` archives and uploads the current production iOS app through
  its configured CLI workflow, and attaches English-only What to Test notes via
  the App Store Connect API when configured. It runs only as `$push_to_testflight`
  or `/push_to_testflight` and preserves the app version.

### kFlows

kFlows combines the personal workflows with the engineering skills from the
existing Matt Pocock v1.3.2 installation. Source metadata is recorded per skill
in the manifest, and the upstream MIT license is preserved. Each complete skill
directory is installed as one unit. Codex installs kFlows at user level in
`~/.agents/skills`; each project keeps its own `AGENTS.md`, GitHub tracker
configuration, label mapping, and domain rules. The iOS bundle stays project-local.

- `setup-kflows` configures GitHub Issues, canonical labels, and the root
  `AGENTS.md`. Its `$setup-kflows triage` mode handles issue triage using bundled
  brief and rejection references; no separate `triage` skill is installed.
- `grill-me` and `grilling` sharpen a plan or design through an interview.
- `$grill-with-docs` uses `grilling` and `domain-modeling` to sharpen a design
  and record agreed terminology and qualifying decisions in `GLOSSARY.md` and
  `docs/adr/`.
- `to-spec` and `to-tickets` publish an agreed specification and linked tickets.
- `implement`, `tdd`, and `code-review` implement and verify the agreed work.
- `codebase-design` and `improve-codebase-architecture` guide module design
  and architectural improvements.
- `domain-modeling` maintains `GLOSSARY.md` and architectural decisions.
- `improve-test-quality` audits and improves regression protection and feedback time,
  including behavior-to-test mapping and brief repository agent guidance when useful.
- `writing-for-agents` guides skill and project instruction authoring.

- `grill-me-in-batch` sharpens multiple features in one chat, tracking shared
  decisions and dependencies. It requires the included `grilling` skill and runs only
  through explicit `$grill-me-in-batch` or `/grill-me-in-batch` invocation.
- `to_ticket_yolo` runs the included `to-spec` then `to-tickets`, publishing a spec and
  linked issues without approval pauses. It requires those two skills and project
  tracker configuration, and runs only when explicitly invoked as
  `$to_ticket_yolo` or `/to_ticket_yolo`.

- `remind_me_later` creates GitHub ticket(s) via the included `to-tickets` skill
  with the project's canonical `ready-for-human` label instead of `ready-for-agent`,
  so deferred items stay queued for human review. It runs only when explicitly
  invoked as `$remind_me_later` or `/remind_me_later`.

- `ticket_marathon` runs dependency-ready tickets one at a time from one
  orchestrator chat in Codex (`references/codex.md`), the Claude Code desktop
  app (`references/claude-code.md`), or Antigravity (`references/antigravity.md`).
  Orchestrator titles include the repository and run date. Worker follow-up
  authorization persists across resumes. Completed dispatches can be archived
  with durable evidence and permanent duplicate-worker protection.
  `plan` proposes ticket batches and applies approved `batch:<id>` labels,
  `list` shows them, `report` summarizes shipped features and new behaviors
  from the current run, and `batch:<id>` limits a run to one batch.
  Each worker gets an isolated worktree and exclusive runtime resources. The
  orchestrator integrates verified results one at a time; when a resumed
  deferred worker diverges or conflicts, the original ticket chat resolves it
  with both tickets’ requirements and checks.
  The marathon rechecks the full live queue before finishing and continues in
  the current chat when newly eligible tickets appear within the selected scope.
  In Claude Code it pauses near plan usage limits (`references/claude-code-quota.md`)
  and resumes after the reset.
  It requires project tracker configuration and runs only through explicit
  `$ticket_marathon` or `/ticket_marathon` invocation.

- `show_me` builds a throwaway self-contained HTML visual (UI mockup following the
  repo's design guide, flow, diagram, or side-by-side comparison against today's
  behavior) displayed as an artifact so an idea is agreed before coding.

- `harness_improver` investigates the current chat and related workers for recurring
  workflow blockers, then proposes reusable harness fixes with evidence and quality
  checks. It includes issue read/write, bounded history and test-result helpers,
  and runs only through explicit `$harness_improver` or `/harness_improver` invocation.

- `sync_skills` compares installed skills with the collection and publishes newer
  local versions directly to the default branch without a PR, unless a review
  workflow is explicitly requested. It runs only as `$sync_skills`
  or `/sync_skills`, with optional skill names to narrow the scope.

- `merge-to-local-main` ships the current chat's work through a pull request
  against `main`: a subagent runs and fixes the tests, the PR description records
  every change, and the PR merges once local checks and CI are green. It then
  fast-forwards local `main` and keeps the chat open. It requires explicit
  invocation via `/merge-to-local-main` or `$merge-to-local-main`.

- `pull_main` fast-forwards local `main` to the latest remote `main` without merging,
  rebasing, or switching the current branch, and stops on divergence. It runs
  only as `/pull_main` or `$pull_main`.

- `clean_up_chat` removes finished Git worktrees and archives finished Claude
  Code chats for the current project, and shuts down idle booted iOS simulators.
  It keeps anything active, uncommitted, or tied to an open issue or PR, asks
  once before acting, and never deletes branches or simulators. It runs only as `/clean_up_chat` or `$clean_up_chat`.

The underscore spellings of `to_ticket_yolo`, `remind_me_later`, `ticket_marathon`,
`harness_improver`, `sync_skills`, and `clean_up_chat` preserve their requested invocation names.

### Misc

Use `/free_space` to clear idle build and download caches on macOS, or
`/free_space preview` to estimate reclaimable space. Each run then lists larger
cleanups (unavailable simulators, leftover temp checkouts, Docker data, device
support, archives) and deletes one only after the user picks it.

### Destructive-command hooks

The hook bundle stores one shared Python implementation plus separate merge
fragments for Codex and Claude Code. The installer merges the selected adapter
into existing user configuration and never replaces unrelated hooks or settings.

## Repository map

```text
bundles/
├── build-ios-apps/
│   ├── INSTALL.md
│   ├── manifest.json
│   ├── UPSTREAM.md
│   ├── .codex-plugin/
│   ├── .mcp.json
│   ├── agents/
│   ├── assets/
│   └── skills/
├── kflows/
│   ├── INSTALL.md
│   ├── manifest.json
│   └── skills/
├── misc/
│   ├── INSTALL.md
│   ├── manifest.json
│   └── skills/
└── destructive-command-hooks/
    ├── INSTALL.md
    ├── manifest.json
    ├── shared/
    ├── harnesses/
    └── tests/
```

Agents should start with this README, select one bundle, read that bundle's
`manifest.json`, and then follow only its `INSTALL.md`.
