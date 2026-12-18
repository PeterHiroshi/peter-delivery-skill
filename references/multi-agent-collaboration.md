# Several agents on one repo (Forge, Codex, Claude Code)

Load when more than one agent works the same repo for Peter: Forge (the Grok Bot
teammate, which reaches Peter's Mac remotely and can launch cloud agents), the
local Codex (desktop app or `codex` CLI), and Claude Code. Standing instruction,
Peter 2026-10-25.

## C1. peter-delivery is every agent's default contract

Every agent works under this skill on every coding task, whether or not Peter
names it. Peter should never have to say "use peter-delivery" again.

## C2. One branch and one worktree have one owner

- Before you create or touch a worktree, read the coordination file. It lives in
  the repo's worktree base (for example `.worktrees/COORDINATION.md` or
  `.work/worktrees/COORDINATION.md`), and that directory must be git-ignored.
  Then claim the work with one row: agent, ticket, branch, worktree path, state,
  and last update (with a timezone).
- Never commit, check out, rebase, reset, or clean in a worktree another agent
  owns, and never push to its branch. Release your row when the PR merges or the
  work is dropped.
- Measure whether a worktree is in use before claiming it. Check
  `git worktree list`, the last commit time, `git status`, and the `cwd` of
  recent Codex sessions in `~/.codex/sessions/`. A dirty tree, or a session there
  in the last 24h, means it is taken. Ask Peter. Do not assume it is abandoned
  (failure mode 2).
- A cloud agent pushes to its remote branch. Never check that branch out in a
  local worktree while the cloud agent is still running.

## C3. Hand-offs go through artifacts, not memory

**Peter, 2026-11-10, novmuser-ai-x-team:** Forge and Forge-mini must each
implement actual work and cross-review; one implementation owner per ticket.
At investigation or implementation start, move Jira to In Progress and read it
back for all issue types. Record owner, scope, acceptance, branch and worktree.
Serialize overlapping changes. After independent Codex review, unit/integration
tests and CI pass with no open P0/P1, rebase-merge develop pinned to the reviewed
HEAD and advance DEV without per-ticket approval. Never substitute local green
for CI or merge for deployment. Preserve review dependencies until checks finish.
Prod/IAM/main/force-push boundaries remain. Peter's specified NOVM-354/401
takeover supersedes old Linc ownership notes only for those tickets; #259 remains
untouched and #257 parked.

Hand work over through the coordination row, the design doc and ledger in the
repo, and the PR. Never rely on another agent's chat history. A hand-off states
what is verified and what is not (gates 2 and 9), per check.

