# Delivery rhythm: whose eyes, in what order

Peter is the only one who can accept a UI. Everything here exists to move his review earlier and make the work before it cheap.

> Part of the `peter-delivery` contract. Rule numbers are stable — repo notes and
> `SKILL.md`'s gate table address rules by number, so they are never renumbered.

### 31. UI first behind a typed seam; the backend lands after Peter has accepted the interaction (Peter 2026-09-20)

Peter: 「大部分的剪裁都是前端功能，我需要等待很长时间后才能去验收，验收不合格又需要
等待很长时间……我希望能尽可能缩短这个反馈链路」. The pipeline had the
highest-variance, human-gated step last. Rule 22's session paid the full bill:
design doc → TDD → three browser runs → adversarial review → five-locale copy,
then he opened it and the replica was wrong. Everything downstream of the replica
had verified the wrong thing.

Three stages, one hand-off each, every one a runnable increment.

**A — interactive replica. Target: half a day. tsc green is the whole gate.**
Real components, real routes, real interaction state. Data arrives through a
**seam**: one module `lib/<feature>/<thing>-seam.ts` that exports the exact
signature the backend will implement and returns typed fixtures for now. Not msw,
not storybook — one file. `-seam.ts`, not `-source.ts`: in moodio-agent
`*-source.ts` already means "where a media asset comes from"
(`lib/workstation/capture-source.ts`, `lib/image/editor-source.ts`,
`lib/library/picker-sources.ts`), so that suffix would read as one more
media-source helper on the repo this rule was written for.
Not in stage A: persistence, migrations, permission edges, the locale sweep,
tests, review agents, a design doc.
Hand off three things: screenshots of the prototype beside mine for **every
screen the flow touches** (entry → dialog → result page → toast → the sidebar row
it creates), the scope ledger (rule 30), and the numbered test cases (rule 24).
**This round is the acceptance round.** Nothing below this line starts before he
accepts.

**B — wire the backend.** Replace the seam's implementation. The signature does
not move, so no UI code changes. NOW write the tests (the seam's contract, plus
the route called on the running app, rule 29), the migration, the locale sweep,
and one adversarial diff pass.

**C — harden.** Concurrency, caps, error codes. A risk gate appears only for
money / permissions / data loss / migrations.

**Why a seam and not just "keep the layers separate".** Rule 25 asked for three
homes and got a posture; a seam is a checkable artifact with a signature. It also
makes stage A non-throwaway — the same UI code enters B unchanged — and it gives
the interaction logic (ordering, which row is active, version actions, search) a
home that node-only vitest CAN test. That leaves only pixels for Peter's eyes,
which is the division rule 24 already asked for.

Stage A's work lands as its own local commit on the feature branch, so he can
review and revert it alone; B and C stack on top and the branch opens one PR
(Peter 2026-09-20).

### 5. Design doc before code — in the REPO, including before tests

Conversation consensus does not substitute. Write the design to a file, present
it, wait. This is a standing requirement from earlier work
(`design-doc-before-coding`), and it applies to TDD tests too.

**The file goes in the repo, in English, and ships in the branch.** A
scratchpad file is not the deliverable and neither is a long chat message —
both are invisible to the PR reviewer and to whoever opens the code later. In
moodio-agent the convention is `docs/design-<meegle-id>-<slug>.md`
(`design-14663293-duplicate-node-references.md` is the model): root cause
traced in code → the class sharing the mechanism as a table with a verdict per
row → each decision and its why → what the tests drive and what they cannot →
verification. Reference it from the module it explains.

Meegle 14959916 (2026-09-20) is the cost of getting this half right: I wrote
the whole design — root cause, class matrix, semantics, two open questions —
to the session scratchpad and into a chat message, got Peter's answers, and
shipped code, commit and PR with no document in the repo. 「缺必要设计文档
（英文），补上」. Writing it took ten minutes; it should have been the first
artifact, not a patch after the PR.

