# Role-to-Model Routing & Cross-Family Pairing

Assign models intentionally by cognitive role: put strong orchestrating/reasoning models on the Leader and Independent Reviewer, fast strong coding models on Implementers, and cheap/fast models on read-only Native Subagents.

## 1. Always Discover Live Model IDs First

Never hardcode stale model names from memory. Query the execution host right before spawning workers:

```bash
orca agent installed --json
orca agent models --agent antigravity
orca agent models --agent codex
orca agent models --agent claude
```

**Important CLI rules:**
- `orca` model IDs take base ID + separate `--effort` (e.g. `--model gemini-4-neon --effort high`). Passing `--effort` in `orca` **always requires** `--model`.
- `agy models` (standalone `append-worktree.sh` / direct `agy` CLI) uses effort-suffixed IDs such as `gemini-4-neon-high` or `claude-opus-5-5-high`.
- Only pass `--agent` IDs that are actually enabled on that host (check `orca agent installed`; if `codex` or `claude` is disabled in Orca on a host, use `antigravity` or invoke `codex exec` directly where installed).

---

## 2. Capability Tiers & Verified Model Mapping

Verified live on Peter's M4 MacBook Pro and `mac-mini-orca` (`2026-12-07`):

| Role | Capability Tier | Antigravity (`orca --agent antigravity`) | Native Subagent / External CLI |
| --- | --- | --- | --- |
| **Group Leader / Architect / Final Judge** | **Tier S (Orchestrator & Deep Reasoning)** | `gemini-pro-orchestrator-neon` (Orchestrator Neon, default for Antigravity UI Leaders), or `gemini-4-neon --effort high` / `xhigh`, or `claude-opus-5-5 --effort high` | Codex `gpt-6.2-sol` (`xhigh`) |
| **Implementer / Delivery Coder** | **Tier A (Fast High-Precision Coder)** | `gemini-4-hydrogen --effort high` (or `medium` for routine fixes), `claude-sonnet-5-5 --effort high`, `gemini-4-carbon --effort high` | Codex `gpt-6.2-sol` (`medium`/`high`), Claude Sonnet |
| **Independent Reviewer / Adversarial QA** | **Tier S (Cross-Family from Author)** | Pick the **opposite family** from Author (see matrix below): `claude-opus-5-5 --effort high` ↔ `gemini-4-neon --effort high` | `codex exec review --base <base>` (read-only diff review across families) |
| **Native Subagents (Search / Triage / Pre-Scan)** | **Tier B (Low Latency / Low Cost)** | N/A (runs inside session) | Antigravity `invoke_subagent(..., Model="flash" \| "flash_lite")`; Claude `haiku`; lightweight Orca worker `gemini-4-carbon --effort low` |
| **Creative / Media Director (e.g. Video Studio)** | **Tier S (Taste & Consistency)** | `gemini-pro-orchestrator-neon` or `claude-opus-5-5 --effort high` | — |
| **Creative / Media Specialist (AE / DaVinci / LUT)** | **Tier A (Focused Execution)** | `gemini-4-hydrogen --effort high` or `claude-sonnet-5-5 --effort high` | Native `flash` subagents for asset/LUT/codec checks |

---

## 2b. Effort-Level Right-Sizing & Inline vs. Subagent Break-Even

Output and hidden reasoning tokens cost **3×–5×** input tokens. Match effort strictly to cognitive risk and never let discovery subagents inherit parent Tier S + `high`:
- **Mechanical / grep / log-slicing / 1-file typo or lint:** Use Tier B (`Model="flash"` / `"flash_lite"`, Claude `haiku`) or Tier A `--effort low|medium` (`gemini-4-carbon --effort low`, `gemini-4-hydrogen --effort medium`).
- **Standard feature / scoped bug fix:** Use Tier A `--effort medium|high` (`gemini-4-hydrogen`, `claude-sonnet-5-5`, Codex `gpt-6.2-sol medium`).
- **Architecture, ambiguous root cause, final cross-family review:** Use Tier S `--effort high|xhigh`.
- **Inline vs. Subagent break-even:** Execute 1–3 targeted file reads, quick `rg`, or CLI lookups **inline** in the warm cached session (zero cold-prefix boot cost). Spawn a Tier B subagent only when raw exploration/logs exceed ~300 lines or when fanning out multi-lens read-only pre-reviews. See [`token-optimization.md`](token-optimization.md).

---

## 3. Mandatory Cross-Family Review Matrix

Author and Reviewer MUST come from different model families whenever supported on the host:

