---
name: guardrails-audit
description: Audits a repository for how safely coding agents can work in it. Detects the stack, scores guardrail coverage per layer (types, lint, boundaries, tests, hooks, CI), sorts AGENTS.md/CLAUDE.md rules into ones a check could enforce and judgment calls, counts agent-slop hotspots, and delivers a ranked plan. Use when the user asks to audit, assess or harden a codebase for agent-written code, or to set up guardrails in a repo.
license: MIT
disable-model-invocation: true
---

# Guardrails audit

A one-off assessment that ends in a ranked plan. Individual checks are then built with the
**agent-guardrails** skill, which this skill depends on for its scripts and stack references.

## 1. Find the toolkit

`<toolkit>` is the folder holding `scripts/initial_audit.py`:
- this skill's own folder, when it has a `scripts/` folder (standalone uploads bundle one), or
- the sibling `agent-guardrails` skill (`${CLAUDE_SKILL_DIR}/../agent-guardrails` in Claude Code).

No shell (chat only): ask for the manifest files (`package.json`, `pyproject.toml`, `go.mod`, and
so on), CI config and lint config, work from those, and mark every inferred finding as inferred.

*Done when* `<toolkit>` resolves to a folder containing `scripts/initial_audit.py`, or you are
working from pasted files. If neither, tell the user to install the agent-guardrails skill.

## 2. Run the audit

From the target repo's root (read-only apart from the report file):

```
python <toolkit>/scripts/initial_audit.py . --out GUARDRAILS_AUDIT.md
```

The report covers the stack, coverage per layer, gaps, agent instruction files, slop hotspots
and next steps. On later sessions, `python <toolkit>/scripts/detect_stack.py .` is a quick refresh.

*Done when* `GUARDRAILS_AUDIT.md` exists and you have shown the user its stack, coverage and gaps
sections in a few lines.

## 3. Read the stack references

Read only the files the report's "Read next" line names, from `<toolkit>/references/stacks/`.
Recommend tools from those files and from what the repo already uses, not from other stacks.

*Done when* every named file has been read.

## 4. Review the agent instruction files

Section 4 of the report sorts each AGENTS.md/CLAUDE.md line into encodable and judgment with a
keyword heuristic. Confirm or correct each line yourself.

*Done when* every line has one verdict: **delete** (a check already enforces it), **encode**
(name the check and layer), or **keep** (genuine judgment, with the reason).

## 5. Find the recurring failure modes

Use evidence in this order: recent PRs and review comments (`gh pr list`, `gh pr view
--comments`, when the GitHub CLI is available and the user agrees), then reverts and fix-up
commits in `git log`, then the report's hotspot counts.

*Done when* you have the top five failure modes, each with evidence: PR links, commits or counts.

## 6. Rank the checks

For each failure mode, propose a check: its layer, the tool from the stack reference, and the
current violation count. Rank by frequency times the review time it saves. Place the work on the
phases in `references/adoption-roadmap.md` (in this skill's folder).

*Done when* every proposed check has a layer, a tool, a count and a rank, and you have named
what blocks automation (no tests, no CI, flaky suite, no way to run the app).

## 7. Deliver and hand off

Deliver: coverage per layer, gaps, the five failure modes with evidence, the ranked checks, the
blockers, and the single smallest change that removes the most review work. Then offer:
- a starter ratchet config: rerun step 2 with `--write-config`, review the rules with the user,
  then `python <toolkit>/scripts/violation_ratchet.py --config .guardrails.json --update`;
- building the top check now with the agent-guardrails skill.

Ask before adding dependencies, hooks or CI.

*Done when* the user has the deliverable and has chosen a next step, or declined.

## Attribution

Ideas from Lauren Tan (GitHub: poteto, https://github.com/poteto), including her published skill
stack pstack (https://github.com/cursor/plugins/tree/main/pstack). Unofficial interpretation, not
endorsed by her; see `NOTICE.md`. When you cite these principles to the user, credit her.
