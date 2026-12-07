# 2026-12 results: token cost, and what we actually cannot read

Run date 2026-12-07, one machine, local transcription only, no cloud ASR in any
arm. Protocol preregistered at `81c9042` before any scored run.

**Bad news first, because it is the most useful thing in this document: on
questions whose answer is visible on screen, this skill answered 1 of 6 at its
shipped defaults.** An external transcript-only tool answered 0 of 6. Both
results are near the floor. The visual advantage this project claims over a
transcript-only tool is real in principle and mostly unrealized in practice,
and the two causes are now isolated and measured.

## Arms

| arm | what it is |
|---|---|
| `ours-balanced` | the shipped default, scene-aware frames |
| `ours-evidence` | question-aware retrieval, engages with a question on videos over 9 minutes |
| `baseline-transcript` | an external transcript-only importer, pinned release, documented defaults, zero frames |

Reader tokens = text characters / 4 plus, per frame, (width x height) / 750 with
dimensions measured by ffprobe. **The repo convention is chars/3.6**
(`tests/test_skill_progressive_disclosure.py:25`), so every text figure below
understates by about 11%. The relative comparisons are unaffected because the
same convention is applied to every arm. Future runs use 3.6.

## Token cost, corpus of 9 captioned videos

| video | type | baseline | ours-balanced | ours-evidence |
|---|---|---|---|---|
| Ken Robinson TED | talk 20m | 6,172 | 13,376 | 8,775 |
| Python OOP | screencast 15m | 5,176 | 7,563 | 7,538 |
| Claude Code | screencast 22m | 8,844 | 25,569 | **2,477** |
| repo roundup | talk 43m | 16,976 | 33,692 | **11,505** |
| Karpathy LLMs | talk 60m | 21,356 | 29,679 | **11,129** |
| Alan Watts | short 4m | 1,518 | 10,816 | n/a |
| TypeScript 100s | short 2.4m | 1,554 | 6,093 | n/a |
| Gangnam | music canary | 1,091 | 25,808 | n/a |
| Rick Astley | music canary | 1,772 | 26,364 | n/a |

Substantive videos only (canaries excluded, per the protocol): baseline 61,596,
ours-balanced 126,788. **Our default costs roughly twice the baseline.**

On the five videos where evidence mode engages: baseline 58,524, ours-evidence
41,424, **29% below the baseline**. Per video it ranges from 72% cheaper to 42%
more expensive, because evidence cost depends on the question: the same 20-minute
talk cost 3,830 tokens for a narrow question and 8,775 for a broad one.

Canaries, reported separately because they answer no scored question: our
default spends 25,808 and 26,364 tokens on music videos that carry nothing a
reader needs, against the baseline's 1,091 and 1,772. Both hit the 100-frame
cap because the frame selector allocates by visual change and hard cuts look
like scene changes.

Measured run-to-run variance on one short video was 7% (5,678 versus 6,093), so
no difference under about 10% in this document should be treated as real.

### What the 2.0x does and does not establish

Stated precisely, because the headline is easy to read as more than it is, in
either direction.

**On the question path, the only path where both axes were measured, we win
both.** Evidence mode costs 41,424 against the baseline's 58,524, 29% less, and
scores 3/6 against 0/6 with zero hallucinations in roughly sixty gradings. That
is cheaper and more accurate at the same time, on the same questions.

**The 2.0x figure is a cost comparison with no value comparison attached.** It
comes from the default path on substantive videos, 126,788 against 61,596. No
summary benchmark exists in this repository, so nothing measures what the extra
spend buys on the task the default path is actually for. That cuts both ways
and should be read both ways:

- It is not established that the default path loses on efficiency, because
  the comparator produces zero frames and therefore cannot answer a question
  about the screen at all. On the six screen questions the same default path
  scored 1/6 against the baseline's 0/6.
- It is equally not established that the extra spend is justified. "We ship
  frames and they do not" is an explanation, not evidence. Until a frozen
  summary benchmark exists, the honest statement is that the default path's
  cost is measured and its value is not.

**Partly answered on 2026-12-07.** That frozen summary benchmark now exists at
`../2026-12-summary-coverage/`, with claim keys hash-frozen before any arm ran
and a screen stratum authored from a selector-independent uniform sweep rather
than from our own frames. Both arms were blind-graded by independent readers.
On three videos the default path delivers **8 of 10 screen-only facts against
0 of 10** for a transcript-only arm, the spoken stratum ties 16/16, and there
are zero contradictions on either side, at 2,377 image tokens per screen-only
fact. So the default path's value is no longer unmeasured.