**Proportionality:** a one-line fix does not need a document. Multi-file, new
abstractions, or anything touching a contract does — **and so does a bug fix
whose class sweep touches more than one surface**, which is most of them here.
"It's a bug, not a feature" is not an exemption; the playbook's bug-fix path
has its own design-doc step for that reason. If unsure, write three bullets and
ask if that is enough.

**Exception — a task that references an existing prototype (rule 22):** the
prototype IS the design. Do not write a design doc, do not propose
alternatives, do not "improve" it. Replicate it 1:1 and hand the replica
over for review; the doc, if one is wanted at all, comes after acceptance.

**Systems & pipeline design checklist (2026-12-21, ECS GPU HLS postmortem):**
When designing a backend pipeline, async worker, media/compute job, or infra
rollout, include these five checks in the design note BEFORE coding — missing
them turned a "working" GPU renderer into 9× slower scheduling, 152 s CPU
fallback, flickers, and blurry streams in production:

1. **Real-workload stress matrix & heterogeneous isolation:** enumerate actual
   production extremes (per-axis hardware limits like H.264 NVENC's 4096-px
   edge cap, not just total pixels), mixed fast/slow item types (never lock
   plain video behind one 3D-world straggler lane — split execution groups),
   and non-deterministic assumptions (ECDSA signatures are randomized so
   quantized expiry never stabilizes URLs; OpenGL vs Vulkan driver determinism).
2. **Explicit `purpose` with safe default:** when one pipeline serves different
   trade-offs (e.g., `preview` speed-first vs `export` quality-first), pass
   `purpose` explicitly into a pure policy function and default to the strictest
   path so fast-path shortcuts never leak into fidelity-critical outputs.
3. **Never trade product quality for ops capacity:** when replacing an existing
   path, anchor quality to its real baseline (e.g., 23 Mbps export) and solve
   queue backpressure by scaling capacity, not silently shedding resolution or
   bitrate.
4. **Multi-entry concurrency & read/write state closure:** list every trigger
   that can enqueue the same work (debounce save, share-link copy, manual sync)
   and add lease/dedup markers; ensure state reconciliation does not rely solely
   on one reader role (e.g., guest-only share links left rows stuck in `armed`
   until a cron + admin reconciler settled them from S3).
5. **Standard protocol over brittle shortcuts:** prefer a minimal spec-compliant
   operation (e.g., rewriting ~20 bytes of fMP4 `tfdt`/`sidx`/`mfhd` headers for
   zero-discontinuity HLS) over convenience flags (`#EXT-X-DISCONTINUITY` per
   segment) that native players like Safari handle poorly.

### 22. Prototype tasks: replicate 1:1 FIRST, Peter reviews, THEN tests, THEN backend hardening (standing instruction, Peter 2026-09-15)

Meegle 14294602 sub-02: Peter pointed at `moodio-ui` for the interaction.
I read the prototype's markup, wrote a design doc, got it confirmed, did
TDD, three browser runs, an adversarial review round, five-locale copy —
hours of work — and then he opened it: "你完成的和 moodio-ui 中的样式完全
不一致呀". The dialog was the app's own panel chrome with descriptions the
prototype never had. Everything downstream of the replica (tests, review,
i18n guards) had verified the wrong thing, and the one deliverable he
actually asked for — a 1:1 copy of the prototype — was the part not done.
His words: "连我最初想要的 1:1 复刻原型这个任务都没有完成，更不要提后续的测试了".

The order for any task that names a prototype, mockup, or reference UI:

1. **Replicate fast.** Render the prototype (screenshot + computed styles),
   build the same thing in the app with the same geometry, copy and
   structure, screenshot mine beside it, hand BOTH over. Minutes to an
   hour, not a day. No design doc, no options, no tests yet, no review
   agents, no i18n sweep. tsc green is enough to hand over.
2. **Peter reviews the replica.** Fix what he points at. Repeat until he
   accepts. Nothing below this line starts before acceptance — every hour
   spent below it before acceptance is wasted when the replica is wrong.
