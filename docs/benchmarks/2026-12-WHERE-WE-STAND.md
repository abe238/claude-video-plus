# Efficiency and accuracy: where this actually stands (2026-12-07)

One page, because the evidence is spread across four benchmark folders and the
honest answer is not the same on both paths. Every number here is measured and
linked; nothing is inferred.

## The short version

**We win both axes on the question path. On the default path we cost about
twice the comparator, and we now know, for the first time, what that buys.**

| path | efficiency vs transcript-only baseline | accuracy |
|---|---|---|
| question (`--detail evidence`) | **41,424 vs 58,524, 29% cheaper** | **3/6 vs 0/6**, zero hallucinations |
| default (`--detail balanced`) | **126,788 vs 61,596, about 2.0x** | **11/16 vs 0/16** screen facts, 20/20 spoken both, zero contradictions either side |

Sources: `2026-12-default-mode/RESULTS.md` for the cost rows and the question
path, `2026-12-summary-coverage/RESULTS.md` for the default-path accuracy.

## What is settled

- **The question path wins outright.** Cheaper and more accurate on the same
  questions, across roughly sixty blind gradings. That is the configuration the
  skill recommends when a question is asked, and it is not in doubt.
- **The default path's 2.0x is no longer unexplained.** Four videos, keys
  frozen by hash before any arm ran, a screen stratum authored from a frame
  sweep that shares no code with the selector, both arms blind-graded by
  independent readers who were not told how the reports were produced. Frames
  deliver 11 facts out of 16 that no transcript-only reader could reach. The
  comparator reaches 0 of 16 and **invents none of them**, which is the part of
  the result most worth keeping.
- **Three candidate efficiency wins were built, measured and rejected**: a
  frames-per-minute cap (turned a correct answer into an abstention on a dense
  screencast), an interstitial detector (its luma test cannot see text at all),
  and a corrected classifier v2 (fires on a dark code editor, which is the main
  use case). Each is written up with its disqualifying measurement.

## What is not settled, and why

- ~~There is no untouched-upstream control.~~ **Run on 2026-12-07 once the
  owner approved it; see `2026-12-default-mode/CONTROL-83da59f.md`.** It is a
  patched control, because `83da59f` predates ffmpeg 9 and exits 1 without the
  two-line `-vsync` fix. Headline: on a local file the control produces **no
  transcript at all**, because `download.py:27-38` hardcodes
  `"subtitle_path": None` for local sources, so the caption path exists only
  for URLs. On frames we are mixed against it, 48% cheaper on a screencast and
  2.1x more expensive on a 59.8-minute slide talk. On accuracy against this
  control on local files there is no contest: 20 of 20 spoken claims for
  v1.8.1 against 0 of 20, because the control ships nothing to score.
- **The default path is not shown to win on efficiency, and on current evidence
  it should not try to.** The newest measurement points the other way: on a
  screencast the shipped 512x288 frames are below the legibility floor, and a
  blind grader had to run ffmpeg on every frame it read a fact from. The
  indicated change is to spend **more** on that content, not less. Shipping a
  cost reduction now would be shipping against the measurement.
- **Four videos, one of them a 4-minute cut.** Widening the corpus hit a
  YouTube 429 and stopped there, per the standing rule.

## Why the default path cannot win on tokens, and the sixth rejection

**The 2.0x is arithmetic, not a tuning gap.** Across the corpus our *text
alone* is 86,596 tokens against the transcript-only baseline's 64,459
**total** (`2026-12-default-mode/RESULTS.md:396-398`). We are over the line
before a single frame is counted, so no frame-side change of any size can make
the default path cheaper than that comparator. Only routing a question to
evidence mode can, and there we are already 29% below it.

Every frame-budget experiment in this series was aimed at a target that cannot
be reached that way. The last of them makes the point:

