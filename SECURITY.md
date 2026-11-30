# Security

## Reporting a vulnerability
Please report security problems privately through GitHub's
[private vulnerability reporting](https://github.com/jonam17/agent-guardrails-playbook/security/advisories/new)
rather than a public issue. Expect a first reply within a week. Include the script or template,
the command you ran, and what an attacker could do.

## What runs where
- **Scripts** (`skills/agent-guardrails/scripts/`) are stdlib-only Python. They read files in
  the repo you point them at and write only `GUARDRAILS_AUDIT.md` (with `--out`),
  `.guardrails.json` (with `--write-config`, never overwriting) and `.guardrails-baseline.json`
  (with `--update`, never raising a count). They make no network calls.
- **`ratchet_hook.py`** runs with your user's permissions whenever Claude Code fires the hook you
  configured. It only runs the ratchet and never writes files.
- **Regex rules** in `.guardrails.json` are compiled and run against your files. Treat that file
  like code: review changes to it (CODEOWNERS), since a slow pattern can stall CI or a hook. The
  hook has a timeout for this reason.
- **Workflow templates** use `permissions: contents: read` and pin every action to a commit SHA.

## In scope
The scripts, hook, workflow templates and release tooling in this repository. The stack
references and example configs are advice; report a wrong or unsafe recommendation as a normal
issue.