A fourth video, a 4-minute screencast cut, was added the same day and brings
the totals to **11 of 16 screen facts against 0 of 16**, spoken 20/20, zero
contradictions on either side.

Two caveats belong next to those numbers. The stratum was corrected downward
once already, because the baseline grading showed two "screen-only" claims were
spoken (the ASR spells them "black nose" and "ha cou", which defeated an
exact-term probe). And **legibility, not selection, is now the binding
constraint**: on the screencast every screen fact the grader recovered required
cropping and upscaling the frame with ffmpeg, and one value stayed unreadable
at 16x and became crisp only when the clip was re-run at 1024x576.

**Run on 2026-12-07; it is half right.** See "The resolution arithmetic,
finally measured" in `../2026-12-summary-coverage/RESULTS.md`. On the Karpathy
talk, 1024x576 does fix legibility, and it matters more than expected: a blind
grader could not read the leaderboard at the shipped 512x288 without cropping
and upscaling it first, which covers 3 of the 9 screen facts the default path
delivers. But at equal token budget, 10 large frames in place of 40 small ones
deliver 1 of 6 screen facts instead of 5. Fewer and larger is not free.

**The one experiment that would settle it** is the repo's own unimplemented
recommendation from "The resolution arithmetic" above: 6 frames at 1024x576
cost fewer tokens than 48 frames at 320x240, so the default path could send
far fewer, far larger frames at equal or lower cost. Three of the six scored
failures were legibility, which that would fix. Two were coverage, which it
would make worse, and the 2026-12-07 cap experiment in `FRAME-DENSITY.md`
showed coverage loss is real and costs a correct answer. So it is a genuine
trade with evidence on both sides, and it needs the summary benchmark first,
not another frame heuristic.

## Spoken-question accuracy: saturated, no separation

Two graders per answer, labels withheld, keys frozen 2026-07. Every arm scored
2/2 on every spoken question tested, including the transcript-only baseline.
Spoken content is a solved problem for all three tools and cannot discriminate
between them.

## Screen-evidence accuracy: the real finding

Six questions whose answers appear only on screen, authored from a neutral
fixed-interval frame grid, each one attacked by an adversary holding only the
caption transcript so anything a transcript could answer was dropped. Scoring
separates being right from being honest: an abstention earns no factual credit
and is recorded as an abstention rather than a hallucination.

| arm | factual | fully correct | abstained | hallucinated |
|---|---|---|---|---|
| ours-evidence | 2/12 | 1/6 | 5 | 0 |
| ours-balanced | 2/12 | 1/6 | 5 | 0 |
| baseline-transcript | 0/12 | 0/6 | 6 | 0 |

**Zero hallucinations in 18 gradings.** Every arm that could not read something
said so plainly. For a tool feeding a coding agent this matters more than the
score: a wrong answer gets acted on, an abstention gets a second look.

### Why we only scored 1 of 6

An oracle arm settles the attribution. For each question the exact keyed frame
was extracted at the reader's own resolution and handed to a reader alone:

| question | key | readable at 512px (our default) | readable at 1024px |
|---|---|---|---|
| chapter card title | Managing Multiple Projects | yes | yes |
| preview port | 4599 | **no** | yes |
| paper title | PIXELRAG: Web Screenshots Beat Text... | yes, strained | yes |
| HN counts | 147 points, 76 comments | **no** | yes |
| diagram label | Ethernet | yes | yes |
| leaderboard rating | 1125 | **no** | yes |

So the six failures split in two:

1. **Resolution, 3 of 6.** The port, the thread counts and the Elo rating were
   illegible at 512px even in the correct frame, and all three read correctly at
   1024px. This is a defect in our defaults, not a selection failure.
2. **Selection, 2 of 6.** The chapter card and the paper title were legible at
   our resolution but never captured. On the chapter-card question the reader
   received 8 frames and none contained the card.

### The resolution arithmetic

Fewer large frames cost less than many small ones:

| configuration | image tokens |
|---|---|
| 48 frames at 320x240 (our balanced on a 20m talk) | 4,896 |
| 6 frames at 1024x576 | 4,716 |
| 12 frames at 512x288 (evidence mode today) | 2,364 |
| 3 frames at 1024x576 | 2,358 |

