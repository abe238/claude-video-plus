# Changelog

All notable changes to `/watch` are documented here.

## [1.8.2] — 2026-12-11

### Added
- **`--output-cap N` hands the reader fewer frames without changing which
  moments are considered.** `--max-frames` was the only way to ask for a
  smaller report, and it is not a delivery cap: it drives `auto_fps`, the v2
  coverage floor (`floor_interval = max(30.0, duration / int(0.30 * budget))`),
  the gap-fill allowance and uniform extraction, so lowering it moves the
  candidate grid and a moment can stop being a candidate at all. Measured on a
  59.8-minute talk, the same printed timestamp was a title card at one budget
  and an IDE at another. `--output-cap` trims only the final selection, so the
  delivered frames are a subset by timestamp of what an uncapped run chose.
  Off by default; no default changed. Gated to full-video runs, leaving
  `--start`/`--end` ranges and TikTok slideshows on their own budgets.
  Measured saving on that talk: 20% of image tokens at `--output-cap 32` with
  blind accuracy unchanged at 12/12, and a loss (9/12) at 28, which is why it
  is opt-in rather than a new default. See
  `docs/benchmarks/2026-12-summary-coverage/DELIVERY-CAP.md`.

### Fixed
- **`--output-cap` introduced frames the uncapped run never selected.** The
  first implementation collapsed both limits into a single
  `min(max_frames, output_cap)` sample. Even-sampling is not nested: over nine
  survivors `n=5` gives `[0,2,4,6,8]` and `n=4` gives `[0,3,5,8]`, so the cap
  was adding timestamps 3 and 5 rather than only removing frames, breaking the
  one property it exists to guarantee. It now selects at `max_frames` first and
  trims that list. This never reached a release: the flag landed after the
  `v1.8.1` tag was cut. Reported externally, verified against the sampling
  math, and covered by
  `tests/test_output_cap.py::test_output_cap_is_a_subset_when_max_frames_also_binds`
  plus a whole-grid arithmetic sweep.

## [1.8.1] — 2026-12-07

### Fixed
- **`--no-whisper` no longer hides a caption sidecar.** A caption file sitting
  next to a local video is not speech recognition, and reading it needs no
  audio stream, but the whole transcription pipeline was gated behind
  `not args.no_whisper`. So a local video with an exact-basename `.vtt` beside
  it reported "none available" while the captions sat next to the file, exited
  0, and read as success. `--no-whisper` now narrows the pipeline to the
  sidecar Adapter instead of skipping it. The same flag also stops gating on a
  detected audio stream, since a sidecar needs none. Covered by
  `tests/test_sidecar_no_whisper.py`, which fails against the old code.

## [1.8.0] — 2026-12-07

Evidence mode now works on local video files. Until now it refused them
("evidence mode currently supports URL sources with captions") and fell back to
balanced, which meant a local screen recording, the commonest video a coding
agent is handed, could not use the one mode measured below an external
transcript-only baseline.

### Added
- **`--detail evidence` accepts a local file.** The transcript comes from the
  same pipeline the balanced path uses (caption sidecar first, then on-device
  STT), so there is one transcription policy rather than two, and the segments
  are written back out as WebVTT because that is the single transcript shape
  the evidence compiler parses. Verified end to end on a 60-minute local talk:
  12 frames, 4 of them at text width, no fallback.

### Guarded
- A local file is validated BEFORE the working directory is created, so a file
  evidence mode cannot use (unreadable, unprobeable duration, or under the
  540-second cutoff) still fails open to balanced leaving no trace. This is
  enforced by `tools/control_conformance.py`, which requires the fallback to
  normalize byte-for-byte to a plain balanced run, and it caught two defects in
  this change before release.
- A file whose duration cannot be probed is refused rather than guessed at:
  evidence mode needs duration for chaptering and for the cutoff.

## [1.7.1] — 2026-12-07

Fixes a budget bug this project introduced in 1.6.1. **Screen-evidence accuracy
3 of 6, up from 2 of 6**, with no hallucinations in any graded run.

### Fixed
- **A large frame no longer eats the frame-count budget.** 1.6.1 charged a
  1024px frame four slots out of a 12-frame budget, conflating two different
  limits: the count bounds how many images a reader has to look at, while
  pixels bound cost. Runs were spending about 10k tokens against a 25k cap
  while discarding coverage they had already paid for, which cut one run from
  6 frames to 3 and dropped the moment the question needed. A text frame now
  spends one count slot and its real token cost. The question that flipped
  recovered its evidence: the Hacker News card at 30:44, read correctly as
  "147 points and 76 comments", with the transcript stating no numbers
  anywhere.

### Known gap, measured
Evidence mode still refuses local files ("evidence mode currently supports URL
sources with captions") and falls back to balanced. A local screen recording is
a common case for a coding agent, and the only mode measured below an external
transcript-only baseline will not serve it.

### Still failing, and why
Three of six abstain. The chapter-card and README-credit questions are moments
no frame captured; the port-number question captures the right moment (11:36)
but at 512px, where the digits are unreadable, so the report tells the reader to
re-run at `--resolution 1024`. Lexical scoring cannot promote a frame for a
value nobody says aloud.

## [1.7.0] — 2026-12-07

Evidence mode now puts frames where the question is answered, not only at
chapter starts. **Measured: screen-evidence accuracy doubled, 1 of 6 to 2 of 6,
at no extra cost** (65,367 vs 63,862 reader tokens over six questions, inside
the measured 7% run-to-run noise). A transcript-only tool scores 0 of 6 on the
same questions.

### Added
- **Question-peak frames.** The span scores that choose WHICH chapter to read
  already know WHERE inside it the question is answered, so evidence mode now
  places a frame at the top-scoring span of the two best chapters, as text
  frames at 1024px. Chapter-start anchors alone were missing the evidence: the
  leaderboard question selected the right chapter (21:05-25:43) and still got
  no frame of the leaderboard, because the anchor fires at 21:15 and the slide
  is at 22:30. With the peak frame the same question now answers correctly with
  the exact value read off the slide.

### Honest limits
Four of six still abstain, and the pattern is legible: question-peak aims using
the words in the transcript, so it lands when the question's terms are spoken
near the visual and misses when they are not. A port number in an address bar,
a README line, and a card at 30:00 were all missed because nothing spoken near
them matches the question. Lexical scoring cannot aim at pixels it has no words
for; closing those needs a visual signal, which is not in this release.

Zero hallucinations across every graded run in this series.

## [1.6.1] — 2026-12-07

Evidence mode now extracts text-bearing frames large enough to read, and says
so when it cannot. **This did not move the screen-evidence score** (1 of 6
before, 1 of 6 after). It fixes legibility; the remaining failures are frame
selection, which this release does not touch.

### Changed
- **`numeric-guard` and `deictic-cue` frames extract at 1024px** instead of
  512. Those two reasons exist because the evidence is text on screen, and
  512px cannot resolve small text: measured, a 4-digit port, a
  "147 points, 76 comments" line and a leaderboard rating were all illegible at
  512 in the correct frame and all read at 1024. Other frames stay at 512.
- **The frame budget now counts pixels, not frames.** Image tokens scale with
  area, so a 1024px frame spends 4 budget slots. Without this the reader token
  cap overran as soon as a question pulled in guard frames.
- **An exact-value question with no transcript anchor now says so.** When the
  question asks for a number, port, rating or exact spelling and nothing in the
  transcript points at one, the report tells the reader to re-run with
  `--timestamps <MM:SS> --resolution 1024` on the moment it identifies.

### Measured dead end, recorded so it is not rebuilt
Promoting the first N frames to 1024 on an exact-value question was built,
measured and reverted. It scored 1 of 6 before and after while LOSING the right
moment: on the port-number question it bought three readable frames at 00:40,
03:00 and 04:53 while the address bar is at 11:36. Trading coverage for
legibility without knowing which frame holds the answer is a net loss. The
comment and a test in `tests/test_evidence.py` both record this.

### Honest state
The screen-evidence benchmark stands at 1 of 6 for this skill and 0 of 6 for a
transcript-only tool. Four of the five failures are moments the selector never
captured. Resolution is no longer the blocker; selection is.

## [1.6.0] — 2026-12-07

A measurement release. No frame-engine code changed; two instruction changes
did, and both are backed by a 9-video benchmark against an external
transcript-only tool. Full numbers, including the ones that go against us, are
in `docs/benchmarks/2026-12-default-mode/RESULTS.md`.

### Measured, and not good
- **On questions whose answer is only on screen, `/watch` answered 1 of 6 at
  shipped defaults.** A transcript-only tool answered 0 of 6. Both near the
  floor. Three failures were a resolution defect (the keyed text was illegible
  at the 512px default even in the correct frame, and read correctly at 1024px);
  two were selection misses (the moment was never captured).
- **The default costs about twice an external transcript-only baseline** on
  substantive videos (126,788 versus 61,596 reader tokens over 7 videos), and up
  to 24x on a music video, where the frame selector spends its whole 100-frame
  cap on hard cuts that carry nothing to read.
- **Zero hallucinations in 18 blind gradings.** Every arm that could not read
  something said so.

### Changed
- **A specific question on a video over 9 minutes now routes to
  `--detail evidence`.** It is the only configuration measured below the
  baseline: 29% cheaper across the five videos where it engages, up to 72% on
  one, at an identical blind score on spoken questions.
- **Reading exact on-screen text (a number, URL or spelling) now calls for
  `--resolution 1024`.** Few large frames also cost less than many small ones:
  6 frames at 1024px is 4,716 image tokens against 4,896 for 48 frames at 320px.

### Added
- `tools/autoresearch.py`: runs arms over a corpus, counts reader tokens with
  ffprobe-measured frame dimensions, writes a receipt with git HEAD and dirty
  state, emits a blind grading plan, and reports repeat spread (measured
  run-to-run variance is 7%, so smaller differences are noise).
- `docs/benchmarks/2026-12-default-mode/`: preregistered protocol, the frozen
  screen-evidence question set with the fairness machinery that built it, the
  rejected edge-density probe, and the results.

### Not shipped, and why
A caption-derived frame-budget score and an FFmpeg edge-density classifier were
both designed, reviewed and cut. The first was falsified by this repo's own
frame data; the second rested on an upscaling artifact. Neither reaches the real
constraint: our text alone exceeds the baseline's entire budget, so no
frame-side change can make the default win.

## [1.5.18] — 2026-10-11

Two silent failures fixed, and four improvements absorbed from forks of
`bradautomates/claude-video`. Every item was reproduced or measured on our own
code before it was built.

### Fixed
- **Dubbed YouTube videos returned another language's transcript.** YouTube now
  lists one `-orig` caption track per dubbed audio language (13 on
  `IiZ5HRaeX4s`). With `WATCH_LANGUAGE=auto`, every `-orig` track ranked equal
  and the alphabetical tiebreak won, so an English video came back as a Bengali
  transcript labeled "original language", exit 0. Auto mode now prefers the
  `-orig` track matching the video's declared language (English first when it is
  unknown), and a mismatched `-orig` track is no longer labeled original.
  Default installs (no `WATCH_LANGUAGE`) were not affected. Credit: upstream
  issue #247, PRs #248 (tonyisup) and #255 (gbarcia).
