---
description: Run one RRSI-bounded self-evolution and 6-pillar Google-grounded eval cycle (`Correctness >= 80`, `Controllability >= 80`, `Trajectory`, `Efficiency`, `Token Economy`, `RSI Generalization`), triggering AGY internal RSI hooks (`/learn`, `/boost`, `flash` Critic/Pruner) and materializing Notion SIM
argument-hint: [bot, group, or evolution focus]
---

Run an outer Google RSI + AGY trigger self-evolution cycle for: $ARGUMENTS

Load `~/.claude/skills/peter-delivery/skills/peter-delivery-orca-team/references/rsi-evolution.md`.

Execute strictly in order:
1. **Dream-RSI Offline Probe:** Allocate unique run snapshot paths (`BEFORE=$(mktemp /tmp/rsi-before.XXXXXX.json)` and `AFTER=$(mktemp /tmp/rsi-after.XXXXXX.json)`) and run `~/.local/bin/rsi-eval audit --days 7 --save-json "$BEFORE"` (0 LLM token replay across `SOUL.md`, `MEMORY.md`, `orchestration.db`, `agent-session-domain.db`, AGY `transcript.jsonl`).
2. **Runtime Trigger Bridge:** Run `~/.local/bin/rsi-eval trigger --runtime auto --target "${ARGUMENTS:-fleet}" --audit-json "$BEFORE"`. If on Antigravity (`agy`), activate `/learn` / `/boost` (interactive) or spawn a read-only `invoke_subagent(TypeName="research", Role="RSI Critic & Pruner", Model="flash")` (unattended Orca) to screen proposals and prune bloat.
3. **RRSI Regularized Edit (`<= 3` edits) + Independent Review:** Apply at most 3 localized improvements to `SOUL.md` (`<= 30L`), `MEMORY.md` (`<= 20L`, via `orca bot memory forget`), or skill/reference rules. NEVER weaken Red Lines or edit `bot.json`, `AGENTS.md`, `CLAUDE.md`, or `orca-status` hooks. For any skill or code change, run an independent cross-family review (`codex exec review` / opposite-family Tier S; or isolated read-only subagent disclosed under Gate 9) before adoption.
4. **Adoption Gate:** Run `~/.local/bin/rsi-eval audit --days 7 --save-json "$AFTER"` and `~/.local/bin/rsi-eval compare --before "$BEFORE" --after "$AFTER"`. Revert immediately unless exit code is `0` (`ADOPT`).
5. **Notion SIM Materialization:** Log the hypothesis, surface, delta, and rollback pin to your Space's `RSI · 评测基线与自进化台账 (SIM)` via `~/.local/bin/rsi-eval sim-log` (zero secrets, zero Notion MCP) and pass `~/.local/bin/llm-wiki lint <SPACE_ID>`; roll up fleet scoreboards separately to Global RSI Hub `43084fec-0de0-81be-a4f3-e6c78e9e3670` via `rsi-eval publish-report`.