A **28-frame budget**, derived from the control's 19-versus-40 observation,
graded blind against the already-frozen keys: 27% fewer image tokens across
four videos, and not one of 36 verdicts moved. It went to the council and was
**rejected the same day**. `max_frames` is not an output cap; it drives
candidate generation, so 28 raises `floor_interval` on the 59.8-minute talk
from 119.6s to 448.5s and reopens the coverage hole the v2 work closed. The
giveaway was in my own table: the talk returned 22 frames against a cap of 28,
six below the cap, because the floor had stopped producing candidates. A tie
in blind grading cannot distinguish "the frames were unnecessary" from "the
grid moved and got lucky". See `2026-12-summary-coverage/COUNCIL-BUDGET-28.md`.

What both reviewers proposed instead was built the same day and shipped as
`--output-cap`, off by default: separate candidate supply from delivery, so
the capped frames are provably a subset of the uncapped ones. It works as
designed, and the measurement is humbling. A delivery cap of 28 on the talk
scores **9/12 against the rejected budget's 12/12**, because even-sampling
evicts the one frame carrying the leaderboard while the budget's shifted grid
happened to land on it. The largest cap that costs nothing is 32, worth 20% of
image tokens. **Structural safety bought predictability, not accuracy**, and
the eviction policy is now the open problem. See
`2026-12-summary-coverage/DELIVERY-CAP.md`.

## The decisive video, measured 2026-12-10

The full 22-minute screencast the council named first, and that the YouTube
rate limit had blocked. The subtitle endpoint still 429s, but the video
endpoint serves and the skill's own on-device `yap` adapter supplies the
transcript, so it was reachable all along.

All three arms scored **7/10, identically, on the same claims**: the default
63 frames, `--output-cap 32`, and the rejected `--max-frames 28`. Half the
image tokens removed, 32% off the total, and not one verdict moved. The
structural difference stays visible where it matters: the delivery cap leaves
all 70 candidates intact, the budget leaves 55.

Two things that measurement exposed, both accidental and both useful: the
chapter-card titles **animate in**, so every arm including the uncapped one
caught `#6` as a bare number with no title, and three independent graders
reported that at 512 px the port digits never resolve, one writing that
"upscaling added no information". On a screencast it is the frame size, not
the frame count, that costs facts. See
`2026-12-summary-coverage/FULL22-RESULTS.md`.

## The one lead worth taking next

Resolution is content-dependent, and that is new:

| content | 512 to 1024 | verdict |
|---|---|---|
| slide talk | 4x image cost, three marginal facts become crisp | not worth it |
| screencast | UI chrome goes from unreadable at 16x upscale to legible unaided | the facts do not otherwise exist |

So the candidate is a content-aware resolution rule rather than a content-aware
frame budget. It should be treated with suspicion: "detect a screencast" is the
same shape as the three visual classifiers this series already rejected, and
the prior from that record is that it fails. It needs the same gate they got.

## One more efficiency idea, measured and dropped (2026-12-07)

The report's frame list repeats the full absolute directory on every line,
although the section already states it once at the top. On the Karpathy run
that is 7,913 characters, 2,198 text tokens, for 40 frames.

It is not worth taking, and the number is why. Most of that figure is an
artifact of the test path: these runs used a session scratchpad directory 139
characters long, while a default run uses `mkdtemp(prefix="watch-")`, about 60
characters with `/frames/`. The real saving is roughly 40 x 60 characters, near
**670 tokens against a 31,000-token report, about 2%**.

Against that, the reader is told to pass each path to the Read tool, which
requires an absolute path. Replacing full paths with basenames asks every host
to join the directory itself, and a host that does not fails to open any frame
at all. A 2% saving is not worth a failure mode that costs 100% of the frames,
so this is recorded rather than shipped.

## Standing rule this series has earned

Every change to selection, scoring or sizing gets a frozen key set, a blind
grader, and a measurement that could disqualify it, before it ships. Four of
the seven things tried in this series were disqualified by their own
measurement, and two of the write-ups were corrected downward by graders who
caught errors in the author's own keys. That hit rate is the argument for the
process, not against it.