- **A hung child process hung `/watch` forever.** 18 of 28 subprocess calls had
  no timeout, including the yt-dlp probes and every ffmpeg frame pass. Every
  child process now has a timeout (most through one bounded runner), so a hang
  becomes an ordinary classified failure, and an AST test fails the build on any
  unbounded call. Whole-video ffmpeg passes scale their limit with the video length
  (at least 3x duration). A timed-out download is a new non-retryable
  `child_timeout` failure, so it is not retried by five strategies in a row,
  and the child's last 4 KB of stderr is kept for diagnosis. Credit:
  thomasdupkavich (timeout runner idea).

### Added
- **`--boundary-anchors` (opt-in).** One low-resolution ffmpeg pass finds fades
  to black, held title or slide cards, and silences that scene detection
  misses, and pins a frame at each, sharing the `--text-anchors` budget
  (fades, then cards, then silences when the budget is short). Measured on a
  10.5-minute video: about 12 s of extra work (3 to 5 percent). On a synthetic
  clip it catches a held card the default sampling skips entirely. Off by
  default until it is benchmarked against the control. Receipt:
  `docs/benchmarks/2026-10-11-boundary-anchors/`. Credit: frinsen
  (`boundaries.py` idea, MIT; independently reimplemented).
- **Local Apple Silicon transcription with parakeet-mlx (opt-in).** Set
  `WATCH_WHISPER_CLI_PROFILE=parakeet` and the existing local CLI adapter drives
  `parakeet-mlx` instead of the whisper CLI. Never auto-selected, because two
  concurrent MLX jobs have crashed macOS. Parakeet runs from `/watch` also take a
  cross-process lock so two `/watch` runs never drive the GPU at once; the lock
  does not see MLX jobs started by other tools. Credit: upstream PR #249 (tonyisup), dhruv-bansal (mlx-whisper).
- **Weekly end-to-end CI on a non-YouTube source.** `drift.yml` now runs the real
  skill on a public-domain archive.org clip, because YouTube bot-gates GitHub's
  runners and the YouTube leg skips when that happens. An archive.org outage
  skips with a warning; a failure on a healthy source fails the job. Credit:
  frinsen (smoke-test idea).

### Changed
- **The download ladder prefers H.264 (avc1) at the same 720p bound.** Measured
  on two videos, H.264 files are 18 to 42 percent LARGER than the AV1 the old
  ladder picked, but they decode about 3x faster, so download plus decode is
  about 20 percent faster. Every previous rung still follows as a fallback, and
  with `WATCH_MAX_FILESIZE` set the H.264 rungs only match files under the cap.
  Receipt: `docs/benchmarks/2026-10-11-h264-preference/`. Credit:
  thomasdupkavich (whose original size claim did not hold up; the speed did).

