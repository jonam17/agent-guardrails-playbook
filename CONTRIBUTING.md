# Contributing

This repo practices what it preaches: a correction becomes a check, not a paragraph.

## Ground rules
- **Scripts stay stdlib-only Python 3.10+.** `tests/test_stdlib_only.py` fails on any third-party
  import in `skills/agent-guardrails/scripts/`; users run them with no install step. CI tests 3.10
  through 3.14 on Linux, macOS and Windows.
- **Every bug fix ships with a test** in `tests/`. Tests use `unittest` (no pytest needed, but
  `pytest` will also run them).
- **Skills follow their own advice.** State the target behavior rather than a prohibition, end each
  step on a checkable completion criterion, and keep `SKILL.md` under 500 lines. Rules that carry
  behavior are pinned in `tests/test_docs_facts.py` with the reason they exist: if you remove one
  on purpose, remove its pin in the same PR and say why.
- **Frontmatter:** only `name`, `description`, `license`, `compatibility`, `metadata` and
  `allowed-tools` survive into the Claude.ai zips. Claude Code-only keys (such as
  `disable-model-invocation`) are allowed in the repo; `tools/build_skill_zip.py` strips them.
- **Evals:** behavioral tests are case folders in each skill's `evals/` (skill-creator's layout:
  `prompt.md`, `case.yaml`, `graders/`, `files/` + `place-files.sh`). Trigger tests are
  `evals/trigger-queries.json` with near-miss negatives. `tests/validate_skill.py` checks both.
  Running the behavioral cases spends tokens: `claude plugin eval skills/<skill>` (Claude Code
  2.1.269+) or skill-creator.
- **Stack references** (`references/stacks/*.md`): when you add or change a tool recommendation,
  say which tool version you checked it against. Label untested advice as untested.
- **Attribution:** the core ideas are Lauren Tan's ([poteto](https://github.com/poteto)), published
  as pstack. Keep the credit in `README.md`, `NOTICE.md` and each `SKILL.md` intact.

## Run the checks locally
```bash
ruff check .
python -m unittest discover -s tests -v
python tests/validate_skill.py
claude plugin validate .        # if Claude Code is installed
```

## Releasing
1. Move the `Unreleased` items in `CHANGELOG.md` under a new version heading.
2. Bump `VERSION` and `.claude-plugin/plugin.json` `version` together (the validator checks they
   match).
3. Run `claude plugin validate .`.
4. Tag and push: `git tag v0.2.0 && git push origin v0.2.0`. The release workflow checks that the
   tag matches `VERSION`, builds one `<skill>-<version>.zip` per skill, and publishes a GitHub
   release using that version's CHANGELOG section as the notes. Plugin users get the new version
   from the marketplace once `plugin.json` changes on the default branch.