Six readable frames cost less than 48 unreadable ones. The lever was never how
many frames to send; it is sending few enough that each can be large enough to
read.

## Candidate measurement: raising resolution did not move the score

v1.6.1 made `numeric-guard` and `deictic-cue` frames 1024px. Re-run of the same
six questions, same blind protocol:

| arm | factual | fully correct | abstained | hallucinated |
|---|---|---|---|---|
| v1.6.0 evidence (512px) | 2/12 | 1/6 | 5 | 0 |
| v1.6.1 candidate (1024px text frames) | 2/12 | 1/6 | 5 | 0 |

No change. Total cost over the six questions went slightly DOWN, 64,900 to
63,862 reader tokens, so the legibility was free, but it bought no answers.

**Why**, from the readers' own notes: the remaining failures are not blurry
frames, they are missing moments. The chapter card, the README paper title, the
Hacker News card and the leaderboard slide were never extracted at all. Only
one failure (the port number) had the right moment captured and unreadable, and
the guard did not fire there because the port is never spoken.

### A dead end worth recording

An intermediate build promoted the first N frames to 1024 whenever the question
asked for an exact value and the transcript held no anchor. It was built,
measured, and reverted:

| | frames | widths | result |
|---|---|---|---|
| before promotion | 12 | all 512 | right moment captured (11:36) but illegible |
| with promotion | 3 | all 1024 | readable frames at 00:40, 03:00, 04:53; right moment gone |

Same score, worse evidence. Trading coverage for legibility without knowing
which frame holds the answer is a net loss. Promotion needs relevance, which
the frame stage does not have.

What shipped instead: keep full coverage at the cheap width, and when an
exact-value question has no transcript anchor, tell the reader in the report to
re-run with `--timestamps <MM:SS> --resolution 1024` on the moment it finds.
That is a two-step path to a correct answer rather than a one-step path to a
confident wrong one.

## Question-peak placement: the first change that moved the score

v1.7.0 places a frame at the top-scoring span of the two best chapters, as a
text frame at 1024px, instead of relying on chapter-start anchors alone.

| build | factual | fully correct | abstained | hallucinated | cost over 6 questions |
|---|---|---|---|---|---|
| baseline, transcript-only | 0/12 | 0/6 | 6 | 0 | n/a, zero frames |
| v1.6.0, 512px frames | 2/12 | 1/6 | 5 | 0 | 64,900 |
| v1.6.1, text frames at 1024 | 2/12 | 1/6 | 5 | 0 | 63,862 |
| **v1.7.0, question-peak** | **4/12** | **2/6** | 4 | 0 | 65,367 |

The cost spread across all three builds is 2.4%, inside the measured 7%
run-to-run variance, so the accuracy came free.

What changed on the question that flipped: the leaderboard question had
selected the right chapter all along (21:05-25:43) and still never saw the
leaderboard, because the chapter anchor fires at 21:15 and the slide is at
22:30. The peak frame lands at 23:58 and the answer reads straight off it:
"Claude-2 has an Arena Elo rating of 1125."

### Why the other four still abstain

Question-peak aims with the transcript, so it lands when the question's words
are spoken near the visual and misses when they are not:

| question | where the answer is | where the peak landed | why |
|---|---|---|---|
| port number | address bar at 11:36 | elsewhere | the port is never spoken |
| README paper title | 14:00 | 15:41 | the paper is never named aloud |
| HN points and comments | card at 30:00 | 27:33 | counts are never spoken |
| chapter card #8 | a title card | no card in any frame | cards carry no speech at all |

That is the honest ceiling of a lexical signal: it cannot aim at pixels it has
no words for. Closing those four needs a visual signal, which this release does
not have and which the rejected density probe did not provide.

## Correction: the harness inflated our own text numbers

Every `ours-*` figure in this document was produced with a deep `--out-dir`
under a scratch path, and the report prints each frame's absolute path on its
own line. That made our text envelope look worse than it is in normal use,
where the working directory is a system temp path.

Re-measured on the TED talk with the default working directory:

| | as benchmarked | default working dir | external baseline |
|---|---|---|---|
| Frames section | 10,031 chars | **6,454 chars** | n/a, no frames |
| text tokens | 8,477 | **7,557** | 6,166 |
| image tokens | 4,896 | 4,896 | 0 |
| total | 13,376 | **12,453** | 6,172 |

