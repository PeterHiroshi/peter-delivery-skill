# Compounding Bot Memory: Notion LLM Wiki (`ntn` + `llm-wiki`)

Borrowing Andrej Karpathy's **LLM Wiki** architecture, bots never re-derive durable project or cluster knowledge from scratch or bloat `MEMORY.md` with prose walls. Instead, knowledge compounds across sessions inside **compiled Notion Wiki pages** maintained through the official **`ntn` CLI** and [`../../../scripts/llm-wiki.py`](../../../scripts/llm-wiki.py) (`~/.local/bin/llm-wiki`).

---

## 1. Four-Tier Memory Hierarchy

| Tier | Store | Mutability & Lifecycle | What Belongs Here |
| --- | --- | --- | --- |
| **Tier 0 — Hot Execution State** | `<worktree>/.work/handoffs/<slug>/HANDOFF.md` + `state.json` | Ephemeral; deleted with worktree | Active branch/SHA, verification oracle, round findings |
| **Tier 1 — Fast Pointer Cache** | `<bot-home>/MEMORY.md` (`<= 20` lines) | Warm prefix; 1 line/fact, zero volatile data | Hard owner preferences + Wiki Space `Index` / `Log` IDs |
| **Tier 2 — Compiled Notion LLM Wiki** | Notion `Bot LLM Wiki` (`42f84fec-0de0-8181-a385-f5016ffc4af3`) | Compounding, cross-linked Markdown | Architecture, locked decisions, pitfalls, runbooks, domain specs |
| **Tier 3 — Immutable Raw Sources** | Git commits, PRs, Jira/Meegle, Orca Items, `memory/*.md` | Read-only ground truth | Exact diffs, CI logs, original tickets, historical journals |

---

## 2. Verified Live Notion Directory (`Peter Ma’s Space`)

- **Global Hub (`Bot LLM Wiki (全局记忆中枢)`):** `42f84fec-0de0-8181-a385-f5016ffc4af3`
- **Global RSI Hub (`RSI · 全局自进化中枢与评测大盘`):** `43084fec-0de0-81be-a4f3-e6c78e9e3670` (eval scoreboard + SIM rollup)
- **Schema (`Schema · LLM Wiki 维护规范`):** `42f84fec-0de0-81b9-be44-d5845e62265f`

| Space | Host / Owner | Space Root (`Index`) ID | `Log` Page ID | Canonical Cross-Links (Do Not Duplicate) |
| --- | --- | --- | --- | --- |
| `Wiki · MacPro Copilot` | M4 (`MacPro copilot`) | `42f84fec-0de0-812d-a8fd-eb29d48454fa` | `42f84fec-0de0-81ae-88bc-c4807544413a` | `团队与规则` (`41284fec-0de0-8140-a1a8-de6326fc4eda`) |
| `Wiki · MacMini Copilot` | `mac-mini-orca` (`MacMini Copilot`) | `42f84fec-0de0-81b1-ae2d-c308bcc19a8f` | `42f84fec-0de0-81d2-894c-eb0afcd1f40f` | `决策记录` (`41284fec-0de0-81b8-89a5-edb160a25b70`) |
| `Wiki · Novmuser Group` | `mac-mini-orca` (`Novmuser Peter Leader` + team) | `42f84fec-0de0-818e-b5c1-c100f94222b2` | `42f84fec-0de0-81a0-b0ae-d1f3eb7882ab` | `项目 · novmuser` (`41284fec-0de0-8127-9613-fc6e66db2acd`), `交付与验收 · novmuser` (`41284fec-0de0-8165-9162-cb097ddd71f3`) |
| `Wiki · Limfx Group` | `mac-mini-orca` (`Limfx Peter Leader` + team) | `42f84fec-0de0-811b-9a2b-c9816af03c1b` | `42f84fec-0de0-811c-9661-f5ca836f6b99` | `项目 · Limfx (math_ai)` (`42f84fec-0de0-81d5-86d2-f6b22abb0453`) |
| `Wiki · Moodio Group` | `mac-mini-orca` (`Moodio Leader` + team) | `42f84fec-0de0-819b-901e-f090a6cf2ee5` | `42f84fec-0de0-8131-a744-df2d0f3da5e8` | Meegle `ozn2tr`, `references/projects/moodio-agent.md` |
| `Wiki · VideoStudio Group` | `mac-mini-orca` (`VideoStudio Leader` + team) | `42f84fec-0de0-81f5-a184-d27c77dbc43c` | `42f84fec-0de0-8109-be95-e07e58b21744` | `IcestoneTech/video-studio-core`, `peterhiroshi-hub/orca-video-studio` |
| `Wiki · 品牌片精修 3 人组` | M4 (`创意总监` + AE + DaVinci/LUT) | `42f84fec-0de0-8114-81fa-d713a81ef9d5` | `42f84fec-0de0-81fe-8d2b-f5a30dc36325` | Local Video Studio brand/media specs |

