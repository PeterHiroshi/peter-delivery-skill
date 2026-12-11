# Token Economy & Context Austerity

Minimize token spend without cutting verification quality. Multi-agent workflows routinely multiply costs **7×–15×** due to duplicated system prompts, separate context windows, eager MCP schemas, and hidden reasoning output (`3×–5×` input cost). Follow these seven laws across all Orca groups, workers, and subagents.

---

## 1. Avoid the 7×–15× Multi-Agent Multiplier
- **Single-agent first:** Solve sequential, single-repo, or localized tasks with one DRI + 1 cross-family review. Never wake a multi-bot group for routine work.
- **Inline vs. Subagent break-even:** Execute **1–3 targeted file reads**, quick `rg` searches, or single `git`/`gh` commands **inline** inside the warm cached session (zero cold-prefix boot cost). Spawn a Tier B native subagent ONLY when raw exploration/log slicing would bloat main context (`> ~300` lines) or for parallel multi-lens read-only pre-reviews.
- **Zero idle chatter:** Ban `[FYI Standby]` broadcasts, acknowledgement/thanks replies (`"收到"`), and wake-up pings to idle bots just to confirm rule updates (Orca hot-injects updated `SOUL.md` on the next real turn).

## 2. Prompt Cache & Lean Standing Files
- **Protect cache prefixes (`0.05×–0.1×` read vs `1×` write):** Prompt caching requires a byte-identical prefix. Never place volatile timestamps, session UUIDs, or live task counters at the top of `SOUL.md` or system specs.
- **Keep standing files tiny:** Keep every `SOUL.md` **<= ~30 lines (~2 KB)** and `MEMORY.md` as a **`<= 20`-line pointer cache** (1 dated line per durable fact + Notion Wiki `Index`/`Log` IDs; details compiled into Notion LLM Wiki or `memory/<topic>.md`).
- **Batch & reset cleanly:** Batch independent read/lookup calls in parallel within one turn. Use `/compact` or a fresh worker/session when pivoting to unrelated topics instead of dragging `100k+` stale tokens.

## 3. MCP & Tool-Surface Diet
- **Prefer CLI over heavy MCP:** Heavy MCP servers inflate every turn's baseline and often eagerly inject full JSON schemas into spawned subagents (e.g., Notion's 77-tool / 245 KB MCP can even hit host schema cutoffs). Prefer lean CLI tools (`gh`, `orca`, `git`, `jq`, `python3`, `codex exec`, and Notion's official `ntn` CLI — with `scripts/notion-cli.py` as zero-dep REST fallback — instead of the 245 KB Notion MCP) whenever available.
- **Least-privilege tool attachment:** Attach an MCP server ONLY to the specific bot that genuinely requires it, and restrict custom subagent tool allowlists instead of granting wildcards (`*`).
- **Progressive skill & Wiki loading:** Read `SKILL.md` and only the single `references/` file section relevant to the current task — never bulk-read all references at session start. Similarly, for Notion **LLM Wiki** reads (`llm-wiki` / `ntn`), always read the Space `Index` first and open **1–3** relevant topic pages on demand instead of bulk-loading an entire space or dumping raw logs.

## 4. Model Tier & Effort Right-Sizing
- Output and hidden reasoning tokens cost **3×–5×** input tokens. Never leave grunt work on Tier S + `high`/`xhigh` or let discovery subagents inherit parent Tier S + `high`.

| Task Class | Minimum Effective Tier / Effort |
| --- | --- |
| Grep, codebase discovery, log slicing, 1-file typo/lint, mechanical check | **Tier B / Low-Medium:** `invoke_subagent(..., Model="flash" \| "flash_lite")`, Claude `haiku`, `gemini-4-carbon --effort low`, `gemini-4-hydrogen --effort medium` |
| Standard feature, scoped bug fix, unit test authoring | **Tier A:** `gemini-4-hydrogen --effort medium\|high`, `claude-sonnet-5-5 --effort medium\|high`, Codex `gpt-6.2-sol` (`medium`) |
| Architecture, ambiguous multi-layer root cause, final cross-family review | **Tier S:** `gemini-4-neon --effort high`, `claude-opus-5-5 --effort high`, Codex `gpt-6.2-sol` (`high`\|`xhigh`) |

## 5. Script-Over-Context & Targeted I/O
- **Filter before reading:** Use `codebase-memory-mcp` (`search_graph`, `trace_path`, `get_code_snippet`) or CLI filters (`rg -n`, `jq`, `python3 -c`, `sed -n`, `git diff --stat`) plus bounded `StartLine`/`EndLine` reads (`<= 150` lines) instead of streaming entire 1,000+ line files or raw JSON payloads into context.
- **Externalize verbose logs:** Redirect build, test, and server logs to `.work/handoffs/<task-slug>/logs/` and inspect only the failing frames (`±15` lines).
- **Rex fail-only log gating ([`rex-war-room.md`](rex-war-room.md)):** Run dev servers and remote commands (`rex -S <host>`) in persistent Rex panes (Session Restore + OSC 7501), and finite build/test suites via `rex run` → `rex wait --json` (zero polling), pulling `rex capture --trim | tail -n 120` **only on non-zero exit** (never dump passing logs).

## 6. Evidence Reuse, Delta-Only Loops & 2-Strike Circuit Breaker
- **Reuse SHA-bound checks:** Never re-run an identical passing suite across 3 agents on the same immutable `head_sha`. Cite the exact SHA + command result.
- **Delta-only follow-ups:** On review Round 2+, inspect ONLY the incremental commit diff and affected criteria.
- **2-strike circuit breaker:** After **2 failed attempts** at the same sub-goal, stop retrying blindly (avoiding quadratic failure-context replay) and switch evidence route or escalate.
- **Silent maintenance:** Keep recurring maintenance automations `NO_REPLY` on no-op checks; alert only on state changes, failures, or stalls `> 4h`.

## 7. Strict Output & Wire Budgets
- **Zero process narration:** Do not echo whole files, re-summarize read artifacts, or narrate obvious tool steps in replies.
- **Bounded artifacts:** Keep `HANDOFF.md <= 120 lines` (updated in place, never append-only), inter-agent Orca wire messages to **5–8 lines**, and subagent return summaries **<= 20 lines** with exact `file:line` pointers.
- **Quantitative RSI Token Scoreboard:** Run `~/.local/bin/rsi-eval audit --days 7` (0-token Dream-RSI offline replay) to audit standing prefix bytes (`<= 4608 B`), zero Notion MCP, prompt cache hit rate (`cache_read / (input + cache_read) >= 85%`), avg output (`<= 1200 tok/step`), and `xhigh` effort ratio (`<= 35%`); gate prompt/skill edits via `rsi-eval compare` (see [`rsi-evolution.md`](rsi-evolution.md)).
