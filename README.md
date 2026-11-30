<p align="center">
  <img src="assets/logo.svg" width="112" height="112" alt="Agent Guardrails logo: a ratchet gear with a check mark">
</p>

<h1 align="center">Agent Guardrails</h1>

<p align="center"><strong>Tell the agent once. Enforce it forever.</strong></p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#quick-start">Audit your repo</a> ·
  <a href="#scripts-stdlib-only-python-310-no-installs">Scripts</a> ·
  <a href="NOTICE.md">Credits</a>
</p>

<p align="center">
  <a href="https://github.com/jonam17/agent-guardrails-playbook/actions/workflows/ci.yml"><img src="https://github.com/jonam17/agent-guardrails-playbook/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License: MIT"></a>
  <a href="https://github.com/jonam17/agent-guardrails-playbook/releases"><img src="https://img.shields.io/github/v/release/jonam17/agent-guardrails-playbook?include_prereleases&label=version" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-blue.svg" alt="Python 3.10+">
</p>

Tooling for one idea: **turn every agent correction into a deterministic check** (a type, lint
rule, import boundary or test) instead of another line in AGENTS.md. It ships two skills, a
stack-aware audit, per-stack lint recipes, and a violation ratchet that runs in CI, at commit
time and inside the agent's own loop.

> **Credit:** the idea is **Lauren Tan**'s ([poteto](https://github.com/poteto)). She publishes her
> own workflow as [pstack](https://github.com/cursor/plugins/tree/main/pstack), where this is the
> principle `principle-encode-lessons-in-structure`. If you want her approach as she wrote it, use
> pstack. This repo is independent, unofficial tooling for that principle, not affiliated with or
> endorsed by her. See [NOTICE.md](NOTICE.md).

## Install

**Claude Code (plugin):**
```
/plugin marketplace add jonam17/agent-guardrails-playbook
/plugin install agent-guardrails@agent-guardrails-playbook
```
On Claude Code 2.1.275 or later, one step works too:
`/plugin install agent-guardrails --marketplace jonam17/agent-guardrails-playbook`.
The plugin adds two skills: `agent-guardrails`, which Claude uses on its own when you correct it,
and `/agent-guardrails:guardrails-audit`, which you run.

**Claude.ai:** download `agent-guardrails-<version>.zip` and `guardrails-audit-<version>.zip` from
the [latest release](https://github.com/jonam17/agent-guardrails-playbook/releases/latest) and
upload each under Settings > Skills. Each zip works on its own.

**Skill folders** (Claude Code without the plugin, or other agents that read `SKILL.md`): copy both
`skills/agent-guardrails` and `skills/guardrails-audit` into your skills directory, for example
`~/.claude/skills/`. The audit uses the other skill's scripts, so install them together.
`npx skills add jonam17/agent-guardrails-playbook` should find both skills (untested here).

**Agents without skills:** copy `templates/AGENTS.md`, and paste the audit report into the chat.

## Quick start
```bash
# 1. Audit: stack, coverage per layer, gaps, AGENTS.md review, slop hotspots
python skills/agent-guardrails/scripts/initial_audit.py /path/to/repo --out GUARDRAILS_AUDIT.md --write-config
# 2. Baseline existing violations so CI passes today and counts can only go down
python skills/agent-guardrails/scripts/violation_ratchet.py --config .guardrails.json --update
# 3. Burn down: the one file to fix next, per rule
python skills/agent-guardrails/scripts/violation_ratchet.py --config .guardrails.json --next
```
Or ask Claude to run `/agent-guardrails:guardrails-audit`.

## Make the checks block
Copy `skills/agent-guardrails/scripts/` to `.guardrails/scripts/` in your repo and commit
`.guardrails.json` and `.guardrails-baseline.json` (add both to CODEOWNERS). Then pick any of:

| Where it blocks | Template (in `skills/agent-guardrails/assets/templates/`) | Setup |
|---|---|---|
| Every PR | `guardrails.yml` | Copy to `.github/workflows/`. Fails on a raised count and on a hand-raised baseline |
| Every commit | `pre-commit-config.yaml` or `git-pre-commit.sh` | Merge into `.pre-commit-config.yaml`, or copy to `.git/hooks/pre-commit` |
| Every agent turn | `claude-hooks.json` | Merge into `.claude/settings.json`: a Stop hook, so Claude cannot finish a turn that added violations |

The Claude Code hook (`ratchet_hook.py`) blocks only when a count rises above its baseline, never
blocks twice in a row, and does nothing in repos without `.guardrails.json`.

## Contents
| Path | What it is |
|---|---|
| `skills/agent-guardrails/` | Model-invoked skill: turn a correction into a check. Scripts, stack references, templates |
| `skills/guardrails-audit/` | User-invoked skill: audit a repo and deliver a ranked plan |
| `templates/AGENTS.md` | Minimal drop-in AGENTS.md for Codex, Cursor and other agents |
| `templates/CLAUDE.md` | Claude Code drop-in (imports `@AGENTS.md`) |
| `chatgpt-instructions.md` | Custom GPTs / ChatGPT Projects |
| `.claude-plugin/` | Plugin and marketplace manifests |

## Scripts (stdlib-only Python 3.10+, no installs)
| Script | Purpose |
|---|---|
| `initial_audit.py [path] [--out F] [--write-config]` | First-run report + optional starter `.guardrails.json` |
| `detect_stack.py [path] [--json]` | Stack + guardrail coverage + gaps (read-only) |
| `audit_agent_files.py [path]` | Classify AGENTS.md/CLAUDE.md rules as encodable vs judgment |
| `violation_ratchet.py --config .guardrails.json [--update \| --next]` | Fail if a count rises above baseline; `--next` names the file to fix next |
| `ratchet_hook.py` | Claude Code Stop/PostToolUse hook that runs the ratchet inside the agent's loop |

## How it adapts to any stack
1. `initial_audit.py` scans manifests, configs, CI, hooks and agent files, then reports languages,
   frameworks, existing guardrail tools, **gaps per layer**, encodable-vs-judgment rules in your
   AGENTS.md/CLAUDE.md, and a hotspot scan of common agent-slop patterns for your stack.
2. The skill loads only the matching file from `skills/agent-guardrails/references/stacks/`
   (JS/TS, Python, Go, Rust, JVM, Ruby, PHP, or `other.md` with a first-principles fallback).
3. It uses the repo's existing tools first, and falls back to the regex **ratchet** (any language)
   when no custom-lint option exists.

## The model in one picture
```
1. Code & architecture   (types, API design, directory layout)   <- most deterministic
2. Static analysis       (lint rules, boundary checks)
3. Verification          (tests, runtime, property-based, formal)
4. Prose                 (AGENTS.md, skills, rules)              <- last resort
```
For layer 3, pstack's `create-verification-skill` builds a project-local driver for your app.

## Data handling
No server, no telemetry. The scripts run locally, read your repo, and write only the files you ask
for (`--out`, `--write-config`, `--update`). Nothing leaves your machine except what your agent
sends to its model provider as part of a normal session, and what you choose to post to GitHub.
The audit skill reads PRs with your own `gh` login only when you agree.

## Source notes
Figures from the talk (her reported numbers, unverified here): ~3,000 PRs shipped by one engineer
in a month; ~11,000 PRs/month team-wide; ~0.5% revert rate; ~70% of tokens on verification. The
transcript used for this repo had speech-to-text artifacts.

## Limitations
Regex ratchets are a blunt fallback: they also match strings and comments, so prefer real linter
or AST rules. Hotspot patterns are starting points. The Rust, JVM, Ruby and PHP references and the
example configs have not been checked against real projects. Behavioral evals (in each skill's
`evals/`) are written but not yet run against a model.

## Development
```bash
ruff check .
python -m unittest discover -s tests -v   # stdlib only
python tests/validate_skill.py
python tools/build_skill_zip.py           # -> dist/<skill>-<version>.zip
claude plugin validate .                  # needs Claude Code installed
```
CI runs the first four on Linux, macOS and Windows (Python 3.10 to 3.14), lints the workflows
including the `guardrails.yml` template, and runs that template's steps and the hook against this
repo's own `.guardrails.json`. Releases: see [CONTRIBUTING.md](CONTRIBUTING.md#releasing) and
[CHANGELOG.md](CHANGELOG.md). Security: [SECURITY.md](SECURITY.md).

## License
[MIT](LICENSE). Attribution for the underlying ideas: [NOTICE.md](NOTICE.md).