**Scar (2026-10-24/25, novmuser-ai-x-frontend PR #4).** A cloud agent reported
"typecheck, lint, test, build all green". The repo's own
`scripts/owner-dispatch` gate was not in that list, and CI went red on it. The
agent relaying a report checks it against the repo's CI job list. "All checks"
means the checks CI runs, not the ones the reporter remembered.

## C4. The author does not certify its own diff

The agent that wrote a change does not run the adversarial review on it. The
other agent does: `codex exec review --base <base>` from the worktree, or a
scoped `codex exec` per area when the diff is large. If the review cannot be
obtained (quota, timeout), report it as ⚠️ not obtained. Never report it as
done (see the moodio-agent note).

Do not wait to be asked. Before requesting or performing a merge, run the
independent Codex review (`codex exec review --base <base>`, or `--commit <sha>`)
on every PR or diff. Record the findings and what happened to each one (fixed in
which commit, or declined and why) in a PR comment. A PR with no recorded Codex
review is not ready to merge.

## C5. Approvals belong to one repo

Each repo's `AGENTS.md` and its project note decide who approves pushes and
merges. A standing approval in one repo does not carry over to another (for
example, novmuser-ai-x allows feature-branch pushes, but math_ai needs Linc to
approve every merge to develop). Ask once per repo.

## C6. Lessons come back here, from any agent

Whichever agent learns a lesson writes it back here under rule 32.

Peter's 2026-11-10 instruction also requires merging durable lessons into the
relevant Notion active rule or delivery page with provenance. At task start, read
the skill, repo AGENTS.md, accepted team notes, Notion team index and the relevant
active rule/delivery page, and apply the lessons without waiting for a reminder.
Current Notion rule source:
https://app.notion.com/p/41284fec0de08140a1a8de6326fc4eda

Run `git pull --rebase` first, because more than one agent edits this repo. Commit
by pathspec and push to `PeterHiroshi/peter-delivery-skill`.
`~/.codex/skills/peter-delivery` is a separate, non-git copy that drifts.
Refresh it from this repo only with Peter's OK, because it may hold edits made
by Codex.

## C7. Language

Chat with Peter is in Chinese. Repo artifacts are in English. The coordination
file is in English, so every agent parses it the same way.

## C8. Single-agent first & native subagents before multi-bot fan-out

Full team playbook: [`../skills/peter-delivery-orca-team/SKILL.md`](../skills/peter-delivery-orca-team/SKILL.md).

- Do not activate a multi-bot group or parallel write workers for single-repo
  sequential coding, small/medium features, or unlocalized bugs. Fragmenting a
  sequential chain across contexts degrades quality and burns wall-clock time.
- Whenever the active harness supports native subagents (`Antigravity: invoke_subagent` /
  `run_workflow`, `Claude Code: Agent`, `Codex: spawn_agent`), use them for
  in-workspace exploration, root-cause tracing, log triage, and multi-lens
  read-only code reviews instead of spawning extra Orca bots or worktrees.
- Escalate to parallel Orca write workers (capped at 2–3 concurrent lanes) only
  for genuinely disjoint files/modules, separate repositories, or remote hosts.

## C9. Max-flat topology, DRI ownership & anti-approval-trap

- **Max handoff depth <= 2:** `Owner -> Leader (DRI) -> Executor / Reviewer`.
  Ban multi-hop relay chains, `[FYI Standby]` broadcasts, and clerical ping-pong
  ("please close sub-item" or "please delete my worktree" — the owner does it).
- **Two default active roles per coding group:** Leader/Delivery DRI and
  Independent Reviewer/QA. `Product` and `Release` bots engage on-demand only
  when PRD scoping or prod/infra boundaries actually trigger.
- **No internal approval traps:** Once Peter authorizes a task or sprint,
  advance through implementation, Draft PR, CI, cross-family review, P0/P1
  fixes, and reversible DEV checks on deterministic gate passes. Ask Peter ONLY
  for the Narrow Red-Line List (prod/data mutations, IAM/secrets, protected
  `main` merge when policy requires human merge, force-push, unbudgeted spend).

## C10. Materialized handoff manuals & concise wire pointers

- Every cross-agent handoff writes/updates `<worktree>/.work/handoffs/<task-slug>/HANDOFF.md`
  (<= 120 lines) and `state.json` (criteria start `"UNVERIFIED"` until proven by
  SHA-bound evidence; see [`../skills/peter-delivery-orca-team/references/handoff-manual-template.md`](../skills/peter-delivery-orca-team/references/handoff-manual-template.md)),
  and mirrors key transitions to the Orca Item / pinned PR comment via
  `scripts/mirror-handoff.py` (using official `ntn` CLI with `scripts/notion-cli.py` fallback instead of Notion MCP).
- Inter-agent wire messages carry only a 5–8 line executive pointer (`task_id`,
  `head_sha`, `verdict`, `PROGRESS: ~<n>%`, `handoff_path`, `next_action`). Never dump raw logs or
  full chat transcripts onto the wire.

## C11. Role-to-model routing & mandatory cross-family review

- Always discover live IDs with `orca agent models --agent <id>`. Route Leader
  to Tier S orchestrator/reasoning, Implementer to Tier A strong coder, Native
  Subagents to Tier B fast/light (`flash`/`haiku`), and Independent Reviewer/QA
  to a Tier S **cross-family** model (`Gemini <-> Claude <-> Codex`).
- **Claude quota fallback (same-tier Antigravity):** When `claude-opus-5-5` or
  `claude-sonnet-5-5` hits quota limits, immediately switch to an
  equivalent-tier Antigravity Gemini model (`claude-opus-5-5 high` ->
  `gemini-4-neon high` -> `gemini-4-carbon high`; `claude-sonnet-5-5 high` ->
  `gemini-4-hydrogen high` -> `gemini-4-carbon high`) rather than waiting for a
  quota reset or downgrading tier; for QA, keep a fresh zero-history read-only
  context and disclose the single-family fallback under Gate 9 `Unverified`.
- Reviewer runs read-only with fresh context and sends minimal P0/P1 repros
  directly back to the Author (delta-diff re-review, max 2 rounds before Leader
  intervenes). See [`../skills/peter-delivery-orca-team/references/model-routing.md`](../skills/peter-delivery-orca-team/references/model-routing.md).

## C12. Token economy & context austerity

Full playbook: [`../skills/peter-delivery-orca-team/references/token-optimization.md`](../skills/peter-delivery-orca-team/references/token-optimization.md).

- **Inline vs. subagent break-even:** Execute 1–3 targeted file reads, quick `rg`, or CLI lookups inline in the warm cached session; spawn a Tier B subagent only when raw exploration/logs exceed ~300 lines or for multi-lens read-only pre-reviews.
- **Cache-friendly standing files:** Keep `SOUL.md <= 30 lines` and `MEMORY.md` 1-line/fact with no volatile timestamps/counters at the top; batch independent read calls and reset stale sessions on topic pivots.
- **MCP & reference diet:** Prefer lean CLIs (`gh`, `orca`, `git`, `jq`, `codex exec`) over bloated MCP servers; restrict subagent tool allowlists; load only the needed skill reference section on demand.
- **Right-size effort & script I/O:** Avoid inheriting Tier S + `high` on mechanical discovery or formatting; filter big files/logs via scripts (`rg`/`jq`/`python3`) and bounded line reads instead of raw dumps.
- **Evidence reuse & 2-strike stop:** Reuse SHA-bound green suites and review delta diffs only; after 2 failed attempts on the same sub-goal, stop retrying and switch evidence route or escalate.
- **Zero idle chatter:** Keep `HANDOFF.md <= 120 lines`, Orca wire pointers 5–8 lines, and maintenance checks `NO_REPLY` when idle; ban `[FYI Standby]` broadcasts and ack replies.

## C13. Compounding bot memory (Notion LLM Wiki via `ntn`)

Full protocol & live directory: [`../skills/peter-delivery-orca-team/references/llm-wiki.md`](../skills/peter-delivery-orca-team/references/llm-wiki.md).

- Keep local `MEMORY.md` as a slim `<= 20`-line pointer cache (`Index` / `Log` IDs + hard rules) and compile durable cross-session knowledge in **Notion `Bot LLM Wiki`** (`42f84fec-0de0-8181-a385-f5016ffc4af3`) using official `ntn` + [`../scripts/llm-wiki.py`](../scripts/llm-wiki.py) (`~/.local/bin/llm-wiki`), never Notion MCP.
- **Query:** Read Space `Index` first (`llm-wiki read <SPACE_ID>`), then open **1–3** relevant topic pages on demand.
- **Ingest & Lint:** Compile durable outcomes/decisions in place at milestones via `llm-wiki upsert --index-page <SPACE_ID> --log-page <LOG_ID>` (zero raw logs or secrets), and run `llm-wiki lint <SPACE_ID>` periodically (silent when clean).

## C14. Outer Google RSI control, AGY trigger & 6-pillar eval (`rsi-eval`)

Full protocol & scoring rubric: [`../skills/peter-delivery-orca-team/references/rsi-evolution.md`](../skills/peter-delivery-orca-team/references/rsi-evolution.md).

- **Outer RRSI + Dream-RSI:** Run `~/.local/bin/rsi-eval audit` offline across `SOUL.md`, `MEMORY.md`, `orchestration.db`, `agent-session-domain.db`, and AGY `transcript.jsonl`; cap harness edits at `<= 3` per cycle (`flash` Critic & Pruner pass) and promote ONLY when `rsi-eval compare` exits `0` (`ADOPT`: 0 hard-gate violations, dual floors `Correctness >= 80` & `Controllability >= 80` preserved, Composite up or bytes pruned).
- **AGY Internal RSI Trigger Bridge:** `rsi-eval trigger --runtime auto` emits `<AGY_RSI_TRIGGER>` on Antigravity (driving `/learn`, `/boost`, `flash` Critic/Pruner, and effort right-sizing) or `<OUTER_RSI_TRIGGER>` on Codex/Claude (with cross-family review), while keeping Red Lines, `bot.json`/`AGENTS.md`/`CLAUDE.md`, and `orca-status` hooks immutable.
- **Notion SIM Materialization:** Log hypotheses, surface diffs, score deltas, and rollback pins via `~/.local/bin/rsi-eval sim-log` to each Space's SIM page and Global RSI Hub `43084fec-0de0-81be-a4f3-e6c78e9e3670` (zero Notion MCP, zero secrets).
