# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/). Until 1.0, minor versions may change script flags or
config formats; breaking changes are called out under **Changed**.

## [Unreleased]

## [0.1.0] - 2026-11-27

First public release: unofficial tooling for Lauren Tan's (GitHub:
[poteto](https://github.com/poteto)) principle "encode lessons in structure" from her skill stack
[pstack](https://github.com/cursor/plugins/tree/main/pstack). Turn each agent correction into a
deterministic check instead of a prose rule. See [NOTICE.md](NOTICE.md).

### Added
- **Two skills.**
  - `agent-guardrails` (model-invoked): turns a correction into a check, with a completion
    criterion on every step, a rationalizations table, and a branch for reviewing AGENTS.md lines.
  - `guardrails-audit` (user-invoked in Claude Code): runs the audit and delivers a ranked plan.
- **Claude Code plugin**: `.claude-plugin/marketplace.json` and `plugin.json`, so the repo installs
  with `/plugin marketplace add` and `/plugin install`. Passes `claude plugin validate`.
- **Stack references** for JavaScript/TypeScript, Python, Go, Rust, JVM, Ruby, PHP, and a
  first-principles `other.md` fallback.
- **Scripts** (stdlib-only Python 3.10+, no installs):
  - `initial_audit.py`: stack, coverage per guardrail layer, gaps, AGENTS.md/CLAUDE.md review,
    slop-hotspot counts, and an optional starter `.guardrails.json`.
  - `detect_stack.py`: stack and coverage report (Markdown or `--json`).
  - `audit_agent_files.py`: classifies agent-instruction lines as encodable vs judgment.
  - `violation_ratchet.py`: regex ratchet for any language. Counts may only go down, `--update`
    refuses to raise a baseline, `--not-raised-vs` blocks hand-edited baselines in PRs, and
    `--next` names the one file to fix next for a one-file-per-PR burn-down.
  - `ratchet_hook.py`: a Claude Code Stop or PostToolUse hook that runs the ratchet inside the
    agent's loop. It blocks only on a raised count and never blocks twice in a row.
- **Enforcement templates** in `skills/agent-guardrails/assets/templates/`: `guardrails.yml`
  (GitHub Actions), `pre-commit-config.yaml`, `git-pre-commit.sh` and `claude-hooks.json`.
  Shipping them inside the skill means every install method has them.
- **Agent templates**: `templates/AGENTS.md` and `templates/CLAUDE.md` (imports `@AGENTS.md`),
  phrased as target behavior rather than prohibitions.
- **Evals** in skill-creator's case-folder format: five behavioral cases with fixture repos
  (including a deadline-pressure case), and trigger queries with near-miss negatives for each skill.
- **Examples**: ESLint, Ruff, import-linter and golangci-lint configs, a PR template built
  around verification evidence, and ChatGPT/Custom GPT instructions.
- **Repo tooling**:
  - MIT license, SECURITY.md, a README "Data handling" section.
  - CI: ruff, actionlint, a test matrix on Linux, macOS and Windows for Python 3.10 to 3.14,
    and skill, eval and manifest validation, with mutation tests that prove the validator
    catches each problem.
  - Tests that pin README facts and key skill rules to the tree.
  - Every action pinned to a commit SHA.
  - A release workflow that publishes one zip per skill.
  - A `dogfood-template` job that runs the workflow template and the hook against this repo's
    own `.guardrails.json`.

### Fixed (found by the new tests before release)
- `initial_audit.py --out FILE` without a repo path, or with `--out` before the path, used the
  output file name as the repo root and crashed. Arguments are now parsed with argparse, and a
  repo path that does not exist gives a clear error.
- The `no-broad-except` hotspot pattern missed both `except Exception as e:` and bare `except:`.
  It now matches `except:`, `except Exception[ as e]:`, `except BaseException:` and
  `except (Exception, ...):`, and still skips specific exceptions and `ExceptionGroup`.
- On Windows, any non-ASCII text (an em dash in AGENTS.md, an accented path, a source line printed
  by the ratchet) could crash the scripts on a legacy code-page console or pipe. Output is now
  UTF-8 everywhere, and files are read and written as UTF-8.
- `.cursor/rules` files were reported with a backslash path on Windows.
- When a count rose, the ratchet printed the last hits in path order as if they were the new ones,
  which could point at an old, baselined line. The baseline stores counts, not locations, so it
  now lists every current hit (capped at 50) and points to the diff for the new ones. Found by
  running the scripts against the eval fixtures.
- Claude.ai rejects Claude Code-only frontmatter keys at upload, so the zip builder now strips
  them. The audit zip also bundles the scripts and stack references it needs to work on its own.

### Known limitations
- **Not yet tested in real-world use:** the Rust, JVM, Ruby and PHP stack references, and the
  example configs (ESLint, Ruff, import-linter, golangci-lint) checked against real projects and
  current tool versions. Tests cover stack *detection* for every family, not whether each
  reference's advice is correct. Reports are welcome (see the "Stack reference report" issue template).
- The behavioral evals are written and validated for structure but have not been run against a
  model. `npx skills` installs are untested.
- The `guardrails.yml` template's commands pass local end-to-end tests against a throwaway git repo
  (base branch plus PR branch) and run on this repo's own PRs through the `dogfood-template` job,
  but the template has not yet been used in a third-party repo. The Claude Code hook is tested
  with simulated hook events, not in a live session.
- Regex ratchets are a blunt fallback: they match pattern text inside strings and comments.
  Prefer real linter or AST rules where the stack has them.
- Figures quoted from the talk (PR volume, revert rate, token split) are her reported numbers and
  are unverified here.

[Unreleased]: https://github.com/jonam17/agent-guardrails-playbook/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/jonam17/agent-guardrails-playbook/releases/tag/v0.1.0
