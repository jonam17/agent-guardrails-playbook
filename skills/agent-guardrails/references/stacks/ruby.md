# Ruby

| Layer | Tools |
|---|---|
| L1 | Sorbet or RBS + Steep; dry-types/dry-struct at boundaries |
| L2 | RuboCop (custom cops, `Style/*`, `Rails/*`), Packwerk (package boundaries), Brakeman (security), `rubocop-sorbet` |
| L3 | RSpec/Minitest, Rantly (property), Capybara/Playwright, mutant |
| Enforcement | pre-commit + CI `rubocop && srb tc && rspec` |

Ban APIs with a custom cop or `Style/BannedMethod`-style config; enforce layers with Packwerk.