3. **Then tests + polish**: the guard tests, the locale sweep, the failure
   cases, the harness runs.
4. **Then backend stability**: concurrency, caps, error codes, the review
   round, the DB checks.

**1:1 means the same options in the same order, too.** After the restyle
Peter asked why the dialog had seven cards when the prototype has four. I
had derived the list from the repo's document-type registry and then asked
him whether to trim it — deriving from the codebase what the reference
already states, and turning my deviation into a question for him. When a
reference exists, every enumerable thing on the screen (options, order,
labels, icons, copy) comes from the reference; the codebase supplies only
what the reference cannot (ids, routes). A deviation is a defect to fix,
not a question to ask.

**A reference app's BEHAVIOUR is a rule to derive, not an option to offer.**
Meegle 15308241 (2026-10-12): Peter sent three CapCut screenshots of
"闭合空隙". I offered him three abstract rules to choose from; he picked
one, then a batch rule, both of which his own screenshots contradicted
(a lane with a clip at the click point still moved). It took four more
screenshots and "先摸清楚剪映的逻辑，告知我，然后再工作" before I measured
every screenshot (pixel edges → frames) and found the one rule that fit
all seven. When the reference shows behaviour: measure each screenshot,
state the rule that explains ALL of them with a per-screenshot table, list
the cases no screenshot shows — THEN ask about only those. Options offered
before the derivation make Peter choose blind, and his answer then
overrides the reference he gave.

**And 1:1 covers every screen the flow touches, not the first one.** Third
round, same day: the dialog now matched, and Peter opened the RESULT —
the imported page still had the app's own header (section label, small
serif title), no meta row, the app's editor typography, opened in compare
view; and the chooser refused `.doc`, which the prototype accepts. I had
compared the one screen he first complained about and stopped. Before
handing a replica over, walk the prototype's flow end to end (entry →
dialog → result page → toast → the sidebar row it creates) and measure
every screen; the format list and copy are part of the screen.

This inverts my default (design → tests → build → verify → report). The
default optimises for not shipping bugs; for a prototype task the bug
that matters is "not what he asked for", and only his eyes find it. The
same applies to any task where the acceptance criterion is visual and the
reference exists: the reference is the spec, the replica is the first
deliverable, everything else waits.

**When the surface already ships, the first deliverable is the DIFF, not the
replica** (Peter 2026-10-16, Editing tab vs a whole-product demo):
「demo中不是每个UI都是要变的……列出来和当前UI/UX不一致的，然后我去逐个验收并做取舍；只有
完成1后你才能再去产出最终的UI/UX报告以及交互json，否则又会出现之前“挤牙膏”式的修改」.
A product-vision demo against a shipping screen is not a change list: 1:1 would
build what he rejects, and finding the differences one review at a time is the
toothpaste pattern. Run BOTH, hand over every difference as one ledger with
demo|current crops and a decision per item (R1); turn his decisions into the
final spec plus an interaction JSON — the acceptance oracle replayed before every
hand-off (R2); only then stage A (R3). No code before R2 is accepted. Method,
JSON shape and scripts: [`ui-replication.md`](../ui-replication.md).

### 23. `ccl-skills` is DISABLED, not merely opt-in — recall one by name for a genuine risk gate (Peter 2026-09-15, 2026-09-19, switched off 2026-09-20)

The pack (product-rd-workflow, web-react-dev, multi-agent-delegation, code-review,
testing-strategy…) was loaded through its hooks four times in one session; its
gates pushed the work toward design docs, delegation charters and coverage sweeps
while the replica was still wrong. Peter: "ccl-skills 要慎用，这个 skills 会花费
大量 token 和时间……特别是上述这种任务，简直就是浪费时间". Again on 2026-09-19 —
"ccl-skills 太慢了，以后慎用" — mid-task, watching a forced `defect-diagnosis` load
land in the middle of a one-file bug fix.

Measured on 2026-09-20, which is why it is now off rather than discouraged:

