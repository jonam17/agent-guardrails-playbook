// Example ESLint 9 flat-config guardrails. Adapt paths and names to your repo.
// Messages follow the what / why / do-instead template so agents can self-correct.

const fixRoot = "Fix the root cause; do not suppress or add an explanatory comment.";

export default [
  {
    // Product code: raw useEffect and timer workarounds are banned.
    files: ["src/**/*.{ts,tsx}"],
    ignores: ["src/platform/**"], // the one place safe wrappers live
    rules: {
      "no-restricted-syntax": [
        "error",
        {
          selector: "CallExpression[callee.name='useEffect']",
          message: `useEffect is banned in product code: it needs expert nuance and is routinely misused. Use useMountEffect, derive state, or handle it in an event handler. ${fixRoot}`,
        },
        {
          selector: "CallExpression[callee.name=/^(setTimeout|requestAnimationFrame|requestIdleCallback)$/]",
          message: `Imperative timers are banned: they patch over architecture clashes and cause GC jank. Use the scheduler in src/platform or restructure the data flow. ${fixRoot}`,
        },
      ],
    },
  },
  {
    // Layer boundary: renderer must not import main-process code.
    files: ["src/electron-renderer/**/*.{ts,tsx}"],
    rules: {
      "no-restricted-imports": ["error", { patterns: [{
        group: ["**/electron-main/**"],
        message: `Renderer code must not import main-process code (long tasks, jank). Expose a typed IPC contract instead. ${fixRoot}`,
      }]}],
    },
  },
  {
    // Mirror rule for the other direction.
    files: ["src/electron-main/**/*.ts"],
    rules: {
      "no-restricted-imports": ["error", { patterns: [{
        group: ["**/electron-renderer/**"],
        message: `Main-process code must not import renderer code. Use the typed IPC contract. ${fixRoot}`,
      }]}],
    },
  },
];
