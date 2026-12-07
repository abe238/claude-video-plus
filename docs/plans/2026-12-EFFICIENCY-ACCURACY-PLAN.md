# 2026-12 efficiency and accuracy plan (revision 2, post-council)

Goal: be the most token-efficient AND the most accurate video input for a coding
agent. Revision 2 exists because revision 1's headline item was falsified, by
this repo's own frame data and by two outside reviews. The original is in git
history; this file is the plan of record.

Measured against `docs/benchmarks/2026-12-default-mode/PROTOCOL.md` (amendments
in section "Protocol amendments" below, all frozen before any candidate run).

## What revision 1 got wrong

Revision 1 proposed scoring "visual necessity" from the caption track and
scaling the frame budget by it. Two independent reviews called that unsound for
screencasts, and our own corpus proves them right.

Frames and image-token share per video, `ours-balanced`, measured 2026-12-07:

| video | frames | image share of reader cost |
|---|---|---|
| Gangnam (music canary) | 100 (the cap) | 76% |
| Rick Astley (music canary) | 100 (the cap) | 75% |
| repo roundup, talk 43m | 73 | 43% |
| Claude Code, screencast 22m | 63 | 49% |
| TED talk 20m | 48 | 37% |
| Karpathy, talk 60m | 40 | 27% |
| Alan Watts, short 4m | 38 | 69% |
| TypeScript, short 2.4m | 19 | 61% |
| **Python OOP, screencast 15m** | **11 (fewest)** | 29% |

The selector allocates by visual CHANGE, and change is anti-correlated with
information. A music video's hard cuts saturate the cap. A static code editor,
where the screen is the entire content, gets the fewest frames in the corpus.

A caption-derived score would have pushed the same lever the wrong way again: a
clearly narrated screencast has no bare deixis, high word density, no silent
stretches, so it scores "transcript stands alone" and loses even more frames.
The signal has to be information density, not change and not narration style.

## Confirmed constraints the plan must respect

Verified at source during the council pass, each one a thing revision 1 would
have broken:

- `references/structural-analysis.md:10-17` **requires** `--detail balanced` for
  whole-timeline coverage and forbids running that mode from evidence output.
- `watch.py:590-594` falls back evidence to balanced on failure, described in
  the code as the deterministic control sampler. Balanced is a safety net.
- Existing installs carry `WATCH_DETAIL=balanced` in `~/.config/watch/.env`.
- `evidence.py:59` already has a `DEICTIC_RE`, used at `:423` and `:458`. Deictic
  cueing is extended shipped code, not a new feature, and no new script file is
  added, so `tools/build_skill_bundle.py:15-21`'s `RUNTIME_SCRIPTS` allowlist
  stays untouched.
- `transcribe.py:148` emits segments as `start`/`end` in float **seconds**. Any
  detector must consume that contract, not a millisecond schema.
- `frames.py:577` `text_anchor_limit` returns 0 for caps 1-3, so shrinking a
  budget silently no-ops `--text-anchors` and `--boundary-anchors`.
- `download.py:326` already caps descriptions at 2,000 chars, and the
  description is the only feature with a measured accuracy win (18/18 versus
  17/18 in July). It is not a token problem and will not be gated.
- Repo token convention is `chars/3.6` (`tests/test_skill_progressive_disclosure.py:25`),
  not `chars/4`.
- `AGENTS.md`: optimization claims are measured against untouched upstream
  `83da59f`.

## Items

### F1 - Stop spending frames where there is no information (defect fix)

Problem: a music video receives 100 frames because its cuts look like scene
changes. This is a defect under any reading, not a behavior preference.

