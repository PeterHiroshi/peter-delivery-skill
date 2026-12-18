---
description: Coordinate a multi-agent or Orca group task with flat topology, single-agent-first escalation, native subagents, materialized handoffs, strict author/reviewer separation, and token/context optimization
argument-hint: <delivery objective or group task>
---

Use `peter-delivery` and `peter-delivery-orca-team` for: $ARGUMENTS

Load:
1. `~/.claude/skills/peter-delivery/SKILL.md`
2. `~/.claude/skills/peter-delivery/skills/peter-delivery-orca/SKILL.md`
3. `~/.claude/skills/peter-delivery/skills/peter-delivery-orca-team/SKILL.md`

Start at Decision Gate 0 (choose the lowest effective tier: Tier 0 Solo + Review → Tier 1 Native Subagents → Tier 2 Flat 2-Hop Orca Workers → Tier 3 Rare Group Squad). Enforce Author != Reviewer cross-family separation, materialized `.work/handoffs/<slug>/HANDOFF.md` + `state.json`, mandatory evidence-based progress percentages (`PROGRESS: ~<n>%` / `k/N accepted (pct%)`; `100%` only on full acceptance + closure) on every active status report or handoff, token economy (inline 1–3 reads, CLI over heavy MCP, effort right-sizing, SHA-bound check reuse), Notion LLM Wiki memory (`~/.local/bin/llm-wiki` + `skills/peter-delivery-orca-team/references/llm-wiki.md`), outer Google RSI + AGY internal trigger + 6-pillar eval (`~/.local/bin/rsi-eval` / `/peter-delivery:rsi-evolve` + `references/rsi-evolution.md`), and zero routine approval traps.