| | |
| --- | --- |
| SKILL.md bodies | **1.00 MB** across 33 skills |
| all markdown | **9.25 MB / 598 files** |
| one owner | product-rd-workflow 75 KB ≈ 21K tokens; skill-extraction-workflow 114 KB |
| a typical delivery's routing | 5 owners (product-rd → worktree-isolation → testing-strategy → code-review → defect-diagnosis) ≈ **70K tokens of process prose before the first line of code is read** |
| hook surface | every Edit/Write, every Bash, every UserPromptSubmit, every Stop, SubagentStart/Stop, Compact |
| opt-out switch | **none** — `hooks/skill-loading.py` has no env or config escape; disabling the plugin is the only lever |

So `enabledPlugins["ccl-skills@ccl-skills"]` is `false` in
`~/.claude/settings.json`. **Settings are read at session start** (rule 7): the
session that flips it still has the hooks registered, and only the next one is
clean.

- Never invoke a `ccl-skills:*` skill on my own initiative — not for routing, not
  for review, not because a hook's text suggests it.
- Recall one **by name** for a genuine backend risk gate (money, permissions, data
  loss, migrations, a cross-repo contract): say "this is a risk class, I am
  loading feature-risk-router", re-enable if needed, load **that one**, and do not
  follow its routing into further loads or dispatches.
- If a hook checkpoint ever blocks an edit, load the one it names, once, continue,
  and say in the report that the load was forced — so a slow turn is not read as
  my choice.
- The hook checkpoint fires on the first source EDIT, so if the plugin is ever back
  on, finish the reading and the diagnosis BEFORE touching a file: by then the load
  buys nothing and can be answered in one pass.

**The honest accounting, and the reason this is not trading stability for speed.**
Rule 22's session ran the full ccl process and the deliverable was still wrong; the
canvas overlay class (rule 3) was closed by an independent review, not by a ccl
gate. The pack was never delivering the guarantee it was being paid for. What
replaces it costs a small fraction:

1. the repo's own gates — tsc, the whole suite, scoped eslint (the hardest of them);
2. **one** adversarial diff pass (a single subagent with a numbered checklist, or
   `/codex`) — Peter's review is the one that matters for UI;
3. targeted mutation where a new assertion could pass vacuously or guards a
   high-risk boundary (rule 6 of the done table);
4. calling a changed route on the running app (rule 29);
5. the scope ledger (rule 30) for the half neither testing nor review ever covered.

**Do not spend more time configuring a gate than the gate can return.** In the
session that produced this skill I burned time on `review_gate.sh` plan schemas and
never got a single run to completion because HEAD kept moving. If a gate is not
returning value, say so and move on.

**Do not build a second lightweight process pack instead.** This skill already is
one. A second copy splits the source of truth and doubles the maintenance; the
only part of ccl-skills worth reproducing is the part that is not prose — a hook,
which is deterministic and costs nothing until it fires.

### 24. Use the current real-product QA instruction (updated 2026-11-12)

Same session, one step later. After the cloud-doc editor replica I spent
two-plus hours driving it through headless Chrome on the shared `:3000`
(1–4 s per request, 60–90 s to open one pane, minted token expiring
unnoticed, waits on the wrong selector) and still did not reach the
interaction that crashed for Peter within ten seconds of clicking. Peter:
"目前先不要用无头浏览器去验证，相反可以将 test case 交给我，我去真实交互中去
测试，从而提升研发时间".

That was a 2026-09-15 instruction for a costly shared dev-server loop. Peter's
later novmuser QA instruction explicitly requests Computer Use on the real
product, with the product's agent generating and revising varied work. Treat
the older instruction as history, not a current prohibition.

- For current novmuser author-visible acceptance, run focused code checks and
  then exercise the served product with Computer Use. Record operation IDs,
  saved versions and what survived reload. Do not write the creative content
  yourself when the criterion is agent behavior.
- Avoid unbounded browser exploration and duplicate automation. Give each
  session one acceptance question and stop once its answer is observed.
