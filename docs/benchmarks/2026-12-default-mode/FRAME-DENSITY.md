# Where the default path's token cost actually goes (2026-12-07)

Status: **the cap is REJECTED. Do not ship it.** A test case built on
2026-12-07 to probe the one risk the council named turned a correct answer into
an abstention. The measurement of where tokens go stands and is still useful;
the remedy does not. See "The case that kills it" below.

The 2026-12 series established that the default path costs about twice the
external transcript-only baseline, because we ship frames and the comparator
ships none. That framing is true and also unhelpful, because it treats every
frame as equally earned. This measures which frames are earned.

## Bad news first

- **The blind re-grade below proves less than it looks.** All four readers
  answered from the transcript and **opened zero frames**, unprompted. So the
  grade shows the cap does not break these two questions; it does not show the
  cap is safe for questions that need frames, because neither question did.
  That is exactly what the frozen set predicts for these videos, and it is why
  the result is reported as a null rather than a win.
- **Two videos, two questions.** Four readings is a small grade, and both keys
  are spoken.
- **A per-minute cap is a blunt instrument.** It is indifferent to content, so
  a genuinely dense four-minute screencast would be cut as hard as a music
  video. Nothing in this corpus tests that case, and it is the case most likely
  to be wrong.
- The frame counts come from the existing corpus-9 balanced runs, so they
  inherit every limitation of that run, including single runs per cell.

## The blind re-grade (added 2026-12-07)

Both arms were run end to end on local copies of the four affected videos, with
captions supplied as sidecars, after the `--no-whisper` sidecar fix made that
possible. Reports were relabeled `R3`, `R4`, `R7`, `R9` under a fixed
non-alphabetical mapping and handed to four independent readers, each given one
question, no answer key, no arm label, and an explicit instruction that a wrong
answer scores worse than an abstention.

| label | video | arm | frames | verdict |
|---|---|---|---|---|
| R4 | `rBpaUICxEhk` | baseline | 38 | correct |
| R3 | `rBpaUICxEhk` | **capped** | 16 | correct |
| R7 | `zQnBQ4tB3ZA` | baseline | 19 | correct |
| R9 | `zQnBQ4tB3ZA` | **capped** | 9 | correct |

**4 of 4 correct in both arms, no abstentions, no hallucinations, no
difference between arms.** Every reader reported opening zero frames; see the
first bullet for why that limits the claim.

Canaries: `9bZkp7q19f0` and `dQw4w9WgXcQ` both exited 0 in both arms, which is
the whole criterion the frozen set sets for them.

Reader tokens measured on these four videos, image tokens from ffprobe
dimensions over 750 and report text over 3.6 characters per token:

| video | arm | frames | image | text | total |
|---|---|---|---|---|---|
| `zQnBQ4tB3ZA` | base | 19 | 3,736 | 2,330 | 6,066 |
| `zQnBQ4tB3ZA` | cap | 9 | 1,769 | 1,796 | **3,565** |
| `rBpaUICxEhk` | base | 38 | 7,471 | 3,263 | 10,734 |
| `rBpaUICxEhk` | cap | 16 | 3,146 | 2,090 | **5,236** |
| `9bZkp7q19f0` | base | 100 | 19,661 | 5,718 | 25,379 |
| `9bZkp7q19f0` | cap | 16 | 3,146 | 1,256 | **4,401** |
| `dQw4w9WgXcQ` | base | 100 | 19,661 | 6,347 | 26,008 |
| `dQw4w9WgXcQ` | cap | 14 | 2,753 | 1,779 | **4,532** |
| **total** | base | 257 | | | 68,186 |
| **total** | **cap** | 55 | | | **17,734 (-74.0%)** |

The text column falls as well as the image column because the report lists
every frame, so a shorter frame list is itself cheaper. The -74% is over the
four affected videos only; the corpus-wide figure stays -43%.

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

## The case that kills it

The corpus had no short, dense screencast, which is the case a per-minute cap
is most likely to damage, so one was built: a 240-second 1280x720 cut of
`ZW6d_2rwcdk` from 10:00 to 14:00, with its captions sliced to match. The cut
contains chapter card #8 at 03:29 clip time, whose title is on screen and in
no caption. Both arms were run and graded blind by independent readers with no
key and no arm label.

