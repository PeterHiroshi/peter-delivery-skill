# Materialized Handoff Manual & Wire Protocol

Never transfer multi-agent state through conversational memory or pasted chat history. Handoffs go through **two compact on-disk files** updated in place, plus a **5–8 line wire pointer**.

Ensure `<worktree>/.work/` is listed in `.gitignore` (or `.git/info/exclude`) before writing handoff files. For cross-host handoffs (`--on <server>`) where the target cannot mount the sender's worktree, transmit the `HANDOFF.md` body via `--body-file` or attach it to the PR / repo artifact path.

---

## 1. `HANDOFF.md` Template (Hard Cap: <= 120 Lines)

Path: `<worktree>/.work/handoffs/<task-slug>/HANDOFF.md`

```markdown
# Handoff: <TICKET_OR_TASK_ID> — <Short Plain Title>

## 1. Binding & Ownership
- Repo / Branch: `<org/repo>` @ `<branch>` (base `<base_sha>`, head `<head_sha>`)
- Worktree: `<absolute-worktree-path>` (host: `<host-id>`)
- PR / Tracker: `<PR_URL>` | `<Jira/Meegle/Item>`
- Progress: `<~n>%` (`<verified delta; remaining acceptance gap>` — `100%` only after full acceptance + closure)
- Current DRI -> Next Owner: `<role/bot>` -> `<role/bot>`

## 2. Goal & Binary Acceptance Oracle
- User-visible outcome: <1-2 sentences>
- Non-negotiable binary checks:
  - [ ] <Criterion 1 with observable check>
  - [ ] <Criterion 2 with observable check>

## 3. Locked Decisions & Non-Goals
- Locked: <choices already made so downstream does not re-litigate>
- Non-goals: <explicit exclusions>

## 4. Changed Surface (Files & Symbols)
- `<path/to/file.ts>`: `<SymbolName>` — <1-line what changed and why>

## 5. SHA-Bound Verification Evidence
| Check | Scope / Command | Head SHA | Result |
| --- | --- | --- | --- |
| Typecheck / Lint | `<cmd>` | `<sha>` | PASS (`0 errors`) |
| Unit / Integration | `<cmd>` | `<sha>` | PASS (`42/42`, mutation checked) |
| Real-product / UI | `<Chrome DevTools / Computer Use / route call>` | `<sha>` | UNVERIFIED (reason) |
| Test Video (IcestoneTech QA Guard) | `<Playwright / CDP / screencapture path + case timestamps>` | `<sha>` | PASS (`<N>` cases, playable) or N/A |
| Perf / Target hardware | `<clean-room profile, host mount/scaling readback, or N/A>` | `<sha>` | N/A or PASS (`CPU/GPU/wall`) |

## 6. Open Gaps, Risks & Reviewer Findings
- Unverified: <explicit list of gaps; never omit>
- Findings:
  - `[P1][OPEN] <file:line>` — <minimal repro + impact + expected fix>

## 7. Single Next Action & Stop Condition
- Next action: <one concrete executable step for Next Owner>
- Stop condition: <exact condition for worker_done / handback / escalation>
```

---

## 2. `state.json` Schema (Default-UNVERIFIED Contract)

Path: `<worktree>/.work/handoffs/<task-slug>/state.json`

Why JSON alongside Markdown: Anthropic's long-running harness research found frontier models preserve structured state fields far more reliably in JSON than in free-form Markdown lists, preventing silent criterion drops or premature completion claims. Every criterion starts `"UNVERIFIED"` until bound to a command/SHA proof.

```json
{
  "schema_version": 1,
  "task_id": "NOVM-488",
  "slug": "fix-chatbox-empty-space",
  "repo": "IcestoneTech/novmuser-ai-x",
  "host": "mac-mini-orca",
  "worktree": "/abs/path/to/worktree",
  "branch": "fix/novm-488-chatbox-gap",
  "base_sha": "abc1234",
  "head_sha": "def5678",
  "pr_url": "https://github.com/org/repo/pull/123",
  "current_dri": "Delivery",
  "next_owner": "QA",
  "stage": "REVIEW",
  "review_round": 1,
  "verdict": "READY_FOR_REVIEW",
  "progress_pct": 70,
  "evidence_videos": [],
  "criteria": [
    {
      "id": "AC-1",
      "description": "Completing first-scene organization collapses chatbox spacer cleanly",
      "status": "UNVERIFIED",
      "evidence_sha": null,
      "command_or_probe": "Chrome DevTools DOM height readback after action"
    }
  ],
  "findings": [
    {
      "id": "F-1",
      "severity": "P1",
      "file_line": "src/components/Chatbox.tsx:142",
      "repro": "Organize first scene -> spacer remains 240px due to stale minHeight latch",
      "status": "OPEN",
      "fixed_sha": null
    }
  ]
}
```

