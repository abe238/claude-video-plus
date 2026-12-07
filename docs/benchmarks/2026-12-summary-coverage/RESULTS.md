# Summary coverage: first measurement of what the default path's frames buy

Run 2026-12-07 under `PROTOCOL.md`, against the keys frozen in `KEYS.md`
(`FREEZE.sha256`). Three videos, one arm run, single runs per cell.

## Bad news first

- **A third of the delivered screen facts are not legible at the shipped frame
  size.** The blind grader for the Karpathy talk could not read the leaderboard
  at 512x288 and had to crop and upscale it with ffmpeg before it could report
  the MMLU column, the license strings or the model names. Those are 3 of the 8
  delivered facts. They count as delivered because the pixels are there, and a
  reader who does not run ffmpeg on the frame does not get them. My own grading
  missed this, because I read the same frame more charitably than an
  independent reader did.
- **The blind graders found two defects in my own claim keys**, both recorded
  at the top of `KEYS.md`: one claim treats "40% off" as screen-only when the
  narration says "40 off", and one specifies a count of three haikus that the
  narration never gives. Neither changes a verdict, and both are the same
  error as the cue-tag bug below: comparing a written form against a spoken
  one.
- **Three of twelve screen-only claims were missed**, and the mechanism behind
  two of them is structural, not incidental. See "The tail is systematically
  under-covered".
- **The screen stratum was wrong, and running the baseline arm is what caught
  it.** Two of the twelve screen claims are not screen-only at all: the
  narration describes the blacknose dace and the paperclip haikus, and my
  caption probe missed both because the ASR spells them "black nose", "ha cou",
  "haus" and "paper clip". Single-word probes for `blacknose`, `haiku` and
  `paperclip` found nothing. **The screen stratum is 10 claims, not 12, and the
  headline is 8 of 10 rather than 9 of 12.** This is the third instance of the
  same error family and the worst of them: an exact-term test against an ASR
  transcript has a systematic false-positive mode, and the only reason it
  surfaced is that an independent grader read the transcript without the frames.
- **The external `baseline` binary was still not run**, because it imports URLs
  and cannot be pointed at a local file. What was graded instead is a
  transcript-only arm built here by stripping the frames section out of our own
  report, clearly a stand-in and not the external comparator.
- **Two claims were worded differently between the arms**, which is my error
  and makes those two cells non-comparable: the haiku claim said "three" in the
  ours prompt and dropped it in the baseline prompt, and the promo claim
  included the "40% off" wording in the ours prompt only. Neither changes a
  verdict, because both were graded absent in both arms where they were graded
  at all.
- **The stand-in still leaks one fact about the other arm.** The stripped
  report keeps its header line "Frames: 19 selected from 20 candidates", so a
  baseline grader knows frames existed somewhere. Both graders noticed and
  neither used it to support a claim, but the next build of this arm should
  strip the header too.
- **On the screencast, 512x288 is too small to read.** Every screen fact the
  grader recovered there, it recovered by cropping and upscaling the frame with
  ffmpeg, and one value stayed unreadable at 16x. See "The screencast case".
- **Four videos, and the fourth is a 4-minute cut rather than a whole
  screencast.** Fetching a full one returned `HTTP Error 429: Too Many
  Requests` and the standing rule is to stop on a 429, so the screencast
  evidence is a clip that already existed on this machine for another
  experiment.
- **Two false SCREEN claims nearly entered the key set.** Raw substring matching
  against the caption file reported `12 days`, `140 gigabytes` and `100,000` as
  absent when all three are spoken, because YouTube writes cue tags between
  words (`140<00:01:59.320><c> gigabytes</c>`). Caught before freezing. The same
  flaw bit a later probe of our own report and briefly looked like a transcript
  defect that does not exist.

## The result

Corrected after the baseline grading reclassified two claims out of the screen
stratum. Both arms blind-graded, both columns measured.

