# AGENTS.md (minimal, drop-in)
<!-- Principles adapted from Lauren Tan's (GitHub: poteto) work; see the agent-guardrails-playbook NOTICE.md. Remove this line freely. -->

Prose is the weakest layer of trust. Keep this file short; encode everything else in code.

## Principles
- Fix a recurring problem with a type, lint rule, import boundary or test. This file holds only
  what none of those can.
- Copy patterns from code that passes every check. When you meet an anti-pattern, deprecated
  code or a workaround, clean it up or flag it.
- Fix the root cause instead of explaining a shortcut in a comment.
- When a lint rule blocks you, change the code so the rule passes; the error message names the
  approved alternative. Suppression comments are not an option.
- Cross directory and layer boundaries only through their typed contracts.

## When corrected or when a bug is found
1. Fix the root cause.
2. Add a deterministic check (lint rule, type, or test) with an error message that says what
   is wrong, why, and what to do instead. Sweep or baseline existing violations.
3. Only if it cannot be encoded, add one line below under "Judgment calls".

## Verification before "done"
- Run the app or the tests yourself and report what you ran and the result.
- Include evidence in the PR: test output, screenshots or a recording, state or invariant checks.
- Update FEATURE_MAP.md when user-visible features change.

## Judgment calls
(Add only what cannot be encoded.)