---

## 3. Standard Space Layout & Page Header

1. **Space Root = `Index`:** Holds `## Index` (bullet catalog of every child topic page: `- **Title** (\`<id>\`) | <category> | <1-line summary> | updated: YYYY-MM-DD`) and `## Cross-Links` (pointers to Hub & canonical Notion pages). **Never** use `replace_content` on a Space Root or Hub — use `llm-wiki upsert --index-page` or `llm-wiki patch` (`update_content`) so Notion's `<page url=...>` subpage tags stay intact.
2. **`Log` Child Page:** Append-only chronological record (`[YYYY-MM-DD] <ingest|query|lint> | <title> | by <bot> — <note>`) written via `PATCH /v1/blocks/{log_id}/children` (`llm-wiki log`).
3. **Topic Pages:** One focused topic per page, prefixed with a compact metadata line:
   `**Category:** <architecture|decisions|pitfalls|runbooks|domain-specs|entities> | **Updated:** YYYY-MM-DD | **Provenance:** <PR/Item/commit/file>`

---

## 4. Core Three Operations (`Query` / `Ingest` / `Lint`)

### A. `Query` (Progressive Disclosure — Read `Index` First)
1. Always start with `llm-wiki read <SPACE_ID>` (or `ntn pages get <SPACE_ID>`).
2. Open **1–3** relevant topic pages (`llm-wiki read <PAGE_ID>`); never bulk-fetch an entire space.
3. If a query yields a high-value synthesis across multiple sources, compile that synthesis back via `llm-wiki upsert` so future turns reuse it.

### B. `Ingest` (Compile In Place at Milestones)
Trigger only on **durable outcomes**: merged PRs, closed Jira/Meegle tickets, resolved root-cause pitfalls, new architecture constraints, or confirmed owner decisions. Do NOT write raw CI logs, chat transcripts, or transient WIP states.
```bash
# Write/update topic page + surgically update Space ## Index + append Log in one call:
~/.local/bin/llm-wiki upsert \
  --parent <SPACE_ID> \
  --title '<Topic Title>' \
  --file /tmp/topic.md \
  --category pitfalls \
  --summary '<One-line takeaway>' \
  --index-page <SPACE_ID> \
  --log-page <LOG_ID> \
  --actor '<Bot Name>'
```
- When revising an existing claim, mark superseded decisions explicitly (`Superseded YYYY-MM-DD by ...`) instead of silently creating conflicting pages.
- For small targeted edits on one page without rewriting the whole page, use `~/.local/bin/llm-wiki patch <PAGE_ID> --old '...' --new '...'`.

### C. `Lint` (Structural & Semantic Health)
Run periodically by the Space Owner (`Leader DRI` or standalone Copilot) and after multi-page ingests:
```bash
~/.local/bin/llm-wiki lint <SPACE_ID>
```
- Exit `0`: `Log` exists, `## Index` is well-formed, 0 orphan pages, 0 broken Index IDs, 0 duplicate titles.
- Also scan touched pages for stale claims, contradictions, or missing cross-links. Keep routine `lint` passes silent (`NO_REPLY`) unless repairs or escalations occur.

---

## 5. Group Ownership & Hard Guardrails

- **Shared Group Wiki = Single Source of Truth:** Every group shares one Wiki Space (`Novmuser`, `Limfx`, `Moodio`, `VideoStudio`, `品牌片精修 3 人组`). Individual specialists (`Delivery`, `QA`, `AE`, `DaVinci/LUT`) **ingest directly** into their boundary topic pages without routing through the Leader; the **Leader DRI** owns `Lint`, taxonomy hygiene, and cross-link consistency.
- **Standalone Bots:** `MacPro copilot` and `MacMini Copilot` maintain their own Spaces (`macpro`, `macmini`) and cross-link cluster topology rather than duplicating group project pages.
- **Zero Notion MCP:** Always use `ntn` + `~/.local/bin/llm-wiki` (0 B context tax vs. 245 KB Notion MCP).
- **Zero Secrets:** `llm-wiki.py` blocks `ntn_*`, `secret_*`, `sk-*`, `ghp_*`, `AKIA*`, `Bearer *`, and private keys before any API call; still verify manually that zero credentials, tokens, or PII enter Notion.
