# JavaScript / TypeScript

Contents: layer map, banning APIs, boundaries, verification, frameworks, gotchas.

## Layer map
| Layer | Tools |
|---|---|
| L1 types/architecture | `tsconfig` `strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`; zod/valibot for boundaries; branded types |
| L2 static | ESLint 9 flat config (custom rules, `no-restricted-syntax`, `no-restricted-imports`), Biome (GritQL plugins), `eslint-plugin-boundaries`, `import/no-restricted-paths`, dependency-cruiser, Nx/Turborepo boundaries, `knip` (dead code) |
| L3 verification | Vitest/Jest, Playwright (also CDP for agents), fast-check (property), Storybook interaction tests, Bombadil (UI property testing) |
| Enforcement | husky/lefthook + `tsc --noEmit && eslint --max-warnings 0` in CI |

## Banning APIs
- `no-restricted-syntax` with AST selectors (see `assets/examples/eslint.guardrails.example.mjs`).
- `no-restricted-imports` for modules; `no-restricted-globals` for globals.
- Custom rule when the selector is too blunt (needs scope analysis): have the agent write it.

## Frameworks
- **React:** ban raw `useEffect` in product code; wrap in `useMountEffect`/data-fetching library; `eslint-plugin-react-hooks` exhaustive-deps as error; forbid `setTimeout` in components.
- **Electron:** directories `main/` and `renderer/` with no cross-imports; typed IPC contract.
- **Next.js:** forbid server-only imports in client components (`server-only` package); boundary rule for `app/` vs `lib/server`.
- **Node services:** forbid `process.env` outside one config module; ban `console.log` in favor of a logger.

## Gotchas
Monorepos: put rules in the shared config package and apply by glob. Many `eslint-disable` comments
are a smell: ban blanket disables or require a ticket ID.
