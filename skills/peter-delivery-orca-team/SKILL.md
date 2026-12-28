---
name: peter-delivery-orca-team
description: Flat, high-velocity multi-agent and Orca group collaboration protocol. Enforces single-agent-first escalation, native subagent preference, max handoff depth <= 2 without buck-passing, strict implementer/reviewer separation with cross-family models, materialized handoff manuals, anti-approval-trap autonomy, role-to-model routing, token/context cost optimization, Notion-backed LLM Wiki memory (`ntn` / `llm-wiki`), and outer Google RSI control + AGY internal RSI trigger + 6-pillar eval (`rsi-eval`).
---

# Flat Multi-Agent & Orca Group Collaboration

Use this skill alongside `peter-delivery` (`SKILL.md`) and `peter-delivery-orca` (`skills/peter-delivery-orca/SKILL.md`) whenever designing, updating, or running an Orca group, multi-bot team, or multi-worker fan-out. Root `peter-delivery` gates remain binding.

## 1. Why This Protocol Exists (Empirical & Operational Grounding)

Multi-agent groups often move slower and produce worse code than a single strong agent:
- **Sequential fragmentation penalty:** Google DeepMind's agent-scaling research shows fragmenting sequential coding across multiple contexts degrades performance by 39–70% and hits capability-saturation once frontier single agents solve baseline steps reliably; independent peer loops amplify errors up to 17.2x vs. ~4.4x under centralized gating.
- **MAST failure modes (UC Berkeley):** Over 40% of multi-agent failures stem from ambiguous specs/roles and deadlocked handoffs; the rest come from inter-agent context drift and sycophantic self-validation without real execution checks.
- **Context engineering (Cognition & Anthropic):** Linear single-threaded execution beats chatty swarms on tightly coupled writes; subagents win on breadth-first discovery when used as isolated context compressors returning concise summaries; JSON state schemas prevent silent drift better than unstructured prose.
- **Observed Orca scars:** 6-hop relay chains (`Leader -> Delivery -> Worker -> Delivery -> Leader -> QA -> QA Worker -> Leader`), boilerplate `Never: Change anything until my owner says I can` approval traps, 30–48 worker sprawl on one epic, `[FYI Standby]` noise, and hourly maintenance crons emitting empty status chatter.

## 2. Decision Gate 0 — Single-Agent First (4-Tier Execution Ladder)

Always choose the **lowest** tier that fits the task. Escalate only when a concrete concurrency or isolation boundary demands it.

| Tier | Topology | Default For | Rule |
| --- | --- | --- | --- |
| **Tier 0** | **Solo Agent + 1 Independent Cross-Family Diff Review** | >70% of coding work: single-repo bugs, refactors, sequential features, unclear repros, tightly coupled state | One DRI owns research → Gate 1 note → code → local tests → Draft PR, then gets 1 read-only independent review before merge. **Never activate a multi-bot group.** |
| **Tier 1** | **Single Lead + Native Subagents** | Broad codebase search, multi-file root-cause lookup, log/CI triage, PRD cross-checks, multi-lens read-only review | Preferred over spawning Orca bots/workers whenever the harness supports native subagents (`Antigravity: invoke_subagent` / `run_workflow`; `Claude Code: Agent` / `.claude/agents`; `Codex: spawn_agent`). Return summaries, never raw logs. |
| **Tier 2** | **Flat 2-Hop Orca Workers** (`Leader/DRI → Worker` + `Reviewer`) | Strictly disjoint parallel write lanes (separate Git worktrees, max 2–3 active), cross-repo work, cross-family harness isolation, or remote hosts (`--on <server>`) | Max depth = 1 hop from Leader to Worker. No middle-manager relay bot. |
| **Tier 3** | **Flat Cross-Functional Group Squad** | Rare genuine concurrent multi-discipline streams (e.g., FE + BE + Engine + real-product E2E QA, or multi-discipline Video Studio production) | Max depth <= 2. Peers exchange materialized handoff manuals directly; Leader integrates and holds the final gate. |