Change: after candidate selection and before extraction, score each candidate
frame's information density with FFmpeg plus stdlib only: edge or luma-variance
statistics over a low-resolution decode, reusing the existing `_changed_cell_pct`
machinery in `frames.py:854-920` and the decode pattern in `boundaries.py:19-127`.
Frames whose density is below threshold do not earn a slot, and the uniform-fill
path stops topping up to the cap on low-density material. Whole-timeline
coverage is preserved explicitly: opening, middle and close always keep a frame
so structural analysis and the evidence fallback stay intact.

Files: `frames.py`, `vision.py` (density helpers live beside the existing
scorers), `watch.py` (report line naming the density decision).

Measurable win: the two canaries from 25,808 and 26,364 reader tokens to under
6,000 each, with no change to any scored question's answer.

Verification: corpus rerun; the canary rows; a unit test that a synthetic
low-density clip yields a small frame set and a synthetic text-heavy clip does
not.

Risk: a dark or low-contrast but genuinely informative scene scoring as empty.
Mitigated by the always-keep timeline anchors and by thresholding on relative
rather than absolute density. Neighbors that must agree: `text_anchor_limit`
callers, `extract_slides`, `extract_storyboard_frames`, the focused-range path,
and the report header's frame count, which must report the frames actually
handed to the reader, not the selector's intent.

### F2 - Earn frames where the words point but never name

Problem: `SKILL.md:141` asks the model to notice "look here" cues and re-run
with `--timestamps`, which is judgment, unmeasured and usually skipped. Evidence
mode already automates it; balanced does not.

Change: promote `evidence.py`'s `DEICTIC_RE` into a shared helper both paths
call, and tighten it with the two filters validated against a labeled sample:
the cue must end the utterance (nothing names the referent afterward) and
existential "there is / here are" is excluded. On the labeled sample this
reproduced an external tool's three flagged moments exactly, with zero false
positives over 427 segments, while a looser pronominal variant produced five
anaphoric false positives. Pin a frame at each surviving cue.

Files: `evidence.py` (regex moves to a shared helper), `frames.py`, `watch.py`,
`references/flags.md`. Cue timestamps are tracked separately from `_manual_cues`
so an automatic pin can never evict a user's explicit `--timestamps`.

Measurable win: accuracy on the F4 visual question set, where the answer is on
screen at a moment the words point at.

Verification: F4 question set, blind graded; a unit test on the terminal-position
and existential filters using the labeled sample's three positives and five
known-negative lines.

Risk: low and additive. The tightened regex is strictly narrower than the
shipped one on the sample, so evidence mode cannot lose cues it has today. That
must be proven by test, not assumed.

### F3 - Route question-bearing calls to the mode that already wins

Problem: evidence mode is the only arm beating the baseline (-29% on the five
videos where it engages), yet it only runs when a question is passed explicitly.

Change: `SKILL.md` instructs that `/watch <url> <question>` uses
`--detail evidence --question "..."` by default, keeping balanced for
question-less summaries and structural analysis.

Files: `SKILL.md`, `references/flags.md`. Documentation only, no code path
changes, and the detailed text goes in `flags.md` to stay under
`MAX_SKILL_MD_CHARS = 20_000`.

Measurable win: on the corpus's question-bearing cases, the default path moves
from balanced cost to evidence cost.

Risk: evidence mode retrieval can miss, which happened once in July and was
fixed. The existing fallback to balanced stays, and `MIN_EVIDENCE_SECONDS` (540)
still gates short videos.

### A2 - Coverage map in the report

Unchanged from revision 1 except for scope honesty: every corpus video uses
native captions, so this is a unit-tested correctness improvement and is NOT
part of the token or accuracy claim. Record interval and outcome where each
chunk is processed, including an unattempted tail, and mark native-caption holes
`unknown` rather than inferring silence.

Files: `transcription.py`, `transcription_adapters.py`, `watch.py`, tests.

### F4 - A question set that can discriminate, with a holdout

Problem: every arm scores 2/2 on spoken questions, so the corpus cannot show an
accuracy win. Revision 1's answer was fairly called a stacked deck: the same
party authored the questions, chose the timestamps, and would then tune a
threshold against them.

