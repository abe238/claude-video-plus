# A frame budget of 28: the first efficiency candidate that survived (2026-12-07)

Status: **REJECTED by council the same day. Do not ship.** See
`COUNCIL-BUDGET-28.md`.

The short reason: `max_frames` is not an output cap. It drives candidate
generation and the coverage floor, so lowering it to 28 raises
`floor_interval` on the 59.8-minute talk from 119.6s to **448.5s** and on the
22-minute screencast from 44.0s to **165.2s**, reopening the exact hole the v2
coverage work closed. The giveaway was in the table below and I missed it: the
talk returns **22 frames against a cap of 28**, six below the cap, because the
floor stopped generating candidates. The blind grading was real; it simply
cannot tell "the extra frames were unnecessary" from "the grid moved and
landed somewhere equally good".

The measurement below is left unedited as the record of what was tested.

## Where the idea came from

The `83da59f` control run (`../2026-12-default-mode/CONTROL-83da59f.md`) showed
upstream sampling **19 frames** across the 59.8-minute slide talk where v1.8.1
samples **40**. That is a 2.1x gap on the content where we are most expensive,
and nothing in this series had ever tested whether our extra frames carry
anything. So: cap the budget at 28 and grade the result against the keys that
were already frozen.

## Method

`--max-frames 28` on all four videos, everything else identical. Graded blind
against `KEYS.md` and `KEYS-SCREENCAST.md` by four independent readers, one per
video, each given one report with no arm label and no indication that a
comparison existed. The keys were frozen before any of this was contemplated,
which is the only reason this test is worth anything.

## Result

| video | frames 100 → 28 | score at 100 | score at 28 | image tokens | change |
|---|---|---|---|---|---|
| `zjkBMFhNj_g` talk, 59.8m | 40 → 22 | 12/12 | **12/12** | 7,840 → 4,325 | **−44.8%** |
| `rBpaUICxEhk` Watts, 4.0m | 38 → 28 | 5/6 | **5/6** | 7,448 → 5,505 | **−26.1%** |
| `ZW6d_2rwcdk` screencast cut | 17 → 14 | 7/10 | **7/10** | 3,342 → 2,752 | **−17.7%** |
| `zQnBQ4tB3ZA` TypeScript, 2.4m | 19 → 19 | 7/8 | **7/8** | 3,724 → 3,735 | +0.3% |
| **total** | 114 → 83 | | **identical** | **22,354 → 16,317** | **−27.0%** |

**Every claim that was supported at the default budget is supported at 28, and
every claim that was absent is still absent.** Not one verdict moved.

## Why this is not yet a licence to ship

- **The candidate grid moves, and here it moved in our favor.** The leaderboard
  slide was captured at 24:36 at the default budget and at **24:06** at 28, a
  different frame of the same slide, and it happened to carry all three of its
  claims. The rejected per-minute cap failed on exactly this mechanism going
  the other way: `base/frame_0071_t03m30s.jpg` was a title card while
  `cap/frame_0015_t03m30s.jpg` at the same printed second was an IDE
  (`../2026-12-default-mode/FRAME-DENSITY.md`). Four videos is not enough to
  know which way it falls in general.
- **Two graders split on one claim, which exposes a defect in my key.** The
  claim asserts the tip calculator "shows a bill amount of 100, a tip total of
  $15.00, a grand total of $115.00". The app passes through many states; the
  captured frames show it at `0.00` and later at `$84.50` with `$19.94` each.
  One grader called that **absent** ("different moments"), the other
  **contradicted** ("what is captured is incompatible") while explicitly
  offering absent as the conservative reading. Both runs deliver the same three
  screen facts, so the comparison is unaffected, but the key should have named
  a moment instead of a state. Recorded, not edited.
- **Four videos, single runs**, against a measured 7% variance.
- **The budget only binds where a video would exceed it.** Here that is the
  talk and the Watts animation. A video already under 28 frames is untouched,
  which is why TypeScript is a null row.

## Recommendation

Take it to the council as a Lane 2 change, with a wider corpus if the YouTube
rate limit clears. It is the only candidate this series has produced that
reduces cost without moving a single blind verdict, and it came from the
control run the repo rules required all along, which is an argument for the
rule.

If it ships, the honest framing is narrow: **a 27% image-token reduction on
this corpus with no measured accuracy change on 36 blind-graded claims.** Not
"frames were wasted", because on the screencast the budget barely binds and
the real problem there is frame size, not frame count
(`RESULTS.md`, "The screencast case").
