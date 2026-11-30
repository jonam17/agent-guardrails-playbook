# Lint and Static-Analysis Patterns

Contents: error-message template, ban-a-primitive, import boundaries, workaround detectors,
comment policy, shrinking allowlists, tooling by language.

## Error-message template

```
[rule-name] <What is wrong>.
Why: <consequence, e.g. extra renders, GC churn, layer leak>.
Do instead: <the approved API/pattern>. Fix the root cause; do not suppress or add a comment.
```

Agents read lint output. A good message is the cheapest, most reproducible instruction you have.

## Pattern 1: Ban a high-nuance primitive

Examples: raw `useEffect` in product code, `setTimeout`/`requestAnimationFrame` as quick fixes,
`any`, `eval`, unscoped global state.
- Ban in product directories; allow inside one designated module that wraps it safely.
- Point the error at the wrapper (`useMountEffect`, `scheduler.after`, etc.).

## Pattern 2: Import/layer boundaries

- Encode layers in directory names, then forbid cross-layer imports.
- Tools: ESLint `no-restricted-imports` / `import/no-restricted-paths`, `eslint-plugin-boundaries`,
  dependency-cruiser, Nx module boundaries, Python `import-linter`, Go `depguard`.
- Typical splits: main vs renderer process, server vs client, domain vs infrastructure.

## Pattern 3: Workaround detectors

Agents patch architectural clashes with timers, retries, `sleep`, or defensive try/catch.
Ban the patch, not just the symptom, and say what the root-cause fix looks like.

## Pattern 4: Comment policy

Rationale: comments go stale, are rarely read, and give agents room to rationalize.
Options, strict to loose: ban all but a short allowlist (license headers, `eslint-disable`
with a required ticket ID); or forbid TODO/HACK and "because" justifications near banned APIs.
Choose what your team can sustain.

## Pattern 5: Allowlists that shrink

When a new rule has existing violations, record them in a baseline file and fail on any
*new* violation. Track the count in CI so it only decreases.

## Tooling by language

| Language | Options |
|---|---|
| TS/JS | ESLint custom rules, Biome plugins, `no-restricted-syntax`, dependency-cruiser, TS strict flags |
| Python | Ruff, custom flake8/pylint checkers, import-linter, mypy/pyright strict |
| Go | golangci-lint, depguard, custom analyzers |
| Rust | Clippy lints, `deny.toml`, `#![forbid(...)]` |

Have the agent write the custom AST rule; this is cheap now and is the point.
