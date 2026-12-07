# The upstream control at 83da59f, finally run (2026-12-07)

`AGENTS.md` requires measuring optimization claims against the untouched
upstream control. The run was refused by the sandbox classifier on every
attempt through this series; the owner approved it and it has now run.

**This is a patched control.** `83da59f` predates ffmpeg 9, which removed
`-vsync`, so an unpatched run exits 1 with "Unrecognized option 'vsync'" and
zero frames. The two occurrences were rewritten to `-fps_mode`, announced by
the runner, and nothing else was changed.
Command: `docs/benchmarks/2026-12-default-mode/run-upstream-control.sh`.

## Bad news first

- **The comparison is not like-for-like, and it cannot be made so.** On a local
  file the control produces **no transcript at all**, so its reports are frames
  plus a header. Comparing totals would flatter it for shipping less. Only the
  image-token column compares two builds doing the same job.
- **Three videos, all local files.** No URL-sourced control run was made, so
  everything below is specifically about the local-file path. On a URL the
  control does fetch captions and the picture would differ.
- **Single runs per cell**, against the 7% variance this series measured.
- The control samples uniformly (`reason=uniform` on every frame) while v1.8.1
  uses scene detection, so frame counts are not a quality signal in either
  direction.

## The finding that dominates everything else

At `83da59f`, `skills/watch/scripts/download.py:27-38`, `resolve_local()`
returns a dict with `"subtitle_path": None` hardcoded. The caption path exists
only for URL sources (`watch.py:96-106`, inside `if url_source:`).

**So upstream never reads captions for a local video file.** Not with
`--no-whisper`, not without it, not with a correctly named `.vtt` sitting
beside the file. Both control configurations were run to confirm this is not a
flag artifact, and both produced "No transcript available" on all three
videos.

That is a strictly larger gap than the `--no-whisper` sidecar bug fixed in
v1.8.1. v1.8.1 fixed a flag that suppressed a working sidecar adapter; the
control has no sidecar adapter to suppress.

## Reader tokens, patched control versus v1.8.1

Both builds, `--detail balanced`, 512x288 frames, same three local files, same
convention (image = ffprobe `w * h / 750` per real frame, text = characters
/ 3.6).

| video | build | frames | image | text | total | transcript |
|---|---|---|---|---|---|---|
| `ZW6d_2rwcdk` cut, 4.0m | control | 33 | 6,468 | 1,974 | 8,442 | **none** |
| | **v1.8.1** | 17 | **3,342** | 2,604 | 5,946 | full |
| `zjkBMFhNj_g`, 59.8m | control | 19 | 3,724 | 1,401 | 5,125 | **none** |
| | **v1.8.1** | 40 | 7,840 | 23,418 | 31,258 | full |
| `zQnBQ4tB3ZA`, 2.4m | control | 18 | 3,528 | 1,260 | 4,788 | **none** |
| | **v1.8.1** | 19 | 3,724 | 2,324 | 6,048 | full |

Image tokens, the only column where both builds are doing the same job:

| video | control | v1.8.1 | change |
|---|---|---|---|
| screencast cut | 6,468 | 3,342 | **-48.3%** |
| TypeScript | 3,528 | 3,724 | +5.6% |
| slide talk | 3,724 | 7,840 | **+110.5%** |

## What this says

**On frames we are mixed, and the split is informative.** On the screencast we
spend half what upstream spends, because near-duplicate dedup collapses a
screencast's long static stretches while uniform sampling cannot. On the
59.8-minute slide talk we spend 2.1 times as much, because upstream samples 19
frames across an hour and we sample 40. Whether 19 is thrift or
under-coverage is not settled here; what is settled is that the two builds
disagree most on long talks and least on short explainers.

**On accuracy, against this control, on local files, there is no contest.**
The 2026-12 summary-coverage benchmark scores 20 of 20 spoken claims for
v1.8.1 across four videos. The control would score **0 of 20 on local files**,
because it ships no transcript to score. That is not a tuning difference; it
is a capability the control does not have on this input.

**The 2.0x headline is unaffected.** That figure compares the default path
against an external transcript-only importer, not against upstream, and
nothing here changes it. What this run does change is that the repository rule
requiring a control comparison is now satisfied, and the answer is recorded
rather than owed.

## Reproducing

```
bash docs/benchmarks/2026-12-default-mode/run-upstream-control.sh <video> <out-dir>
```

The runner announces the ffmpeg 9 patch, uses a throwaway worktree and removes
it on exit. For the matched configuration that lets the control attempt
transcription, run the same checkout without `--no-whisper`; the result on a
local file is identical, for the reason in the section above.
