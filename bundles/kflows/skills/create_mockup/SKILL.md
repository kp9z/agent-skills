---
name: create_mockup
description: Generate a quick, throwaway HTML mockup of an app screen or assistant reply so the user and agent align on a UI idea before any production code. Use for /create_mockup or when the user asks to "mock up", "sketch" or "show me what it would look like".
---

# Create mockup

A fast alignment tool, not a design deliverable. No production code, no repository changes.

## Steps

1. **Pin the scenario.** From the request (or the conversation) name the screen or question, the persona or audience segment, and the real data to show. Prefer real data from the project (eval fixtures, test fixtures, sample records) over invented values. Never invent a person's numbers that contradict the data.
2. **Read the design system.** Find the project's design reference (for example `docs/DESIGN.md`, a design-system folder or theme file named in `AGENTS.md`). Take its colors for light and dark appearance, spacing and radius tokens, typefaces and the rules for the screen being mocked. Without one, use a neutral, restrained style and say so.
3. **Choose 2–3 variants.** Always include "Today" (current behaviour) as variant A so the change is visible. Each other variant tests one idea. Label each with a one-line hypothesis and a word count for any reply text.
4. **Build one HTML file** in the scratchpad: variants side by side, each in a device frame matching the project's reference device (for example an iPhone 15 at 393×852 pt, rounded corners, status bar, sheet chrome). For a component gallery, show cards in a responsive grid instead. Use design tokens as CSS variables with a dark-mode block. Draw charts as inline SVG. Frames wrap below each other on narrow screens. Static is fine; add interaction only if it is the point.
5. **Publish privately** as an artifact when an artifact tool is available, otherwise give the file path. Republish to the same artifact on revisions so the link stays stable.
6. **Close with the decisions** the mockup surfaces: 2–4 numbered questions, each with a recommended answer.

## Rules

- Copy follows the product's own rules and terminology (glossary, principles, units as the app shows them).
- Mark mock data as mock in the page header.
- Keep it quick: one pass, then iterate on feedback.
