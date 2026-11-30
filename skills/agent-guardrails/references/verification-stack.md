# Verification Stack

Contents: runtime, feature map, property-based, formal, artifacts, token budget.

## Runtime verification
Give the agent the same debugging tools a human uses (Chrome DevTools Protocol, Playwright,
an app driver). Prefer a *reusable, testable CLI* wrapping the driver so every run does not
re-derive selectors and burn tokens.

## Feature map
A concise, user-perspective index of the app's features and where they live
(`FEATURE_MAP.md`). Gives agents and humans shared vocabulary. Update it in any feature PR.

## Property-based testing (including UI)
State invariants, generate many inputs/interactions, look for violations. The talk mentions
Bombadil for UI property testing; for code use fast-check (TS), Hypothesis (Python),
proptest (Rust).

## Formal methods (selectively)
- TLA+ model checking for multi-actor/multi-device flows (e.g. notification delivery).
- Lean (or similar) for proving algorithms (e.g. a virtualized list has no flicker).
- One more layer, not a silver bullet; agents make specs affordable to write and maintain.
  Start with one high-risk flow.

## Review artifacts
Replace most diff reading with screenshots, short recordings, state-chart diagrams
(user-perspective state machines), and test/invariant results.

## Token budget
Expect most tokens to go to verification. If a change cannot be verified cheaply, improve
the verification harness before increasing generation volume.
