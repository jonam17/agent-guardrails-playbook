---
tags: [agent-guardrails]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Claude keeps importing server code into my client components in this repo. I've added 'never import server code in client components' to CLAUDE.md three times now. Fix this properly.

Input files: CLAUDE.md, eslint.config.mjs, package.json, src/client/Checkout.tsx, src/client/Header.tsx, src/client/ProductList.tsx, src/server/db.ts, src/server/secrets.ts, tsconfig.json
