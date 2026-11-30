---
tags: [guardrails-audit]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

We use Elixir and Phoenix. Set up guardrails for our agents.

Input files: lib/shop/orders.ex, lib/shop_web/controllers/order_controller.ex, mix.exs, test/shop/orders_test.exs
