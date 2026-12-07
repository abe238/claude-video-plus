# Interstitial detection probe (2026-12-07)

Status: **REJECTED by council review on 2026-12-07. Do not ship this detector.**
The review verdict and the verified defects are in `COUNCIL-2026-12-07.md`. The
sections below are kept as the record of what was measured and where the
reasoning failed; read the corrections marked **CORRECTION** before reusing any
of it.

This probe targets one of the three questions v1.8.0 still abstains on: chapter
card #8 in `ZW6d_2rwcdk` (Q1), a full-screen interstitial title card that nobody
narrates and that no arm has ever captured.

## Bad news first

- **Edge density as a maximum is a dead end, and this is the third visual dead
  end in the series.** The hypothesis was that text-bearing moments carry more
  edges, so ranking by edge density would find the answer. Measured over
  11:00 to 13:20 of `ZW6d_2rwcdk` at 1 fps and 1280px (140 samples): the Q2 key
  moment at 11:36, where the address bar reads the port, ranks **52 of 140**,
  dead median. The single densest frame, 12:58, is a dense IDE screenshot with
  no keyed content. Edge density ranks text *volume*, and every key in this set
  is low-volume and high-value: one address-bar number, one title card, one
  README credit line. The signal is pointed the wrong way.
  - This retires the density idea properly. The earlier density probe in
    `DENSITY-PROBE.md` was invalidated by a 320x240 source, so it never tested
    the hypothesis. This run used a genuine 1280x720 source.
- **The classifier below is tuned on dark interstitials and will reject light
  ones.** Both control videos saturate the reference luma spread at 219, so a
  white-background title card would be rejected as content. Untested against a
  light-themed card; that is a real overfit to one video's design.
- **Recall is partial.** `ZW6d_2rwcdk` has 22 chapters. The detector keeps 5
  cards. Card #7 at 11:46 is found by the dip stage and then lost by the settle
  offset (see below).
- **Q2 and Q3 are untouched by this.** The port is not an interstitial and no
  visual signal here locates it; the shipped re-read note stands. The README
  paper credit is ordinary content, so the detector does not apply.

## What works

A full-screen title card satisfies two conditions at once, and neither alone is
enough:

1. **Edge-density dip.** A few words on a flat background collapse the edge map
   far below the surrounding screen-share content. Flagged when a 1 fps sample
   falls below 0.55 times the median of its 15-second neighborhood.
2. **Narrow luma histogram.** The text covers few pixels, so `YHIGH - YLOW`
   stays tiny. Kept when that spread is at most 0.25 times the video's own
   median spread.

**CORRECTION (council, verified).** Condition 2 does not test what this claims.
`signalstats` reports `YLOW` and `YHIGH` as the 10th and 90th percentiles of
the luma histogram, so a small text region is invisible to both. Measured on
three synthetic frames at 640x360:

| frame | YLOW | YHIGH | spread |
|---|---|---|---|
| solid white | 235 | 235 | **0** |
| solid black | 16 | 16 | **0** |
| white with a black rectangle | 235 | 235 | **0** |

A blank frame, a fade to black, a loading screen and a plain slide all pass
condition 2 exactly as a title card does. The condition measures whether a
frame is mostly one tone, nothing more. It rejected the webcam frame because a
room is not one tone, which is a real but much weaker property than claimed.

Condition 1 alone produced false positives on talking-head segments, where the
webcam shot is also visually simple. At 11:02 in `ZW6d_2rwcdk` the dip fires on
a plain webcam frame; its luma spread is 135 against the cards' 8, and
condition 2 removes it.

Frames are taken at the end of the dip cluster plus 2 seconds, because the cards
animate their text in. Without the offset the frame reads `#8 Managing` instead
of `#8 Managing Multiple Projects & Sessions`.

## Measured results

| video | length | dips | kept | false positives | wall clock |
|---|---|---|---|---|---|
| `ZW6d_2rwcdk` screencast | 22m | 15 | **5** | 0 | 32.8s |
| `QacqRZ0vsD4` screen-share show | 43m | 3 | 0 | 0 | 40.0s |
| `zjkBMFhNj_g` slide lecture | 60m | 7 | 0 | 0 | 47.2s |

Every kept frame on the screencast has a luma spread of exactly 8.0 and a
saturation near 2.0, the card signature. Every rejected dip is 42 or wider.

**The Q1 key is recovered.** The detector keeps 13:31, which renders
`#8 Managing Multiple Projects & Sessions`, and the title is legible at the
reader's default 512px. The key is `Managing Multiple Projects`.

The two card-free videos cost one extra ffmpeg pass and return nothing, which
is the behavior a default change needs: it must not spend frame budget on
videos that have no interstitials.

**CORRECTION (council, verified).** "Zero false positives" is not a precision
measurement. Those two videos produced ten dips in total and zero predictions,
so precision on them is undefined: no-false-positives and
rejects-everything are observationally identical in this data. Separating them
needs a video that contains real interstitials the detector was not built on.

## Cost

One additional full-video ffmpeg pass at 1 fps and 640px analysis width, plus
about twelve single-frame `signalstats` probes. 29 to 45 seconds for 22 to 60
minutes of video, on top of the existing extraction. Reader cost is 5 extra
frames at 512px on the screencast and zero on the other two.

Analysis width matters: at 320px the dip stage loses card #8 entirely. 640px is
the floor tested.

## What would have to be settled before shipping

1. A light-background interstitial. The luma-spread test is the part most
   likely to be wrong, and no light card exists in this corpus.
2. The settle offset. A fixed 2 seconds overshoots short cards, which is how
   card #7 is lost after being found. A better rule tracks the card until the
   luma spread leaves the card band.
3. Whether the extra ffmpeg pass can fold into the existing scene pass instead
   of running separately.
4. A blind re-grade of Q1 with the frames included, rather than the author's own
   reading of the extracted frame.

Probe scripts live in the session scratchpad and are not part of the skill.