Change, with the fairness machinery the reviews demanded:

1. Questions come from a neutral fixed-interval frame grid (one frame per 60 to
   150 seconds at 1280px, straight from ffmpeg), never from any arm's selector.
2. Every candidate question is then attacked by an adversary holding only the
   caption transcript. Anything it can answer, or nearly answer, is dropped.
   This already removed a proper-noun question whose owner handle appeared in
   the uploader description.
3. Questions are split into deictic-cued and non-deictic strata, so F2 cannot be
   credited for frames it would never have pinned.
4. Thresholds are tuned on a development set of videos that are NOT in corpus-9,
   locked, and only then run against corpus-9 once.

Files: `docs/benchmarks/2026-12-default-mode/QUESTIONS.md`,
`ANSWER-KEYS.sha256`, `DEV-SET.md`.

### D1 - VAD: investigate and document, do not delete

Revision 1 said delete. That was wrong twice. `config.py:27-30` documents
`WATCH_VAD` as a detected Silero model for whisper-cli, so these are live
user-facing keys feeding a function that returns `[]`: a regressed feature, not
dead config. Deleting them would break anyone who set them. Also, revision 1's
claim of a duplicated `language = _whisper_language(...)` line was false, it is
called exactly once at `transcription_adapters.py:700`, and the claim is
withdrawn.

Change: document the current state in code where the dead path is, and open an
issue. No deletion, no silent re-enable, in this release.

### Deferred

- **E3, ranged media fetch**: deferred by the owner; download wait is not a pain
  point and a short stream would corrupt frame timestamps.
- **A4, chunk-seam overlap**: touches every adapter at once, so it goes in its
  own batch with its own old-versus-new table.
- **Description gating**: dropped outright, see constraints above.

## Protocol amendments (frozen with this commit, before any candidate run)

1. **Scoring separates correctness from abstention.** For an answerable visual
   question: 2 requires the keyed fact plus a supporting timestamp; an honest
   "no visual evidence available" earns 0 factual credit but is recorded
   separately as an abstention rather than a hallucination. Revision 1's rubric
   scored that refusal as correct, which let a candidate pass by dropping the
   very frame the question needed.
2. **Token convention is `chars/3.6`**, matching the repo.
3. **Arms add untouched upstream `83da59f`** under identical accounting, as
   `AGENTS.md` requires, with `ours-balanced` as the user-regression comparator
   and the external importer as a transcript-only token floor.
4. **The headline total covers substantive videos only.** Canaries are reported
   in their own table. Revision 1's 178,960 included 52,172 of canary cost, 29%
   of the total, against zero scored questions.
5. **Development and confirmatory sets are disjoint.** Thresholds are tuned on
   the dev set; corpus-9 runs once, after the candidate is frozen.
6. **Per-question rows.** Cost is published per arm and question, with text and
   image cost split, because evidence mode's cost depends on the question asked.
7. **Disclosed inconsistency from revision 1**: the protocol cited evidence mode
   at 38% below the baseline while the plan table showed 42% above it. Both are
   real measurements of different questions on the same video, which is exactly
   why amendment 6 exists.

## Order

1. Freeze F4 questions and the dev set.
2. F1 plus F2 (the detector feeds F2's pins, the density probe feeds F1).
3. F3, A2, D1.
4. Dev-set tuning, lock thresholds.
5. Corpus-9 confirmatory run, blind grading, publish with every loss.

## What would make this plan wrong

- Density scoring cannot tell a code editor from a stage shot on real video.
  Then F1 ships as a canary-only cap and the token claim shrinks to the music
  cases.
- Pinned cue frames do not improve visual-question accuracy over evenly spaced
  frames at the same token budget. That comparison is a required arm, not an
  optional one.
- The candidate loses a single scored question against `ours-balanced`. Then it
  does not ship as a default at any token saving.
