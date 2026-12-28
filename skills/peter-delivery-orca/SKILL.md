---
name: peter-delivery-orca
description: Run Peter's delivery contract through Orca worktrees and supervised workers across Codex, Antigravity, and Claude, with independent cross-agent review. Use when a delivery task uses Orca sessions or Peter asks to optimize Orca coordination; not for worktree setup alone.
---

# Peter delivery on Orca

This is an adapter, not a second delivery policy. First read the installed root
`SKILL.md` (`~/.gemini/config/skills/peter-delivery/SKILL.md`,
`~/.codex/skills/peter-delivery/SKILL.md`, `~/.claude/skills/peter-delivery/SKILL.md`,
or the source checkout's root `SKILL.md`) and relevant references. Whenever
coordinating Orca groups, multi-bot teams, or multi-worker fan-out, also load
`peter-delivery-orca-team` (`../peter-delivery-orca-team/SKILL.md` /
`skills/peter-delivery-orca-team/SKILL.md`). When the active session runs in
Antigravity (`ANTIGRAVITY_AGENT=1`), also load `/peter-delivery-antigravity`.
Root scope, authorization, QA, review, CI, Jira, merge and DEV gates remain
authoritative. User instructions take precedence. For mechanical worktree setup
alone, use `/peter-delivery-append-worktree` (Antigravity),
`$peter-delivery-append-worktree` (Codex), `/peter-delivery:append-worktree`
(Claude), or `scripts/append-worktree.sh`.

## Start from the outcome

1. State the user-visible acceptance result and the deadline. Read only the
   current, assigned Sprint issues and their comments when that is the scope.
   Give every issue one owner and one next action. Keep a short scoreboard of
   accepted, in progress and blocked outcomes; PRs and dispatched workers are
   evidence, not completed outcomes.
2. Make the smallest executable dependency graph. Dispatch distinct deliverables
   in owned worktrees: implementation, independent adversarial review, actual
   product acceptance. Give each worker its exact input SHA/configuration, one
   acceptance oracle, evidence location, dependency, and stop condition. Start
   only workers that can act now. Serialize shared branches, migrations, paid
   budgets and the DEV release lane. Do not spawn a worker to poll CI or merely
   forward messages.
   Before parallel work crosses repositories, freeze the producer/consumer
   identity and scope in one example that both owners can validate. Include
   whether an anchor names saved content or an unadopted candidate, the exact
   version and operation, and who may apply a choice. A field-name match is not
   enough; stop the combined acceptance claim when these meanings differ.
3. Prefer one focused implementation and one reviewer per independent change.
   Review the actual diff. Reuse exact-tree evidence; review only changed code
   after a follow-up. Run checks that observe the risk. Do not repeat a full
   suite because a different worker already ran it at the same immutable tree.
   When a parallel PR merges and advances `develop`, its sibling owner integrates
   that exact base normally, then rebinds focused checks, delta review and CI to
   the resulting head. Earlier CI proves only the earlier base.

## Flat team, single-agent first & native subagents

Full team protocol lives in [`../peter-delivery-orca-team/SKILL.md`](../peter-delivery-orca-team/SKILL.md).
Apply these defaults on every Orca delivery and group run:

- **4-tier escalation ladder (lowest tier wins):**
  - *Tier 0 — Solo Agent + 1 Cross-Family Review* (default for single-repo bugs, refactors, sequential features, unclear repros): one DRI executes end-to-end and gets one read-only independent diff review. Never wake a multi-bot group.
  - *Tier 1 — Single Lead + Native Subagents* (preferred over extra Orca bots/workers): use native subagents (`invoke_subagent` / `run_workflow` in Antigravity, `Agent` / `.claude/agents` in Claude Code, `spawn_agent` in Codex) for codebase exploration, log triage, PRD checks, and multi-lens read-only pre-reviews; return compressed summaries only.
  - *Tier 2 — Flat 2-Hop Orca Workers*: use `orca orchestration worker-start` only for strictly disjoint parallel write lanes (cap 2–3 active), cross-repo isolation, or remote servers (`--on <server>`). Max hop depth = 1 from Leader to Worker.
  - *Tier 3 — Flat Cross-Functional Group Squad*: rare concurrent multi-discipline work only; max depth <= 2, direct peer artifact handoffs, zero middleman relays.
- **No relay chains, empty chatter, or approval traps:** Keep coding groups to 2 default active roles (Leader/Delivery DRI + Independent QA); invoke `Product` and `Release` on-demand only. Ban `[FYI Standby]` broadcasts, internal bot-to-bot formal sign-offs, and post-close "please delete worktree / close sub-item" hops (the DRI cleans immediately). Keep hourly maintenance checks silent unless state changes or work stalls > 4h.
- **Direct Author <-> Reviewer loop via materialized handoffs:** Write `<worktree>/.work/handoffs/<task-slug>/HANDOFF.md` (<= 120 lines) + `state.json` (criteria default `"UNVERIFIED"` until proven), mirror milestones to the Orca Item / pinned PR comment via `scripts/mirror-handoff.py` (`~/.local/bin/mirror-handoff`, using official `ntn` CLI with `scripts/notion-cli.py` fallback instead of Notion MCP), and pass a 5–8 line wire pointer. Reviewer sends minimal P0/P1 repro + `file:line` directly back to Author (delta-diff follow-ups, max 2 rounds before Leader intervenes).
- **Role-to-model routing:** Discover live IDs via `orca agent models --agent <id>`. Pair Tier S orchestrator/reasoning for Leader, Tier A fast coder for Implementer, Tier S **cross-family** model (`claude-opus-5-5` <-> `gemini-4-neon` <-> `codex exec review`) for Reviewer/QA, and Tier B `flash`/`haiku` for Native Subagents. On Claude quota limits, immediately switch to equivalent-tier Antigravity (`claude-opus-5-5 high` → `gemini-4-neon high` / `gemini-4-carbon high`; `claude-sonnet-5-5 high` → `gemini-4-hydrogen high` / `gemini-4-carbon high`), keeping fresh zero-history read-only QA isolation and disclosing the single-family fallback under Gate 9. See [`../peter-delivery-orca-team/references/model-routing.md`](../peter-delivery-orca-team/references/model-routing.md).
- **Token economy & context austerity:** Keep `SOUL.md <= 30 lines` and `MEMORY.md` 1-line/fact without volatile prefix data; run 1–3 targeted reads inline (subagents only for >300-line triage/multi-lens review); prefer CLI (`gh`/`orca`/`jq`) over bloated MCPs; right-size model `--effort`; use scripts + bounded reads over raw logs; reuse SHA-bound green checks and delta diffs; ban standby/ack chatter. See [`../peter-delivery-orca-team/references/token-optimization.md`](../peter-delivery-orca-team/references/token-optimization.md).
- **Rex war room & fail-only logs:** Run dev servers and remote host ops (`rex -S <host>`) in persistent Rex panes (OSC 7501 + Session Restore), and finite build/test lanes via `rex run` → `rex wait --json` → fail-only `rex capture --trim | tail -n 120`; never stream passing full logs or poll in a loop. See [`../peter-delivery-orca-team/references/rex-war-room.md`](../peter-delivery-orca-team/references/rex-war-room.md).
- **Compounding LLM Wiki memory (`ntn` + `llm-wiki`):** Keep `MEMORY.md <= 20` lines as a pointer cache to your Notion LLM Wiki Space (`42f84fec-0de0-8181-a385-f5016ffc4af3`); read `Index` first (`~/.local/bin/llm-wiki read <SPACE_ID>`) + 1–3 pages on demand, compile durable lessons/decisions in place at milestones (`llm-wiki upsert`), and keep Spaces lint-clean (`llm-wiki lint`). See [`../peter-delivery-orca-team/references/llm-wiki.md`](../peter-delivery-orca-team/references/llm-wiki.md).
- **Outer Google RSI control & AGY internal trigger (`rsi-eval`):** Run `~/.local/bin/rsi-eval audit|trigger|compare` on milestones or 2-strike friction (triggering AGY `/learn` + `/boost` or `flash` Critic/Pruner), promote only 6-pillar dual-floor gains (`Correctness >= 80` & `Controllability >= 80`, `<= 3` edits/cycle), and materialize Notion SIM ledgers via `rsi-eval sim-log` (Global Hub `43084fec-0de0-81be-a4f3-e6c78e9e3670`). See [`../peter-delivery-orca-team/references/rsi-evolution.md`](../peter-delivery-orca-team/references/rsi-evolution.md).

## Keep the feedback loop short

- **Serial topics and next-task confirmation (Peter, 2026-11-13).** For Peter's
  current Jira queue, keep one active product topic and one implementation
  owner; the coordinator reviews, integrates and accepts that topic. After its
  full goal and Jira Done are verified, proactively select the best next issue
  and explain the reason and acceptance scope. Wait for Peter's confirmation
  before starting it or moving it to In Progress. Continue the already
  authorized active topic without asking again. Before final source freeze,
  reconcile both the issue description and all current scope-changing comments
  against the ledger; do not close from an earlier, smaller ledger.

- **Jira ownership tags (Peter, 2026-11-15).** Use Jira labels as the shared
  reservation source: `owner-peter` for Peter and `owner-orca` for this agent.
  New automatic pickup excludes both labels with
  `(labels IS EMPTY OR labels NOT IN ("owner-peter", "owner-orca"))`; resume only
  the known active issue owned by this run. Preserve existing assignees and
  unrelated labels. Before work, add `owner-orca` using an additive label update
  and read it back. Re-read reservations before work and publication. If Peter
  reserves an active issue, stop duplicate edits and hand off its branch/evidence;
  `owner-peter` takes precedence if both labels appear. Never clear Peter's tag
  to make an issue eligible. A local queue mirrors Jira, not the other way around.

- **Remote freshness (Peter, 2026-11-15).** Refresh relevant remote refs at task
  start, after a long wait or an external merge, and before commit, push, merge
  or deployment. Use `git pull --ff-only` for a clean tracking checkout. The sole
  task writer integrates latest `develop` normally into a feature branch after
  preserving pending edits; the coordinator may fetch without changing files in
  that lane. Record remote SHA and actual DEV consumption separately. Rebind
  delta review and CI if the integrated tree changes; reuse identical-tree evidence.

- **Progress reports always include a percentage (Peter, 2026-11-13 / 2026-12-18).** Applies to **every** active task, Orca Item, team/group report, `HANDOFF.md` / wire pointer, and non-Jira project (Meegle, VideoStudio, Breaker, creative squads), not only Jira tickets. For one deliverable, state estimated end-to-end completion (e.g. `NOVM-72: about 80%` or `GT-R 商业成片：约 65%`) with the verified delta and remaining acceptance gap; explain the basis when first reporting or when it changes (tests, PRs, renders, and CI are evidence, not a completion denominator). For a backlog/multi-slice batch, use accepted deliverables over explicit total (`3/6 accepted, 50%`) and show active-item estimates separately. Reserve `100%` strictly for full user-visible acceptance and tracker closure (Jira/Meegle/Orca Item Done readback). If new evidence reopens work, revise the percentage down and say why.

- Name the product-acceptance owner and the next executable integration step
  when assigning implementation. A default-off seam, Draft PR or merged source
  is a dependency milestone; keep the issue moving through DEV consumption and
  real product acceptance without opening unrelated feature work.
- Before each push, run the cheap deterministic CI preflight that applies to
  the changed surface: generated-file drift when generated files are affected,
  contract/ownership checks when those records change, and a focused
  old-red/new-green regression for a bug fix. For a changed guarded agent path,
  include one ordinary creative control and one adversarial output-channel
  control. A docs-only follow-up can use a mechanical delta check. Let hosted
  exact-head CI cover environment-specific suites; do not repeatedly run a
  full local suite known to fail for an unchanged host limitation.
- Before a DEV rollout, run local integration checks for the changed paths and
  their actual risk boundary. For a cross-service author-visible flow, freeze
  the exact source SHAs and artifacts of the participating services, then
  exercise that flow across those same versions. Include its transport and
  saved-state readback, an ordinary creative control when an agent is involved,
  and old-red/new-green failure control for a bug fix. Use actual built services
  where available; a mocked provider or synthetic source may replace only the
  external call it names. Record environment-only gaps and resolve them with
  reviewed DEV acceptance. Single-repository tests and green CI do not replace
  local integration for a changed cross-service path. For worker, media/compute
  pipeline, or infra changes, also exercise representative heavy and mixed
  workloads on the target hardware/runtime, read back mounted host resources
  and live scaling behavior (`df -h`, active capacity/queue metrics), and run
  any live benchmark with a fresh test ID, isolated cache, and scale-in
  protection so runs cannot contaminate each other or get evicted mid-check.
  Batch reviewed, CI-qualified changes into one rollout per service instead of
  redeploying after each PR.
- A reproducible P0/P1 becomes the current author's next action. Send the
  minimal failing input, visible/storage consequence and exact files to that
  author, fence merge and DEV, then review only the repair delta and rerun the
  exact-head CI. Do not create a second writer on the same worktree or replace
  the fix with another default-off side branch. If a settled Dispatch is reused,
  confirm its terminal owns the worktree before starting any new worker there.
- Count completion by the issue's user-visible oracle and Jira readback. When
  reporting a deadline, show the remaining acceptance gap for each In Progress
  issue; keep a held To Do separate from an unresolved bug. Do not count workers,
  PRs, tests or green publication as closed issues.
- **Review handoff & closure: `@peter.ma` on Jira + Done + worktree cleanup (Peter, 2026-11-19).**
  Sync routine progress/percentages to the Orca workspace board (`orca worktree set`).
  Whenever an issue is ready for Peter to review or accept, deliver the real-device multi-case test video(s) + trustworthy evidence + reviewer-ready `OPEN` PR (plus pasteable English Lark message where org policy requires it; never self-merge into `main`); for Jira-tracked repos, post a Jira comment with a
  native `@peter.ma` mention stating the verified build/evidence and what to check.
  Once verified accepted, transition Jira to `Done` and read it back, then remove the
  local Orca/Git worktree (after landing/pushing commits and releasing finished workers)
  to free disk space. Propagate these rules to child sessions that manage worktrees or sub-tasks.

## Use the installed Orca protocol

Read `orca skills get orca-cli` and `orca skills get orchestration` before using
Orca. For a larger task graph, read the version-matched coordinator-loop guide
through `orca skills get orchestration --reference references/coordinator-loop.md`.
Prefer `orca orchestration worker-start` for supervised tasks and
`orca worktree create` for a full handoff. Record Run, Task, Dispatch, worktree
and branch identifiers at creation; treat a started worker and a queued worker
as different states. Do not infer success from an accepted terminal input.

For `moodio-agent`, copy the same host's main checkout `.env` to the root of
each new worktree as a setup step, before running the app or QA. With native
Orca creation, make this explicit in the worker brief; with `append-worktree.sh`,
verify the copy it already makes. See the
[Moodio worktree instructions](../../references/projects/moodio-agent.md#copy-env-into-new-worktrees).

After dispatch, yield for Orca's event wake. Do not repeatedly call
`orca orchestration check`, poll CI in a loop, or send terminal keystrokes as
task steering. `check` consumes mail and can hide a wake. Use
`orca orchestration send --to dispatch:<id>` for a correction or follow-up.
If startup or delivery is uncertain, inspect that terminal once before retrying;
never create a duplicate worker to resolve silence. A worker's completion must
include its actual outcome, exact evidence, unresolved risk and resource cleanup.
If it exited without `worker_done`, recover the existing dispatch; do not count
an escalation as a finished task.
When `worker-start` fails at `agent-update-prompt`, read that terminal's rendered
screen before acting. If it is only the Codex update menu, choose its skip
option, confirm the agent is idle and no task input ran, then release the failed
Dispatch and retry the **same Task** with `--retry-of`, the same worktree and
agent. Record both Dispatch IDs. Do not start a fresh Task, install an update,
or resend the task to a prompt whose state is unknown. This recovery has twice
prevented a blocked startup from turning into duplicate source work.

## Agent harnesses and product boundaries

- Codex (`--agent codex`), Antigravity (`--agent antigravity`), or Claude
  (`--agent claude`) may implement in its owned Orca worktree; a separate
  reviewer checks the immutable candidate. Keep the review independent of the
  author (cross-family pairing — e.g. Codex author + Antigravity reviewer, or
  Antigravity author + `codex exec review --base <base>` — is preferred). Do not
  silently change model, effort or permission settings when creating sessions;
  note that in `orca`, passing `--effort` requires passing `--model`.
- **Antigravity inside Orca (`ANTIGRAVITY_AGENT=1`):** after `orca orchestration
  worker-start`, yield by ending the Antigravity turn cleanly so Orca's event
  wake delivers completion. Never schedule an Antigravity `schedule` cron/timer
  to run `orca orchestration check` (which consumes Orca mail and hides wakes),
  and keep Gate 1 design docs and `.work/qa/<task>/` evidence inside the owned
  worktree rather than Antigravity's private `brain/<conversation-id>/` folder.
- Use real-device / real-browser multi-case QA (**IcestoneTech QA Guard**, Chrome CDP / Playwright / Computer Use) to experience author-visible behavior in the real product and record **playable test video(s)** (`.mp4`/`.webm`, Git-ignored QA dir + case timestamps + verified non-empty playback) paired with SHA-bound trustworthy evidence (`0` console/hydration/page errors, exact SHA, CI, test/mutation counts).
  In QA, give the product agent a small goal and let it generate and revise;
  avoid writing its screenplay for it. A synthetic fixture proves only its
  stated boundary. Match the fixture's admitted harness and scope to the actual
  UI request before diagnosing a pre-admission error as a product defect. Record
  the consumed build, operation and visible result.
- **Iron Rule: NEVER self-merge into `main`.** On dedicated-review repos (including `JerryYang666/*`), deliver the test video(s) + trustworthy evidence + reviewer-ready `OPEN` PR + pasteable English Lark message and **STOP** (never run `gh pr merge` into `main` or bundle it into multi-step `ask_question` options).
- Use the prescribed Jira skill/API, not a browser, for issue writes. Read back
  transitions, assignee and comments. Treat CI green, merged source, published
  artifact, DEV consumption and Jira acceptance as five separate facts.
- When local secret scanning passes but CI fails, inspect the exact redacted
  finding and CI ref scope before changing product code. A repository-wide scan
  can include a closed PR's stale remote branch. Remove only an owned,
  superseded ref after verifying it is closed and linked to its replacement;
  rerun the exact CI gate. Do not add a broad secret-scan exemption.

## Deadline and recovery

At the deadline, report the verified scoreboard and the shortest remaining
critical path. In the last five minutes, stop expanding scope: read back actual
product and Jira state, collect outstanding worker outcomes, and name blockers.
Continue authorized work after the checkpoint only if the user still wants it.
Give the user a concise update whenever a material gate changes; avoid status
chatter that does not change the next action.

Do not install a Codex hook that consumes Orca mail, blocks normal tools or
duplicates the delivery gates. A hook is useful only after a measured repeated
failure, with an opt-in, nonblocking check and a demonstrated rollback path.
