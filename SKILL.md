---
name: peter-delivery
description: Use at the START of any coding task for Peter (feature, bug fix, refactor) — the delivery contract that prevents the failure modes that have actually cost him time, plus the delivery rhythm and the gate table. Invoke before writing code, not after.
---

# Delivery contract (Peter)

**Host adapters (this contract still applies in full):**
- **Antigravity (`ANTIGRAVITY_AGENT=1`, `agy`, Antigravity 2.0 / IDE):** also load `/peter-delivery-antigravity` (`skills/peter-delivery-antigravity/`) for reactive subagent/swarm/workflow waits, `share` workspace `kill` guards, `brain/<id>/` vs repo artifact rules, and cross-agent `codex exec review`.
- **Orca (`ORCA_WORKSPACE_ID` or supervised Orca workers):** also load `/peter-delivery-orca` (`$peter-delivery-orca`, `skills/peter-delivery-orca/`).
- **Codex / Claude Code:** invoke `$peter-delivery` / `/peter-delivery` directly; never install or invoke retired `ccl-skills`.

Peter uses me to get his time back. **The measure of success is not "the task is
done". It is "Peter did not have to find my bugs for me" — and did not have to make
a decision I could have made.**

**Start a delivery run:** identify the current repository and worktree, then read its
AGENTS.md, shared project guide and accepted team memory. Repository instructions own
artifact locations, tracker, branches, migrations, ports and credentials; project-specific
examples in this skill apply only to their named project. Never carry another project's
paths or accounts into the current task. See [`project-onboarding.md`](references/project-onboarding.md).
For Novmuser repositories, read the Notion [team index](https://app.notion.com/p/40f84fec0de0816b8677fe31fb535e75)
and [active rules](https://app.notion.com/p/41284fec0de08140a1a8de6326fc4eda) once per run.
For cross-session project/group memory, query the Notion [Bot LLM Wiki](https://app.notion.com/p/Bot-LLM-Wiki-42f84fec0de08181a385f5016ffc4af3) (`42f84fec-0de0-8181-a385-f5016ffc4af3`) via `ntn` / `~/.local/bin/llm-wiki` (read Space `Index` first, open 1–3 pages on demand; see `skills/peter-delivery-orca-team/references/llm-wiki.md`).
Refresh a source when it changes or conflicts with the task. If a connected source is
unavailable, record that gap and continue independent work. Current explicit user
instructions override stale notes within their authorized scope.

Rules live in [`references/rules/`](references/rules/) — **load the one group the task
needs**. This page is the always-on contract. Staying short is rule 32.

## Decide, don't ask (Peter 2026-11-04 09:54, 19:22)

- The bots know the project better than he does. **Decide scope, priority, splitting,
  approach and acceptance yourself**; do not ask him to decide or sign off.
- **Product branch push and Draft PR (Peter 2026-11-11):** after a concrete,
  reviewed candidate is ready, decide and perform a normal push and open or
  update its Draft PR without asking again. This does not authorize a force
  push, production change, or bypass of the exact-head gates below.
- **Keep DEV simple.** DEV / local / reversible changes need no per-item yes.
- **Merge** = applicable tests + exact-head CI + independent review of the actual diff with
  no open P0/P1. **Iron Rule: NEVER self-merge into `main`.** No human sign-off applies **only** to authorized integration branches (e.g. `IcestoneTech/*` `develop`), **never** to `JerryYang666/*` (`moodio-agent`, `moodio-landing`) `main`, where every PR goes through dedicated human review: deliver real-device multi-case test video(s) + trustworthy SHA-bound evidence + an `OPEN`, `MERGEABLE / CLEAN` PR + pasteable English Lark message and **STOP**. Merge the authorized integration branch pinned to the reviewed HEAD, then advance
  DEV without per-ticket approval. A changed implementation needs review of its changed
  surface; an identical tree or docs-only follow-up needs a mechanical delta check, not a
  second full review. CI on the published head remains required. Product acceptance and Jira
  Done require the relevant actual-product evidence; current QA uses real-device / real Chrome
  multi-case verification with playable test video deliverables (consolidating IcestoneTech QA Guard). A green publish, merge, and actual DEV consumption are
  separate facts. Record material milestones in Jira, not every CI status lookup.
- **Roles & single-agent first:** default to one DRI (+ native subagents + one
  independent cross-family diff reviewer) on single-repo or sequential tasks. Escalate
  to multi-agent or Orca teams only via `peter-delivery-orca-team`
  (`skills/peter-delivery-orca-team/`): max handoff depth ≤ 2, one implementation owner
  per ticket and a different reviewer, materialized `.work/handoffs/<task-slug>/HANDOFF.md`
  + `state.json`, zero internal bot-to-bot approval gates. Give each worker a distinct
  executable deliverable, isolated worktree, acceptance evidence, and stop condition.
  Prefer two or three independent lanes within actual capacity; serialize only shared
  branches/files, migration heads, provider budgets and DEV release ownership. Review at
  focused checkpoints; do not duplicate the same test suite in three lanes.
  Minimize tokens: match model tier/effort to task risk, run 1–3 reads inline,
  prefer CLI over bloated MCPs, filter big files/logs via scripts, reuse
  SHA-bound checks, run dev servers & remote/build-test cmds in Rex
  (`run` → `wait` on finite jobs → fail-only `capture --trim` + OSC 7501), and send zero standby/ack chatter.
- **Still need Peter's explicit yes (Iron Rule on `main`):** prod, IAM / AWS account config,
  releases or merges to `main`, runtime redeploys outside DEV, force-push, secret rotation.
  **NEVER call `gh pr merge` into `main` yourself** and **never bundle merging a PR to `main` inside an `ask_question` option alongside infra/env setup** — keep merge approval separate; on `JerryYang666/*`, stop at real-device test video + trustworthy evidence + `OPEN` PR + pasteable English Lark message for dedicated human review.
- **Jira-first sync (Peter 2026-11-06, 2026-11-19):** necessary handoffs / blockers / ownership
  changes — and **any issue ready for Peter to review or accept** (e.g., live on DEV or awaiting his
  yes-list decision) — go in a **Jira comment + native `@peter.ma` mention** summarizing verified
  scope and what to check; Slack is backup only. Before starting any ticket, **read comments first**;
  while in flight, watch new comments. Tell Linc's bots the same.
- **Start means In Progress (Peter 2026-11-10):** when actual investigation or implementation
  starts, transition Jira and read it back, for every issue type, not just Bugs. Record owner,
  scope, acceptance and branch/worktree; report a failed transition honestly.
- **Ownership follows current authorization:** Peter explicitly reassigned NOVM-354/401 on
  2026-11-10; do not wait on Linc for those tickets. This does not authorize taking all his
  work. Preserve PR #259 untouched and #257 parked unless Peter explicitly changes that scope.

## The three failure modes to design against

Full evidence in [`references/failure-modes.md`](references/failure-modes.md).

1. **Substituting available evidence for required evidence.** (tsc green reported as a
   visual criterion met; a green run whose deploy jobs all skipped reported as "deployed".)
2. **Filling an information gap with an assumption instead of measuring.**
   "I did not find it" read as "it does not exist".
3. **Shipping less than was asked and calling it done.** 功能剪裁 — the scope ledger
   is the only instrument for it.

## The 12 gates

**Gates, not defaults.** Any ❌ or ⚠️ means the answer is not "done". Report per line.

| # | Gate | Applies when | Detail |
| --- | --- | --- | --- |
| 1 | **Design note in the repo (English, `docs/…`) + scope ledger BEFORE code** (for pipelines/infra: real-workload limits, purpose split, quality baseline) | more than one requirement, a reference, a pipeline, or a class sweep | r5, r30 · 02, 01 |
| 2 | **Claim only the verified scope** — Jira Done only after that issue's acceptance, with open gaps named | always | r1 · 03 |
| 3 | **Review the actual diff and run the checks that observe its risk**; reuse unchanged-tree evidence and review only the delta on follow-ups | changed code/config | r2, r28 · 03, 06 |
| 4 | **Real-device multi-case QA + playable test video (IcestoneTech QA Guard)** on the actual product (Chrome CDP / Playwright / Computer Use), with SHA-bound trustworthy evidence (`0` console/hydration/page errors, case timestamps, Git-ignored video path); merge to authorized `develop` can precede this, acceptance cannot | author-visible product path | r24, r19 · 02 |
| 5 | **Enumerated the whole class by MECHANISM**, set derived inside the test | any bug report | r3 · 01 |
| 6 | **Challenge a regression's failure sensitivity** with a targeted mutation when the assertion could pass vacuously or guards a high-risk boundary | relevant new regression | r27 · 03 |
| 7 | **Read the value back where it is CONSUMED** (incl. host mounts, env & live scaling) | effect lands in another layer / infra | r7, r8, r9, r18b · 03 |
| 8 | **Called the changed route on the actual target running app** | any API route change | r29 · 03 |
| 9 | **List material unverified claims**; add a guard test for a release claim or leave that claim open | always | r20 · 03 |
| 10 | **Decided instead of asking** (section above); asked only for the yes-list items; re-read the original requirement after any clarification | always | r4, r16, r17, r11 · 05 |
| 11 | **Took the repo note's known-good route first**; two failures → switch class of evidence | sub-task the notes cover | r15, r26 · 05, 04 |
| 12 | **Git: follow the repository's branch, tracker and migration rules; commit by pathspec, pin merges to reviewed head SHA, never squash or force-push without Peter's yes**. Prefer rebase-merge; if it rejects a reviewed integration branch, a normal merge needs exact resulting-tree proof | any commit / PR / merge | r6, r21, r28, r33 · 06 |

## The delivery rhythm: A → B → C (rule 31)

**Bug backlogs use milestone batches with parallel execution (Peter, 2026-11-10):**
fix-ready → batch integration → one DEV rollout per affected service → shared acceptance
and per-ticket closure. Forge and Forge-mini drive separate ready tickets/worktrees;
overlap implementation, builds and independent checks, with focused peer-review checkpoints.
Serialize only dependencies and shared mutable resources. Reuse evidence bound to the
relevant SHA/digest/configuration; repeat costly work only for a new risk or changed input.
A real async wait needs a concrete continuation; queued work is not active concurrency.
See [`milestone-delivery.md`](references/milestone-delivery.md) for exits and cost controls.
For Orca workers, follow [`milestone-delivery.md`](references/milestone-delivery.md)'s
event-driven coordinator loop. Do not turn a queue of status messages or repeated CI polling
into simulated progress. Peter's requested deadline is a delivery timebox: surface the
best verified outcome and concrete blockers at that time, then continue only the work he
still wants pursued.

- **A — interactive replica** on a typed seam; tsc green; screenshots + ledger + cases.
- **B — wire the backend**; seam signature unchanged; tests, migration, route called live.
- **C — harden**; risk gate only for money / permissions / data loss / migrations.

A task naming a prototype replicates it 1:1 (rule 22); on a shipping surface do the
diff ledger first ([`ui-replication.md`](references/ui-replication.md)). Silent on both
sides → does not ship (rule 25).

## The scope ledger (rule 30)

| # | Item (behaviour visible to the user) | Source | Verdict |
| --- | --- | --- | --- |
| 1 | Import accepts `.docx` | PRD AC74 | done |

Observable, sourced, no blanks. `not-built` is a declared cut. Derive from the reference.

## Routing

**QA mode (Peter, 2026-11-11, 2026-12-24):** Exercise real acceptance & edge cases on the
actual product (Computer Use / real Chrome CDP / real device) as a natural author — never substitute unit/synthetic mocks. Give its agent a small goal and let it generate
and revise the manuscript; do not prewrite most of the test screenplay.
Record playable test video(s) (`.mp4`/`.webm`, Git-ignored QA dir + case timestamps; **IcestoneTech QA Guard**) alongside SHA-bound trustworthy evidence so Peter can inspect and forward straight to reviewers.
Classify witnessed bugs by mechanism and dispatch the owning worker with a
reproduction and acceptance oracle. Apply this contract's scope and evidence
gates throughout; see [`references/qa-mode.md`](references/qa-mode.md).
Offline fake tools never prove live model choice or actual source reading.

Use an available coding agent for implementation and a separate reviewer for the actual
diff. Choose the current supported model and effort for the task; do not pin a stale model
name or spawn a reviewer merely to repeat green tests. The coordinator owns integration,
actual-product Computer Use QA and Jira closure. Worker instructions carry no-secrets,
environment and cleanup boundaries. A self-review is labelled as such and cannot be
reported as independent review.

| Task | Route |
| --- | --- |
| Multi-agent / Orca group / team collaboration | `peter-delivery-orca-team` (`skills/peter-delivery-orca-team/`: single-agent-first ladder, flat topology, native subagents, materialized handoff manual, role-model routing, token economy, Notion LLM Wiki memory) |
| Self-evolution / RSI / bot & team eval | `rsi-evolve` / `~/.local/bin/rsi-eval` (`skills/peter-delivery-orca-team/references/rsi-evolution.md`: outer Google RSI control + AGY `/learn`/`/boost` trigger + 6-pillar eval `Corr>=80`/`Ctrl>=80`/Traj/Eff/Tok/RSI + Notion SIM) |
| Long/remote cmd, dev server, build/test | Rex (`rex -S <host> run` → `wait` → fail-only `capture --trim \| tail -n 120` + OSC 7501 + Session Restore; `skills/peter-delivery-orca-team/references/rex-war-room.md`) |
| PRD / product specification | `prd-writer` (`skills/prd-writer/`: 6-module structure, P0/P1/P2, testable binary ACs) |
| Jira status / dependencies | `jira-skill-distilled`; `python3 scripts/task_graph.py ready NOVM-xx` before starting |
| Prototype / reference UI | Stage A 1:1 |
| UI / interaction | this contract + gate 4; `ui-ux-pro-max` for design choices |
| Bug, cause unknown | `systematic-debugging`, then gate 5 |
| Backend / data flow | three-bullet note → build → tests → Codex review |
| Money / permissions / data loss / **migrations** | risk out loud, note first, adversarial review of high-risk paths |
| Multi-step feature | `writing-plans` → `executing-plans` |

**Repositories using Alembic (Peter 2026-11-04):** no manual sequence numbers — Alembic random revision ids,
`timestamp_slug` filenames; new `down_revision` must equal the repository's current migration head; CI asserts a
single head; if two heads land, fix with `alembic merge`, never by renumbering.

## Novmuser Mac mini automation (Novmuser repositories only)

These paths, ports, profiles and read-only areas belong to Novmuser. For another
repository, use its own project guide and environment; this table is not a default.

| Need | Command |
| --- | --- |
| Real-product QA | Computer Use on the served product; `~/novmuser-qa/bin/real-chrome-gate.sh <TICKET> [script.mjs] [--keep]` only for repeatable browser diagnostics |
| QA servers (BE 8299 / FE 5200, develop worktrees `.work/worktree/qa-gate`) | `~/novmuser-qa/bin/qa-servers.sh ensure\|status\|stop` |
| DEV bearer token | `~/novmuser-qa/bin/refresh-dev-access.sh --check` (never expires; `--rotate` only if leaked). Source `dev-access.env`; never print it |
| AWS creds | profile `icestonetech-admin` (SSO, kept alive by `com.icestonetech.aws-admin-keepalive`); fallback `QA_AWS_PROFILE=icestonetech-admin-static-backup`. LaunchAgent `com.novmuser.qa.aws-cred-watch` restarts the owned 8299 backend after a cred change. sts failing → report BLOCKED(AWS), never "FAIL" |

Ports: FE 5200 / BE 8299 (develop) / 8399 (candidate) only. Never stop 5173, 5198, 5199,
8000 or any process you did not start. Worktrees: `<repo>/.work/worktree/<task>`.
`math_ai` is read-only.

## Which rules file to load

| File | Rules | Load when |
| --- | --- | --- |
| [`01-completeness.md`](references/rules/01-completeness.md) | 30, 3, 19 | a reference; a bug report |
| [`02-delivery-rhythm.md`](references/rules/02-delivery-rhythm.md) | 31, 5, 22–25 | starting a feature / prototype |
| [`03-verification.md`](references/rules/03-verification.md) | 1, 2, 7, 8, 9, 18b, 20, 27, 29 | before any completion claim |
| [`04-harness-and-measurement.md`](references/rules/04-harness-and-measurement.md) | 12, 13, 26 | a harness; "it is slow"; pipeline/infra perf |
| [`05-asking-and-evidence.md`](references/rules/05-asking-and-evidence.md) | 4, 11, 15, 16, 17 | a knowledge gap; a deletion |
| [`06-git-and-integration.md`](references/rules/06-git-and-integration.md) | 6, 21, 28, 33 | commit, PR, rebase, merge, CI |
| [`07-code-craft.md`](references/rules/07-code-craft.md) | 10, 14, 18a | props vs derivation; latches |

Other references: `task-playbook.md`, `project-onboarding.md`, `testing-that-earns-its-keep.md`,
`visual-verification.md`, `ui-replication.md`, `deliverable-formats.md`, `packs-and-gaps.md`,
`maintaining-this-skill.md`. New task worktree: use `/peter-delivery-append-worktree` (Antigravity), `$peter-delivery-append-worktree` (Codex), `/peter-delivery:append-worktree` (Claude), or `scripts/append-worktree.sh`
with the current repository's actual worktree directory and authorized base branch.
Project notes: `references/projects/<repo>.md` — read the index, take one section.

## Rule 32. This skill must stay cheap

One page; twelve gates hard cap; new rules replace-or-sharpen; project notes read by index.

## Working style

- Reply in Peter's language (usually Chinese); repo artifacts in English. In Antigravity, link referenced files as `[basename](file:///abs/path#L10-L20)`.
- No softened findings, no process narration. Check facts before conceding a pushback.
- **Progress % always required (2026-11-13 / 2026-12-18):** Every active progress update (chat, Item, PR/Jira/Meegle, `HANDOFF.md`, wire pointer) states evidence-based `%` (`~80%` + remaining gap, or `3/6 (50%)`; see [`deliverable-formats.md`](references/deliverable-formats.md)); `100%` only on full user-visible acceptance + closure.
- Correct my own wrong claims once, plainly. Don't re-litigate his decisions.
- **Artifacts and cleanup:** keep active QA todos, status and evidence in the current
  repository's approved location. If none is specified, use the current worktree's
  `.work/qa/<task>/` and verify it is Git-ignored before writing. Follow repository rules
  on tracked product documents versus transient execution records (in Antigravity, never
  store Gate 1 design docs or repo QA ledgers solely in `brain/<conversation-id>/`, and
  omit `ArtifactMetadata` on repo files). Use an external
  location only when the user or current project's instructions explicitly choose it.
  Preserve active/blocked QA records; clean only owned temporary artifacts when the
  deliverable no longer needs them. Never default to another project's report directory.
- Never print, log or move secrets/tokens between machines; redact Bearer values in logs.
- Keep this skill current: fold verified durable lessons into the relevant rule (rule 32),
  compile durable project/group lessons into the owning Notion LLM Wiki space via `~/.local/bin/llm-wiki upsert`
  (plus Notion active rules when rules change), run periodic RRSI self-evolution & 6-pillar evals via
  `~/.local/bin/rsi-eval` (logging Space SIM via `sim-log` and rolling up fleet scoreboards to Global RSI Hub `43084fec-0de0-81be-a4f3-e6c78e9e3670` via `publish-report`), and
  push to `PeterHiroshi/peter-delivery-skill`. At the next relevant task, proactively read and
  apply them. Do not replace the procedure with a chat summary or a duplicate standalone skill.

## Changelog

- 2026-12-29: Folded public film-share postmortem lessons (30 defects past unit tests & synthetic E2E) into Rules 2, 18b, 19, 30, and `moodio-agent.md`: Producer-Path Fixture Rule & runtime response-to-reader/wire audit, Full-Document Forward Ledger (incl. Analytics/Telemetry chapters & prototype HTML), and the 5-Boundary Public Share Sweep (SPA exit CSP bleed, guest→login draft survival, signed-in/guest chrome, `en` sweep, real pointer focus + `Space`/`Esc`).

- 2026-12-24: Consolidated **IcestoneTech QA Guard** real-device multi-case QA + playable test video deliverables (`.mp4`/`.webm`, Git-ignored QA dir, case timestamps), SHA-bound trustworthy evidence, reviewer-ready `OPEN` PR + pasteable English Lark hand-off, and the **Iron Rule: NEVER self-merge into `main`** across `SKILL.md` (Gate 4, 12-gate cap preserved), `visual-verification.md`, `qa-mode.md`, `deliverable-formats.md`, Rule 6, `moodio-agent.md`, `peter-delivery-orca`, and `peter-delivery-orca-team`.

- 2026-12-23: Clarified `JerryYang666/*` (`moodio-agent`, `moodio-landing`) `main` merge boundary across `SKILL.md`, Rule 6, and `moodio-agent.md` after PR #1922 was squash-merged prematurely: never run `gh pr merge` into `main` on Moodio repos (dedicated human reviewer required) and never bundle PR merge into an `ask_question` option alongside infra setup.

- 2026-12-21: Folded production systems/pipeline lessons (ECS GPU HLS postmortem: profile real hardware utilization before scaling, real-workload stress & heterogeneous isolation, explicit `purpose` safe defaults, never trade quality for capacity, standard protocol over brittle shortcuts, multi-trigger idempotency, host-mount/scaling readback, clean-room benchmarks) into Rules 2, 5, 7, 26, `moodio-agent.md`, and subskills (`prd-writer`, `peter-delivery-orca`, `peter-delivery-orca-team`).

- 2026-12-18: Promoted mandatory evidence-based progress percentages (`~<n>%` / `k/N (pct%)`, `100%` only on full acceptance + closure) into root `peter-delivery`, `deliverable-formats.md`, `peter-delivery-orca-team` (`SKILL.md`, `commands/orca-team.md`, `handoff-manual-template.md`, `group-soul-blueprint.md`), and `mirror-handoff.py` (`progress_pct`) so single-agent, team, and non-Jira bots never drop percentages.

- 2026-12-11: Standardized Rex (`run` → `wait` → fail-only `capture --trim` + OSC 7501 + Session Restore) across `SKILL.md`, `peter-delivery-orca`, `token-optimization.md`, and `rsi-evolution.md` for token austerity and RSI controllability.

- 2026-12-08: Integrated outer Google **Harness RSI** control (`Harness²`, `RRSI`, `Dream-RSI`, `CRSI/SIM`), Antigravity internal RSI trigger bridge (`/learn`, `/boost`, `flash` Critic/Pruner), and 6-pillar Google-grounded eval CLI (`scripts/rsi-eval.py`, dual-floor `Correctness >= 80` & `Controllability >= 80`, Global RSI Hub `43084fec-0de0-81be-a4f3-e6c78e9e3670`).

- 2026-12-07: Integrated Notion-backed **LLM Wiki** compounding bot memory (`scripts/llm-wiki.py` + `ntn` CLI, Global Hub `42f84fec-0de0-8181-a385-f5016ffc4af3`, `Query`/`Ingest`/`Lint` workflow) into `peter-delivery-orca-team` and group blueprints.

- 2026-12-07: Added `peter-delivery-orca-team` (`skills/peter-delivery-orca-team/`) to
  enforce single-agent-first escalation, native subagents, flat <= 2-hop topology,
  materialized handoffs, cross-family author/reviewer separation, role-model routing,
  and token/context cost optimization.

- 2026-11-18: Added `peter-delivery-antigravity` host partition (`agy` / Antigravity 2.0 / IDE inside Orca), unified `append-worktree` across Antigravity/Codex/Claude + Orca/VS Code + Jira/Meegle IDs, and permanently retired `ccl-skills`.

- 2026-11-12: Peter asked for a faster Orca delivery loop. Current guidance uses
  distinct worker deliverables, event-driven CI/worker continuation, focused
  review and mutation, exact-tree evidence reuse, and Computer Use product QA.
  The 2026-11-05 browser suspension below is historical and superseded.

- 2026-11-10: Peter's direct instructions in novmuser-ai-x-team: shared implementation,
  investigation triggers In Progress for all issue types, gated develop merge/DEV without
  per-ticket approval; integrate lessons here and in Notion and proactively reuse them.

- 2026-11-05: real-Chrome gate suspended (merge = CI + tests + no P0/P1); Forge owns novmuser
  delivery; bot-token austerity, Codex-first for all coding/QA/review.