The conclusion survives, at 2.0x rather than 2.2x: our default still costs
about twice a transcript-only tool, and the cause is still that we ship images
and a slightly larger text envelope for the same captions. But the published
per-video `ours-balanced` numbers above are high by roughly 900 tokens on a
48-frame run, and anyone reproducing this should use the default working
directory.

### Residual text waste, measured and deliberately NOT taken

The frame list repeats a 93-character absolute path on all 48 lines, about
4,464 characters, when the directory is already printed once above. Collapsing
to bare filenames would save roughly 780 tokens, about 6% of our text.

Not doing it: the reading agent calls Read on those paths, and Read needs them
absolute. Trading a risk of unreadable frames for 6% of text is a bad deal when
frames are the capability the whole comparison turns on. Recorded here so the
next person weighing it has the number rather than the intuition.

## The budget bug, and the third point

v1.6.1 charged a 1024px frame four slots out of a 12-frame budget. That
conflated two limits that bound different things: the count bounds how many
images the reader must look at, and pixels bound cost. Measured consequence:
runs spent about 10k tokens against a 25k cap while discarding coverage they
had already paid for, and one run fell from 6 frames to 3, losing the moment
its question needed.

Separating them (one count slot per frame, real token cost against the token
cap) produced the third correct answer:

| build | factual | fully correct | abstained | hallucinated |
|---|---|---|---|---|
| baseline, transcript-only | 0/12 | 0/6 | 6 | 0 |
| v1.6.0 / v1.6.1 | 2/12 | 1/6 | 5 | 0 |
| v1.7.0, question-peak | 4/12 | 2/6 | 4 | 0 |
| **v1.7.1, budget fix** | **6/12** | **3/6** | 3 | 0 |

The question that flipped is the Hacker News card. Its frame came back at
30:44 and 1024px, carrying "HACKER NEWS · 147 POINTS, 76 COMMENTS", and the
reader noted the transcript states no numbers anywhere: the answer exists only
in pixels, which is exactly what this benchmark was built to measure. Image
cost for that run was 5,309 tokens across 12 frames.

### The three that still abstain

| question | status |
|---|---|
| chapter card #8 | no frame ever captures the card; it is a brief full-screen interstitial nobody narrates. **A later probe recovers it**: see `INTERSTITIAL-PROBE.md`, held for review rather than shipped |
| README paper credit | frames land on other parts of the same README |
| preview port | the right moment (11:36) IS captured, at 512px, where the digits are unreadable |

The port case is the instructive one: selection succeeded and resolution
failed, and no lexical signal can promote that frame because the port is never
spoken. The shipped behavior for it is honest rather than clever: the report
tells the reader to re-run with `--timestamps 11:36 --resolution 1024`.

### A gap this work exposed but did not fix

