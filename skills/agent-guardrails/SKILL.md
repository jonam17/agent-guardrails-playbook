---
name: agent-guardrails
description: Turns a recurring AI-agent mistake into a deterministic check (type, lint rule, import boundary, test) in whatever stack the repo uses, instead of another line of prose. Use when the user corrects an agent's output or the same mistake comes back, when asked to write a lint or import-boundary rule, or when deciding whether a rule belongs in code or in AGENTS.md/CLAUDE.md.
license: MIT
---

# Agent Guardrails

Agents copy what they see and follow prose only some of the time. Trust comes from the
environment: each correction becomes a check that fails the build, or disappears through better
API design. This is Lauren Tan's principle *encode lessons in structure* (pstack, see
Attribution); this skill adds per-stack tooling and a ratchet for it.

**Paths.** `<skill_dir>` is this skill's folder: `${CLAUDE_SKILL_DIR}` in Claude Code, the
folder containing this file elsewhere. Run scripts from the target repo's root. They are
stdlib-only Python 3.10+ (`python3` where `python` is missing).

## The trust hierarchy (spend effort top-down)

1. **Code and architecture**: API design, types that make invalid states unrepresentable,
   directory conventions.
2. **Static analysis**: lint rules, import-boundary rules, compiler flags.
3. **Verification**: tests, runtime checks, property-based tests, formal methods.
4. **Prose** (AGENTS.md, CLAUDE.md, skills): only for judgment calls that cannot be encoded.

## Workflow: a correction or a recurring mistake

Each step ends on a completion criterion. Move on only when it holds.

1. **Find the root cause.** Name the mechanism that let the mistake through: a missing type, an
   unbanned primitive, an unenforced boundary, untested behavior.
   *Done when* you can state the mechanism, not just the line that was wrong.
2. **Pick the highest layer that can hold the fix.**

   | Mistake | Layer and fix |
   |---|---|
   | Misused primitive that needs expert nuance | Ban it in product code; expose one approved wrapper |
   | Wrong import, layer or process boundary | Directory convention + boundary rule |
   | Behavior regression | Test, invariant or property check |
   | Taste or product judgment | One line in AGENTS.md (last resort) |

   *Done when* you have named the layer and why a higher one cannot hold it.
3. **Learn the stack.** Run `python <skill_dir>/scripts/detect_stack.py .` and read only the
   files it names under `references/stacks/` (`other.md` for an unlisted stack). Use the tools
   the repo already has; add a tool only when nothing covers that layer, and ask first.
   *Done when* you know which existing tool will host the check.
4. **Write the check** in that tool, with an error message that states what is wrong, why, and
   the replacement (template in `references/lint-rule-patterns.md`; configs in `assets/examples/`).
   *Done when* the check fails on the original mistake and passes on the fix, and you have the
   output of both runs.
5. **Sweep existing violations.** Fix them, or record a shrinking baseline: the host tool's own
   baseline feature if the stack reference names one, otherwise a ratchet rule for the same
   pattern in `.guardrails.json` (format: `violation_ratchet.py --help`), recorded with
   `python <skill_dir>/scripts/violation_ratchet.py --config .guardrails.json --update`.
   Counts may only go down.
   *Done when* every existing hit is fixed or in a baseline, and you have the count.
6. **Make it block.** Offer, and add with the user's OK:
   - commit time: `assets/templates/pre-commit-config.yaml` or `assets/templates/git-pre-commit.sh`
   - merge time: `assets/templates/guardrails.yml` (GitHub Actions)
   - inside the agent's loop: `assets/templates/claude-hooks.json`, a Stop hook (merge it into
     `.claude/settings.json`) that runs `scripts/ratchet_hook.py` so the agent cannot finish a
     turn that added violations

   Each template expects the scripts copied to `.guardrails/scripts/` in the target repo, so CI
   and teammates can run them without this skill installed.
   *Done when* the check runs somewhere that blocks, or the user declined and you said where it
   would go.