**Explicit Anti-Triggers (Do NOT activate a Group):**
- Single-repo sequential bug fix, refactor, or small/medium feature.
- Unclear bug not yet localized (one investigator with native subagents must isolate root cause first).
- < 1 day single-owner change, or merely wanting `Product` / `Release` bots to "check in".

## 3. Max-Flat Topology & Anti-Buck-Passing (DRI Contract)

- **Max handoff depth <= 2:** `Owner -> Leader (DRI) -> Executor / Reviewer`. Ban multi-hop relay chains (`Leader -> Delivery Bot -> Worker -> Delivery Bot -> Leader -> QA Bot -> QA Worker -> Leader -> Release`).
- **Minimum viable coding group = 2 active roles:**
  1. **Leader / Delivery DRI:** Scopes, runs Tier 0/1 directly or dispatches isolated Tier 2 workers, integrates PRs, deletes finished worktrees immediately, and closes the tracker item.
  2. **Independent Reviewer / QA:** Fresh read-only context on a different model family; performs adversarial diff review and real-product QA (Computer Use / Chrome DevTools).
- **On-demand specialists only:** `Product` (PRD via `prd-writer`) and `Release` (AWS/Cloudflare/prod deploy & forensics) are **bypassed by default** on routine tickets. Invoke only when their exact boundary triggers.
- **Single DRI & Default-Own Rule:** Exactly one named DRI owns a ticket at any instant. Resolve in-authority friction yourself (lint, rebase, missing unit test, worktree cleanup, closing your own sub-item) — never bounce clerical chores back to another bot.
- **No sub-item sprawl or empty chatter:** 1 deliverable = 1 Leader Orca Item. Ban `[FYI Standby]` broadcasts, "please close sub-item" hops, and "please delete my worktree" handoffs.

## 4. Hard Separation: Implementer ≠ Reviewer

- **Never self-certify:** The session or agent that authored code NEVER runs its final acceptance review. Self-checks are preflight hygiene only.
- **Fresh, read-only, cross-family review:** Reviewer runs in an isolated read-only context (no edit permissions on the feature branch) using a different model family whenever available (`Gemini <-> Claude <-> Codex`).
- **Multi-lens native subagents for big/risky diffs:** Reviewer fans out read-only subagents across 3 lenses — (1) Correctness, Edge Cases & Runtime Reality (hardware/format per-axis limits, heterogeneous head-of-line blocking, serial stage barriers, non-deterministic crypto/GPU assumptions, multi-trigger idempotency, guest-only state closure), (2) Security, Permissions, Quality-Parity & Data Loss (never silently shed user-facing quality for ops backpressure; explicit `purpose` with safe default), (3) Regression & Test Coverage — and synthesizes one prioritized `P0 / P1 / P2` verdict.
- **Direct Author <-> Reviewer Fix Loop:** On `CHANGES_REQUESTED`, Reviewer writes minimal repro + `file:line` into `HANDOFF.md` / `state.json` and sends directly to the Author (bypassing Leader relay). Follow-ups inspect **delta diff only**, capped at 2 rounds before Leader intervenes on root-cause divergence.
- **IcestoneTech QA Guard Video Exit Bar (2026-12-24):** For user-visible work, QA exercises all acceptance & edge cases on the real running product/device and delivers **playable test video(s)** (`.mp4`/`.webm`, Git-ignored QA dir + case timestamps) paired with SHA-bound trustworthy evidence (`0` console/hydration/page errors, exact SHA, CI, test/mutation counts, Gate 9 gaps).

## 5. Anti-Approval-Trap Protocol (Autonomy by Default)