- If the product is unreachable, report the blocked visual claim and continue
  independent work. Do not convert a synthetic API probe into a real-product
  pass.

### 25. Layer UI, interaction and backend so the prototype replica can be reshaped (Peter 2026-09-16)

Meegle 14294602, subtask 05 review. Peter, confirming the bios-in-outline
design: "你一定要把 UI 和 UX 隔离开，未来 UI 可能还会发生变化，另外一定要隔离
后端逻辑，后端逻辑相对变化少，但是 UI/UX 部分可能还会发生较大的变化，你先按照
原型去快速复刻，从而可以留下充足的时间进行后续的调整".

- Three layers, three homes: **backend** (save cores, routes, agent
  context — changes rarely, keep it free of any UI notion), **interaction
  logic** (what a click does: ordering, search, which row is active,
  version actions — pure modules under `lib/` and hooks, unit-tested),
  **UI** (the markup + CSS that copies the prototype — expected to be
  reshaped, so nothing else may depend on its structure).
- Replicate the prototype fast and 1:1 first (rule 22); the time saved is
  for the reshaping rounds that follow. A component that mixes fetches,
  state and prototype markup is the thing that makes those rounds slow.
  Verify that the deliverable branch contains the referenced native renderer: a
  data-only backport can leave new Markdown under an old plain-text node (Moodio
  onboarding, 2026-10-26). Read back the actual node title and rendered body on
  that branch before handing it over; source-content equality cannot prove UI parity.
  Replacing the old owner can also bypass its rollout gate: Moodio native
  onboarding ignored the legacy `onbguide` check. Carry that gate through entry
  and native action APIs, while preserving durable enrollment and paid receipts.
- Concretely for a studio surface: pure logic in `lib/workstation/<x>.ts`,
  state + handlers in a hook or the surface, markup in the component;
  the server never learns a class name or a layout decision.
- And nothing the prototype or the requirement does not say (Peter, same
  day, on the document scaffolds I had seeded: "上来不需要给定默认的模版，
  原型和需求中都没有规定，你不要自己发散需求"). Where both are silent the
  default is the empty / minimal behaviour; a gap worth filling is an open
  question in the report, not a feature in the commit.
- **Small "helpful" additions count as drift too.** Same story, 2026-09-16
  (storyboard block): a 剧本 / 文档 kind tag on the chat's writing cards
  that the story never asked for ("使用户能区分剧本生成结果" was already met
  by the phase labels), and Peter: "你现在已经开始漂移了，没有的功能为什么要
  随便加". Before committing any element, name the prototype screen or the
  requirement sentence it comes from; if neither exists, it does not ship.
  When he says something is not in the prototype, check `git log
  --diff-filter=A` first: a thing that predates the branch is removed on
  his word without argument, and a thing that IS in the prototype (the
  分镜表's 「撤销删除」, `07-create-assets.js` `renderShotDeletionUndo`) is
  defended with the file and line, not conceded.
- **The same drift at the deliverable level: a skill task touches only the
  skill.** 2026-09-20, the session that produced rules 30–32. Peter asked me to
  design a working method and put it in this skill, presented me with options, and
  ticked "落成约定" for the stage-A seam. I read that as authorization to write
  `docs/ui-first-seam.md` and a new `CLAUDE.md` section in `moodio-agent`. He
  stopped it mid-task: 「停，我不是让你改这个 repo 中的任何东西，我只是让你优化
  peter-delivery，你在当前 repo 的任何改动作废」. A convention he approves is
  approved as a **rule here**, not as a commit in whatever product repo is the
  cwd — that repo has its own review path and inherits the change into every
  future session, so it is a separate decision of his. When the task is
  "improve the skill / the process", every file I touch is under the skill; if
  instantiating a rule in a product repo looks useful, offer it in one line and
  let him ask. Generally: an answer to a design question authorizes the design,
  and each step's blast radius is checked against what he asked for, not against
  what the design implies.