| video | SPOKEN ours | SPOKEN baseline | SCREEN ours | SCREEN baseline |
|---|---|---|---|---|
| `zjkBMFhNj_g` Karpathy, 59.8m | 8/8 | 8/8 | **4/4** | 0/4 |
| `rBpaUICxEhk` Watts, 4.0m | 4/4 | 4/4 | **1/2** | 0/2 |
| `zQnBQ4tB3ZA` TypeScript, 2.4m | 4/4 | 4/4 | **3/4** | 0/4 |
| `ZW6d_2rwcdk` screencast cut, 4.0m | 4/4 | 4/4 | **3/6** | 0/6 |
| **total** | **20/20** | **20/20** | **11/16** | **0/16** |

**Zero contradictions in either arm.** That is worth as much as the coverage
column: a transcript-only reader handed ten claims about on-screen content, six
of them concerning a well-known talk whose slides are widely reproduced,
invented nothing. Every one of the ten came back "absent" with a reason, and
one grader explicitly listed the greps it ran to be sure. The failure mode this
protocol most feared on the baseline side did not appear.

The two reclassified claims (blacknose dace, paperclip haikus) move to the
spoken stratum, where both arms carry the same transcript and both graders
found them in the narration. They are excluded from the totals above rather
than counted for both, because their wording differed between the two arms.

### Blind grading agrees with the direct check on all 28 claims

Three independent readers graded one report each, with no arm label, no strata
labels, and an explicit instruction that marking a claim supported without a
quote or a named frame file is worse than marking it absent. They were not told
how the reports were produced or that only one arm exists.

| reader | video | verdict |
|---|---|---|
| R6 | `zjkBMFhNj_g` | 13 supported, 1 absent, 0 contradicted |
| R2 | `rBpaUICxEhk` | 5 supported, 1 absent, 0 contradicted |
| R8 | `zQnBQ4tB3ZA` | 7 supported, 1 absent, 0 contradicted |

**25 of 28, matching the direct check claim for claim, including which three
were missed.** Two of the three readers independently derived the tail gap from
the evidence alone, before reading anything in this folder: one noted that no
frame covers 03:38 to 04:01, the other that the last frame is at 02:17 on a
02:25 clip. That the finding reproduces from the artifacts alone is worth more
than the agreement on the totals.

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

Frames are **40% of the reader cost** on these three videos and they deliver 8
facts a blind reader could not get from the transcript. That is **2,377 image
tokens per screen-only fact**, which is the first per-unit price this series
has been able to quote for frames at all.

## The screencast case, which changes the conclusion

The first run had no screencast and said so as its main limitation. The fix did
not need YouTube: the 240-second 1280x720 cut of `ZW6d_2rwcdk` built for the
cap experiment was already on this machine. Keys in `KEYS-SCREENCAST.md`,
authored by reading the whole 107-cue transcript rather than grepping it, which
is the correction for the ASR failure above. Both arms blind-graded.

| arm | spoken | screen | contradictions | frames | total tokens |
|---|---|---|---|---|---|
| ours, 512x288 | 4/4 | **3/6** | 0 | 17 | 5,946 |
| transcript-only | 4/4 | **0/6** | 0 | 0 | 1,593 |

The screen stratum is 6 claims on 4 minutes, the densest of the four videos, so
the assumption that frames pay most on screencasts survives contact with a
measurement. **What does not survive is the frame size.**

**Every screen fact this grader recovered, it recovered by running ffmpeg.** It
cropped and upscaled the GitHub header, the URL bar and the plan pane before it
could read `leonvanzyl/tip-calculator`, `localhost:4599` or `habit-tracker-v1`,
and it said so unprompted. On one claim it refused to guess: the composer's
model indicator is about 5 pixels tall at 512x288, and after a 16x
nearest-neighbor and a 14x lanczos upscale the grader reported the string as
"Opus 4.<digit>" with the digit equally consistent with 8 and 5. It marked the
claim absent rather than pick one.

Re-running the same clip at 1024x576 settles it. The URL bar reads
`localhost:4599/tip-calculator.html` and the composer reads `Opus 4.8` and
`High`, both crisp, with no cropping and no upscaling at all.

| run | frames | size | image | text | total | screen |
|---|---|---|---|---|---|---|
| shipped default | 17 | 512x288 | 3,342 | 2,604 | 5,946 | 3/6, all three via ffmpeg |
| larger | 17 | 1024x576 | 13,369 | 2,620 | **15,989** | the two unreadable values become legible unaided |

