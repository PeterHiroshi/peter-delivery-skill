# Deliverable formats

## Reporting status

Never "完成 / done". Report per line with an evidence-based completion percentage, so Peter can see both progress and the remaining gap without asking:

```
进度：约 80%（依据：generation-rules 门禁与全量单测已通过；距闭环仍缺：浏览器视觉与响应式验收）

已验证：
- typecheck 干净
- generation-rules 门禁 462 通过（起点 409）
- 全量 4587 通过
- 0 lint error（node-composer 的 2 个 setState 是既有的，baseline 有 4 个）

未验证：
- 视觉：没在浏览器里看过。dev server 起不来（worktree 的 node_modules 不完整）
- 跨浏览器 / 响应式断点

要我先修环境再看，还是你直接验收？
```

Rules:

- Always include an evidence-based percentage (`~80%` for one task, `3/6 accepted (50%)` for a backlog); explain the basis on first report or change, and reserve `100%` strictly for full user-visible acceptance + tracker closure.
- Numbers, not adjectives. "462 通过（起点 409）" shows movement; "全绿" hides it.
- "Pre-existing" needs evidence — compare against the untouched baseline, or say
  the origin is unverified.
- **The unverified list is the important half.** Lead with verified, but never
  omit the gap.

## Commit messages

The repo has `generating-commit-messages` (`.claude/skills/`). Essentials:

- Behaviour before implementation. What was broken → what happens now → why.
- Self-contained: the reader was not in this conversation.
- No Claude/AI/session attribution beyond the configured `Co-Authored-By`.
- Note behaviour deliberately unchanged, so a reviewer does not assume it moved.

## Pull requests

Use `raising-pull-requests` (`.claude/skills/`). Before opening:

1. Confirm the base and that the branch actually has commits it lacks
2. Read the whole diff — describe the diff, not the commit list
3. Run the strongest validation the repo defines (tests, typecheck, lint, build)
4. Scan for secrets, debug leftovers, binaries, `git diff --check`
5. `gh pr list --head <branch>` — never duplicate
6. **Get Peter's approval to push** — every time

Structure: Summary / Changes / Why / Testing / Notes. `Testing` must be true —
never claim browser verification that did not happen. `Notes` must state
migrations, flags, and anything intentionally unchanged.

**Final hand-off bundle (reviewer-gated repos, incl. `JerryYang666/*`, 2026-12-24):**
deliver all three together and **STOP — Iron Rule: NEVER self-merge into `main`**:
1. **Playable real-device multi-case test video(s)** (**IcestoneTech QA Guard**, Git-ignored QA dir + clickable path + case timestamps + verified non-empty playable check) plus **SHA-bound trustworthy evidence** (exact head SHA, exact-head CI counts, test/mutation counts, `0` console/hydration/page errors, explicit Gate 9 unverified boundaries).
2. **Reviewer-ready `OPEN`, `MERGEABLE / CLEAN` PR** (clean reviewer-facing description, zero internal Orca/bot chatter in GitHub PR comments).
3. **Pasteable English Lark message** (below) ready for Peter to forward straight to the human reviewer.

## Lark message

**In the same final reply as every PR hand-off, unprompted, under an explicit
Lark message label — except for icestonetech projects.** Include existing and
updated PRs. English regardless of conversation language: 1–3 self-contained,
pasteable sentences with the actual PR link inside. A generic English closing
line does not replace this message, even in a brief reply.

**Not for `IcestoneTech/*` repos** (e.g. `math_ai`). Peter said so on 2026-09-06
after PR #374 there: the hand-off is already the `gh pr comment` automated
review, the PR link commented on the Jira issues, and the chat notification to
Linc. Decide by the git remote's organisation, not the directory name. See
[`projects/math_ai.md`](projects/math_ai.md).

Written for a teammate scrolling a channel deciding whether it concerns them —
not for a reviewer reading the diff.

**Keep it plain and short. This is a colleague's chat message, not a release
note.** Two or three sentences. If it needs a semicolon, split it.

```
PR #557 — the video settings panel now shows each setting's name above its
control. Before, it was a row of bare values whose names only appeared on
hover. Frontend only, no migration.

https://github.com/JerryYang666/moodio-agent/pull/557
```

Include: what changed, why anyone should care, the link, anything the team must
act on (migration, blocking decision). Exclude: implementation detail already in
the PR body.

**Strip the AI tells.** These are what make a message read as generated:

| Don't | Do |
| --- | --- |
| "Two related fixes ride along" / "Additionally, this also…" | Start a new sentence, or leave the minor fix out |
| Em-dash-stitched clauses running past two lines | One idea per sentence |
| "comprehensive", "robust", "streamline", "enhance", "leverage" | Say the concrete thing |
| Listing all three fixes at equal weight | Lead with the one people noticed; the rest is "plus two smaller fixes in the same area" |
| Quoting error strings and model names | Only if a teammate needs to recognise it |
| "no migration, no feature flag, no change to provider selection or pricing" | "No migration." — the rest is PR-body detail |

The test: read it aloud. If it sounds like a person telling a colleague what
they did, it passes. If it sounds like a summary of a summary, cut it again.

## Language

- **Chat replies** — Peter's language (usually Chinese)
- **Everything landing in the repo** — English: docs, comments, commits, PR
  bodies, Lark messages
- **Scratchpad** — Chinese fine

Peter writing Chinese prompts is not a signal that deliverables should be
Chinese. (`docs-must-be-english`)

## Design docs

Before non-trivial code, and before TDD tests. Cover:

- decisions and rationale
- type/interface shapes, and **each caller's actual data shape**
- state matrix for multi-step or multi-table writes, including partial failure
- open questions
- what counts as verified

Present it and wait. Conversation consensus does not substitute.
(`design-doc-before-coding`)
