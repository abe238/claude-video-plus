# Council review of the 28-frame budget (2026-12-07)

Reviewers: agy on Gemini 4 Neon (medium) and Codex on gpt-6.2-astra (medium),
both read-only against the working tree. Every claim below was checked against
the source or reproduced here before being recorded.

## Verdict

**Do not ship the 28-frame budget.** It passed its own blind grading and is
still wrong, for a reason the grading could not see: `max_frames` is not an
output cap. It drives candidate generation and the coverage floor, so lowering
it changes which moments are ever considered. Both reviewers found this
independently and the arithmetic reproduces exactly.

The measurement was not useless, but it measured the wrong object.

## Confirmed problems, most serious first

### 1. The coverage floor collapses, and my own data already showed it (both; reproduced here)

`floor_interval = max(30.0, duration / int(0.30 * budget))`
(`frames.py:63-64, 1036-1045`). Reproduced with the repo's constants:

| video | budget 100 | budget 28 |
|---|---|---|
| 59.8m talk | 119.6s | **448.5s** |
| 22m screencast | 44.0s | **165.2s** |
| 4m cut | 30.0s | 30.0s |

Two things follow. On a 60-minute talk the selector is guaranteed nothing for
**7.5-minute stretches**. On the 22-minute screencast the floor returns to
165s, which is essentially the hole the v2 coverage work existed to close.

**The evidence was in my own results table and I did not interrogate it.** The
59.8m talk returned **22 frames against a cap of 28**, six below the cap. I
recorded that number and moved on. It is not slack; it is the select-stage
floor failing to generate candidates. agy named this from the table alone.

### 2. The premise that the cap "only binds above 28 frames" is false (agy; confirmed)

`auto_fps(240, 100)` targets 80 candidates, one per 3.0s. `auto_fps(240, 28)`
targets 28, one per 8.6s, a 2.9x coarser grid **before** dedup. That is why
the 4-minute screencast moved from 17 frames to 14 although it never
approached either cap. I reported that movement as a risk and treated the
tie as reassurance; the reviewers correctly read it as the grid-shift
mechanism that already disqualified the per-minute cap.

### 3. A reproduced counterexample on a 4-frame output (Astra)

Astra ran a read-only probe with the repo's own `auto_fps` and
`_window_partition`: a 240s black clip with a white card visible from 31-33s.
At budget 100 the uniform fallback kept four frames **including the card**; at
28 it kept three, **all black**. Both exit 0. A synthetic clip is weaker
evidence than a corpus video, but the failure is in the repository's own
selection functions, and it shows the cap can lose the only visual event in a
video whose output is four frames.

### 4. Mode inversion and five neighbors the change does not name (agy; confirmed)

`config.py` returns 50 for `efficient` and 100 for `balanced`. At 28 the
**cheaper mode would emit nearly twice the frames of the default**. Confirmed
by reading the file. Also confirmed: `evidence.py:40`
`DEFAULT_COVERAGE_FRAMES = 32`, so an evidence-mode failure falling back to
balanced would deliver *fewer* frames than evidence mode, breaking the
fail-open promise in `README.md`. Focused `--start/--end` tiers (30/60/80/100),
the `text_anchor_limit` of `(3 * max_frames) // 10`, and TikTok slideshows at
35 slides are all driven by the same constant.

### 5. The test suite fails immediately (both; confirmed)

`tests/test_config.py` asserts `frame_cap("balanced") == 100` and
`frame_cap("anything-else") == 100`. A one-constant change fails there before
the release workflow builds anything, and leaves `SKILL.md`, the setup wizard
and `focus-ranges.md` promising caps the runtime no longer honors.

### 6. The corpus excluded the videos the cap would hurt most (agy; confirmed)

From `../2026-12-default-mode/FRAME-DENSITY.md`, the substantive videos cut
hardest by a 28-cap are the full 22m screencast (63 frames), the 43.5m
screen-share show (73) and the 20.1m talk (48). **None was in the test.** Of
the two test videos that exceeded 28, one is the whiteboard animation whose
entire screen stratum is two claims. Six of the eleven supported screen claims
needed grader ffmpeg upscaling, so the denominator is both small and soft.

## What survives

- **Both reviewers independently proposed the same fix, and it is the real
  candidate: separate candidate supply from delivery.** Keep `auto_fps` and the
  coverage floor as they are, decouple `floor_interval` from the budget with a
  time ceiling, and apply any output cap after dedup, on full-video runs only.
  That cuts reader image tokens without touching which moments are considered,
  which is the one property the rejected cap and this budget both violated.
- agy's duration-tiered output cap, matching the tiers `auto_fps` already has,
  as a better-shaped alternative to a flat number. 41% of the 9-video corpus's
  frames come from two music videos at the 100-frame ceiling.
- The negative result itself. The blind grading was real and the tie was real;
  it simply cannot distinguish "the extra frames were unnecessary" from "the
  grid moved and happened to land somewhere equally good".

## The larger point this settles

agy pulled forward something already recorded in
`../2026-12-default-mode/RESULTS.md:396-398` and verified here: **our text
alone across the corpus is 86,596 tokens against the baseline's 64,459
total.** No frame-side change of any size can make the default path cheaper
than a transcript-only comparator, because the frames are not what put us over
the line. Only routing a question to evidence mode does that.

So the default path's 2.0x is not a tuning problem awaiting a cleverer cap. It
is arithmetic, and every frame-budget experiment in this series, including this
one, was aimed at a target that cannot be reached that way.

## Run facts

Run folder `~/.cache/astra-agy-council/20261207-160430-44771`. agy on
Gemini 4 Neon medium, 20.1 KB; Codex on gpt-6.2-astra at medium effort,
7.5 KB. Both exited 0. Neither failed. Working tree unchanged by the run.
agy could not run shell commands, so its test-suite impact list is from
reading; Astra's counterexample ran ffmpeg and the repo's functions in memory
without invoking the CLI.
