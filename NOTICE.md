# Attribution

The ideas in this playbook come from **Lauren Tan** (GitHub: [poteto](https://github.com/poteto)).

## Her published work: pstack
Lauren Tan publishes her own agent workflow as **pstack**, an MIT-licensed skill stack:
[`cursor/plugins/pstack`](https://github.com/cursor/plugins/tree/main/pstack). Community
mirrors and ports include [backnotprop/pstack](https://github.com/backnotprop/pstack) (for
`npx skills`) and [michael-denyer/pstack-claude](https://github.com/michael-denyer/pstack-claude)
(Claude Code, Codex and other harnesses). **If you want her approach as she wrote it, use pstack.**

This repo's core idea is one pstack principle, `principle-encode-lessons-in-structure`: when a
correction recurs, encode it as a lint, runtime check or script instead of more text. pstack
states that principle. This repo is **tooling for it**: an audit that detects the stack and its
guardrail gaps, per-stack lint and boundary recipes, and a CI ratchet whose violation counts can
only go down. For verification harnesses, pstack's `create-verification-skill` and
`create-formal-verification-skill` go further than this repo, and the skills here point to them.

No pstack text or code is copied into this repository. If that changes, the copied files will
carry pstack's MIT notice (Copyright (c) 2026 Lauren Tan).

## Her talk
The framing also draws on her conference talk on trusting coding agents and running a high-volume
"software factory" (reported by third-party listings as "All Code Is Slop (Except Mine)"). Ideas
credited to her: turn every agent correction into a deterministic check, treat the codebase as a
garden agents copy from, replace diff review with verification artifacts, and finish the inner
loop before automating an outer loop. Figures cited in this repo (such as ~11,000 PRs/month and
~0.5% revert rate) are her reported numbers and are unverified here.

## Other influences
Conventions borrowed from other public skill repos, credited where used:
- Rationalization tables and tiered skill evals: [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills).
- Positive phrasing, completion criteria, and the user-invoked vs model-invoked split:
  `writing-for-agents` in [mattpocock/skills](https://github.com/mattpocock/skills).
- Pinning documented facts and rules with tests: [michael-denyer/pstack-claude](https://github.com/michael-denyer/pstack-claude).
- The one-file-per-PR burn-down (`violation_ratchet.py --next`): the "ratchet task" in the
  in-progress `software-factory` skill of [mattpocock/skills](https://github.com/mattpocock/skills).

## Status
This repository is an independent, unofficial interpretation. It is not affiliated with or
endorsed by Lauren Tan, Cursor, or the authors above. Any errors, scripts and templates here are
the maintainer's own (Jonathan Morales, [jonam17](https://github.com/jonam17)). If an author or publisher requests changes or removal, please open an issue.
