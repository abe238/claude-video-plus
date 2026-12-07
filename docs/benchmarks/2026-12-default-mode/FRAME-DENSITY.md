# Where the default path's token cost actually goes (2026-12-07)

Status: **measurement plus a proposed cap, not shipped.** The cap is held for
council and adversarial review with the interstitial probe.

The 2026-12 series established that the default path costs about twice the
external transcript-only baseline, because we ship frames and the comparator
ships none. That framing is true and also unhelpful, because it treats every
frame as equally earned. This measures which frames are earned.

## Bad news first

- **No accuracy was re-measured here.** Everything below is a token
  measurement plus an argument from the frozen question sets about why the
  dropped frames are not load-bearing. That argument is not a blind re-grade,
  and a blind re-grade on the four affected videos is the work this does not
  do.
- **A per-minute cap is a blunt instrument.** It is indifferent to content, so
  a genuinely dense four-minute screencast would be cut as hard as a music
  video. Nothing in this corpus tests that case.
- The frame counts come from the existing corpus-9 balanced runs, so they
  inherit every limitation of that run, including single runs per cell.

## The measurement

Frames per minute across the nine-video corpus, with durations and frame
counts measured from the real run artifacts:

| video | length | frames | frames/min |
|---|---|---|---|
| `dQw4w9WgXcQ` Rick Astley | 3.6m | 100 | **28.16** |
| `9bZkp7q19f0` Gangnam Style | 4.2m | 100 | **23.79** |
| `rBpaUICxEhk` Alan Watts | 4.0m | 38 | 9.47 |
| `zQnBQ4tB3ZA` TypeScript in 100 Seconds | 2.4m | 19 | 7.88 |
| `ZW6d_2rwcdk` screencast | 22.0m | 63 | 2.86 |
| `iG9CE55wbtY` | 20.1m | 48 | 2.39 |
| `QacqRZ0vsD4` screen-share show | 43.5m | 73 | 1.68 |
| `ZDa-Z5JzLYM` | 15.4m | 11 | 0.71 |
| `zjkBMFhNj_g` slide lecture | 59.8m | 40 | 0.67 |

**Frame density varies 42-fold across the corpus, and the ordering is driven by
visual change rate rather than by information.** The two densest entries are
music videos. The sparsest is a sixty-minute technical lecture. The selector
allocates by how much the picture moves, and a music video moves constantly
while carrying almost nothing a reader can retrieve.

Total: 492 frames, 92,209 image tokens, using the repo convention
`(width * height) / 750` with dimensions measured by ffprobe on the real
extracted frames rather than assumed.

## What a frames-per-minute cap would cost

| cap | frames | image tokens | change |
|---|---|---|---|
| none (today) | 492 | 92,209 | — |
| 6 per minute | 319 | 58,196 | **-36.9%** |
| **4 per minute** | **290** | **52,494** | **-43.1%** |
| 3 per minute | 276 | 49,742 | -46.1% |

At 4 per minute only four of the nine videos change at all:

| video | frames now | under cap |
|---|---|---|
| `9bZkp7q19f0` | 100 | 16 |
| `dQw4w9WgXcQ` | 100 | 14 |
| `rBpaUICxEhk` | 38 | 16 |
| `zQnBQ4tB3ZA` | 19 | 9 |

None of the three videos carrying the 2026-12 screen-evidence questions is
touched, because all three already sit below the cap.

## Why the dropped frames look unearned

Checked against `../2026-07-bakeoff/corpus9/QUESTIONS-FROZEN.md`:

- `9bZkp7q19f0` and `dQw4w9WgXcQ` are **unscored canaries**. The frozen set
  lists them only as "does the tool run without crashing?". They answer no
  question in any suite, and together they consume **200 of 492 frames, 41% of
  every frame the corpus produces**.
- `rBpaUICxEhk` asks for Watts's central analogy for life, and `zQnBQ4tB3ZA`
  asks what TypeScript adds to JavaScript. Both keys are spoken, so both are
  answerable from the transcript alone and neither depends on a frame.

So the 43% token cut falls almost entirely on frames that no frozen question
has ever needed. That is an argument, not a result; see the first bullet.

## What would have to be settled before shipping

1. A blind re-grade of the four affected videos under the cap, against the
   2026-07 frozen keys, scored the same way as the original 18/18.
2. A case the corpus lacks: a short, genuinely dense screencast, where a
   per-minute cap would cut real evidence. Without one, the cap is untested
   where it is most likely to be wrong.
3. Interaction with the existing cap and with the dedup pass. The two music
   videos are at the 100-frame ceiling today, so the selector already wanted
   more than it got, and the frames that survive are post-dedup and therefore
   visually distinct. Distinct is not informative, which is the same wall every
   visual signal in this series has hit.
4. Whether the cap belongs in the shared budget function rather than in each
   caller.