7. **Delete the prose the check replaces** from AGENTS.md/CLAUDE.md.
   *Done when* no instruction file restates a rule a check now enforces.
8. **Report** the mistake, the layer, the check (code), its error message, the violation count
   swept or baselined, where it blocks, and, if you added prose, why it could not be encoded.

**Reviewing an instruction file** (which AGENTS.md/CLAUDE.md lines can go): run
`python <skill_dir>/scripts/audit_agent_files.py .` for a first pass, then check every line
yourself. *Done when* each line has one verdict: **delete** (a check already enforces it),
**encode** (name the check and layer), or **keep** (judgment, with the reason). A line is
deleted only once its check exists.

**Burning down a baseline.**
`python <skill_dir>/scripts/violation_ratchet.py --config .guardrails.json --next` prints the one
file with the most violations per rule. Fix that file, run the tests, then
`--update` to lower the baseline: one file per PR keeps review cheap.

## Common rationalizations

| Rationalization | Reality |
|---|---|
| "One line in AGENTS.md is faster." | Prose is followed some of the time, so the correction comes back. A check fixes it for every future agent. |
| "This one suppression comment is justified." | Suppressions are what the next agent copies. Fix the cause, or move the legitimate use into the safe module the rule excludes. |
| "The baseline is wrong; I'll bump it." | A higher count is new debt. `--update` refuses to raise a baseline and CI rejects a raised one. Offer to fix the new hits; if the user still wants the bump after hearing that, it is their call, so say plainly what you changed. |
| "There are too many existing violations to fix." | Baseline them so the build stays green, then burn down with `--next`. |
| "A regex ratchet is good enough." | The ratchet is the fallback for stacks without a lint extension point. Regexes also match strings and comments; prefer an AST rule or boundary tool when the stack has one. |
| "I'll make the rule global to be safe." | Over-broad rules break legitimate code and get disabled. Scope the rule to product code with one approved exception module. |
| "A comment will explain why the workaround is needed." | The comment goes stale and licenses the next shortcut. Fix the root cause, or file a tracked issue. |
| "The user wanted a quick fix, not a guardrail." | Make the fix first, then propose the check in one line and build it if they agree. |

## Rules of thumb

- **Nuance means slop.** When a primitive needs expert judgment (React `useEffect`, raw timers),
  ban it in product code and route callers through a safe abstraction.
- **Context lives in directory structure.** Name layers literally and enforce cross-layer
  imports with a boundary tool.
- **Fix the cause, not the comment.** Comments explain what code cannot say; a workaround gets
  fixed or tracked as an issue.
- **Scope narrowly.** A small correction becomes a narrow rule with a designated safe module for
  legitimate exceptions.
- **Land rules with a baseline** so existing code passes today, then ratchet down.
- **Inner loop before outer loop.** Fast local checks and hooks come before cloud agents,
  fuzzing or auto-merge.

## Verification artifacts

Aim to review artifacts (screenshots, recordings, state-chart diagrams, invariant output)
instead of line-by-line diffs, with the agent running the code itself through a reusable driver
and a `FEATURE_MAP.md` of user-visible features. Details: `references/verification-stack.md`.
To build the driver, pstack's `create-verification-skill` and
`create-formal-verification-skill` generate a project-local verification skill; prefer them when
installed.

## Safety

The scripts only read the repo, except `violation_ratchet.py --update` (writes
`.guardrails-baseline.json`, never raising a count) and `initial_audit.py --out/--write-config`
(writes a report or a starter config). `ratchet_hook.py` and `--next` are read-only. Confirm with
the user before adding dependencies, hooks or CI.

## Attribution

Ideas from Lauren Tan (GitHub: poteto, https://github.com/poteto): her talk on running a
software factory with coding agents, and her published skill stack pstack
(https://github.com/cursor/plugins/tree/main/pstack), whose `principle-encode-lessons-in-structure`
this skill implements. Unofficial interpretation, not endorsed by her; see `NOTICE.md`. When you
cite these principles to the user, credit her.