| Author Model Family | Preferred Reviewer Model (in Priority Order) |
| --- | --- |
| **Gemini** (`gemini-4-hydrogen`, `gemini-4-neon`, `gemini-4-carbon`, `gemini-pro-orchestrator-*`) | 1. `claude-opus-5-5 --effort high` (Antigravity / Claude)<br>2. `codex exec review --base <base>` (`gpt-6.2-sol`) |
| **Claude** (`claude-sonnet-5-5`, `claude-opus-5-5`) | 1. `gemini-4-neon --effort high` (Antigravity)<br>2. `codex exec review --base <base>` |
| **Codex / GPT** (`gpt-6.2-sol`) | 1. `claude-opus-5-5 --effort high` (Antigravity / Claude)<br>2. `gemini-4-neon --effort high` (Antigravity) |

### Quota-Limit Fallback Ladder (Same-Tier Antigravity Continuity — 2026-12-07)

Third-party Claude quota inside Antigravity (`claude-opus-5-5`, `claude-sonnet-5-5`) is significantly tighter than native Gemini quota (e.g., 70h+ reset windows under heavy review workloads). Never stall waiting for a quota reset and never downgrade cognitive tier to `flash`, `low`, or `medium`: immediately switch to an equivalent-tier `--agent antigravity` Gemini model:

- **Tier S (`claude-opus-5-5 --effort high`):** `gemini-4-neon --effort high` → `gemini-4-carbon --effort high`.
- **Tier A (`claude-sonnet-5-5 --effort high`):** `gemini-4-hydrogen --effort high` → `gemini-4-carbon --effort high`.

When Independent QA/Review falls back to the same model family due to Claude quota exhaustion (or when cross-family tools are disallowed), enforce a **fresh, zero-history, isolated read-only worktree/session** and explicitly flag the single-family fallback under Gate 9 `Unverified`. Inside native Antigravity `swarm`, switch models in place via `swarm{action:"model", name, model}` instead of `kill` + `add`.

- **RSI Self-Evolution & Eval Routing (`rsi-eval`):** Outer RSI controller / Lead runs on Tier S (`Orchestrator (Neon)` / `gemini-4-neon`), AGY internal RSI Critic & Pruner runs on Tier B (`invoke_subagent(..., Model="flash")`), and skill/code mutations require cross-family review (`codex exec review` or opposite-family Tier S) + `rsi-eval compare` before `ADOPT` (see [`rsi-evolution.md`](rsi-evolution.md)).

---

## 4. Concrete Dispatch Examples

### A. Antigravity Native Subagents (Tier 1 — Inside Same Workspace)
- Fast codebase / log lookup:
  `invoke_subagent(TypeName="research", Role="Root Cause Tracer", Model="flash", Prompt="...")`
- Multi-lens read-only pre-review (fan out 3 parallel `research` subagents via `invoke_subagent` or `run_workflow`, then synthesize):
  1. `Correctness & Edge-Case Auditor` (`Model="inherit"` or `"pro"`)
  2. `Security & Data-Loss Auditor` (`Model="inherit"` or `"pro"`)
  3. `Regression & Test-Coverage Auditor` (`Model="flash"`)

### B. Orca Worker Dispatch (Tier 2 — Isolated Worktree)
```bash
# Implementer worker (Gemini 4 Hydrogen High)
orca orchestration worker-start \
  --environment local \
  --worktree new-child --repo <repo-selector> --name <slug> \
  --agent antigravity --model gemini-4-hydrogen --effort high \
  --spec-file .work/handoffs/<slug>/worker-spec.txt

# Independent cross-family reviewer worker (Claude Opus 5.5 High on same read-only worktree/branch)
orca orchestration worker-start \
  --environment local \
  --worktree branch:<branch> \
  --agent antigravity --model claude-opus-5-5 --effort high \
  --spec-file .work/handoffs/<slug>/review-spec.txt
```

### C. Persistent Orca Bot UI Model Settings (Recommended Defaults)
Orca CLI `--model` configures launched workers, while persistent Orca Bot chats use each bot's Orca UI model setting. Recommended UI defaults for Peter's bots:
- **Leader Bots** (`Peter Mini Copilot`, `peter pro copilot`, `* Leader`, `创意总监`): `Orchestrator (Neon)` (`gemini-pro-orchestrator-neon`) or `Gemini 4 Neon (High)`.
- **Delivery Bots** (`* Delivery`, `Motion Graphic 与 AE 专家`, `达芬奇精剪与 LUT 调色师`): `Gemini 4 Hydrogen (High)` or `Claude Sonnet 5.5 (High)`.
- **QA / Reviewer Bots** (`* QA`): `Claude Opus 5.5 (High)` (when Delivery defaults to Gemini/Hydrogen) or `Gemini 4 Neon (High)` (when Delivery defaults to Claude/Codex); switch immediately to equivalent-tier Antigravity (`Gemini 4 Neon (High)` → `Gemini 4 Carbon (High)` in a fresh read-only context) whenever Claude quota is exhausted.
- **On-Demand Specialists** (`* Product`, `* Release`): `Gemini 4 Neon (High)` / `Orchestrator (Neon)` for Product; `Gemini 4 Hydrogen (Medium/High)` for Release forensics.
