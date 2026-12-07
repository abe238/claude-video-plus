# Edge-density probe: can FFmpeg alone tell a code editor from a talking head?

> **Outcome: no, not on this evidence. The signal was NOT adopted and plan item
> F1 was cut.** An adversarial review found, and one `ffprobe` call confirmed,
> that the clean "talking head floor" below was an artifact of upscaling a
> 320x240 source. Read "Result 4" before using any number in this file.

Date: 2026-12-07. Machine: the same one every other 2026-12 measurement ran on.
Method: pure FFmpeg plus standard-library Python, no OpenCV (forbidden by
`AGENTS.md` after the 2026-07 ablation).

This exists because plan item F1 rests on a claim that had never been measured:
that an information-dense screen can be distinguished from an information-poor
one cheaply, without a model and without OpenCV. It can, but only under
conditions the first attempt got wrong.

## Signal

```
ffprobe -f lavfi "movie=<frame>,edgedetect=low=0.1:high=0.3,signalstats" \
        -show_entries frame_tags=lavfi.signalstats.YAVG
```

The mean luma of the edge map, 0-255. Text and UI chrome are edge-dense; skin,
sky, bokeh and film grain are not.

## Result 1: on our own output frames, the signal INVERTS

Run against the JPEGs `--detail balanced` actually hands the reader (auto-scaled
to 320x240 on a 20-minute video), 12-frame sample per video, median:

| video | content | edge density |
|---|---|---|
| Alan Watts, short 4m | hand-drawn animation | 29.85 |
| repo roundup, talk 43m | screen share | 12.11 |
| Gangnam, music | fast cuts | 8.85 |
| TED talk 20m | talking head | 4.91 |
| Claude Code, screencast 22m | code editor and UI | 4.34 |
| Rick Astley, music | fast cuts | 3.88 |
| TypeScript, short 2.4m | code and title cards | 3.46 |
| Python OOP, screencast 15m | code editor | 3.23 |

Screencast median 3.78 versus talk-and-music median 8.85: a separation ratio of
**0.43x**, which is to say the signal points the wrong way. Two causes, both
real: at 320px wide, code text degrades into low-contrast mush and stops
producing edges, while line art and hard cuts keep theirs.

Conclusion: a density probe must NOT read the frames we ship. It needs its own
decode at a higher resolution.

## Result 2: at 1280px, the signal works

Neutral fixed-interval grids decoded straight from the source at 1280px wide,
10-frame sample per video, median:

| video | content | edge density | p25 | p75 |
|---|---|---|---|---|
| repo roundup | screen share | 6.75 | 6.59 | 6.93 |
| Karpathy | slides | 6.05 | 3.30 | 9.40 |
| Claude Code | screencast | 3.82 | 2.33 | 4.52 |
| Gangnam | music, fast cuts | 3.14 | 2.07 | 4.55 |
| TED talk | talking head | **1.00** | 0.97 | 1.21 |

Information-dense content separates from information-poor content by **2.92x**,
and the talking head is an unambiguous floor at 1.00 with a p75 of 1.21: the
tightest distribution in the set.

## Result 3: density alone cannot separate music from a screencast

Music at 3.14 versus screencast at 3.82 is 1.2x, well inside the overlap of
their p25-p75 ranges. Density answers "is there anything to read" and nothing
else. A music video has moderate edge density from cuts, titles and crowds
while carrying nothing a reader needs.

So density is necessary and not sufficient. It needs a second axis, and the
engine already computes one: `_changed_cell_pct` in `frames.py:854-920`. The
three cases separate on the pair:

| content | visual change | edge density | frames deserved |
|---|---|---|---|
| music video | high | moderate | few: nothing to read |
| screencast, slides | low to moderate | high | many: text to read |
| talking head | low | very low | few: nothing to read |

This is why the current engine misallocates: it sees only the change axis, so
hard cuts saturate the cap (both music canaries hit 100 frames) while a static
code editor starves (Python OOP got 11, the fewest in the corpus).

## Cost

One extra low-resolution decode pass per video, before frame selection. Not yet
timed end to end; that number goes in the implementation receipt rather than
being guessed here.

## Result 4: the separation was an upscaling artifact, and the probe is rejected

Measured source resolutions of the corpus videos as downloaded:

| video | source |
|---|---|
| TED talk (the "talking head floor", 1.00) | **320x240** |
| Claude Code screencast | 1280x720 |
| repo roundup | 1280x720 |
| Karpathy | 1280x720 |
| Gangnam | 1280x720 |

The TED video is a 2006 upload at 320x240. Decoding it into a "1280px grid"
upscaled it 4x, which smooths gradients and suppresses edge energy on its own.
So the cleanest result in Result 2, the 1.00 floor with the tightest
distribution in the set, measures an upscale and not a talking head. The 2.92x
separation does not stand as written, because the low end of it is that one
video.

Three further objections, all verified in source, finish the item off:

1. The plan proposed reusing the decode pattern in `boundaries.py`, which is
   `PROBE_WIDTH = 160` (`boundaries.py:19`, used at `:117`). Result 1 shows the
   signal inverts at that size. The plan's own cited mechanism was in the
   regime where the probe fails.
2. Downloads are capped at `height<=720` (`acquisition.py:570`), so 1280 wide
   is the native ceiling for 16:9 and unavailable for anything smaller. There
   is no headroom above the resolution where the signal worked.
3. The proposed second axis was degenerate. `_changed_cell_pct`
   (`frames.py:854-869`) is a pairwise comparison of two 16x16 thumbnails, and
   after window partitioning every kept candidate is "changed" by
   construction, so it cannot separate a music video from a scrolling
   screencast. The free per-video change signal is cut rate
   (`scene_count / duration`, already computed at `frames.py:1055`), which this
   probe never measured.

**Decision: F1 is cut from the 2026-12 release.** A density classifier is not
ruled out forever; it is unproven, and the one measurement that looked like
proof was an artifact. Reviving it requires a dev set with dark-theme editors,
natural-footage video where the picture is the content, and a per-video change
signal, measured at native resolution inside the existing scene pass rather
than in a second low-resolution decode.

## What this does not establish

- One sample per content type. Five videos is a direction, not a distribution.
- No dark-theme editor in the sample. A dark IDE at low contrast is the obvious
  false negative and needs a case before the threshold is fixed.
- The `edgedetect` thresholds (0.1 and 0.3) are FFmpeg defaults, not tuned, and
  tuning them on these five videos would be fitting the probe to the test set.
- Nothing here measures whether frames chosen this way answer questions better.
  That is the F4 question set's job, and a uniform-placement arm at equal token
  budget is required alongside it.
