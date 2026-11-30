# Unknown or unlisted stack (C#, Swift, Kotlin-only, Elixir, Dart, C/C++, Terraform, etc.)

Do not guess. Derive the plan from first principles:

1. **Find the language's native analyzer extension point.** Examples: Roslyn analyzers and
   `.editorconfig` severities plus `BannedApiAnalyzers` (C#); SwiftLint custom rules and SwiftPM
   target boundaries (Swift); Credo custom checks and `boundary` library (Elixir); `custom_lint`
   and `dart analyze` (Dart); clang-tidy checks (C/C++); OPA/Conftest or tflint rules (IaC).
2. **Find the dependency/layer tool** for that ecosystem; if none, encode layers as separate
   modules/packages/targets, which the build system enforces.
3. **Find the test framework and any property-testing library.**
4. **Fallback that works anywhere:** `scripts/violation_ratchet.py` (regex ratchet) wired into
   CI. Weak but language-agnostic; replace with AST-based checks when possible.
5. Search the web for "<language> banned API analyzer", "<language> architecture tests",
   "<language> property-based testing" if tool access allows, and confirm versions before use.

State clearly in the output which parts are verified tool knowledge and which are assumptions.