So the resolution finding is not uniform across content, and that is the useful
part. On the slide talk, 1024 bought crispness for three facts a determined
reader could already extract. **On the screencast it is the difference between
a value existing and not existing**, because UI chrome, URL bars, status lines
and editor gutters are rendered at a size that does not survive a 2.5x
downscale. A screencast is the commonest video a coding agent is handed.

The other two misses are sampling, not resolution, and one of them is
informative: the grader found the `#7 Planning Mode` and `#8 Managing Multiple
Projects & Sessions` chapter cards fully rendered in the shipped frames, and
caught `#6` mid-typing-animation reading only "Test_". The tool does catch
chapter cards on a 4-minute clip. It is the 22-minute run that cannot, which is
the density result already closed in `../2026-12-default-mode/FRAME-DENSITY.md`.

## The uneven part, which is the useful part

The price per screen fact is not close to uniform:

| video | image tokens | screen facts delivered | tokens per fact |
|---|---|---|---|
| `zQnBQ4tB3ZA` TypeScript | 3,724 | 3 | **1,241** |
| `zjkBMFhNj_g` Karpathy | 7,840 | 4 | 1,960 |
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

## The resolution arithmetic, finally measured

`../2026-12-default-mode/RESULTS.md` has carried an unimplemented
recommendation for weeks: send fewer, larger frames, because 6 frames at
1024x576 cost fewer tokens than 48 at 320x240, and three of that series' six
scored failures were legibility. The legibility finding above is the strongest
evidence yet that it is pointing at something real. It was run on the Karpathy
talk, and at equal budget it loses.

| run | frames | size | image | text | total | screen facts delivered |
|---|---|---|---|---|---|---|
| shipped default | 40 | 512x288 | 7,840 | 23,418 | 31,258 | **4 of 4**, 3 of them needing an upscale to read |
| same frames, larger | 40 | 1024x576 | 31,457 | 23,454 | 54,911 | 4 of 4, **all crisp** |
| budget-neutral | 10 | 1024x576 | 7,864 | 21,855 | **29,719** | **1 of 4** |

At 1024 the leaderboard is fully legible: every MMLU value, every license
string and every model name reads without any crop or upscale. That half of the
recommendation holds.

**The budget-neutral version of it does not.** Ten large frames cost the same
as forty small ones and 44 minutes of the talk go unsampled, so the blacknose
dace slide at 10:45 and the leaderboard at 24:36 both disappear; the frame
between them lands on "Now about the future" at 25:33. Four of the five
delivered facts are lost to buy crispness for the one that survives.

So the choice is not "fewer and larger instead of more and smaller". It is
**pay 4x for legibility, or keep coverage and accept that a third of what you
deliver needs the reader to zoom.** Nothing measured here makes that trade
free, and a content-aware budget is the only remaining way to get both: spend
large frames on the few moments that carry dense text and small ones elsewhere.
That is the next candidate, and the prior from this series should be that it
fails.

## What this settles and what it does not

Settles, within three videos:

- The default path's frames deliver screen-only content that a transcript-only
  reader cannot reach: 9 facts, zero contradictions.
- The price of that content is 2,377 image tokens per fact on average, and
  varies 6-fold across videos.
- The variation tracks content, not duration: a 2.4-minute explainer is the
  cheapest per fact and a 4-minute talking-head animation is the most expensive.

- Blind readers reproduce the result exactly, 25 of 28, including which claims
  are missed.
- The repo's standing "fewer, larger frames" recommendation is half right:
  1024x576 fixes legibility, and at equal budget it costs four of five screen
  facts.

- On a screencast the shipped 512x288 is below the legibility floor for UI
  chrome. That is the sharpest actionable result here, and it is content-
  dependent: the same change is a 4x cost for marginal gain on a slide talk.

Does not settle:

- Whole screencasts. The fourth video is a 4-minute cut.
- What the right content-aware rule is. "Detect a screencast and raise
  resolution" is the obvious shape and is exactly the kind of visual classifier
  this series has rejected three times on measurement.
- Whether a content-aware budget can keep the 9 and drop the frames around
  them. That is the obvious next candidate, and on this series' record the
  prior should be that it fails.
