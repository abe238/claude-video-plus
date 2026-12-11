# The delivery cap: built, measured, shipped as opt-in (2026-12-07)

The council's fix for the rejected 28-frame budget, implemented. Both
reviewers proposed it independently: separate the candidate budget from the
delivery cap, so reducing reader cost cannot change which moments the selector
considers.

Shipped as `--output-cap N`, **off by default**. No default was changed.

> **Bug found and fixed after publication (reported externally, 2026-12-10).**
> The first implementation collapsed the two caps into one
> `min(max_frames, output_cap)` sample. Even-sampling is not nested: over nine
> survivors n=5 picks `[0,2,4,6,8]` and n=4 picks `[0,3,5,8]`, so the cap was
> *introducing* timestamps 3 and 5 that the uncapped run never chose, breaking
> the one property it exists to guarantee. Fixed by selecting at `max_frames`
> first and then trimming that list. Covered by
> `test_output_cap_is_a_subset_when_max_frames_also_binds`.
>
> Every test here passed against the broken code, and the reason is worth
> recording: they all ran with `max_frames` above the candidate count, where
> the uncapped arm keeps everything and any subset trivially passes. The
> measurements below are unaffected for the same reason: each used the default
> budget of 100 against 41 and 70 candidates, so `max_frames` never bound and
> the reported selections really were subsets. A run combining
> `--max-frames N` with `--output-cap M` would not have been.

## Bad news first

- **A delivery cap of 28 on the 59.8-minute talk scores worse than the
  rejected budget of 28 did.** 9 of 12 against 12 of 12, both blind-graded
  against the same frozen keys. Even-sampling evicted the single frame
  carrying the leaderboard, and with it the MMLU column, the license strings
  and the model names. The budget version kept those by accident: its shifted
  grid happened to place a frame at 24:06 instead of 24:36.
- So the safe mechanism produced the worse outcome here. **Structural safety
  buys predictability, not accuracy.** The eviction policy is content-blind,
  and a content-aware one would be the fourth visual classifier this series
  has attempted, after three rejections.
- **The usable saving is much smaller than the rejected budget promised.** On
  the talk, the largest cap that costs nothing is 32, worth 20% of image
  tokens, against the 45% the budget appeared to offer before the council
  took it apart.
- One grader's reading of the model-name column at cap 32 came from an 8x
  upscale of a blurry 512px frame and it said so: "inferred from shape, not
  crisply resolved". That is the legibility problem documented in
  `RESULTS.md`, unchanged by any of this.

## What was built

`extract_scene_or_uniform` takes `output_cap` alongside `max_frames`:

| knob | governs | effect of lowering it |
|---|---|---|
| `max_frames` | `auto_fps` target, `floor_interval`, gap-fill allowance, uniform extraction | the selector looks at a coarser grid; moments can vanish before they are candidates |
| `output_cap` | the final even-sample only | the same moments are considered; fewer are handed over |

Applied to the scene path and the uniform fallback. In the uniform path the
population is captured before the trim, so `candidate_count` still reports what
the pass actually examined. Gated to full-video runs in `watch.py`, so a
focused `--start`/`--end` range and TikTok slideshows keep their own budgets,
which is what the council required.

`tests/test_output_cap.py` pins the property the design exists for: for the
same video, a capped run and an uncapped run agree on `candidate_count` and
`deduped_count`, and the capped frames are a **subset by timestamp** of the
uncapped frames. A subset cannot contain a moment the uncapped run never saw,
so the grid-shift failure is impossible rather than merely unobserved. Four
tests, failing before the change.

## Measured

End to end, `--detail balanced`, 512x288, candidate counts identical across
every row (41 on the talk, 80 on the screencast), which is the point.

| run | frames | candidates | image tokens | blind score |
|---|---|---|---|---|
| talk, no cap | 40 | 41 | 7,864 | 12/12 |
| talk, `--output-cap 32` | 32 | 41 | 6,291 (**−20%**) | **12/12** |
| talk, `--output-cap 28` | 28 | 41 | 5,505 (−30%) | **9/12** |
| talk, rejected `--max-frames 28` | 22 | **28** | 4,325 | 12/12 (by luck) |
| screencast, no cap | 17 | 80 | 3,342 | — |
| screencast, `--output-cap 20` | 17 | 80 | 3,342 | unchanged |

The screencast row is the clearest demonstration. Under the rejected budget it
moved from 17 frames to 14 although it never approached either number, because
the candidate grid coarsened. Under the delivery cap it is untouched, because
17 is already below 20 and nothing upstream changed.

## Why it is opt-in and not a new default

A default needs a number, and the measurement says the safe number is close to
what the selector already produces: 32 against a natural 40 on the one long
video tested. That is a 20% image-token saving on one video, within sight of
the 7% run-to-run variance this series measured, and the three corpus videos a
cap would bite hardest are still unmeasured because of the YouTube rate limit.

The flag is worth shipping anyway. Anyone who wants fewer frames today reaches
for `--max-frames`, which silently moves the candidate grid; `--output-cap` is
the correct tool for that intent and now exists, with the subset property
enforced by tests.

## What would make a default defensible

1. The three untested corpus videos the council named: the full 22-minute
   screencast, the 43.5-minute screen-share, the 20.1-minute talk.
2. A retention policy better than even-sampling, which is where the loss
   actually occurred. Every content-aware candidate so far has been rejected,
   so the honest prior is that this fails too.
3. A duration-tiered cap rather than a flat one, matching the tiers `auto_fps`
   already has.
