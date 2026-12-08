# peter-delivery

A Claude Code skill: the delivery contract for working with Peter.

Distilled from real sessions on `moodio-agent`. Every rule exists because
breaking it cost time — the evidence for each is in `references/failure-modes.md`.

## Install

```bash
git clone https://github.com/PeterHiroshi/peter-delivery-skill.git ~/.claude/skills/peter-delivery

# the sub-commands (one symlink each) — a command file must live under
# ~/.claude/commands/, so the repo keeps the original and links it in
mkdir -p ~/.claude/commands/peter-delivery
ln -s ~/.claude/skills/peter-delivery/commands/append-worktree.md \
      ~/.claude/commands/peter-delivery/append-worktree.md
ln -s ~/.claude/skills/peter-delivery/commands/orca.md \
      ~/.claude/commands/peter-delivery/orca.md
ln -s ~/.claude/skills/peter-delivery/commands/orca-team.md \
      ~/.claude/commands/peter-delivery/orca-team.md
ln -s ~/.claude/skills/peter-delivery/commands/rsi-evolve.md \
      ~/.claude/commands/peter-delivery/rsi-evolve.md
mkdir -p ~/.local/bin
ln -sf ~/.claude/skills/peter-delivery/scripts/rsi-eval.py \
      ~/.local/bin/rsi-eval
ln -s ~/.claude/skills/peter-delivery/skills/peter-delivery-orca-team \
      ~/.claude/skills/peter-delivery-orca-team
ln -s ~/.claude/skills/peter-delivery/skills/prd-writer \
      ~/.claude/skills/prd-writer
```

Claude Code picks up `~/.claude/skills/*/SKILL.md` automatically, and the
subdirectory under `~/.claude/commands/` is what names the command
`/peter-delivery:append-worktree`.

## Sub-commands & Bundled Skills

| Command / Skill | What it does |
| --- | --- |
| `/peter-delivery:append-worktree <meegle url> [<meegle url> ...]` | One worktree per link (bare links get their title and type from one `meegle workitem +batch-get`; words beside a link win). Creates the task worktree the way the current repo already does it: layout and branch/directory naming detected from the worktrees that exist, ignored `.env` files copied, `npm install` started in the background, editor opened. `scripts/append-worktree.sh --help` for the flags. |
| `/peter-delivery:orca <objective>` | Apply the same delivery contract through Orca's event-driven workers. The adapter lives in `skills/peter-delivery-orca/` and can also be installed as the separate Codex skill `$peter-delivery-orca`. |
| `peter-delivery-orca-team` (`/peter-delivery:orca-team` · `$peter-delivery-orca-team`) | Bundled under `skills/peter-delivery-orca-team/`: single-agent-first escalation ladder, native subagent preference, flat <= 2-hop group topology, materialized handoff manuals (`HANDOFF.md` + `state.json`), anti-approval-trap autonomy, role-to-model routing, token/context cost optimization, Notion-backed LLM Wiki memory (`references/llm-wiki.md`), and outer Google RSI control + AGY internal RSI trigger + 6-pillar eval (`references/rsi-evolution.md`). |
| `/peter-delivery:rsi-evolve` | Run one RRSI-bounded self-evolution and 6-pillar eval cycle (`audit → trigger → <=3 edits → compare → Notion SIM`). |
| `prd-writer` (`/prd-writer` · `$prd-writer`) | Bundled from [`PeterHiroshi/prd-writer`](https://github.com/PeterHiroshi/prd-writer) under `skills/prd-writer/`: 6-module PRD structure, P0/P1/P2 priority framework, IN/OUT scope boundaries, and binary testable acceptance criteria. |

For a fresh Codex install, clone this same remote as the base skill and link
the bundled sub-skills as separate discoverable skills:

```bash
mkdir -p ~/.codex/skills
git clone https://github.com/PeterHiroshi/peter-delivery-skill.git ~/.codex/skills/peter-delivery
ln -s ~/.codex/skills/peter-delivery/skills/peter-delivery-orca \
      ~/.codex/skills/peter-delivery-orca
ln -s ~/.codex/skills/peter-delivery/skills/peter-delivery-orca-team \
      ~/.codex/skills/peter-delivery-orca-team
ln -s ~/.codex/skills/peter-delivery/skills/prd-writer \
      ~/.codex/skills/prd-writer
```

If `~/.codex/skills/peter-delivery` already exists, refresh that installation
from the repository without discarding local edits, then create the same adapter
symlinks. Updating that checkout updates all bundled skills. The Orca adapters load the
base skill; they do not replace it. The existing `append-worktree` command and
script remain available for setup-only requests.

## What it is

Not a replacement for the installed packs (`superpowers`, `karpathy-skills`,
`ccl-skills`, `ui-ux-pro-max`) — it routes to them, and it starts from an
uncomfortable fact: **two of its rules already existed in those packs and were
violated anyway.**

`superpowers:verification-before-completion` says never claim completion without
fresh evidence. I ran every command I had — but for a render bug in a node-only
repo, *no command proves the claim*, so the rule was satisfied and the bug
shipped. `karpathy-guidelines` says don't assume, ask — but it does not name the
trigger that actually fires: a search that misses, read as proof of absence.

General principles I already agreed with did not stop me. This skill is
deliberately narrower: the specific trigger, in the specific repo, with the
evidence of what happened when it was missed.

## Contents

| File | Purpose |
| --- | --- |
| `SKILL.md` | The contract: non-negotiables, definition of done, routing |
| `scripts/mirror-handoff.py` & `scripts/notion-cli.py` | Mirror `HANDOFF.md` to Orca Items / pinned PR comments / Notion (`ntn` primary, REST CLI fallback) with zero MCP schema bloat |
| `scripts/llm-wiki.py` | Notion-backed LLM Wiki CLI (`ntn` wrapper: `doctor`, `read`, `tree`, `search`, `init-space`, `upsert`, `patch`, `log`, `lint`) with secret-leak guard |
| `scripts/rsi-eval.py` | Outer Google RSI controller, AGY internal RSI trigger bridge, 6-pillar eval (`Correctness`/`Controllability`/`Trajectory`/`Efficiency`/`Token`/`RSI`), RRSI compare gate & Notion SIM CLI |
| `references/failure-modes.md` | The two root causes, with session evidence |
| `references/visual-verification.md` | Looking at what renders — the highest-leverage rule |
| `references/reuse-over-duplication.md` | Derive over pass; ~half of one session's bugs |
| `references/testing-that-earns-its-keep.md` | Regression pins vs discovery; mutation testing |
| `references/task-playbook.md` | Opening moves per task type |
| `references/ui-replication.md` | A reference UI onto a shipping surface: run both, diff ledger, his picks, interaction JSON (`scripts/ui-replication/`) |
| `references/deliverable-formats.md` | Status reports, commits, PRs, Lark messages |
| `references/moodio-agent.md` | Repo-specific traps |

## The one-line version

Green gates are not the deliverable. Look at what renders, enumerate the whole
class before fixing one instance, ask when the answer lives with Peter, and
never say "done" — say what is verified and what is not.
