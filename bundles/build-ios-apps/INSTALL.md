# Install Build iOS Apps

This bundle contains two skills: `apple-design` and `push_to_testflight`. Read
[manifest.json](manifest.json) and [UPSTREAM.md](UPSTREAM.md) before installing.

1. Determine the active harness and its documented skill directory. For Codex,
   use the project's `.agents/skills`; for Claude Code, use `.claude/skills`;
   for Hermes, use `~/.hermes/skills`. Resolve other harness destinations first.
2. Verify every skill path in the manifest. Inspect existing destinations, leave
   identical copies unchanged, and ask before replacing differing skills.
3. Copy each complete listed skill directory, including its references, agent
   metadata, scripts, and templates. Preserve executable permissions and unrelated skills.
4. For `push_to_testflight`, preserve its explicit-only invocation flags and
   install it only into the requested project's skill directory. It requires a
   configured production iOS CLI release workflow and Xcode signing access.
5. Verify skill discovery, names, bundled references, and script permissions.
   Report the bundle version, destinations, installed or unchanged skills, and
   any required session reload.

Do not run bundled scripts or install dependencies merely to copy this bundle.