Evidence mode refuses local files ("evidence mode currently supports URL
sources with captions") and silently falls back to balanced. A local screen
recording is a common case for a coding agent, and the only mode measured below
the external baseline will not serve it. Found while building an offline
iteration path, filed rather than fixed here.

## Scene-shift frames: the second dead end

After question-peak moved the score, the obvious next move was a visual signal
for the questions no one narrates (a title card, a README view, a card showing
points and comments). Evidence mode never used the scene detector, so frames
were placed at scene changes inside the question's chapter.

Result on the five questions that ran: **2 of 5 correct, identical to
question-peak alone**, while frame counts fell (one question went from 6 frames
to 3, because each scene-shift frame is a text frame costing 4 budget slots).
No gain, real cost. Reverted; the shipped build is question-peak only.

Two findings from it are worth keeping:

1. **ffmpeg's 0.4 scene-detection default is blind to screen-share content.**
   On the chapter holding the Hacker News card, thresholds 0.4 and 0.2 found
   zero changes while 0.1 found three, scoring 0.11 to 0.15. A slide swapping
   inside a fixed layout with a static webcam inset moves far fewer pixels than
   a camera cut. Anyone reusing scene detection on tutorial or screen-share
   footage needs a much lower threshold and a hard cap, so the cap bounds cost
   rather than the threshold.
2. **A change signal does not locate an answer.** It locates a change. The
   detector correctly found shifts at 29:47 and 30:33 around the card, and the
   run still abstained, because the frames the budget kept were chosen by a
   signal that does not know what it is looking at.

### Measurement note: the run was cut short

One question (the port number) could not be re-measured in this build: its run
died on a YouTube bot check (`acquisition failed: login_required`) after heavy
fetching across the day's benchmarking. The comparison above is therefore five
questions against the same five, not six. No conclusion here rests on the
missing one.

## What shipped in this release

Two instruction changes, both backed by the measurements above, and no change to
the frame engine:

1. A specific question on a video over 9 minutes routes to `--detail evidence`,
   the only configuration measured below the baseline.
2. A question about exact on-screen text (a number, a URL, a spelling) calls for
   `--resolution 1024`, because 3 of 3 such keys were illegible at the default.

## What was cut, and why

- **A caption-derived "visual necessity" score** that would scale the frame
  budget. Falsified by this repo's own frame data: the selector already starves
  the videos that need frames most (a static code editor got 11 frames, the
  fewest in the corpus, while each music video hit the 100 cap), and a
  caption-based score would have starved the screencast further.
- **An FFmpeg edge-density classifier.** Its apparent 2.92x separation was an
  artifact: the "talking head floor" was a 320x240 source upscaled 4x. See
  `DENSITY-PROBE.md`.
- **Frame-budget shrinking in general.** Our text alone across the corpus is
  86,596 tokens against the baseline's 64,459 total, so no frame-side change can
  make the default win. Only routing to evidence mode can.
- **Description gating**, because descriptions are already capped at 2,000
  characters and are the only feature with a measured accuracy win.
- A coverage map and a VAD cleanup, as unrelated to this claim.

## Honest limits

- **Descriptive only, never a superiority claim.** The 2026-07 protocol requires
  eight question-bearing video families; this set has three videos and six
  scored questions.
- One question (an author name on a slide) was **retired as defective**: the
  keyed frame does not contain the content the question describes. It was
  LLM-authored, which puts the authoring error rate at 1 in 7 and is a reason
  the set stays descriptive.
- Questions were authored by the party that benefits. The neutral grid and the
  caption adversary constrain that; they do not eliminate it.
- The required untouched-upstream control (`83da59f`) was **not run in this
  2026-12 series**, so no number in this document supports a claim against
  upstream. It is not unmeasured in general: `../2026-07-bakeoff/corpus9/RESULTS-tokens.md`
  records ours (v1.2.2) against that same control commit at 23 to 42% fewer
  tokens on substantive videos with a blind judged score of 18/18 against
  upstream's 17/18. That result is five releases old and does not transfer to
  v1.8.0, which changed frame widths, the frame budget and frame placement.
  Re-running it is the first thing the next session should do.
- **The control commit cannot be run untouched on this machine's toolchain.**
  A checkout of `83da59f` was attempted on 2026-12-07 and failed at frame
  extraction: `ffmpeg scene extraction failed: Unrecognized option 'vsync'`,
  zero frames produced, exit 1. The installed binary is ffmpeg 9.1, which
  removed `-vsync`; `skills/watch/scripts/frames.py:71-83` at HEAD probes for
  `-fps_mode` and falls back, but the control predates that fix. So an
  "untouched upstream" frame comparison is not available on ffmpeg 9.x at all.
  Any future control run has to be labeled as a *patched* control: the minimum
  patch is replacing the two `"-vsync", "vfr"` occurrences in the control's
  `frames.py` with `"-fps_mode", "vfr"`. A patched control was prepared and its
  execution was denied by this environment's permission classifier, so no
  frame numbers against `83da59f` appear in this document.
  `run-upstream-control.sh` in this folder does the whole thing in one
  command: it checks out the control in a throwaway worktree, applies and
  announces the ffmpeg 9 patch, runs balanced mode, and cleans up.
  **Run on 2026-12-07 after the owner approved it: see `CONTROL-83da59f.md`
  for the numbers.** On frames we are 48% cheaper than the patched control on
  a screencast and 2.1x more expensive on a 59.8-minute slide talk, and the
  control ships no transcript at all for a local file.
- Transcript parity cannot be assumed either: `parse_vtt` and
  `format_transcript` both changed between `83da59f` and v1.8.0, so a control
  run must measure its own transcript characters rather than inherit ours.
  In the event this was moot on local files: `download.py:27-38` at the
  control hardcodes `"subtitle_path": None` for a local source, so there is no
  control transcript to compare against on that path at all.
- Single runs per cell, against a measured 7% variance.
- The external baseline's internals are a closed binary, so every statement
  about how it works is inference from its output.