| label | arm | frames | reader verdict |
|---|---|---|---|
| R2 | baseline | 17 | **correct**: "Managing Multiple Projects & Sessions", read off a frame, 7 frames opened |
| R5 | **capped at 4/min** | 11 | **ABSTAIN**: "no chapter title card appears anywhere", all 11 frames opened |

**The cap turned a correct answer into an abstention.** No hallucination, which
is the one good thing here.

The mechanism is worse than "fewer frames". Both arms list a frame labeled
`t03m30s`, so the cap looks like a subset of the baseline. It is not. The
baseline chose from 80 candidates and the capped run from 16, so the two runs
sample different grids: `base/frames/frame_0071_t03m30s.jpg` is the title card,
while `cap/frames/frame_0015_t03m30s.jpg`, at the same printed second, is the
IDE. **A cap on the frame budget changes which moments are candidates at all,
so a moment the baseline captured can disappear while the timestamps still
match.** Any future budget change has to be compared on actual frame content,
never on counts or printed timestamps.

Token cost on this clip was 5,898 baseline against 4,423 capped, a 25% saving
for the regression above.

### A second finding, more useful than the cap

Uncapped, this dense screencast drew only **17 frames over 4 minutes, 4.25 per
minute**, nowhere near the 100-frame ceiling. Near-duplicate dedup already
bounds screencast content: 63 of 80 candidates were dropped as duplicates. The
videos that hit 100 frames are music videos precisely because they contain no
near-duplicates. So the frame budget is not actually unbounded on the content
that matters; it is unbounded on content that carries nothing.

And the baseline answered chapter card #8 correctly here, while the full
22-minute run abstained on the same card. The difference is sampling density
near the card: 2.86 frames per minute over 22 minutes misses a 2-second card,
4.25 per minute over 4 minutes catches it. **Q1 is a density problem, not a
detection problem**, which is a cheaper lead than any of the three visual
detectors this series has tried and rejected.

## The density lead, closed with a number

The 4-minute cut suggested Q1 was a density problem. Followed up and it is not
reachable that way.

Raising the budget on the full 22-minute video does nothing. Measured:

| run | selector | candidates | frames kept |
|---|---|---|---|
| default | scene | 70 | 63 |
| `--max-frames 94` | scene | 68 | 60 |

The budget was never the binding constraint. **Candidate supply is.** The scene
selector produced 70 candidates over 1321 seconds, one per 19 seconds, and the
v2 coverage floor only guarantees one per
`max(V2_FLOOR_INTERVAL_SECONDS, duration / (V2_FLOOR_CAP_SHARE * budget))`,
which on this video is `max(30, 1321 / 30)` = **44 seconds**
(`frames.py:63-64, 1036-1045`).

A chapter card is on screen for about 2 to 3 seconds. Guaranteeing one lands
inside it needs roughly 440 candidates on a 22-minute video against the 70
there are now, and the reader would still only see the 100 the cap allows. The
4-minute cut succeeded because the same selector fell back to uniform sampling
at roughly 3-second granularity over a fifth of the duration, not because any
budget was raised.

**So brief on-screen events cannot be caught by raising density at any token
budget worth paying.** That is the argument for detection rather than sampling,
and it means the rejected detector in `INTERSTITIAL-PROBE.md` was aimed at the
right problem with the wrong instrument.

## Chapter metadata as a seek hint: also dead

Both council reviewers proposed using `info.json["chapters"]` timestamps as
cheap candidate windows, since the titles are known to be untrustworthy.
Checked on `ZW6d_2rwcdk`: 21 published chapters against the 7 observed cards,
and **no card falls within 12 seconds of any chapter start**. The nearest is 22
seconds away and most are 25 to 100 seconds off. The uploader's chapter list is
unusable on this video on both axes, titles and timing, so it cannot even serve
as an untrusted seek hint.

## What would have to be settled before shipping

1. ~~A blind re-grade of the four affected videos under the cap.~~ **Done,
   2026-12-07: 4 of 4 in both arms, no difference.** It is a null result on
   two spoken questions, not a demonstration that frames were spare.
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