Valid `verdict` values: `IN_PROGRESS`, `READY_FOR_REVIEW`, `CHANGES_REQUESTED`, `APPROVED`, `BLOCKED`.
Valid `criteria[].status` values: `UNVERIFIED`, `PASS`, `FAIL`, `N/A`.

---

## 3. Compact Wire Message Template (5–8 Lines Max)

Use this exact shape for `orca orchestration send`, `worker-start --spec`, and `worker_done`. Never paste long diffs, terminal logs, or full conversation history onto the wire.

```text
TASK: <task_id> | STAGE: <stage> | VERDICT: <verdict> | PROGRESS: <~n>% | ROUND: <n>
REPO: <org/repo> @ <branch> (head: <head_sha>)
PR / ITEM: <PR_URL_or_none> | <Item_or_Jira>
HANDOFF: <worktree>/.work/handoffs/<task-slug>/HANDOFF.md (+ state.json)
SUMMARY: <1-2 lines of verified facts & delta since last round>
NEXT_OWNER: <role/bot> -> <single executable action + stop condition>
```

---

## 4. Compaction & Hygiene Rules

1. **Update in place, do not append endlessly:** Keep `HANDOFF.md` <= 120 lines. Mark fixed findings `"FIXED"` with `fixed_sha` in `state.json` and keep only open or latest-round items in `HANDOFF.md` Section 6.
2. **Externalize large outputs:** Save raw build logs, stack traces, or screenshots under `.work/handoffs/<task-slug>/logs/` (or `artifacts/`) and link their path rather than pasting them into `HANDOFF.md` or Orca messages.
3. **Invalidate stale evidence on SHA change:** Whenever `head_sha` changes (new commit or rebase), any `PASS` criterion tied to an older SHA on the affected surface must be re-verified or explicitly annotated as `REUSED_UNCHANGED_TREE`.
4. **Cleanup on closure:** `.work/handoffs/<task-slug>/` lives inside the isolated worktree and is removed automatically when the task worktree is deleted after Jira/Meegle closure. For long-lived evidence that must outlive the worktree, keep the final PR comment and tracker link.

---

## 5. Dual-Layer Transparency & Mirroring (Orca Item + Pinned PR + Official Notion CLI `ntn`)

Keep fast local `.work/handoffs/<task-slug>/HANDOFF.md` + `state.json` as the agent hot state, and mirror key stage transitions via `~/.codex/skills/peter-delivery/scripts/mirror-handoff.py` (`~/.local/bin/mirror-handoff`) so Peter always has durable, browser/Orca-visible views without MCP bloat:

| Surface | Trigger / Who Runs | Command Shape | Why |
| --- | --- | --- | --- |
| **Orca Item** (all groups, incl. creative) | Item owner (Leader / solo DRI) on dispatch, verdict & closure | `mirror-handoff --file HANDOFF.md --orca-item <id> [--attach-state]` | Survives worktree deletion; visible across all 5 Orca groups in Orca Items UI |
| **GitHub PR Pinned Comment** (code tasks) | Delivery / QA / Leader on `READY_FOR_REVIEW`, `CHANGES_REQUESTED`, `APPROVED` | `mirror-handoff --file HANDOFF.md --pr <PR_URL>` | Updates ONE `<!-- orca-handoff:<slug> -->` comment in place next to code diff & `head_sha` (0 spam) |
| **Notion Rules / Archive** (low-frequency portal) | Leader / Copilot on rule sync or milestone archive | Primary: official Notion CLI `ntn` (`ntn login` / `NOTION_API_TOKEN`, `ntn pages get\|create`, `ntn api`, or `mirror-handoff --notion-page <url>`); fallback on headless hosts: `scripts/notion-cli.py` | Zero-MCP-schema CLI (`0 B` context tax vs. 245 KB Notion MCP); safe section sync via `ntn api` |