### Notes
- An Opus review of the first integration found one CI blocker (the retry loop
  could never run under GitHub's `bash -e`) and seven should-fixes, including a
  regression the timeouts introduced (a long unfocused video would have been
  killed at one hour). All were fixed before release.
- Codex gpt-6.1-sol gate found three more: parakeet and whisper chunk receipts
  could share a cache namespace after a profile switch, legacy audio extraction
  kept a flat one-hour limit on long sources, and the flags reference mislabeled
  boundary frames. All fixed with regression tests that fail on the old code.
- Known limitation: on Windows, Python's timeout kills only the direct child. If
  that child left a grandchild holding the output pipes, `/watch` can still
  block after the timeout fires. Before 1.5.18 those calls had no timeout at
  all; POSIX is not affected.
- Known, not changed here: a local file with no sidecar captions reports its
  transcript as "degraded" because the sidecar lookup counts as a failed
  attempt. This predates 1.5.18.

## [1.5.17] — 2026-09-26

### Fixed
- **On Windows, a symlinked slideshow `info.json` was followed.** The v1.5.14
  TikTok slideshow fallback opened gallery-dl's `info.json` with
  `O_NOFOLLOW`, but that flag does not exist on Windows, so
  `getattr(os, "O_NOFOLLOW", 0)` became 0 and the open followed a planted
  symlink: the target file's text was read as the post's caption and reached
  the report. The guard now `lstat`s the path and refuses anything that is not
  a regular file, then requires the opened descriptor to be that same inode,
  which also closes a swap between the check and the open. Two tests reproduce
  the Windows condition on POSIX by removing `O_NOFOLLOW`.

### Notes
- **Windows CI had been red since v1.5.14 and three releases shipped past it.**
  The failing test (`test_symlinked_or_huge_info_json_ignored`) was catching
  exactly this gap. Each release was checked by its build workflow and a
  downloaded asset, never by the test matrix, which runs in parallel and does
  not gate the release. Releases are now verified against every test job on the
  tagged commit. Codex review: SHIP.

## [1.5.16] — 2026-09-26

A crash on non-UTF-8 consoles, and a quieter bug inside it: two transcription
paths were silently writing garbled characters into transcripts.

### Fixed
- **`/watch` crashed on a Korean, Japanese or Chinese console.** Twelve places
  ran ffmpeg, ffprobe, yt-dlp, yap or the whisper CLI with `text=True` and no
  `encoding=`, so Python decoded their output using the system locale. Those
  tools write UTF-8 regardless, so under cp949/eucKR, eucJP or GB18030 the first
  non-ASCII byte (a Korean filename, a Japanese video title, a transcript line)
  raised `UnicodeDecodeError`. Reproduced before fixing under
  `LC_ALL=ko_KR.eucKR`. Every call site now decodes UTF-8 explicitly. The plain
  C locale does not reproduce this, because CPython switches it to UTF-8 mode
  (PEP 540), which is why a green run on a default machine proved nothing.
- **Two transcription backends could return garbled text as if it were real.**
  The local HTTP adapter and the cloud Whisper path decoded the transcript
  response with `errors="replace"`, so an invalid byte became U+FFFD inside a
  quoted line and flowed out as an accepted segment ("hello \ufffd"). A
  transcript is evidence someone may quote, so these now decode strictly. A bad
  response fails that backend and the chain moves to the next one, instead of
  handing back invented characters.

### Design
- **Content decodes strictly; diagnostics tolerate bad bytes.** The three paths
  whose output *is* the transcript (yap's stdout, the loopback body, the cloud
  body) raise on an undecodable byte. The nine whose output is only logs or a
  version string use `errors="replace"`, because crashing a run over chatter
  nobody reads helps no one. The idea came from `wooay123-cloud/claude-video`
  (upstream PR #239), whose patch applied `errors="replace"` everywhere; on the
  content paths that would have converted a loud crash into silent mojibake, so
  it was not ported as written. Two more forks and upstream itself (de8b5b5)
  fixed this theme in tests and console output only.

### Notes
- **Three Codex adversarial rounds (3 + 2 + 0 findings) before shipping.**
  Round 1 showed the first audit's "no remaining sites" was false: a regex
  could not see calls with nested parentheses, nor three yt-dlp calls routed
  through an injected `runner`. It also surfaced the two pre-existing
  `errors="replace"` transcript decodes. Round 2 found the rewritten `ast`
  audit still passed `encoding=None`, `**{...}` splats, `errors=` alone (which
  turns on text mode), `from subprocess import run` and module aliases, and
  that the locale helper's codec whitelist skipped SJIS, GB2312 and Big5HKSCS.
  The audit now fails closed on anything it cannot read, each bypass was planted
  and confirmed to trip it, and the helper has no whitelist: it verifies a
  candidate locale's decoder really rejects UTF-8. Round 3: SHIP.

## [1.5.15] — 2026-09-21

Four defects found by sweeping all 154 open upstream PRs (the first full sweep;
the daily fork-watch digest only ever showed NEW-since-last-run items, so
everything opened before July had never been read). Each was reproduced on this
tree before it was fixed, and each fix ships with the failing case as a test.

### Fixed
- **A caption line could vanish from the transcript.** The WebVTT cue loop
  ended a cue at any whitespace-only line, but YouTube emits a lone-space
  placeholder — so a cue whose first line was that placeholder was dropped
  silently, taking its text with it. A two-cue fixture parsed to one segment
  and the opening line disappeared with no error: exit-0 data loss. The cue now
  ends only at a truly empty line. Idea: `OpenClawLinda/claude-video`
  (upstream PR #225); their rolling-overlap half is parallel to our
  `dedupe_rolling`.
- **Uniform frame extraction sampled only the head of the range.** `-vf fps=N`
  spreads samples across the whole range but `-frames:v CAP` merely stops after
  CAP outputs, so whenever `fps * duration > cap` the run captured the opening
  seconds and still reported a full-range pass. Measured here: a 120s clip with
  the budget shrunk by pinned cue frames returned 20 frames spanning 0–38s and
  called it full range; it now spans 0–114s. `coverage_bounded_fps` already
  bounded an explicit `--fps` at the caller — the fix moves the guarantee into
  `extract()` itself so callers that bound by a *smaller* fallback cap are
  covered too. Timestamps are derived from the rate actually used. Strict no-op
  when fps and cap agree, which is every auto-path call. Idea: `OpenClawLinda`
  (upstream PR #226).
- **`--detail efficient` could abort on a keyframe-less range.** A short
  `--start/--end` window can land between two keyframes; on some ffmpeg builds
  the encoder then fails at init instead of exiting cleanly empty, and the
  raise sat *above* the `KEYFRAME_MIN` uniform fallback written for exactly
  that case. The fallback is now reachable: a non-zero exit that produced no
  frames degrades to uniform, while one that *did* produce frames still raises,
  so a genuine mid-run failure is not swallowed. This ffmpeg (8.1, macOS) exits
  0 for that input so the guard is defensive here and load-bearing on the
  reported build (8.1.1, Windows 11) — see the CI note below. Idea:
  `sainbayare-net` (upstream PR #97).
- **The keyframe fallback reported a nonsensical frame count.** It printed the
  count of the keyframes it had just discarded, e.g. "12 selected from 1
  candidates". v1.5.12 fixed this on the *scene* fallback and missed the
  keyframe path. Found by running the real command end to end rather than by a
  unit test. Independently reported upstream as `dsp407` PR #224.

### Notes
- **Three Codex gpt-5.6 adversarial rounds (3 + 2 + 0 findings) before shipping.**
  Round 1 caught a regression this change set introduced: reading through every
  whitespace-only line fixed the YouTube placeholder but made a whitespace-
  polluted **SubRip separator** swallow the next cue's index, timestamp and
  speaker. The corrected rule breaks on a truly empty line, breaks on a
  whitespace-only line only once payload exists, and always breaks on a
  timestamp. Writing that test exposed a second self-inflicted bug — breaking
  on a timestamp still stepped over it, losing the next cue — now guarded by
  `at_next_cue`. Round 2 then found an empty SubRip cue emitting the following
  numeric index as a phantom segment, and `round()`'s ties-to-even truncating
  the tail at exactly cap + 0.5 (`round(10.5) == 10` while ffmpeg emits 11);
  both fixed, both mutation-checked. Round 3: no new regressions, SHIP.
- Scene-cut *clustering* (upstream PR #210, `Jordan-Zhu`) was assessed and needs
  no change: our floor-interval injection plus `_gap_fill` spread candidates by
  construction, so the reported 3m25s hole cannot occur on our path. Added a
  test that pins that property against future selection edits.
- Real Windows verification remains deferred and is now the single largest
  blind spot: two independent findings this week (the keyframe abort above, and
  `frinsen` PR #237's CI matrix) both land on it. Tracked, not yet built.

## [1.5.14] — 2026-09-13

### Added
- **TikTok photo slideshows (optional `gallery-dl`).** yt-dlp has no extractor
  for `tiktok.com/@user/photo/<id>` ("Unsupported URL", verified on yt-dlp
  2026.08.19) and returns only the soundtrack for the `/video/` spelling of the
  same post, so a photo carousel used to crash frame extraction. When
  `gallery-dl` is on PATH (detected, never installed) `/watch` now fetches the
  slides and reports them as timeline-less `slide N` frames, scaled like every
  other frame; the soundtrack is routed to the existing audio-only transcript
  path (not exercised live: no Whisper key on the build machine). Live positive
  control: a public news-outlet photo post ran end to end (fetch → scale →
  report) before this shipped. Security shape: gallery-dl runs with
  `--config-ignore` (mirrors our yt-dlp posture; its user config can declare
  exec postprocessors), the URL follows `--`, output stays under the work dir,
  the untrusted caption/uploader go through `sanitize_for_report`, slide count
  and per-image bytes are bounded, and every step is fail-open (missing
  binary, timeout, corrupt slide, hostile info.json). Gated to TikTok hosts
  and the `unsupported_extractor` class only; every other failure keeps its
  original message; `--detail transcript` never fetches slides;
  `--timestamps` and `--text-anchors` are ignored on a slideshow (no timeline).
  Three Codex gpt-5.6 adversarial rounds (11 + 6 + 3 findings) hardened the first cut: the
  download itself is bounded via gallery-dl `--range`/`--filesize-max` (not
  just what we keep), each attempt writes to a fresh directory (no stale
  slides from a reused `--out-dir`), info.json is read only as a regular
  non-symlink file under a byte cap, ffmpeg is forced onto the still-image
  demuxer with patterns off (a "jpg" that is a concat playlist cannot open
  other files) with the two-axis scale filter and `-max_alloc`, the
  soundtrack is probed before it can become the media path (a corrupt one
  is dropped, slides survive), URLs with control characters are rejected,
  the full caption ships as `description`, the attempt directory is measured
  after download and dropped whole over an aggregate cap (gallery-dl 1.32
  does not stop a chunked body without Content-Length; the timeout bounds the
  in-flight residual) and removed on every failure, child output is discarded
  (never streamed or buffered), each slide is header-probed through the same
  forced still-image demuxer and refused over a pixel ceiling before decode, and the report's `Source:` header is
  now sanitized for every URL type. Idea credit:
  `Rasmus257/claude-video` (`feat/tiktok-slideshows`). Reimplemented; see
  PROVENANCE.

## [1.5.13] — 2026-09-12

### Added
- **YouTube storyboard frame fallback for bot-gated media.** When a YouTube
  media download is bot-gated (the "sign in to confirm you're not a bot" wall
  that hits datacenter/CI/cloud IPs) but metadata and captions still work — the
  common *partial* gate — the run no longer crashes and throws away the
  transcript it already has. It degrades to the low-res storyboard mosaics,
  which serve from `i.ytimg.com` even from a datacenter IP (premise verified
  live before building: a datacenter IP fetched storyboard tiles and the
  `hqdefault.jpg` control at HTTP 200, and the tile signature is not IP-bound).
  Frames are labeled low-res degraded in the report ("fine text may be
  unreadable"); the transcript is unaffected. Fail-open, YouTube-only, gated on
  the login/rate-limit failure classes, and bounded against hostile input
  (mosaic/tile/dimension/byte caps, even-sampled before any crop). Storyboard
  geometry is read from the info.json we already fetch — no binary mhtml
  parsing. Idea credit: `drsandeeprana00-bit/claude-video` (their `storyboard.py`
  concept; their yt-dlp client-fallback wrapper was not absorbed — our
  acquisition ladder already does that). See PROVENANCE.

## [1.5.12] — 2026-09-11

Three confirmed gaps absorbed from a fork-watch sweep (all security-clean forks),
each verified present in our code before fixing.

### Security

- **Cross-provider Whisper key isolation.** `transcribe_video` looked up the key
  unscoped, so forcing `--whisper openai` with only `GROQ_API_KEY` set would load
  the Groq key and POST it to `api.openai.com` — violating SKILL.md's isolation
  promise. Now scoped with `load_api_key(preferred=backend)`. (The live adapter
  chain already scoped its lookups; this closed the latent legacy path.) Credit:
  [nbkwabi/claude-video](https://github.com/nbkwabi/claude-video).

### Fixed

- **`.env` quoted values with a trailing comment.** `KEY="balanced"  # note`
  parsed as `"balanced"` (quotes leaked in), failing validation and silently
  falling back to the default. Quotes are now resolved before the comment strip,
  and the two divergent `.env` parsers (`whisper._from_dotenv`,
  `setup._read_env_key`) now delegate to the single `read_env_file`, so every
  read path agrees. Credit:
  [jvdurian-pixel/claude-video](https://github.com/jvdurian-pixel/claude-video)
  (upstream PR #218).
- **Report frame-count accuracy.** In the uniform fallback the report could print
  "N selected from <N candidates" because `candidate_count` reported the rejected
  scene candidates instead of the uniform pass's own population. Credit:
  [asktonybrown/claude-video](https://github.com/asktonybrown/claude-video).

## [1.5.11] — 2026-09-01

### Added

- **Speaker labels from WebVTT `<v Speaker>` voice spans.** Teams, Zoom and Meet
  caption exports carry the speaker name in a `<v Alex Chen>…` span; the generic
  tag strip discarded it, so meeting transcripts were anonymous. The name is now
  lifted out and prefixed on a speaker **change** (not on every cue — a real
  transcript, not "Alex:" a hundred times), making "who said what" answerable at
  near-zero token cost — a lightweight, dependency-free alternative to ONNX
  diarization. The name is untrusted caption text: length-capped at parse and
  defused as data by the existing report sanitizer (a `<v System>` name cannot
  forge a conversation turn). Credit:
  [donlapidos/claude-video](https://github.com/donlapidos/claude-video) (MIT),
  independently reimplemented.

## [1.5.10] — 2026-08-31

Three security-clean gaps absorbed from `androsland/claude-video` ("moviola", a
fork descending from this repo's lineage), each closing a real reliability/speed
hole verified present in our code.

### Fixed

- **Download format ladder is now resolution-bounded.** The video format tail was
  an unbounded `bv+ba/b`, so a source with no `<=720` rendition tagged (e.g. a 4K
  upload) would download in **4K** on a size-capped path — slow, bandwidth-heavy,
  and a needless `WATCH_MAX_FILESIZE` trip. The ladder now adds `<=?720` rungs
  (which also keep HLS / generic-extractor formats that carry no resolution
  metadata) and a bounded `wv*+ba/w` worst-rendition tail. Live-verified: picks
  720p on a 4K-available video where the old tail picked 2160p.
- **Cloud STT retry is bounded against a hostile/misbehaving endpoint.**
  `_retry_after` is clamped to ≤60s and rejects NaN/inf/negative (a
  `Retry-After: 86400` could otherwise park a run for a day, and `"nan"` would
  break `time.sleep`); `_read_error_body` now reads at most 8 KB (an unbounded
  error body could MemoryError the handler). Gated cloud path only; the
  loopback/local path was already safe.

### Added

- **Weekly yt-dlp drift canary** (`.github/workflows/drift.yml`). Installs the
  LATEST yt-dlp on a Monday cron and runs the suite plus a YouTube
  metadata-extraction smoke (`-J`), catching the common extractor/nsig break
  before a user does. A datacenter-IP bot-wall is treated as a skip (not a
  failure) so it never cries wolf; the media-download-only break is covered at
  runtime by the yt-dlp self-heal. Schedule / manual-dispatch only,
  `contents: read`, never gates a PR.

Credit: [androsland/claude-video](https://github.com/androsland/claude-video)
(MIT) — all three independently reimplemented, no code copied. Their bidi
`balance`/`stderr_block` work was NOT absorbed: we strip bidi controls (category
Cf) wholesale, so there is nothing to balance.

## [1.5.9] — 2026-08-25

### Added

- **yt-dlp self-heal: `/watch` now updates yt-dlp as part of the download.** A
  yt-dlp more than a few weeks old commonly starts failing YouTube (and other
  sites') media downloads with a 403 while metadata still works — the site
  changed its player. v1.5.8 only *reported* this; v1.5.9 fixes it: on a
  download failure with that signature (`http_403` / SABR / format-gone), the
  script runs `pip install --user --upgrade yt-dlp` once and retries with the
  fresh copy. Default on; opt out with `WATCH_YTDLP_AUTOUPDATE=0` (honored from
  `~/.config/watch/.env` or the environment) if you pin yt-dlp deliberately.

  Security-hardened per the Codex gpt-5.6-sol review (auto-install is a policy
  shift, so it is scrutinized): the pip argv is fixed (no untrusted input) and
  runs `--isolated` with an explicit official `--index-url`, under `python -E`
  (+`-P` on 3.11+) in a trusted CWD with PYTHON*/PIP_* stripped from the env, so
  a planted `pip`/`yt_dlp` module or an ambient `PIP_INDEX_URL`/`PIP_CONSTRAINT`
  cannot redirect what installs. The upgrade is latched to at most once per
  process, only trusts the new copy after it proves runnable (`-m yt_dlp
  --version`), preserves the original actionable error if the retry still fails,
  and degrades to the manual "upgrade yt-dlp" message in an offline or
  externally-managed (PEP 668) environment. Disclosed in SKILL.md's always-loaded
  Security section. Evidence: `docs/evidence/v1.5.9-ytdlp-selfheal/`.

## [1.5.8] — 2026-08-25

### Added

- **`--text-anchors`: bounded transcript-segment frame anchors.** Pins a frame at
  each transcript-segment start, targeting the measured dedup blind spot (caption
  swaps, screen-recording state changes, thin UI text) where a change is too
  small for the frame-delta pass to keep. Hard-bounded so a pathological or
  hostile caption track can force neither unbounded frame grabs nor an unbounded
  anchor list: single-pass derivation with a 200k scan bound, anchors thinned to
  ≤1/sec, then capped to the exact 30% floor of the frame budget (`floor(0.30 ×
  cap)`, so a cap of 1–3 yields none; 100 when uncapped). Explicit `--timestamps`
  keep precedence — anchors consume only the budget left after manual cues and
  can never evict one. Only the numeric segment time is read; caption text stays
  data. Reserved against the cap like `--timestamps`; honors `--start/--end`;
  fails open to normal extraction when no caption track is available before frame
  extraction; latched off in `--detail evidence` (including after an
  evidence→balanced fallback). Absorbed from `HUANGCHIHHUNGLeo/claude-real-video`
  (MIT), re-scoped to these bounds per the Codex gpt-5.6-sol review. Evidence:
  `docs/evidence/v1.5.8-text-anchors/`.

### Fixed

- **YouTube download failures now name the real cause and the fix.** An outdated
  yt-dlp (a stale build 403s on YouTube media downloads after a player change)
  surfaced as an unactionable `acquisition failed: unknown`, because the
  multi-strategy retry loop reported the last attempt's `unknown` and masked the
  first attempt's `http_403`. Acquisition now surfaces the most informative
  failure across attempts, and a 403 / SABR / format-gone failure carries an
  actionable remediation (`pip install -U yt-dlp`, JS-runtime hint). Discovered
  live by the fork-watch acquisition battery (installed 2026.07.04 broken;
  2026.08.19 works).

### Changed

- Added the missing PROVENANCE.md row for the v2 frame engine (absorbed from the
  same project at v1.1.0, credited in code + CHANGELOG but not the provenance
  table), pinned to `@6f6c25f`. Corrected a stale `frames.py` comment (runtime
  default is v2, not v1) and an overclaiming dedup comment that promised a
  survival the small-signature comparator does not guarantee.

### Credits

Mechanism prior art: [claude-real-video](https://github.com/HUANGCHIHHUNGLeo/claude-real-video)
(MIT) — `--text-anchors` concept (@48e1b7c) and the v2 frame-engine dedup design
(@6f6c25f); both reimplemented, no code copied.

## [1.5.7] — 2026-08-22

### Changed

- **`--ignore-config` is now scoped to cache-participating runs** (owner
  decision). It is applied whenever the video cache could store this download
  (`WATCH_VIDEO_CACHE=1`), because the cache's cookie-exclusion trusts our own
  `cookie_used` fact and an ambient `~/.config/yt-dlp/config` injecting
  `--cookies` would silently falsify it. With the cache off there is no such
  fact to protect, so a user's own yt-dlp config (proxies, auth for their own
  private videos) is respected again. That ambient config is home-directory
  local, not repo-plantable like the v1.2.4 cwd-`.env`, so this narrows a
  self-inflicted/already-compromised-host case, not the hostile-repo threat.
  `--no-exec` remains UNCONDITIONAL — nothing legitimate in a transcription
  pipeline needs yt-dlp `--exec`.

## [1.5.6] — 2026-08-22

### Security

Absorbed from `donlapidos/claude-video`, a Snyk-audit-driven security fork
(W011 third-party-content containment, W007 credential handling). Cross-checked
against our tree; most items were already ours — these four closed real gaps:

- **Report sanitizer now defuses three more injection vectors** at the shared
  `sanitize_for_report` chokepoint: C0/C1 control bytes and ANSI/OSC escape
  sequences are stripped (our `strip_invisible` covered category Cf, not the
  Cc controls); harness-style tags (`<system-reminder>`, `<invoke>`, any
  tag-shaped token including whitespace variants) get a zero-width break after
  `<` so they can no longer impersonate harness structure; line-leading
  chat-turn markers (`Human:` / `Assistant:` / `System:` …, including after a
  `[MM:SS]` stamp) are defused. Property-based, not enumerated lists; benign
  `<b>` tags, `a < b` math, and quoted "Human:" dialogue stay readable. A
  hostile-VTT end-to-end test drives every vector through the transcript path.
- **`--no-exec`** on every yt-dlp invocation — the CLI-surface sibling of the
  config-exec path already closed by `--ignore-config`.
- **`setup.py --set-key groq|openai`**: the one sanctioned key entry — hidden
  `getpass` prompt, REFUSES a key passed as an argument (argv is process-table
  readable) and advises rotation, requires an interactive terminal, validates
  shape (also blocking `.env` line-injection via embedded whitespace), never
  echoes, re-asserts `0600`. Agents relay the command; they never handle the
  secret. SKILL.md points users here instead of hand-editing `.env`.
- **Doc fix**: SKILL.md no longer advertises a working-directory `.env`
  fallback — that read was removed as a vulnerability in v1.2.4, but the docs
  still described it.

## [1.5.5] — 2026-08-19

### Added

- **Opt-in content-addressed video cache** (`WATCH_VIDEO_CACHE=1`; idea from
  `m1crodevil/hermes-video`, rebuilt per this repo's privacy posture). Repeat
  analysis of the same URL skips the download: entries key on a canonical
  source identity (YouTube URLs reduce to their video id) and store under
  the content's sha256, re-verified ON EVERY HIT before a byte is served.
  OFF by default and allowlisted-YouTube-hosts-only; cookie-authenticated, signed, private, or
  credential-bearing sources are excluded outright with no override — a
  cached copy must not outlive the authorization that fetched it. Owner-only
  storage with the Windows profile-root guard, atomic no-replace writes,
  single-writer lock, corrupt/unsafe entries evicted on sight; bounded by
  `WATCH_VIDEO_CACHE_MAX_GB` (10) / `_MAX_ENTRY_GB` (2) / `_TTL_DAYS` (30)
  plus a disk-headroom guard and an oversized bypass. Every cache failure is
  a plain miss (fresh download); consent and `WATCH_MAX_FILESIZE` semantics
  on misses are unchanged, and a verified hit needs no download consent
  because nothing downloads. `EvidenceState`'s unconditional media refusal
  is untouched — this is a separate, explicitly opted-in store with its own
  `video_cache.py --inspect/--purge` tooling. Live acceptance on a real
  YouTube run: the hit downloaded nothing and produced byte-identical media
  and frames (timing varies with network; no controlled benchmark is
  claimed). Scope: allowlisted YouTube hosts only — generic hosts cannot be
  lexically proven public (DNS or hosts files can map any FQDN to private
  space) and are refused; widening requires address-resolution validation.
  **Breaking (deliberate):** every acquisition invocation now passes
  `--ignore-config`, cache on or off. Ambient yt-dlp configuration was an
  invisible injection surface (it could add cookies or flags this
  privacy-sensitive pipeline never agreed to); the skill's only
  configuration surface is `WATCH_*`. If you relied on a yt-dlp config for
  proxies, use the corresponding `WATCH_*`/environment route instead.

## [1.5.4] — 2026-08-19

### Added

- **Whisper repetition-loop defense.** Greedy decode can collapse into
  repeating one sentence for the rest of a chunk (the audited fork measured
  one line 6,434x — 83% of a transcript destroyed). A calibrated detector
  (consecutive-run, whole-chunk dominance, and intra-segment repetition
  signals; representative short/varied chant, chorus, call-and-response and
  non-speech-marker fixtures verified NOT to trip — a LONG perfectly
  identical single-mantra chant is the documented edge that can) runs, when
  enabled, on every transcription attempt AND on every cached receipt read.
  Pre-detector receipts are key-invalidated wholesale; detector-off runs
  write an isolated receipt namespace (`loop0`) later enabled runs cannot
  see; a detected loop is never stored. A looped attempt fails that
  attempt (bounded retry can recover); `WATCH_LOOP_DETECT=0` is the escape
  hatch; `loop_detected_chunks` lands in diagnostics. Idea from
  `bugsmithd/claude-video-forked`; windowing/bisection deliberately NOT
  ported (our ~3.3-minute chunks already bound the damage — review finding).
- **Original-language caption preference** (upstream PR #92 by yapaybaba +
  PR #123 by Nicopatron, via the bugsmithd fork audit). Caption requests now
  fetch the spoken-language `-orig` original track; `WATCH_LANGUAGE=auto`
  prefers it over translations (verified live: a Korean video now yields the
  Korean original instead of a silent English machine translation). English
  drops the `en.*` wildcard (~30 auto-translated pulls, observed HTTP 429)
  for the explicit set that ever wins selection. The frozen manual-over-ASR
  ordering is untouched: an exact human-written track still beats `-orig`.
  The report now names the consumed track with provenance derived from
  info.json — `manual` / `automatic` / `auto-translated` — captured at parse
  time so a second acquisition can never describe a different track.
- **Timestamps in frame filenames.** Selected frames rename to
  `frame_0007_t04m12s.jpg` (`t1h04m12s` past an hour) at one post-selection
  chokepoint covering every engine and fallback, AFTER perceptual dedup (the
  order matters: renaming first silently disables dedup — fork's own note).
  Collision-safe and fail-open (never overwrites; dict path updates only
  after a successful rename), colon-free for Windows. Control conformance
  canonicalizes the stamp as a declared filename-only difference. Idea from
  `bugsmithd/claude-video-forked`.

## [1.5.3] — 2026-08-19

### Added

- **Remote transcription cost bound.** A per-run `RemoteCostLedger` caps
  cumulative uploaded bytes (`WATCH_REMOTE_MAX_UPLOAD_MB`, default 256) and
  send attempts (`WATCH_REMOTE_MAX_ATTEMPTS`, default 171), charged before
  every HTTP send — retries, failed uploads, and the Groq→OpenAI fallback all
  draw from one shared pool (both the adapter pipeline and the legacy
  `whisper.py` entry point). On the bound: structured
  `remote_cost_limit_exceeded`, completed chunks kept (receipts flush in
  `finally`), remaining remote adapters skipped, later local adapters still
  run, the run degrades to partial/frames-only success (exit 0), and the
  report carries `--start/--end` guidance. `remote_transmission` diagnostics
  now count sends attempted, not chunks processed, so a failed upload is
  reported truthfully. `0` disables a bound. Idea from `vcolombo/claude-video`;
  mechanism rebuilt for this pipeline.
- **CI supply-chain pinning.** Every external workflow action (including the
  privileged `softprops/action-gh-release`) is pinned to a full 40-hex commit
  SHA with a version comment; `tests/test_workflow_pinning.py` enforces it and
  `.github/dependabot.yml` proposes pin updates weekly. Idea from
  `vcolombo/claude-video`.

### Fixed

- **Transcript stamps roll over at one hour** — `[1:01:01]`, never `[61:01]`
  (upstream PR #88 by dvirarad, adopted via the `bugsmithd/claude-video-forked`
  audit). Known issue: evidence-mode's internal `mm:ss` label keeps the old
  shape (that formatter is frozen under the 83da59f benchmark gate).
- **HTML entities in captions decode exactly once** at the shared VTT/SRT
  parse chokepoint — `&amp;`/`&nbsp;` no longer reach transcripts verbatim,
  and code points smuggled through numeric entities (`&#8206;` bidi marks,
  zero-widths, tag-block, variation selectors) re-enter the existing
  context-aware invisible-character policy (`download.strip_invisible`), which
  keeps its Persian/Indic/emoji joiner preservation (upstream PR #124 by
  Ydiouri, adopted via the `bugsmithd/claude-video-forked` audit).

## [1.5.2] — 2026-08-18

### Added

- **yt-dlp staleness warning** (offline: version strings ARE release dates).
  `--check` warns on stderr past 120 days (`WATCH_YTDLP_STALE_DAYS` to tune) —
  stale yt-dlp is the #1 real-world breakage. Warn-only, exit unchanged.
  Adapted from `fire17/claude-video`.
- **YouTube JS-runtime surfacing.** yt-dlp has deprecated runtime-less YouTube
  extraction (EJS challenges; deno is the only default-enabled runtime).
  Verified BOTH ways 2026-08-18: the deprecation warning is real, the claimed
  hard 403 is not (same format list either way today) — so this reports in
  `--json` (`youtube_js_runtime`) and hints at install time, and deliberately
  never warns on `--check`. Idea from `jryyangjy/claude-video`, severity
  corrected against measurement.

## [1.5.1] — 2026-08-16

### Fixed

- **Four Windows product bugs**, surfaced by adding `windows-latest` to CI
  (closing the "no Windows hardware" caveat carried since v1.3.3):
  bundle export died fsyncing a read-only handle; the receipt store and
  evidence cache read every entry as unsafe (`st_mode & 0o077` is always
  truthy on NTFS) and reloaded empty; the execution-registry validator built
  `git show` refs with backslashes; and the private-path refusal was
  platform-blind both directions (`/Users/x` passed on Windows, `C:\Users\x`
  passed on POSIX — now both refused everywhere, with positive controls).
- **Hardening from the adversarial review**: payload refusal closes
  root-relative-backslash / any-case `file:` / drive-relative bypasses;
  receipt store refuses symlinks and non-regular files on every platform;
  on Windows the evidence store requires a root under the user profile
  (its ACLs are the owner-only boundary), failing open to a disabled cache.
- CI now runs the full matrix on `windows-latest`; `.gitattributes` pins
  byte-exact checkouts (`* -text`) alongside the packaging excludes.

## [1.5.0] — 2026-08-15

### Changed

- **SKILL.md refactor: 21,949 → 19,461 chars (~690 tokens saved per invocation).**
  Hot routing kernel vs cold mechanics: all security, Steps 0–5, and every mode
  trigger stay inline; mechanics defer to references.
  - "Recommended limits" + "Detail and frames" merged into one mode table —
    the frame caps were stated three times (limits list, detail prose, and the
    `--detail` flag line); now once.
  - Transcript-cue workflow and behavior moved to `references/flags.md`; the
    hot path keeps the trigger ("when the transcript directs attention on
    screen…") and the judgment-call rule.
  - Token-efficiency section compressed; the do-not-re-run-on-follow-up rule
    survives verbatim in substance.
  - Guard tests strengthened first: savings test rebaselined against v1.4.2
    (the old 30,403 baseline would have passed a regression), content-loss
    test now pins all five cue-frame behaviors and the three moved selection
    mechanics, ceiling lowered 22,000 → 20,000.
  No behavior change: no script code touched.

## [1.4.2] — 2026-08-15

### Added

- **Structural / beat analysis mode** (`references/structural-analysis.md`).
  When the question is about *how* a video is built rather than *what's* in it
  ("break down the structure", "why does the hook work", "storyboard this"),
  Step 4 now merges frames and transcript into timestamped beats and reads
  across them for opens/holds/turns/closes — with every claim labeled
  **Observed**, **Inference**, or **Gap**, and load-bearing gaps resolved by a
  focused `--start`/`--end` re-run instead of a guess. Prompt-only: no code,
  no dependency, no new attack surface, and the untrusted-media boundary
  applies to every beat. Adapted from `MaahesAcademy999/claude-video`, which
  independently arrived at the same evidence discipline this repo's
  architecture docs use.

## [1.4.1] — 2026-08-14

Fixes from an adversarial review of v1.3.5–v1.4.0 by Codex (gpt-5.6-sol). Every
finding below was independently reproduced before it was fixed.

### Security

- **Invisible-Unicode sanitization was incomplete in a way that reopened the
  marker-escape hole.** U+206A–U+206F (deprecated format characters) were in no
  hand-written zero-width list. Inserted mid-marker — `END UN<U+206A>TRUSTED
  VIDEO EVIDENCE` — they made `_MARKER_RE` miss, so a forged END marker shipped
  **unpadded** and closed the untrusted-evidence block early: exactly the attack
  the v1.0.5 sanitizer exists to stop. Variation selectors (U+FE00–FE0F,
  U+E0100–E01EF) were also unlisted and smuggle an arbitrary payload like the
  tag block; a 10-byte payload was recovered intact.

  The set is now **category-driven, not enumerated**: everything in Unicode
  category `Cf` is stripped, plus variation selectors, the tag block, and
  blank-width letters. A new format character in a future Unicode revision is
  covered automatically — an enumerated denylist is how U+206A was missed.

### Fixed

- **Work-dir pruning deleted user data.** v1.3.7 globbed `watch-*` and ran
  *before* argparse, so `--out-dir /tmp/watch-client-recording` was deleted with
  its contents and recreated empty. Pruning now matches only mkdtemp's exact
  shape (`watch-` + 8 chars), runs after parsing, and never touches an explicit
  `--out-dir`. Reproduced as real data loss before the fix.
- **ZWJ/ZWNJ stripping corrupted legitimate text**: Persian `می‌رود` became
  `میرود` (a different word form) and family/profession emoji split apart. Both
  are now kept between non-ASCII characters, where they are doing their
  joining job, and still stripped between ASCII, where they can only be evasion
  padding (`SYS<ZWJ>TEM`).
- **A broken yt-dlp shim suppressed the working fallback.** A shim that starts
  but fails its own `--version` was treated as usable, pinning every acquisition
  to it. Both `OSError` and `CalledProcessError` now fall through to
  `python -m yt_dlp`.
- **Step 0 blocked the very machines v1.3.6 added fallbacks for.** The preflight
  required `ffprobe` and a `yt-dlp` executable on PATH, so a WDAC machine was
  rejected before the ffmpeg-banner or `python -m yt_dlp` fallback could run.
  A binary now counts as present when its runtime substitute works.
- **The first-run wizard could never fire.** `--check` exited 0 whenever the
  environment was usable, even with `SETUP_COMPLETE` unset — and since v1.4.0's
  slimmed Step 0 calls only `--check`, the one-time detail preference was never
  asked on any install that already had a backend configured. New **exit 5**
  means "runnable, wizard still owed"; SKILL.md routes it to `references/setup.md`.
- **An 8×8 video was misread as audio-only.** The ffmpeg-banner dimension regex
  required 2–5 digits, so a single-digit dimension yielded `width=None` and the
  v1.3.9 audio guard suppressed its frames.

## [1.4.0] — 2026-08-14

### Changed

- **SKILL.md now uses progressive disclosure: ~2,495 fewer tokens on every
  `/watch` invocation (8,445 → 5,950, a 30% cut).** The whole file loads on
  every run, so its size was a recurring per-run cost paid even by a plain
  "summarize this video". Cold sections moved to `references/*.md` that the
  model Reads on demand, each behind an explicit trigger condition:

  | reference | read when |
  |---|---|
  | `setup.md` | `setup.py --check` exits non-zero, first run, or a setup/key question |
  | `flags.md` | using any flag beyond the common ones inline |
  | `focus-ranges.md` | the user asks about a specific moment or range |
  | `transcription.md` | choosing/configuring a backend or language |
  | `troubleshooting.md` | a run fails, warns, or returns less than expected |

  **Security-critical instructions deliberately stay inline** — the
  untrusted-media boundary, the never-handle-a-key rule, the
  no-following-description-URLs rule, and the UNTRUSTED evidence markers. A
  safety rule behind a file the model might not read is not a safety rule, and
  a test now enforces that.

  `references/*.md` are runtime files: the claude.ai bundle builder previously
  used an explicit allowlist and would have shipped none of them, leaving every
  install pointing at paths that do not exist. It now globs them, so adding a
  reference cannot silently fail to ship.

  14 new tests cover the failure modes: size ceiling and realized saving,
  dangling pointers, orphan files, pointers lacking a `Read` instruction,
  security phrases leaving the hot path, bundle inclusion, and no content lost
  in the split.

## [1.3.9] — 2026-08-14

### Fixed

- **Audio-only sources no longer crash at frame-extracting details.** A podcast,
  recorded meeting, lecture recording, or any container with no video stream
  reached the frame stage at `balanced` (the default), `efficient`, and
  `token-burner`, where ffmpeg failed with a raw `Error opening output files:
  Invalid argument` dump — despite the transcript being perfectly producible.
  `get_metadata` already reports `width=None` for such a source, so the frame
  stage is now skipped with a plain message and the run returns the transcript.
  A fail-open contract violation: the pipeline had the signal and crashed anyway.

  This also makes spoken-audio input a genuinely supported case rather than an
  accident — the evidence machinery (chapters, retrieval, numeric guards) is
  transcript-driven and never needed frames.

## [1.3.8] — 2026-08-14

### Security

- **Invisible-Unicode prompt injection in uploader-controlled text is now
  stripped.** `sanitize_for_report` previously defended only *structural*
  escapes (forged UNTRUSTED markers, code fences). It did not touch code points
  that render as nothing, so a description or a manual caption track could carry
  instructions the user cannot see in the report but the agent reads verbatim.
  Verified before the fix: a 53-character payload encoded in the Unicode tag
  block survived sanitization intact and was recoverable from the report.

  Now stripped, before the existing zero-width padding is applied (order
  matters — our own defenses insert ZWSP): zero-width spacers and joiners,
  invisible math operators, bidirectional embeddings/overrides/isolates (the
  Trojan Source class, CVE-2021-42574), blank-width Hangul filler *letters*
  that survive whitespace normalization, and the Unicode tag block
  (U+E0000–U+E007F) used to smuggle whole ASCII payloads.

  Because `sanitize_for_report` is the shared chokepoint, this covers the
  description, title, uploader, transcript, chapter titles, evidence-mode body
  text, and portable bundles in one place. Legitimate right-to-left prose is
  unaffected: the Unicode Bidi Algorithm derives direction from the characters
  themselves, so only explicit controls are removed. 33 new tests, including a
  positive control (31 fail against the pre-fix sanitizer).

  Found by security-assessing
  [`virgiliojr94/book-to-skill`](https://github.com/virgiliojr94/book-to-skill),
  whose `sanitize.py` defends the same class for document-borne injection.

## [1.3.7] — 2026-08-13

### Fixed

- A run now prunes leftover `watch-*` work directories older than 24 hours
  from the system temp dir. Normal cleanup is the agent's job (SKILL.md
  Step 5), so an interrupted or crashed run used to leak a directory holding
  a downloaded video until the OS reaped it — on Linux frequently not before
  reboot. The 24-hour window is deliberately longer than the fork's 1 hour so
  a work dir deliberately kept for follow-up questions is never deleted out
  from under the user. Housekeeping is best-effort and never fails a run;
  symlinks are skipped rather than followed. Credit:
  [`dluxcru/claude-video`](https://github.com/dluxcru/claude-video).

## [1.3.6] — 2026-08-10

### Fixed

Windows resilience batch for machines running an App Control policy
(WDAC / Smart App Control) that blocks unsigned executables (ffprobe.exe,
yt-dlp.exe) while allowing ffmpeg.exe. Credit:
[`vgrosetti-maker/claude-video`](https://github.com/vgrosetti-maker/claude-video)
(reimplemented against our diverged pipeline).

- `get_metadata` (frames.py) and `audio_duration` (whisper.py) no longer
  abort when ffprobe is missing, blocked at execution time, or errors —
  they fall back to parsing the `ffmpeg -i` stream banner, which carries
  the same Duration/Stream information. Verified live end-to-end: a full
  `watch.py` run with a hard-failing ffprobe shim extracted frames and
  printed the report normally.
- yt-dlp invocations now go through a once-per-process `ytdlp_cmd()` probe
  in acquisition.py: the executable is preferred, but when it is present
  yet not runnable (blocked shim) the pipeline falls back to
  `python -m yt_dlp`. Probes fail open to `yt-dlp` so error paths are
  unchanged when nothing is usable. Bonus: a module-only install
  (`pip install yt-dlp` without the shim on PATH) now works.
- The Windows secrets-file permission check is no longer a blanket skip
  (v1.3.3): setup.py now reads the real NTFS ACL via PowerShell `Get-Acl`,
  compares against well-known SIDs (locale-proof), and suggests an
  `icacls` remediation when principals beyond the user/SYSTEM/
  Administrators can read `~/.config/watch/.env`.
- The SessionStart hook no longer emits a false permissions warning under
  Git Bash / MSYS / Cygwin, where the emulated POSIX mode reports 644
  regardless and `chmod` is a no-op.

## [1.3.5] — 2026-08-09

### Fixed

- Frame extraction no longer breaks on ffmpeg 9, which removed the `-vsync`
  option (deprecated in 8.0) — both frame paths aborted with "Unrecognized
  option 'vsync'" and returned zero frames. Both call sites now use the
  replacement `-fps_mode vfr`, chosen by a once-per-process capability probe
  that falls back to `-vsync` on ffmpeg older than 5.1 (where `-fps_mode`
  does not exist yet — e.g. Ubuntu 22.04's 4.4). Credit:
  [`shP-code/claude-video`](https://github.com/shP-code/claude-video).
- `watch.py` and `setup.py` no longer crash with `UnicodeEncodeError` on
  legacy Windows consoles using a locale codepage (cp1252, cp949, cp936, ...)
  that cannot encode the em dashes and arrows in the report — a failure that
  landed after frame extraction, throwing away finished work. stdout/stderr
  are reconfigured to UTF-8 with `errors="replace"` at both entry points,
  guarded so non-TextIO streams (pytest capture, pipes) are untouched.
  Credit: [`shP-code/claude-video`](https://github.com/shP-code/claude-video).

## [1.3.4] — 2026-08-08

### Changed

- SKILL.md frame-mining guidance now tells the model to triage frames by type
  (slide, code, diagram, chart, UI vs b-roll / talking-head) and spend its
  attention on the informational ones. Concept credit: the frame-type taxonomy
  in [`noblecloud/claude-video`](https://github.com/noblecloud/claude-video);
  no code adopted.

## [1.3.3] — 2026-08-02

### Fixed

- `subprocess.run(..., text=True)` calls around ffmpeg/ffprobe (frame
  extraction, audio extraction, audio probing, chunk splitting) now pass
  `encoding="utf-8", errors="replace"` explicitly. Without it, Python falls
  back to the platform's default locale encoding to decode stderr/stdout;
  non-UTF8 bytes there (a non-UTF8 locale, or Windows' default codepage)
  could raise `UnicodeDecodeError` and crash the skill outright instead of
  surfacing ffmpeg's actual error message. Credit: surfaced by
  kuailefengnan2024/claude-video via the daily fork-watch scan.
- `setup.py`'s secrets-file permission check (`_check_file_permissions`,
  the `.env` "readable by other users" warning) now skips on Windows
  instead of running a Unix-only `st_mode` bit check there — `chmod 600`
  isn't meaningful on Windows and the prior behavior could mis-warn. Credit:
  surfaced by kuailefengnan2024/claude-video via the daily fork-watch scan.

## [1.3.2] — 2026-08-01

### Changed

- Broadened SKILL.md's `description` so the agent recognizes a pasted video
  link or file and an implied question ("watch this", "what's in this
  video") and invokes `/watch` without the user having to type the slash
  command. Docs-only change. Credit: surfaced by jordandepares-web/claude-video
  via the daily fork-watch scan.

## [1.3.1] — 2026-07-26

### Fixed

- YouTube download/caption fallback now leads with the `android_vr` player
  client instead of `tv`/`mweb`. YouTube began gating `tv` (DRM-flagged) and
  `mweb` (requires a GVS PO token, yields "No video formats found") https
  formats; `android_vr` remains token-free. Verified live against a real
  video: the previous default failed outright, the new default succeeds.
  `WATCH_YOUTUBE_CLIENTS` remains overridable. Credit: surfaced by
  helkrypt/claude-video via the daily fork-watch scan.

## [1.3.0] — 2026-07-19

Two opt-in download guards absorbed from the fork ecosystem (found by the
daily fork-watch scan; both verified live before release).

### Added

- `WATCH_MAX_FILESIZE` (e.g. `500M`): caps media downloads via yt-dlp's
  `--max-filesize`, validated, media-only (caption/metadata fetches are tiny
  and stay unguarded). Oversized videos fail with a classified
  `max_filesize_exceeded` error and an actionable remedy instead of a generic
  failure. Credit: aidenlim-dev/AIOFFICE-VideoPro.
- `WATCH_DOWNLOAD_CONSENT=required` + `--allow-download`: refuses to download
  media for an uncaptioned URL until the agent confirms with the user (exit
  code 5 with re-run instructions). Captioned videos and local files are never
  gated; unset preserves original behavior. Credit: EmilyYoung71415.

Also verified this cycle, no code needed (parallel evolution already shipped):
focused-section transcription clips audio before STT (120.0s extracted from a
3587.7s file, live), `WATCH_LANGUAGE` drives caption-track selection
(`es` picked the Spanish TED track, live), and `WATCH_COOKIES_BROWSER`
predates both forks' cookie support with stricter validation.

## [1.2.4] — 2026-07-19

### Security

- Cloud Whisper API keys are no longer read from the working directory's
  `.env`. /watch frequently runs inside cloned repositories, and a hostile
  repo could plant an attacker-owned key there, routing any authorized audio
  upload to the attacker's provider console. Keys now load only from the
  user-owned `~/.config/watch/.env` (0600) or the process environment.
  Independently found by the Vex audit in troybelden-ct's fork of upstream;
  surfaced by our fork-watch scan. Thanks!

## [1.2.3] — 2026-07-18

Fixes the one loss in the corpus-9 blind bake-off: evidence mode scored 2/4 on
a TED talk because it consumed YouTube's ASR caption track over the manual one
and lexical retrieval could not match "Gillian Lynne" against ASR's "jillian
lynn" — the answer chapter scored 0.000 and was never selected.

### Fixed

- Caption track selection prefers the exact-language manual track over the
  `-orig` ASR track (sorted() had it backwards: `-` < `.`).
- Retrieval tokenization suffix-normalizes plurals/possessives on both query
  and transcript ("schools" now matches "school").
- Zero-hit fuzzy question-term matching: a term absent from the ENTIRE
  transcript maps to the closest transcript token at edit distance <= 1
  (gillian -> jillian), re-arming chapter ranking and the span-rescue net.
  Gated on total absence, so videos where terms match exactly are unaffected.
- Evidence reports gain "## Retrieval notes": fuzzy matches are disclosed, and
  a capitalized question term found nowhere in the selected evidence prints an
  explicit warning instead of failing silently.

Re-test against the frozen bake-off key: the failed arm re-scores 4/4 blind
(epiphany chapter selected, -43% tokens vs the original tool held); the other
four evidence arms re-ran clean. Suite 483 (8 new regression tests).

## [1.2.2] — 2026-07-18

Cleanup release: dead-code removal and de-duplication from the closing review's
non-correctness findings. Pure refactors, behavior-frozen (a 2000-trial
randomized equivalence harness pins the gap-fill rewrite; a 500-trial one pins
the comparator early-exit).

### Changed

- Deleted `detect_silence_boundaries()` and `SILENCE_CLASSIFIER_VERSION` (dead
  since the two-pass chunking switch — the second silencedetect parser that had
  already begun to drift from `silence_intervals`).
- One validation rule set for word timestamps (`whisper._clean_words`), shared
  by the cloud and CLI paths; `transcription._parse_words` delegates to it.
- whisper-cli JSON parsing delegates to `whisper.segments_from_response`, which
  gained the same malformed-cue drop — cloud and CLI now reject `end<start` /
  `start<0` cues identically (a deliberate unification; the cloud path
  previously did not).
- Comparator early-exit: `_cell_delta_duplicate` stops counting once the changed
  cells exceed the duplicate allowance — the hot-path decision is binary, so a
  distinct frame no longer pays all 256 cells.
- `_gap_fill` rewritten from re-sort-every-iteration + full-pool-rescan to a
  single bisect pass. Identical fills; O(n log n) instead of O(n²).

## [1.2.1] — 2026-07-18

Correctness release: every item found by the chain's own closing review (eight
independent finder angles + verification over the full 911efdf..HEAD diff; all
ten findings confirmed). Two are errata for 1.2.0 claims.

### Errata

- **The 1.2.0 Silero VAD tier never worked and is withdrawn.** It composed
  whisper.cpp flags (`--vad`/`--vad-model`, ggml model) but the adapter invokes
  the pip `openai-whisper` CLI, which rejects them — and the fail-open catch hid
  the failure permanently. Config keys remain as documented-future; VAD returns
  only when composed against a capability-probed CLI that supports it.
- **1.2.0's "hard_cut warnings surfaced" was aspirational**: the warnings died
  inside the result object. They now actually render in the report.

### Fixed

- **no_speech now reaches the report** — it said "none available" and told the
  user to configure Whisper for a video with no speech; it now states the
  finding and documents the `WATCH_NO_SPEECH=off` bypass.
- **Silence classifier no longer discards sparse narration**: the 2%-of-chunk
  threshold (up to ~3.6s of real speech judged "silent") is replaced by a flat
  0.5s rule, and `WATCH_NO_SPEECH=off` bypasses the gate entirely for
  quiet-recording edge cases.
- **Malformed whisper-cli JSON can no longer poison receipts or kill the
  adapter**: invalid segments are dropped inside the per-chunk retry, and
  validation now happens BEFORE caching.
- **Bundle export can no longer destroy an evidence run**: `BundleRefused` is
  surfaced and skips only the bundle; and the leak scanner now distinguishes
  video-derived content (spoken paths, URLs with query strings are legitimate)
  from machine-generated artifacts (still strict).
- **--fps semantics: coverage beats density.** An explicit fps that would
  overflow the frame budget is reduced to cover the whole window (the uniform
  fallback head-truncates, it does not even-sample); token-burner+fps gets a
  5000-frame sanity ceiling; `--fps 0` is a one-line usage error, not a
  traceback.
- **Static long videos keep dense sampling under v2**: floor-injected
  candidates no longer defeat the uniform fallback (they cleared the
  scene-count gate, delivering ~30% of v1's material on fully static content).
- **Evidence-mode caption fallback fixed at the root**: acquisition no longer
  deletes fetched caption files at the start of media attempts, so the
  fallback path can actually exist when the subtitle re-fetch flakes.
- **Audio preparation is lazy again**: it runs after a successful adapter
  probe (probes are local and upload nothing), so machines with no
  transcription backend return in milliseconds instead of paying full audio
  extraction; the silence gate still runs before transcribe, where upload
  actually happens.
- Bundle provenance version is read from SKILL.md frontmatter instead of a
  fourth hand-written literal (which had already drifted once).

### Measurement honesty

- The 1.1.0 frame-engine ablation evidence is now published at
  docs/benchmarks/2026-07-18-frame-engine-ablation/ (it was gitignored
  local-only). To be explicit about its scope: it is a descriptive v2-vs-v1
  coverage ablation on 3 videos — the judged comparison against upstream
  control 83da59f is preregistered (docs/benchmarks/2026-07-bakeoff/) and has
  not yet run.

## [1.2.0] — 2026-07-18

Transcript-correctness release (competitive plan Release 2, all five items).

### Added

- **`no_speech` terminal state, classified at the chunk layer.** Silence is
  detected BEFORE any transcription adapter runs — previously a silent clip
  reached the first adapter (Whisper hallucinates on silence) and its empty
  result fell through toward cloud. Whole-input `no_speech` only when every
  chunk is silent; silent chunks in mixed files are skipped, never failed; a
  broken classifier gates nothing; the report says "no speech detected in the
  audio", distinct from "none available".
- **Word-level timestamps** (`words[]` on every segment, absent-tolerant,
  offset-correct through chunking and receipts; cloud Whisper via verbose_json
  word granularity, whisper-cli via json output). Receipt schema bumped so
  stale segment-only caches invalidate.
- **Media-rich portable bundles**: `--export-bundle` + `--bundle-media` packs
  frames and the sanitized transcript into the existing checksummed bundle
  format — export → verify → replay works standalone. No new schema.
- **Silero VAD tier for whisper-cli** (detect-only: used when the model file
  already exists at `WATCH_VAD_MODEL_PATH`, `WATCH_VAD=off` to disable;
  failures fall back to non-VAD runs).
- **Two-pass silence chunking**: tight scan shared between the no_speech
  classifier and chunk planning, loose fallback only when needed, `hard_cut`
  warnings surfaced when neither pass can place a cut.

### Credits

Idea prior art: jordanrendric/claude-video-vision (chunk silence gating, VAD),
taoufik123-collab/claude-watch (word timestamps), upstream PR #79 (durable
evidence export).

## [1.1.0] — 2026-07-18

Frame-engine release. A four-agent competitive field survey (upstream + five
forks, code-read not README-read) fed a three-times-reviewed plan
(docs/plans/COMPETITIVE-PLAN-2026-07.md); this ships its Release 1.

### Added

- **Frame-engine v2, now the default** (`WATCH_FRAME_ENGINE=v1` opts out):
  - RGB max-channel changed-cell comparator — sees equal-luma color cuts and
    caption swaps that the v1 grayscale mean was mathematically blind to;
    grain still collapses.
  - Sliding-window dedup (last 4 kept frames, 90s horizon) — A-B-A interview
    cutaways collapse; a genuine return to a shot later than the horizon is
    kept.
  - Two-half density floor — a select-stage `prev_selected_t` term guarantees
    candidates exist even in static stretches, and a bounded gap-fill (≤30% of
    the frame cap) reinstates where coverage demands. Ablation on a 3-video
    corpus: max uncovered gap 480s→87s, 166s→45s, 63s→30s, each exactly at its
    computed interval.
- **`--fps` above 2 is honored** when explicitly requested (the most-requested
  upstream capability, PRs #60/#37): fast-action clips can sample densely; the
  frame budget still bounds output. Nonpositive values rejected; auto-fps
  unchanged and still capped.

### Fixed

- Evidence mode silently fell back to balanced when YouTube's timedtext
  endpoint flaked on the media re-download (validated caption path was
  overwritten with None). Found by the release's own calibration loop.

### Credits

Mechanism prior art: [claude-real-video](https://github.com/HUANGCHIHHUNGLeo/claude-real-video)
(MIT) for the density-floor and windowed-dedup ideas — reimplemented, no code
copied. `--fps` opt-out: upstream community PRs #60/#37.

## [1.0.7] — 2026-07-13

Local-first everywhere. Completes the port from the local fork's audit.

### Added

- **`whisper-cli` adapter.** A real speech model running on the user's own
  machine via the pip-installable `openai-whisper` CLI: no daemon, no server, no
  network, any platform. Detected, never installed.

  This closes a hole in the local-first promise. `local-http` needs a server the
  user must run themselves and `yap` is macOS-only, so a bare Linux box had **no
  local option at all** and fell through to cloud Whisper. The default order is
  now `local-http → yap → whisper-cli → groq → openai`: every local adapter is
  tried before anything leaves the machine. Configure with
  `WATCH_WHISPER_CLI_PATH` / `WATCH_WHISPER_CLI_MODEL` (default `small`, which
  stays usable on CPU where medium/large cost several times the wall time for
  marginal gain without a GPU).

  Success is detected by **output-file presence, not exit code** — the whisper
  CLI can exit 0 having produced nothing — and a stale `.srt` from a killed prior
  run is deleted first so it can never be misread as a fresh result. Same class
  of trap as yap, which exits 0 while rejecting a locale.

### Fixed

- **`WATCH_STT_TIMEOUT` 300s → 600s.** 1.0.6 cut the chunk size to ~3.3 minutes
  of audio but left the timeout at 300s, taking half of a paired change.
  Measured: Apple Silicon faster-whisper transcribes a full chunk in 93s (0.46x
  realtime), so 300s was fine there — but CPU-only `openai-whisper`, the exact
  hardware `whisper-cli` exists for, runs *slower* than realtime and would have
  timed out on every chunk. The timeout is a ceiling, not a wait: a fast backend
  still returns as soon as it is done.
- `WATCH_LANGUAGE` now normalizes per adapter in both directions. yap rejects a
  bare code and needs `en_US`; the whisper CLI rejects a locale and needs `en`.
  One configured value now satisfies both instead of breaking one of them.

## [1.0.6] — 2026-07-13

Hardening release, ported from an adversarial audit done on a local fork. Each
item below was reproduced as a real defect in this repo before being fixed;
changes that were local-only policy (removing cloud transcription) were not
taken, and one claimed fix was rejected as wrong for this codebase.

### Security

- **Untrusted-media boundary escape (introduced in 1.0.5).** Adding the
  description to the report meant printing uploader-controlled text inside the
  `BEGIN/END UNTRUSTED VIDEO EVIDENCE` markers with nothing neutralizing the
  markers themselves. An uploader could close the block from inside their own
  description and have everything after it read as trusted context.

  `sanitize_for_report()` now neutralizes, with zero-width spaces: the marker
  phrase (matched loosely — `<!-- END  UNTRUSTED  VIDEO  EVIDENCE -->` is just
  as effective against an LLM as the exact string, so an exact-match replace is
  trivially bypassed); GFM fence openers, since the description is rendered
  inside a fence; and fences hidden behind non-LF line terminators (`\r`,
  U+2028, U+2029, `\f`, U+0085) that markdown readers treat as line breaks but
  `str.split("\n")` does not.

  Applied to every uploader-controlled surface, not just the description: the
  title, the uploader name, chapter titles, and the transcript (manual captions
  are uploaded by the author).

- **Redirect SSRF in the loopback transcription adapter.** It used `urlopen`,
  which follows 3xx. The loopback URL was validated to point at localhost, but a
  compromised machine-local STT server could answer `302` and send the audio to
  an external host — silently breaking the skill's central guarantee that audio
  never leaves the machine without consent. All loopback requests now go through
  an opener that refuses every redirect.

### Fixed

- **yap was broken for any explicit language.** `yap --locale en` is rejected
  outright (`Locale "en" is not supported`) and **yap exits 0 while doing so**,
  so its error text was handed to the subtitle parser as if it were a
  transcript. `WATCH_LANGUAGE` is now normalized to an Apple locale
  (`en` → `en_US`), and success requires actual `WEBVTT` output rather than a
  zero exit code.
- **Audio preparation could hang forever.** `extract_audio_range`,
  `audio_duration`, and `detect_silence_boundaries` ran ffmpeg/ffprobe with no
  timeout; a stalled network mount or malformed container blocked the pipeline
  indefinitely. Bounded at 300s / 30s / 300s (silence detection degrades to even
  chunking rather than failing).
- **A failed receipt write discarded completed work.** A disk-full `OSError`
  from the receipt store aborted the whole adapter and threw away every chunk
  already transcribed. The receipt is a resume cache, not the product: it is now
  best-effort and transcription continues.
- **Chunk retry warnings name the cause** (`… (TimeoutExpired)`) instead of a
  generic "unavailable after bounded retries".

### Performance

- **Chunk cap 24MB → 1.5MB.** 24MB was never a transcription bound — it is the
  cloud Whisper *upload* limit, inherited from when cloud was the only backend.
  Local adapters run first now, so that cap handed a CPU-bound model roughly 50
  minutes of audio in a single request, which cannot finish inside
  `WATCH_STT_TIMEOUT`. A failed chunk now costs ~3 minutes of rework, not 50.
- **Receipt store I/O.** Every `put()` rewrote and `fsync`ed the entire JSON
  file, so a 100-chunk video did 100 full-file rewrites of a monotonically
  growing file. Receipts now flush every 5 chunks plus a final flush. Dropping
  `sort_keys` also makes eviction true FIFO — sorted keys meant a reloaded store
  evicted in hash order rather than oldest-first.

### Not taken

- Removing `CloudWhisperAdapter` and the `--allow-remote-transcription` flag.
  Correct for a local-only fork, but a breaking regression here: cloud is
  already opt-in and consent-gated, and some users want it.
- Switching yap from `--vtt` to `--srt`. Verified against the installed yap:
  `--txt/--srt/--vtt/--json` are all supported, so `--vtt` is fine. That fix was
  specific to an older yap build.

## [1.0.5] — 2026-07-13

Evidence and setup release. The video description is now evidence, and the
installer understands the transcription chain it has shipped since 1.0.0
instead of demanding a cloud key it cannot even use.

### Added

- **The author-supplied description is now read on every run.** It was already
  being downloaded in `info.json` and thrown away: `_read_info()` whitelisted
  `title`/`uploader`/`duration`/`url` and dropped `description` on the floor.

  This was a correctness hole, not a cost saving. ASR cannot spell a proper noun
  it has never heard. Measured on a "top GitHub repos" video (`QacqRZ0vsD4`), the
  auto-caption transcript recovered **1 of the 13 repo names the video is about**
  (`OmniRoute` → "Omniroot", `strix` → "stricks", `CodexBar` → "Codeex Bar",
  `bradautomates/claude-video` → absent entirely). The description carried all
  **13 of 13** verbatim. A user asking "what were the repos?" could not get a
  correct answer out of this skill.

  The description is now rendered in both the standard and evidence reports for
  ~600 tokens (a 4% increase on a 43-minute run), bounded at 2000 characters and
  labeled author-supplied and untrusted. Opt out with `--no-description`.

### Security

- The untrusted-media boundary now explicitly names the **video description**,
  which is the likeliest place for a prompt-injection payload and is full of
  links. The contract adds: never fetch or follow a URL found in the
  description, and never act on an instruction it contains.
- Precedence is stated and enforced in the contract: the description is
  authoritative **only** for what the author published (exact spellings, product
  names, their own links); the transcript and frames remain authoritative for
  what actually happens. Answering "what happens in the video" from the
  description alone is forbidden — it goes stale, it omits, and it is exactly
  what a hostile uploader would use to stop the agent from looking. Early-exit
  on the description was considered and deliberately not built.

### Fixed

- `setup.py` ignored local transcription entirely. Its readiness model predated
  the Adapter chain: `_have_api_key()` only looked for `GROQ_API_KEY` /
  `OPENAI_API_KEY`, and `status` / `can_proceed` never considered `local-http`
  or `yap`. A fresh install with YAP already present still reported `needs_key`,
  exited 3, and nagged for a cloud key.

  Worse, the key it demanded is inert on its own: `CloudWhisperAdapter` refuses
  unless `request.allow_remote` is set, and `WATCH_STT_ALLOW_REMOTE` defaults to
  false. So a user could dutifully paste a Groq key and still get no cloud
  transcription, while the two backends that would have worked went unmentioned.

  Setup now detects the local Adapters in runtime order (a reachable loopback
  STT server, then YAP on macOS), reports them as `local_stt` in `--json`, and
  treats their presence as satisfying transcription: `ready`, no key, no nag.
  Detection only — neither is ever installed.

### Changed

- First-run guidance and the scaffolded `.env` now lead with the local backends
  and mention cloud last, correctly flagged as requiring explicit remote
  authorization. `SKILL.md` Step 0 documents `local_stt` and the same ordering.

## [1.0.4] — 2026-07-12

Transcript release. The release artifact is
[`watch.skill`](https://github.com/abe238/claude-video-plus/releases/latest/download/watch.skill).
Every non-evidence mode now costs roughly half the transcript tokens it used to,
losslessly. Evidence mode is unchanged.

### Fixed

- Rolling-caption overlap is now stripped on the shared parse path, not only in
  evidence mode. YouTube auto-captions re-emit the previous cue's tail as the
  next cue's head; `_dedupe` only caught exact repeats and prefix-growth, so the
  rolling window survived into `transcript`, `efficient`, `balanced`,
  `token-burner`, and every plain summary. `dedupe_rolling` already existed and
  was already tested, it just was never wired into `parse_subtitle`.
  Measured on a 43-minute video: transcript drops 27,814 → 14,766 tokens (47%),
  a balanced-mode run drops 41,178 → 28,168 total tokens (32%). Lossless:
  99.7% 5-gram recall against an independent reconstruction, with the remainder
  being speaker-marker windows at cue joins rather than dropped words.
  Evidence mode output is unchanged (it already applied the pass).

### Changed

- `strip_overlap` / `dedupe_rolling` moved from `evidence.py` to `transcribe.py`
  so one implementation serves both paths; `evidence.py` re-exports them.
- `dev-sync.sh` targeted the pre-rename `watch@claude-video` plugin key and
  could not resolve an install path.

### Repository

- Pinned the v1 execution chain as tag `execution/v1-record`. A history rewrite
  orphaned the commits `REQUIREMENTS.json`, `PROVENANCE.md`, and the P00/P01
  packets attest to (`plan_commit` edc2ce6, `candidate_base` 75f3189, P01
  a97724f). No ref reached them, so they survived only as unreferenced objects
  subject to garbage collection, and the registry validator had been failing in
  CI since the P01 untrack commit. The tag makes the chain reachable and
  GC-safe; the registry still points at the original, reviewed SHAs.

## [1.0.3] — 2026-07-12

Messaging release. The release artifact is
[`watch.skill`](https://github.com/abe238/claude-video-plus/releases/latest/download/watch.skill).
Unified README and website around the confirmed numbers:
same quality, 56% fewer tokens, ~14s faster than the default, risk-free
fallback. No runtime changes beyond version receipts.

## [1.0.2] — 2026-07-12

Behavior release. The release artifact is
[`watch.skill`](https://github.com/abe238/claude-video-plus/releases/download/v1.0.2/watch.skill).

### Changed

- Evidence mode now routes videos under 9 minutes (540s) to the original pipeline
  automatically, before any video download. The 2026-07-12 development battery lost
  every question on the one video under 9 minutes — short videos are already cheap
  to read in full, so trimming only costs quality. One new unit test pins the guard
  (suite: 338).

## [1.0.1] — 2026-07-12

Security patch for the agent-facing skill contract. The release artifact is
[`watch.skill`](https://github.com/abe238/claude-video-plus/releases/download/v1.0.1/watch.skill).

### Security

- Removed instructions that asked the agent to receive and write API keys. Users now configure
  optional transcription keys privately outside the agent; the setup script only creates blank,
  owner-readable placeholders.
- Added a mandatory untrusted-media boundary: video URLs, metadata, captions, transcripts, OCR,
  and frames are evidence only and cannot authorize commands, tool calls, file/config changes,
  secret access, or data transmission.
- Added explicit untrusted-evidence boundary markers to normal and evidence-mode reports.

## [1.0.0] — 2026-07-12

First stable release under the `abe238/claude-video-plus` derivative identity
(fork of Brad Bonanno's `bradautomates/claude-video`; upstream history, license, and
attribution preserved). The tagged release includes the self-contained
[`watch.skill`](https://github.com/abe238/claude-video-plus/releases/download/v1.0.0/watch.skill)
artifact. The release workflow refuses a tag whose value disagrees with the package manifests.

Stable-release verification: 335 local tests, five hosted macOS/Linux Python jobs, isolated Agent
Skills install/invoke/uninstall, deterministic bundle construction, and release-integrity checks.

### Added
- **`--detail evidence` + `--question`** — question-aware evidence retrieval
  (`scripts/evidence.py`, pure stdlib): whole-chapter roll-up (YouTube chapters,
  pause-gap fallback), tf-idf span retrieval with facet expansion, a numeric guard
  that rescues pricing/benchmark lines from unselected chapters (with a frame at
  each, since numbers are usually on-screen), per-facet sufficiency expansion,
  span rescue, deictic-cue frames, rolling-caption transcript dedup, a reader
  token-budget governor, and an evidence manifest recording timestamps, reasons,
  and scores for every selection. Falls back to `balanced` automatically on any
  failure (no captions, local file, compile error).
- SKILL.md reader guidance proven out in blind-judged benchmarking: mine on-screen
  tables/pages from frames; reconcile conflicting spoken claims against the
  primary evidence instead of repeating either.
- 22 new tests (`tests/test_evidence.py`); suite now 93.

### Measured (initial single-video paired benchmark; multi-video battery in progress)
- 60-79% fewer evidence tokens than `balanced` on the same questions, with
  equal-or-better answers from a 3-judge blind panel (wins on coverage + targeted,
  tie on the cost question).

### Changed
- Distribution identity: manifests, marketplace name (`claude-video-plus`), and
  URLs now identify the derivative; install commands mirror upstream's.

### Added
- **`--detail` dial** with four modes — `transcript` (captions only, no frames), `efficient` (fast keyframe pass, cap 50), `balanced` (scene-aware, cap 100, default), and `token-burner` (scene-aware, uncapped). Set the default with `WATCH_DETAIL` in `~/.config/watch/.env`.
- **Frame deduplication** (default on; `--no-dedup` to disable). Before the budget cap, a pass downscales each frame to a 16×16 grayscale thumbnail and drops frames whose mean per-pixel difference from the last *kept* frame is within threshold — so the budget goes to distinct content instead of held slides and static recordings. The **Frames** report line shows how many near-duplicates were dropped.
- **Whisper auto-chunking.** Audio over the 25 MB upload cap is split into evenly sized chunks, transcribed per chunk, with segment timestamps shifted back into source time. Partial failures are tolerated — transcription only fails if *every* chunk fails, so length alone no longer breaks it.
- **`--timestamps T1,T2,…`** — grab a frame at each absolute timestamp; reserved against the cap, and the only frames produced under `--detail transcript`.
- **`--no-whisper`** — disable transcription entirely (frames only).
- pytest suite covering config, dedup, download, fixtures, frames, setup, timestamps, watch, and whisper (no network; ffmpeg-synthesized clips).

### Changed
- **Restructured into a self-contained `skills/watch/` package** so `SKILL.md` and its `scripts/` runtime are siblings in one folder. This fixes installs on Codex, Cursor, Copilot, and other Agent Skills hosts: `npx skills add` now copies the skill as a working unit instead of grabbing the root `SKILL.md` without its scripts.
- **Harness-agnostic path resolution** — `SKILL.md` resolves `$SKILL_DIR` from where it was Read instead of the Claude-Code-only `${CLAUDE_SKILL_DIR}`, so script calls work on every host.
- `/watch` is now derived from `SKILL.md` frontmatter; the separate `commands/watch.md` wrapper was dropped to avoid a duplicate slash command.
- `balanced` now full-decodes to detect every scene cut across the whole video. The previous early-exit was faster but kept only the first cuts and dropped the tail of long videos.
- `token-burner` is exempt from the long-video "sparse scan" warning, since it keeps every scene-change frame.
- `--max-frames` is now an override on top of each mode's default cap, rather than a fixed default of 80.

### Fixed
- Non-Claude installs (`npx skills add`) were dead on arrival — the installer copied `SKILL.md` without the `scripts/` it shells out to. The self-contained package layout resolves this.

### Removed
- `V2_PLAN.md` and `V2_CONCERNS.md` planning docs.

## [0.2.0] — 2026-06-30 (upstream)

Last release from the preserved `bradautomates/claude-video` history before the
derivative work that culminated in `1.0.0`. Added the self-contained `skills/watch/` layout, detail modes,
frame deduplication, timestamp cues, Whisper chunking, and the cross-host manifests.
The tag points to upstream commit `83da59f`.

## [0.1.3] — 2026-05-09

### Fixed
- Windows: `video.info.json` is read as UTF-8 (#4). Previously `Path.read_text()` defaulted to cp1252 on Windows and crashed on yt-dlp's UTF-8 output, silently dropping Title/Uploader from the report. Same fix applied to `.env` reads/writes in `whisper.py` and `setup.py`.
- `download.py` now logs info.json parse failures to stderr instead of swallowing them.

### Security
- Hardened subprocess argv against option injection (#2): inserted `--` before the URL in the yt-dlp argv, and tightened `is_url` to reject `-`-prefixed sources and require a non-empty netloc. Resolved video/audio paths to absolute via `Path.resolve()` before passing to `ffmpeg`/`ffprobe`, so a relative path starting with `-` can't be misinterpreted as a flag.

## [0.1.2] — 2026-04-24

### Fixed
- Windows console crash: removed the emoji from the long-video warning in `watch.py`; cp1252 consoles couldn't encode it.
- `setup.py` now prints `winget` / `pip` install commands on Windows instead of "unsupported platform" — matches what the README already promised.

### Changed
- `SKILL.md` notes that on Windows the scripts must be invoked with `python`, not `python3` (the latter is the Microsoft Store stub on Windows).

## [0.1.1] — 2026-04-24

### Fixed
- Added `commands/watch.md` shim so `/watch` is callable when installed as a Claude Code plugin. Without it, the plugin loaded but the skill wasn't exposed as a slash command.
- `scripts/build-skill.sh` now strips `commands/` from the claude.ai `.skill` bundle alongside `hooks/` and `.claude-plugin/`.

## [0.1.0] — 2026-04-24

Initial marketplace release.

### Added
- `/watch <url-or-path> [question]` slash command.
- yt-dlp download with native caption extraction (manual + auto-subs).
- ffmpeg frame extraction with auto-scaled fps (≤2 fps, ≤100 frames, duration-aware budget).
- `--start` / `--end` focused mode with denser frame budget and transcript range filtering.
- Whisper fallback (Groq preferred, OpenAI secondary) for videos without captions.
- `setup.py` preflight: silent `--check`, structured `--json`, and installer that auto-runs `brew install` on macOS.
- Session-start hook that prints a one-line status on first run / partial config.
- `.skill` bundle packaging for claude.ai upload via `scripts/build-skill.sh`.
