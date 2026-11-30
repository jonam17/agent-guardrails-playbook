---
tags: [guardrails-audit]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Audit this Go service for how ready it is for agents to open PRs without me reading every diff.

Input files: AGENTS.md, cmd/server/main.go, go.mod, internal/orders/handler.go, internal/storage/storage.go, internal/storage/storage_test.go
