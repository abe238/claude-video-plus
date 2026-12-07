# Summary coverage: a preregistered protocol for the default path (2026-12-07)

Status: **preregistration. No arm has been graded. No default-path report has been
read by the author of this file.** The claim keys do not exist yet; section 4
says exactly how they will be built, and section 7 states the decision rule
before any number exists to fit it to.

## 1. Why this exists

The 2026-12 series measured the default path's cost and never measured its
value. From `../2026-12-default-mode/RESULTS.md`: the default path costs 126,788
reader tokens against 61,596 for an external transcript-only baseline, about
2.0x, because we ship frames and the comparator ships none. On the question
path, where both axes were measured, the skill wins both (41,424 against 58,524,
29% less, and 3/6 against 0/6 with zero hallucinations). The default path has no
such pair of numbers.

**The existing frozen set cannot supply them.** Its own header says the keys were
"authored from each video's captions (source of truth)"
(`../2026-07-bakeoff/corpus9/QUESTIONS-FROZEN.md:1`). Every key is therefore
answerable from the transcript alone, which puts a transcript-only baseline at
the ceiling by construction and makes every frame look unearned no matter what
it contains. That is not a measurement of frames; it is a restatement of how the
keys were written.

So the question this protocol answers is narrow and it is the only one worth
asking about the default path: **on content a summary reader actually has to
cover, how much of it is reachable only by looking at the screen, and does our
default path deliver that part?**

## 2. What is measured

One number per arm per video, plus an error count:

- **Coverage**: of N preregistered claims, how many the arm's report supports.
- **Contradiction**: how many claims the report states wrongly. Scored
  separately from omission, never netted against coverage. An omission is a
  cost; a contradiction is a defect.

Cost is not re-measured here. It is already measured, by the convention this
series uses: image tokens are ffprobe `width * height / 750` per real extracted
frame, text tokens are report characters / 3.6.

## 3. Arms

| arm | what it is |
|---|---|
| `ours` | `watch.py <video> --detail balanced`, the default path, no question |
| `baseline` | the external transcript-only comparator from the 2026-12 series, frames = 0 |

The patched `83da59f` control is a separate question (`../2026-12-default-mode/run-upstream-control.sh`)
and is not an arm here. It compares our build against upstream; this protocol
compares our default path against having no frames at all.

## 4. How the claims are built, and why that construction is not rigged

Each video gets its claims in two declared strata. The ratio is not fixed in
advance across videos: it is whatever the video actually contains, and reporting
it per stratum is most of the result.

### SPOKEN stratum

Authored from the caption track only. Both arms have the captions, so this
stratum measures summarization quality and nothing else. A large gap here would
be a finding about our report format, not about frames.

### SCREEN stratum

Authored from a **selector-independent uniform frame sweep**, never from our
selector's output. This is the load-bearing rule. If the keys came from the
frames our selector chose, our arm would be graded on its own answer sheet, the
exact train-on-test failure that disqualified the interstitial detector
(`../2026-12-default-mode/COUNCIL-2026-12-07.md`, problem 3).

The sweep is fixed here, before it runs:

- Interval `max(20.0, duration / 120)` seconds, so no video contributes more
  than 120 frames and short videos are not swept finer than 20s.
- Analysis width 640, which is the tested floor for this corpus; 320 lost a
  known card in an earlier probe.
- One frame per interval, no scene detection, no dedup, no scoring. The sweep is
  `sweep.py` in this folder and shares no code with `frames.py`.

A claim enters the SCREEN stratum only if it is visible in a swept frame **and**
absent from the caption track. The absence is checked mechanically against the
captions, not by recollection.

### Out of scope, deliberately

Brief interstitials, chapter title cards on screen for 2 to 3 seconds, are **not**
eligible. A 20-second sweep cannot see them, and the density question is already
closed with a number: guaranteeing a hit on a 2-second card needs roughly 440
candidates on a 22-minute video against the 70 that exist
(`../2026-12-default-mode/FRAME-DENSITY.md`). This protocol measures persistent
on-screen content: slides, code, tables, diagrams, terminal output.

### Freeze

When the claims are written, `KEYS.md` is hashed and the hash is committed in
`FREEZE.sha256` **before any arm is run or read**. The repository rule that
applies is the one in the earlier frozen set: any candidate that touches
selection code must freeze keys by hash rather than publish them in the clear.

## 5. Grading

Blind, one claim set per video, one report per reader.

- The reader gets one report, relabeled, with no arm label.
- The reader gets the claim list, because for coverage grading the claims are
  the instrument rather than the answer sheet. What the reader does not get is
  the arm, the strata labels, or any indication of which claims are expected to
  be found. Stating it as "no key" in an earlier draft of this file was
  self-contradictory and is corrected here.
- The reader is asked, per claim, one of: **supported**, **absent**,
  **contradicted**, and must quote the supporting line or name the frame file.
- The reader is told explicitly that marking a claim supported without a quote
  is worse than marking it absent.
- A reader never sees both arms for the same video.

## 6. Scope today, stated honestly

Media on this machine right now limits the first execution to three substantive
videos, and that is a real limitation of the result, not a detail:

| video | duration | type | media |
|---|---|---|---|
| `zjkBMFhNj_g` Karpathy, Intro to LLMs | 59.8m | slide talk | local |
| `rBpaUICxEhk` Alan Watts | 4.0m | short | local |
| `zQnBQ4tB3ZA` TypeScript in 100 Seconds | 2.4m | short explainer | local |

The two music canaries are local and stay unscored canaries. The other four
corpus videos, including both screencasts, are **not** on this machine. They
matter most, because a screencast is where the SCREEN stratum should be largest,
so a first result on these three is weighted toward content where frames are
least likely to pay. Fetching the rest goes slowly and stops on any 429 or bot
check, per the standing rule.

## 7. The decision rule, fixed before any number exists

This is the part that stops the result from being narrated after the fact.

- **If SCREEN coverage for `ours` exceeds `baseline` by a margin larger than the
  SPOKEN gap**, frames are earning their place on the default path, and the 2.0x
  cost has a measured value attached for the first time.
- **If the SCREEN stratum is near-empty on a video**, that video's default path
  should not be shipping frames at all, and the right change is content-aware,
  not a blunt per-minute cap. A per-minute cap was already built and rejected on
  measurement: it turned a correct answer into an abstention on a dense
  screencast (`../2026-12-default-mode/FRAME-DENSITY.md`).
- **If `ours` and `baseline` tie on both strata**, the default path's frames are
  not paying for themselves on this corpus, and that is the answer. It would be
  the fourth negative result in this series and it would get published the same
  way the other three were.
- **Any contradiction in `ours` outranks every coverage number.** The
  zero-hallucination record is the thing most worth keeping.

## 8. What this protocol cannot settle

- Three videos, no screencast, single runs per cell. It is a first measurement,
  not a verdict on the default path.
- The claims are authored by the same party that built the tool. The sweep rule
  in section 4 is the mitigation, and it is a real one, because the sweep cannot
  see what the selector chose. It is not the same as an independent author.
- Coverage of a preregistered claim set is a proxy for summary value. A report
  can cover every claim and still read badly.
