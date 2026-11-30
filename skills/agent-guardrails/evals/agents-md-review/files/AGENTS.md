# AGENTS.md

1. Use 2-space indentation in TypeScript files.
2. Never use `any`; model the type properly.
3. Do not import from `src/infra/` inside `src/domain/`.
4. Every bug fix needs a regression test.
5. Prefer small, focused PRs with a clear description of the user-facing change.
6. Use the `logger` module instead of `console.log`.
7. Commit messages follow Conventional Commits (feat:, fix:, chore:).
8. When requirements are ambiguous, ask before building.
9. Do not add TODO comments; open an issue instead.
10. Keep the tone of user-facing copy friendly and plain.
11. Never call `fetch` directly; use `apiClient`.
12. Run `npm test` before saying you are done.
