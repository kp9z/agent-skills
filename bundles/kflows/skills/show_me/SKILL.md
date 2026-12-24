---
name: show_me
description: Open a standalone artifact tailored to the current conversation context—Markdown doc or throwaway HTML visual/mockup.
disable-model-invocation: true
---

# Show me

Open a standalone artifact in the artifact pane capturing whatever we are currently discussing. Zero repo changes.

## Steps

1. **Derive scope from context.** Use the active conversation—and any hint passed after `/show_me`—to decide what belongs in the artifact. If the conversation has no topic yet, ask one short question first.
2. **Choose the format that fits the content:**
   - **Markdown (`.md`)**: plans, specs, reports, checklists, tables, drafts, or docs with Mermaid diagrams.
   - **HTML (`.html`)**: UI mockups, side-by-side variants, inline SVG flows/diagrams, dashboards, or interactive prototypes (only when interaction is the point). Read the `generative_ui` skill first if it is available (in Claude, the artifacts `guide` tool's `pages` and `design` topics instead) and follow its theming, responsive layout, and standalone artifact rules.
3. **When aligning on a UI or design change before coding:**
   - Match presentation to the decision (device/viewport frame for UI screens, side-by-side variants for changes, inline SVG for architecture/data).
   - Read and follow the repo's design guide if one exists; use real fixtures or sample data when available and label mock data in the header.
   - Show current behavior as Variant A ("Today") beside 1–2 single-idea variants, each with a one-line hypothesis.
4. **Create or update the artifact, then open it.** Update an existing artifact on the same topic in place. Keep it standalone in the artifact pane rather than embedded inline, unless the user asks for inline. Use the path whose tools this session has:
   - **Claude desktop app** (`mcp__claude-artifacts__*`):
     1. Write the file in the scratchpad and publish it with `publish_files`. The entry file must be `index.html`, so render Markdown content as an HTML page.
     2. Publishing does not open anything. Right after it succeeds, call `mcp__ccd_view__show_pane` with `pane: "artifact"`, on updates too. If it is deferred, load it first with `ToolSearch` (`select:mcp__ccd_view__show_pane`).
     3. If the pane tool is missing or says the session is not on screen, say so in one line and give the link.
   - **Apps with `write_file` and `ArtifactMetadata`**: write into the conversation's artifact directory with `write_file` (or `edit_file` to update), setting:
     - `UserFacing: true`
     - `RequestFeedback: true` only when the artifact is an executable plan awaiting approval; `false` otherwise.
5. **Keep the chat reply brief.** Link to the artifact without repeating its body. When proposing a change before coding, close with 2–4 numbered decision questions, each with a recommended answer; otherwise surface only open decisions or next steps.