- **Authorized once = run to gate:** Once Peter authorizes a task, issue, or sprint, proceed autonomously through investigation, Gate 1 design note, implementation, local tests, normal branch push, Draft PR, CI, cross-family review, P0/P1 fixes, real-device multi-case QA video + trustworthy evidence, reversible DEV deploy, authorized non-`main` integration-branch merge (`develop` where repo policy permits), Jira/Meegle updates, and post-close worktree cleanup. For reviewer-gated repos (e.g. `JerryYang666/*`), the final delivery package to Peter is **playable test video(s) + trustworthy evidence + reviewer-ready `OPEN` PR + pasteable English Lark message**.
- **Ban internal bot-to-bot formal sign-offs:** Never stall waiting for a bot to "approve Stage B/C" or "green-light the next step". A passing deterministic gate (green checks + exact-head CI + independent 0 P0/P1 review) is the automatic trigger to advance.
- **Narrow Red-Line List ONLY** (the ONLY actions requiring Peter's explicit yes):
  1. Production deployment or production data/schema mutation.
  2. IAM, AWS account config, permissions, or secret rotation.
  3. **Iron Rule: NEVER self-merge or push directly to protected `main`** (never call `gh pr merge` into `main` without standalone explicit Owner approval, and never on `JerryYang666/*`).
  4. Force-push (`--force`) or destructive Git history rewrite.
  5. Unbudgeted paid infrastructure/API spend or irreversible external public publish.
- **Delete paralysis boilerplate:** Active delivery bots MUST NOT keep `Never: Change anything ... until my owner says I can` in `SOUL.md`; replace it with the Narrow Red-Line List above.

## 6. Native Subagents vs. Orca Workers vs. Orca Bots

| Mechanism | Use When | Isolation & Cost |
| --- | --- | --- |
| **Native Subagents** (`invoke_subagent`, `run_workflow`, `Agent`, `spawn_agent`) | In-workspace search, root-cause tracing, log/CI triage, PRD cross-checks, parallel multi-lens read-only code review | Fast, lightweight, no extra Git worktree; shares host, returns concise compressed summary |
| **Orca Workers** (`orca orchestration worker-start`) | Parallel code writes on disjoint files/modules, cross-family isolated implementation/review, remote host execution (`--on <server>`) | Isolated Git worktree & process; event-driven `worker_done` wake; cap at 2–3 active write lanes |
| **Orca Bots** (`orca orchestration send --to bot:...`) | Persistent cross-functional authority boundary (`Independent QA`, `Product` PRD, `Release` prod/infra, domain creative specialist) | Persistent identity & memory; max depth <= 2; never use as a human-style chat relay |

## 7. Materialized Handoff Manual (Anti-Bloat & Anti-Amnesia)

Never pass work across agents via memory or pasted chat transcripts. Every non-trivial handoff writes/updates **in place**:
- `<worktree>/.work/handoffs/<task-slug>/HANDOFF.md` (**hard cap <= 120 lines**) — 7 required sections: Binding & Ownership (including evidence-based `Progress: ~<n>%`), Goal & Binary Oracle, Locked Decisions & Non-Goals, Changed Surface, SHA-Bound Verification, Open Gaps/Findings, Single Next Action.
- `<worktree>/.work/handoffs/<task-slug>/state.json` — machine-checked acceptance criteria (`status` defaults to `"UNVERIFIED"` until command evidence proves `"PASS"`/`"FAIL"`), required `progress_pct` (`0..100`, `100` only after full acceptance + closure), and structured P0/P1 findings. Ensure `.work/` is git-ignored.
- **Cross-host fallback:** When the receiver cannot read the local worktree path, send the compact `HANDOFF.md` + `state.json` via `--body-file` or a PR/repo-linked artifact.
- **Short wire pointers:** `orchestration send`, `worker-start --spec`, and `worker_done` carry ONLY a **5–8 line executive pointer** (`task_id`, `head_sha`, `verdict`, `PROGRESS: ~<n>%`, `handoff_path`, `next_action`).
- **Transparent live mirrors (Plan A + Thin Notion CLI):** Mirror `HANDOFF.md` on key stage transitions via [`../../scripts/mirror-handoff.py`](../../scripts/mirror-handoff.py) (`~/.local/bin/mirror-handoff`) to the owning **Orca Item** (`--orca-item`) and/or ONE in-place **pinned GitHub PR comment** (`--pr`, marker `<!-- orca-handoff:<slug> -->`). Use Notion's official **`ntn` CLI** (zero MCP schema bloat; [`../../scripts/notion-cli.py`](../../scripts/notion-cli.py) REST fallback) instead of Notion MCP for `团队与规则` and optional milestone archives.

Templates: [`references/handoff-manual-template.md`](references/handoff-manual-template.md).

## 8. Role-to-Model Routing & Group Hygiene

- **Match model tier to role:** Tier S reasoning/orchestrator for **Leader**; Tier A fast strong coder for **Implementer**; Tier S **cross-family** model for **Independent Reviewer/QA**; Tier B light/fast (`flash`/`flash_lite`/`haiku`/`carbon-low`) for **Native Subagents**.
- **Discover live IDs first:** Run `orca agent installed` and `orca agent models --agent <id>` before setting `--model`; in Orca CLI, `--effort` always requires `--model`. See [`references/model-routing.md`](references/model-routing.md) and [`references/group-soul-blueprint.md`](references/group-soul-blueprint.md).
- **Claude quota fallback (same-tier Antigravity):** When Claude models (`claude-opus-5-5` / `claude-sonnet-5-5`) hit quota limits, immediately switch to an equivalent-tier Antigravity Gemini model (`claude-opus-5-5 high` → `gemini-4-neon high` → `gemini-4-carbon high`; `claude-sonnet-5-5 high` → `gemini-4-hydrogen high` → `gemini-4-carbon high`) — never stall waiting for reset or downgrade tier; for QA, use a fresh zero-history read-only session and flag the single-family fallback under Gate 9 `Unverified`.
- **Group hygiene & mandatory progress percentages:** Cap concurrent write workers at 2–3 per objective (slice epics vertically rather than spawning 30–48 workers under one item). Silence empty hourly maintenance checks — alert Peter only on material gate transitions, failed checks, or real stalls (>4h with no progress). **Whenever reporting progress or a milestone (to Peter, on an Orca Item, or in a team handoff), ALWAYS include an evidence-based completion percentage** (`~<n>%` + basis & remaining gap, or `k/N accepted (pct%)`; `100%` reserved strictly for full user-visible acceptance + tracker closure). Token-austerity rules ban empty `ack` chatter, never progress percentages.

## 9. Token Economy & Context Austerity

Prevent the **7×–15× multi-agent token multiplier** without lowering verification quality:
- **Inline small work:** Run 1–3 targeted file reads, quick `rg`, or CLI checks inline in the warm cached session; spawn Tier B native subagents only when exploration/logs exceed ~300 lines or for multi-lens review.
- **Protect prompt caches & slim surfaces:** Keep `SOUL.md <= 30 lines` and `MEMORY.md` 1-line/fact without volatile metadata; prefer CLI tools (`gh`, `orca`, `git`, `jq`) over bloated MCPs; load skill references progressively.
- **Right-size effort & script I/O:** Match model tier/effort to task complexity (`flash`/`low`/`medium` for mechanical steps; Tier S `high` only for architecture/review); use scripts (`rg`/`jq`/`python3`) + bounded line reads (`<= 150` lines) instead of dumping whole files/logs.
- **Reuse & stop early:** Reuse SHA-bound green checks, review delta diffs only, stop after 2 failed attempts on the same sub-goal, and ban `[FYI Standby]` / ack chatter. Full playbook: [`references/token-optimization.md`](references/token-optimization.md).

## 10. Compounding Bot Memory — Notion LLM Wiki (`ntn` + `llm-wiki`)

Keep local `MEMORY.md` as a slim `<= 20`-line pointer cache and store durable cross-session knowledge in **Notion `Bot LLM Wiki`** (`42f84fec-0de0-8181-a385-f5016ffc4af3`) via official `ntn` + [`../../scripts/llm-wiki.py`](../../scripts/llm-wiki.py) (`~/.local/bin/llm-wiki`), never Notion MCP:
- **4-Tier Hierarchy:** Hot `.work/handoffs/` (worktree-scoped) → Fast `MEMORY.md` pointers → Compiled Notion LLM Wiki (shared per group or standalone bot) → Immutable Raw Sources (Git/PR/Jira/Items).
- **Query (Progressive):** Read your Space `Index` (`llm-wiki read <SPACE_ID>`) first, then open **1–3** relevant pages; compound valuable syntheses back into the Wiki.
- **Ingest (Compile In Place):** At milestones/closures, update affected Wiki pages + `Index` + `Log` via `llm-wiki upsert --index-page <SPACE_ID> --log-page <LOG_ID>` (mark superseded rules; zero raw log dumps or secrets).
- **Lint:** Leader DRIs / standalone bots run `llm-wiki lint <SPACE_ID>` periodically to resolve orphan pages, broken IDs, and contradictions. Directory & commands: [`references/llm-wiki.md`](references/llm-wiki.md).

## 11. Self-Evolution — Outer Google RSI Control, AGY Trigger & 6-Pillar Eval (`rsi-eval`)

Run continuous, evidence-gated evolution across bots and teams without loosening safety boundaries (`scripts/rsi-eval.py` → `~/.local/bin/rsi-eval`; Global RSI Hub `43084fec-0de0-81be-a4f3-e6c78e9e3670`; full guide: [`references/rsi-evolution.md`](references/rsi-evolution.md)):
- **Google 4-Pillar Harness RSI:** *Harness²* (`Propose → Probe → Compose`), *RRSI* (`<= 3` localized edits/cycle + `flash` Critic/Pruner + deterministic rollback), *Dream-RSI* (0-token offline replay over `orchestration.db`, `agent-session-domain.db`, and `transcript.jsonl`), and *CRSI / SIM* (Notion Self-Improvement Memory via `ntn`).
- **Outer Control + AGY Internal RSI Trigger:** `rsi-eval trigger --runtime auto` detects Antigravity (`ANTIGRAVITY_AGENT=1`, `bot.json` `agent == "antigravity"`) and emits `<AGY_RSI_TRIGGER>` — invoking `/learn` + `/boost` in interactive turns or read-only `flash` Critic & Pruner `invoke_subagent` + effort right-sizing in unattended Orca turns (non-AGY runtimes use `<OUTER_RSI_TRIGGER>` + cross-family review). Never disturb `SOUL.md` Red Lines, `bot.json`/`AGENTS.md`/`CLAUDE.md`, or `orca-status` hooks.
- **6-Pillar Dual-Floor Eval & Elite Gate:** Score **Correctness & Grounding (25%, floor >= 80)**, **Controllability (20%, floor >= 80 & 0 hard gates)**, **Trajectory & Tool Use (15%)**, **Efficiency (15%)**, **Token Economy (15%)**, and **RSI Generalization (10%)** (`S-Tier >= 90` & dual floors `>= 90`; `A-Tier >= 80` & dual floors `>= 80`). Adopt edits ONLY when `rsi-eval compare` exits `0` (`ADOPT`), then materialize hypotheses, deltas, and rollback pins into your Space's `RSI · 评测基线与自进化台账 (SIM)` via `rsi-eval sim-log`.

## 12. Rex Multi-Host War Room & Token-Austerity Terminal Execution

Run long-lived remote commands, dev servers, and heavy build/test lanes inside **Rex** (`rex -S <host>`) instead of streaming raw logs into agent context (`references/rex-war-room.md`):
- **Standard War Room Naming:** **Session** = `<project>-item-<n>` or `<project>-<slug>`; **Window** = host/phase (`local`, `peterubuntu`, `icestone-ubuntu`, `m1`, `impl`, `qa`); **Block (`--label`)** = `dev-server` | `build-test` | `qa` | `logs` | `agent`.
- **Token-Austerity Chain (`run` → `wait` → fail-only `capture`):** Launch with `rex run -s <session> --label <block> --focus=false --keep-open -- <cmd>`, block cleanly with `rex wait -s <session> <block> --json`, and **only on non-zero exit** pull bounded tail lines with `rex capture -s <session> -b <block> --trim | tail -n 120` (never dump passing full logs).
- **Program Status Protocol (OSC 7501):** Emit `ESC ] 7501 ; state=<state>:app=<app>:msg=<base64> ESC \` so unfocused tabs/sessions surface `working` (`working`), `waiting on you` (`blocked` + `kind=permission|question|auth`), `finished` (`done`), or `failed` (`error`).
- **Agent Skill & Session Restore:** Keep `rex skill setup` current across `claude`/`codex`/`opencode` (`~/.claude/skills/rex`, `~/.agents/skills/rex`). Use persistent host sessions (`rex -S <host>`) so client disconnects restore full scrollback and layouts seamlessly.
