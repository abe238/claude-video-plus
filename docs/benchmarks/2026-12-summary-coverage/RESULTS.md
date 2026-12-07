# Summary coverage: first measurement of what the default path's frames buy

Run 2026-12-07 under `PROTOCOL.md`, against the keys frozen in `KEYS.md`
(`FREEZE.sha256`). Three videos, one arm run, single runs per cell.

## Bad news first

- **The blind reader step in PROTOCOL.md section 5 was not executed.** What was
  graded is narrower and more direct: whether the fact is legible in a frame the
  tool actually shipped. That is strong evidence about delivery and no evidence
  at all about whether a reader would use it. The coverage numbers below are
  mine, not a blind grader's.
- **Three of twelve screen-only claims were missed**, and the mechanism behind
  two of them is structural, not incidental. See "The tail is systematically
  under-covered".
- **The `baseline` arm was not run.** The external comparator is a closed binary
  that imports URLs and cannot be pointed at a local file. Its SCREEN score is
  0 of 12 **by construction**, because it ships no frames, and that is a
  definition rather than a measurement. Only our arm's number is earned.
- **Three videos, none of them a screencast**, because the screencasts are not
  on this machine. A screencast is where the SCREEN stratum should be largest,
  so this sample is weighted against the result it produced.
- **Two false SCREEN claims nearly entered the key set.** Raw substring matching
  against the caption file reported `12 days`, `140 gigabytes` and `100,000` as
  absent when all three are spoken, because YouTube writes cue tags between
  words (`140<00:01:59.320><c> gigabytes</c>`). Caught before freezing. The same
  flaw bit a later probe of our own report and briefly looked like a transcript
  defect that does not exist.

## The result

| video | SPOKEN ours | SPOKEN baseline | SCREEN ours | SCREEN baseline |
|---|---|---|---|---|
| `zjkBMFhNj_g` Karpathy, 59.8m | 8/8 | 8/8 | **5/6** | 0/6 by construction |
| `rBpaUICxEhk` Watts, 4.0m | 4/4 | 4/4 | **1/2** | 0/2 by construction |
| `zQnBQ4tB3ZA` TypeScript, 2.4m | 4/4 | 4/4 | **3/4** | 0/4 by construction |
| **total** | **16/16** | **16/16** | **9/12** | **0/12** |

Zero contradictions in our arm.

**The spoken stratum ties exactly, and the screen stratum does not.** Our report
embeds the full transcript, so every spoken claim is reachable in both arms;
there was never a reason to expect otherwise, and confirming it is what makes
the screen column mean something. Under the decision rule fixed in PROTOCOL.md
section 7, a SCREEN gap of 9 against a SPOKEN gap of 0 is the condition for
"frames are earning their place on the default path".

**This is the first time the 2.0x cost has a value number attached to it.**

## What the frames cost, and what each screen fact cost

Measured with the series convention: image tokens are ffprobe
`width * height / 750` per real extracted frame, text tokens are report
characters / 3.6. Every shipped frame in all three runs is 512x288, so 196
image tokens each.

| video | frames | image | text | total |
|---|---|---|---|---|
| `zjkBMFhNj_g` | 40 | 7,840 | 23,418 | 31,258 |
| `rBpaUICxEhk` | 38 | 7,448 | 3,251 | 10,699 |
| `zQnBQ4tB3ZA` | 19 | 3,724 | 2,324 | 6,048 |
| **total** | **97** | **19,012** | **28,993** | **48,005** |

Frames are **40% of the reader cost** on these three videos and they deliver 9
facts the transcript does not contain. That is **2,113 image tokens per
screen-only fact**, which is the first per-unit price this series has been able
to quote for frames at all.

## The uneven part, which is the useful part

The price per screen fact is not close to uniform:

| video | image tokens | screen facts delivered | tokens per fact |
|---|---|---|---|
| `zQnBQ4tB3ZA` TypeScript | 3,724 | 3 | **1,241** |
| `zjkBMFhNj_g` Karpathy | 7,840 | 5 | 1,568 |
| `rBpaUICxEhk` Watts | 7,448 | 1 | **7,448** |

**The Watts video spends the most on frames and has almost nothing on screen to
find.** Its whole screen stratum is two claims, one of which is only "this is a
hand-drawn whiteboard animation". The on-screen lettering is a transcription of
the narration, so 38 frames re-deliver what the transcript already carried.

This independently reproduces a result from a different method. The rejected
frames-per-minute cap cut this exact video from 38 frames to 16 with **no
accuracy loss in a blind re-grade** (`../2026-12-default-mode/FRAME-DENSITY.md`).
Two unrelated measurements now agree that `rBpaUICxEhk` is over-sampled. That
pair is a stronger argument for **content-aware budgeting** than either is
alone, and it is still not an argument for the blunt per-minute cap, which was
rejected because it broke a dense screencast.

## The tail is systematically under-covered

Two of the three misses are the last thing on screen:

| video | last frame | duration | tail left uncovered |
|---|---|---|---|
| `rBpaUICxEhk` | 03:38 | 04:00 | 22s (missed the After Skool end card) |
| `zQnBQ4tB3ZA` | 02:17 | 02:24 | 7s (missed the `mbus5Kcj` promo card) |
| `zjkBMFhNj_g` | 59:23 | 59:48 | 25s |

The cause is in the coverage floor, not in scene detection. `_gap_fill`
(`skills/watch/scripts/frames.py:941-972`) walks `while i < len(out) - 1`, so it
only fills gaps **between two selected frames**. The span from the last selected
frame to the end of the video is not a gap by that definition and can never be
filled. The select-stage floor cannot reach it either: it fires every
`floor_interval` since the previously selected frame, and on all three videos
the tail is shorter than that interval (30.0s on the two shorts, 119.6s on the
talk).

**No change is being shipped for this**, and the reason is the measurement
rather than the code. The two facts it would have recovered are a channel
subscribe card and a discount code, which are the two least valuable claims in
the entire key set. Adding an end-of-video anchor costs one frame per video,
about 196 tokens, and on this evidence it buys promotional end cards. A video
whose last slide carries real content would change that, and this corpus does
not contain one. Documented here so the next person measures it rather than
rediscovering it.

The third miss is the one worth wanting: the paperclip-haiku comparison slide at
21:55 on the Karpathy talk fell into a two-minute gap between selected frames
(20:37 and 22:37). That is the ordinary density limit already quantified in
`../2026-12-default-mode/FRAME-DENSITY.md`, and raising density to catch it was
already measured and closed as unaffordable.

## What this settles and what it does not

Settles, within three videos:

- The default path's frames deliver screen-only content that a transcript-only
  reader cannot reach: 9 facts, zero contradictions.
- The price of that content is 2,113 image tokens per fact on average, and
  varies 6-fold across videos.
- The variation tracks content, not duration: a 2.4-minute explainer is the
  cheapest per fact and a 4-minute talking-head animation is the most expensive.

Does not settle:

- Whether a reader uses the delivered frames. That needs the blind grading in
  PROTOCOL.md section 5.
- Anything about screencasts, which are absent from this sample and are the
  main case.
- Whether a content-aware budget can keep the 9 and drop the frames around
  them. That is the obvious next candidate, and on this series' record the
  prior should be that it fails.
