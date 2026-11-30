# CLAUDE.md (drop-in for Claude Code)

@AGENTS.md

## Claude Code specifics
- When I correct you or a mistake repeats, use the `agent-guardrails` skill to turn the
  correction into a check. For a first look at a repo, I run the audit myself:
  `/agent-guardrails:guardrails-audit` (plugin install) or `/guardrails-audit` (skill folder).
- Use the repo's existing tooling (see the audit's stack section). Ask me before adding
  dependencies, hooks or CI steps.
- Verify by running things: tests, the app, a headless browser. Report what you ran and the result.
- Keep this file short. When a line here could be a lint rule, type or test, build that and
  delete the line.
