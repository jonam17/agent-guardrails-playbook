# Adoption Roadmap

Do in order. Do not skip ahead to automation.

## Phase 0: Baseline
- Inventory recurring agent mistakes from recent PRs and review comments.
- List every rule in AGENTS.md/CLAUDE.md and mark it *encodable* or *judgment*.
- Measure PR revert rate, review time per PR, CI pass rate.

## Phase 1: Encode (layers 1-2)
- Convert each encodable rule into a lint rule, type, or boundary check.
- Ban the top 3 high-nuance primitives; add import boundaries; clean up old violations.
- Delete the converted prose.

## Phase 2: Verify (layer 3)
- Agent can run the app/tests end to end with one command.
- Add `FEATURE_MAP.md` and a verification CLI.
- Add property or formal checks to the 1-2 riskiest flows.
- Require verification artifacts in every PR description.

## Phase 3: Reduce human review
- Define paths that still need deep human review (security, billing, migrations).
- Let agents self-merge the rest once checks are green and the revert rate is low.

## Phase 4: Outer loop
- Scheduled/cloud agents: release-time fuzzing that uses the app like a user, auto-opened fix PRs.
- Proceed only if the revert rate is stable and low (the talk reports about 0.5%).

## Exit criteria per phase
Fewer review comments per PR, a falling allowlist count, a stable or improving revert rate,
unchanged or better performance metrics.
