#!/usr/bin/env python3
"""Probe video metadata and extract frames at an auto-scaled fps.

Auto-fps targets a frame budget, not a fixed rate. Token cost scales with frame
count, so budget-by-duration keeps short videos dense and long videos capped.
When a user-specified range is passed, focused-mode budgets denser (they are
zooming in for detail).
"""
from __future__ import annotations

import bisect
import functools
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from config import FRAME_TIMEOUT, PROBE_TIMEOUT, ffmpeg_timeout, run_bounded  # noqa: E402


MAX_FPS = 2.0
SCENE_THRESHOLD = 0.20
# Keep scene-detection results once we have at least this many distinct shots.
# Below this the video is effectively static (screen recording, talking head),
# so we fall back to uniform sampling. Matching the reference fork's behaviour,
# this is a low floor — NOT the frame budget — so normal videos with cuts use
# the (single-pass) scene engine instead of paying for a wasted second decode.
SCENE_MIN_FRAMES = 8
# Below this many decoded keyframes a clip is too sparse for keyframe coverage
# (very short or oddly encoded), so the cheap tier falls back to uniform.
KEYFRAME_MIN = 4
MAX_READ_DIMENSION = 1998
# Frame-delta dedup: downscale each frame to a DEDUP_THUMB x DEDUP_THUMB
# grayscale thumbnail and treat two frames as near-identical when their mean
# per-pixel difference (0-255) is at or below DEDUP_THRESHOLD. Conservative on
# purpose: collapses frames that are visually the same shot; a hard cut or a
# large content change survives. KNOWN BLIND SPOT (measured, see the v0.7.4
# benchmark absorbed from claude-real-video, docs/execution/v1/PROVENANCE.md):
# a change confined to a few pixels once downscaled to 16x16 — a caption swap, a
# single new bullet, thin ink strokes — can average at or below DEDUP_THRESHOLD
# and be dropped. Unlike a within-frame perceptual hash, this distinguishes flat
# frames (solid slides, fades) by luma. The v3 local-change work targets the
# blind spot; do not weaken this comment back into a survival guarantee.
DEDUP_THUMB = 16
DEDUP_THRESHOLD = 2.0
SHOWINFO_TS_RE = re.compile(r"pts_time:([0-9.]+)")

# --- frame-engine v2 (runtime default; WATCH_FRAME_ENGINE=v1 opts out) --------
# Default flipped to v2 after the L3 ablation gate (see resolve_engine below and
# docs/evidence/L3-gate/). Prior art for the mechanisms:
# HUANGCHIHHUNGLeo/claude-real-video (MIT) — reimplemented from the ideas, no
# code copied; credited in docs/execution/v1/PROVENANCE.md. Constants share
# units and are tuned jointly (see tests/test_frame_engine_v2.py). NOTE: v2
# shares v1's small-signature blind spot — up to 5 changed cells of 256 (1.95%)
# still reads as a duplicate at V2_CHANGED_PCT_THRESHOLD.
V2_CELL_TOLERANCE = 25          # per-pixel max-channel delta that marks a cell changed
V2_CHANGED_PCT_THRESHOLD = 2.0  # % of changed cells at/below which frames are duplicates
V2_WINDOW_SIZE = 4              # kept-frame memory: catches A-B-A cutaways
V2_WINDOW_HORIZON_SECONDS = 90.0  # a return to a shot beyond this is kept (new segment)
V2_FLOOR_INTERVAL_SECONDS = 30.0  # target max uncovered stretch on slow content
V2_FLOOR_CAP_SHARE = 0.30       # gap-fill may consume at most this share of the cap


@functools.lru_cache(maxsize=1)
def _vfr_args() -> tuple[str, str]:
    """VFR passthrough flag for the installed ffmpeg.

    ffmpeg 5.1 renamed ``-vsync`` to ``-fps_mode``; 8.0 deprecated the old name
    and 9.0 removed it outright ("Unrecognized option 'vsync'" → zero frames).
    Probe the binary's help once per process: prefer ``-fps_mode``, fall back to
    ``-vsync`` for ffmpeg <5.1 (Ubuntu 22.04 still ships 4.4).
    """
    result = run_bounded(
        ["ffmpeg", "-hide_banner", "-h", "full"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=PROBE_TIMEOUT,
    )
    if "fps_mode" in (result.stdout or ""):
        return ("-fps_mode", "vfr")
    return ("-vsync", "vfr")


def resolve_engine() -> str:
    """Frame-engine selector: env var wins, then user config, default v2
    (flipped after the L3 ablation gate passed: coverage floor holds exactly,
    A-B-A dupes collapse, cost within the cap share — docs/evidence/L3-gate/).
    v1 remains a supported opt-out (WATCH_FRAME_ENGINE=v1). Unknown values fall
    back to the default — an experiment flag must never brick /watch."""
    value = (os.environ.get("WATCH_FRAME_ENGINE") or "").strip().lower()
    if value in ("v1", "v2"):
        return value
    try:
        from config import read_env_file  # same-dir sibling; optional at runtime
        value = str(read_env_file().get("WATCH_FRAME_ENGINE") or "").strip().lower()
    except Exception:
        value = ""
    return value if value in ("v1", "v2") else "v2"


def coverage_bounded_fps(user_fps: float, duration_seconds: float, cap: int | None) -> float:
    """Coverage beats density: an explicit fps that would exceed the frame cap
    over the window is reduced so the WHOLE window is still covered — the
    uniform-fallback path bounds output with ffmpeg -frames:v (head truncation,
    not even-sampling), so an unbounded fps silently covered only the first
    seconds (L6 review). With no cap (token-burner) a sanity ceiling applies.
    """
    if duration_seconds <= 0:
        return user_fps
    if cap:
        return min(user_fps, max(cap / duration_seconds, 0.001))
    # token-burner + explicit fps: explicit opt-in to volume, but not unbounded
    # disk — ceiling keeps a 60-minute static screencast from requesting 108k
    # JPEGs. 5000 frames ≈ 50 balanced runs; loud enough to be deliberate.
    ceiling = 5000
    if user_fps * duration_seconds > ceiling:
        print(
            f"[watch] --fps {user_fps:g} over {duration_seconds:.0f}s would exceed "
            f"{ceiling} frames; sampling at {ceiling / duration_seconds:.3f} fps instead",
            file=sys.stderr,
        )
        return ceiling / duration_seconds
    return user_fps


def resolve_user_fps(fps: float) -> float:
    """An explicit --fps is an informed opt-out of the MAX_FPS clamp (fast-action
    clips need it — upstream's most-requested capability). Auto-fps stays capped;
    only a user-supplied value passes through. Nonpositive is a usage error."""
    if fps is None or fps <= 0:
        raise ValueError("--fps must be a positive number")
    return float(fps)


def _scale_filter(resolution: int) -> str:
    return (
        f"scale=w='min({resolution},iw)':h='min({MAX_READ_DIMENSION},ih)':"
        "force_original_aspect_ratio=decrease:force_divisible_by=2"
    )


def _clamp_fps(fps: float, duration_seconds: float, max_frames: int) -> tuple[float, int]:
    fps = min(fps, MAX_FPS)
    target = min(max_frames, max(1, int(round(fps * duration_seconds))))
    return fps, target


def parse_time(value: str | float | int | None) -> float | None:
    """Parse SS, MM:SS, or HH:MM:SS (with optional .ms) into seconds."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).strip()
    if not s:
        return None
    parts = s.split(":")
    try:
        if len(parts) == 1:
            return float(parts[0])
        if len(parts) == 2:
            return int(parts[0]) * 60 + float(parts[1])
        if len(parts) == 3:
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    except ValueError:
        pass
    raise SystemExit(f"Cannot parse time value: {value!r} (expected SS, MM:SS, or HH:MM:SS)")


def format_time(seconds: float) -> str:
    total = int(round(seconds))
    hours, rem = divmod(total, 3600)
    minutes, sec = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{sec:02d}"
    return f"{minutes:02d}:{sec:02d}"


_STAMPED_RE = re.compile(r"_t\d+[hm]")


def stamp_frame_names(frames: list[dict]) -> list[dict]:
    """Rename each SELECTED frame to carry its timestamp:
    ``frame_0007.jpg`` → ``frame_0007_t04m12s.jpg`` (``t1h04m12s`` past an
    hour). Idea from the bugsmithd fork audit: the model Reads one image per
    tool call, and a timestamp in the filename is visible in the Read result
    itself instead of hand-paired from the report.

    THE single post-selection chokepoint — called at every engine's return,
    after dedup and even-sampling (perceptual dedup requires the numeric
    ffmpeg sequence; renaming earlier silently turns it into a no-op).
    Nearest-second rule matches :func:`format_time`; names stay colon-free
    for Windows. Fail-open and never overwriting: on a collision or any
    rename ``OSError`` the frame keeps its original on-disk path, and the
    returned dict is updated only AFTER its rename succeeded.
    """
    out: list[dict] = []
    for frame in frames:
        value = dict(frame)
        try:
            path = Path(str(frame["path"]))
            if _STAMPED_RE.search(path.stem):  # already stamped: idempotent
                out.append(value)
                continue
            total = int(round(float(frame.get("timestamp_seconds") or 0.0)))
            hours, rem = divmod(total, 3600)
            minutes, sec = divmod(rem, 60)
            stamp = (
                f"t{hours}h{minutes:02d}m{sec:02d}s" if hours else f"t{minutes:02d}m{sec:02d}s"
            )
            destination = path.with_name(f"{path.stem}_{stamp}{path.suffix}")
            # Atomic no-replace: hard-link then unlink the source. A plain
            # exists()+rename() is a TOCTOU overwrite race, and a dangling
            # symlink at the destination passes exists()==False yet gets
            # clobbered. os.link raises FileExistsError on ANY existing
            # destination entry (dangling links included) — fail-open, the
            # frame keeps its original path.
            os.link(path, destination)
            path.unlink()
            value["path"] = str(destination)
        except (OSError, TypeError, ValueError):
            pass  # the unstamped frame is still a perfectly good frame
        out.append(value)
    return out


def _metadata_via_ffmpeg(video_path: str) -> dict:
    """Fallback probe parsing the `ffmpeg -i` stream banner.

    Some Windows machines run an App Control (WDAC / Smart App Control) policy
    that blocks ffprobe.exe while still allowing ffmpeg.exe. ffmpeg prints the
    same Duration/Stream banner to stderr (and exits nonzero for lack of an
    output file — that is expected), so parse that instead of failing the run.
    """
    if shutil.which("ffmpeg") is None:
        raise SystemExit("Neither ffprobe nor ffmpeg is usable. Install ffmpeg.")

    path = Path(video_path).resolve()
    result = run_bounded(
        ["ffmpeg", "-hide_banner", "-i", str(path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=PROBE_TIMEOUT,
    )
    banner = (result.stderr or "") + (result.stdout or "")

    duration = 0.0
    m = re.search(r"Duration:\s*(\d+):(\d{2}):(\d{2}(?:\.\d+)?)", banner)
    if m:
        duration = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))

    width = height = codec = None
    vm = re.search(r"Stream #\d+:\d+.*?: Video: ([A-Za-z0-9_\-]+).*?, (\d{1,5})x(\d{1,5})", banner)
    if vm:
        codec, width, height = vm.group(1), int(vm.group(2)), int(vm.group(3))

    if duration <= 0 and width is None:
        raise SystemExit(f"ffmpeg probe failed: {banner.strip()[-500:]}")

    try:
        size_bytes = path.stat().st_size
    except OSError:
        size_bytes = 0

    return {
        "duration_seconds": duration,
        "width": width,
        "height": height,
        "codec": codec,
        "size_bytes": size_bytes,
        "has_audio": re.search(r"Stream #\d+:\d+.*?: Audio: ", banner) is not None,
    }


def get_metadata(video_path: str) -> dict:
    if shutil.which("ffprobe") is None:
        return _metadata_via_ffmpeg(video_path)

    try:
        result = run_bounded(
            [
                "ffprobe",
                "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                "-show_streams",
                str(Path(video_path).resolve()),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=PROBE_TIMEOUT,
        )
    except OSError:
        # On PATH but not executable (e.g. blocked by an App Control policy).
        return _metadata_via_ffmpeg(video_path)
    if result.returncode != 0:
        return _metadata_via_ffmpeg(video_path)

    data = json.loads(result.stdout or "{}")
    streams = data.get("streams", [])
    fmt = data.get("format", {})
    video_stream = next((s for s in streams if s.get("codec_type") == "video"), {})
    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    duration = float(fmt.get("duration") or video_stream.get("duration") or 0)
    return {
        "duration_seconds": duration,
        "width": video_stream.get("width"),
        "height": video_stream.get("height"),
        "codec": video_stream.get("codec_name"),
        "size_bytes": int(fmt.get("size") or 0),
        "has_audio": audio_stream is not None,
    }


def auto_fps(duration_seconds: float, max_frames: int = 100) -> tuple[float, int]:
    """Pick fps that targets a sensible frame budget for full-video scans."""
    if duration_seconds <= 0:
        return 1.0, 1

    if duration_seconds <= 30:
        target = min(max_frames, max(12, int(round(duration_seconds))))
    elif duration_seconds <= 60:
        target = min(max_frames, 40)
    elif duration_seconds <= 180:  # 3 min
        target = min(max_frames, 60)
    elif duration_seconds <= 600:  # 10 min
        target = min(max_frames, 80)
    else:
        target = max_frames

    return _clamp_fps(target / duration_seconds, duration_seconds, max_frames)


def auto_fps_focus(duration_seconds: float, max_frames: int = 100) -> tuple[float, int]:
    """Denser budget for user-specified ranges — they are zooming in for detail."""
    if duration_seconds <= 0:
        return min(MAX_FPS, 2.0), 2

    if duration_seconds <= 5:
        target = min(max_frames, max(10, int(round(duration_seconds * 6))))
    elif duration_seconds <= 15:
        target = min(max_frames, max(30, int(round(duration_seconds * 4))))
    elif duration_seconds <= 30:
        target = min(max_frames, 60)
    elif duration_seconds <= 60:
        target = min(max_frames, 80)
    elif duration_seconds <= 180:
        target = max_frames
    else:
        target = max_frames

    return _clamp_fps(target / duration_seconds, duration_seconds, max_frames)


def _extract_span_seconds(video_path: str, start_seconds: float | None,
                          end_seconds: float | None) -> float:
    """Length of the range extract() is about to sample. Fail-open: an
    unreadable duration returns 0.0, which leaves the requested fps untouched
    (never make housekeeping able to break extraction)."""
    lo = start_seconds or 0.0
    hi = end_seconds
    if hi is None:
        try:
            hi = float(get_metadata(video_path)["duration_seconds"])
        except (SystemExit, KeyError, TypeError, ValueError):
            return 0.0
    try:
        return max(0.0, float(hi) - lo)
    except (TypeError, ValueError):
        return 0.0


def extract(
    video_path: str,
    out_dir: Path,
    fps: float,
    resolution: int = 512,
    max_frames: int = 100,
    start_seconds: float | None = None,
    end_seconds: float | None = None,
) -> list[dict]:
    if shutil.which("ffmpeg") is None:
        raise SystemExit("ffmpeg is not installed. Install with: brew install ffmpeg")

    out_dir.mkdir(parents=True, exist_ok=True)
    for existing in out_dir.glob("frame_*.jpg"):
        existing.unlink()

    output_pattern = str(out_dir / "frame_%04d.jpg")
    cmd: list[str] = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "error",
        "-y",
    ]

    # -ss before -i = fast seek (keyframe-snap, good enough for preview frames).
    if start_seconds is not None:
        cmd += ["-ss", f"{start_seconds:.3f}"]
    if end_seconds is not None:
        cmd += ["-to", f"{end_seconds:.3f}"]

    # `fps` sets density, `max_frames` is a hard cap. The fps filter samples
    # evenly across the WHOLE range, but `-frames:v` merely STOPS after N
    # outputs — so when the two disagree (fps*duration > cap) sampling at the
    # requested rate captures only the HEAD of the range while the report still
    # calls it a full-range pass (exit-0 wrong answer). Lower the effective rate
    # instead, so the capped frames spread across the range. `coverage_bounded_fps`
    # already does this for an explicit --fps at the watch.py caller; doing it
    # HERE closes the callers that bound by a smaller fallback cap. When the two
    # agree (every auto-path call) effective_fps == fps and nothing changes.
    # Idea: OpenClawLinda fork audit (upstream PR #226).
    effective_fps = fps
    if max_frames and fps > 0:
        span = _extract_span_seconds(video_path, start_seconds, end_seconds)
        # Compare the ROUNDED predicted count, not the raw product: a fractional
        # duration makes the auto path overshoot by a hair (auto_fps_focus(5.6,
        # 100) -> fps 2.0, target 11, and 2.0*5.6 = 11.2), and lowering the rate
        # for 0.2 of a frame would shift every timestamp on a path that is
        # supposed to be untouched (Codex review, 2026-09-21).
        # Half-UP, not round(): Python rounds ties to even, so `round(10.5)` is
        # 10 while ffmpeg emits 11 frames — at exactly cap + 0.5 the tail would
        # be truncated by the very bug this guard exists to prevent (Codex
        # review round 2).
        if span > 0 and math.floor(fps * span + 0.5) > max_frames:
            effective_fps = max(max_frames / span, 1e-6)

    cmd += [
        "-i", str(Path(video_path).resolve()),
        "-vf", f"fps={effective_fps},{_scale_filter(resolution)}",
        # Kept as a rounding backstop only: the rate above already bounds the count.
        "-frames:v", str(max_frames),
        "-q:v", "4",
        output_pattern,
    ]

    result = run_bounded(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                         timeout=ffmpeg_timeout(_extract_span_seconds(video_path, start_seconds, end_seconds)))
    if result.returncode != 0:
        raise SystemExit(f"ffmpeg frame extraction failed: {result.stderr.strip()}")

    offset = start_seconds or 0.0
    frames = sorted(out_dir.glob("frame_*.jpg"))
    # Stamps come from the rate ACTUALLY used, never the requested one.
    fps = effective_fps
    return [
        {
            "index": i,
            "timestamp_seconds": round(offset + (i / fps if fps > 0 else 0.0), 2),
            "path": str(p),
            "reason": "uniform",
        }
        for i, p in enumerate(frames)
    ]


def extract_scene_candidates(
    video_path: str,
    out_dir: Path,
    resolution: int = 512,
    max_frames: int | None = 100,
    start_seconds: float | None = None,
    end_seconds: float | None = None,
    threshold: float = SCENE_THRESHOLD,
    floor_interval: float | None = None,
) -> list[dict]:
    """Extract first frame plus ffmpeg scene-change frames.

    When ``max_frames`` is set, ``-frames:v`` lets ffmpeg stop decoding once it
    has emitted that many frames (early exit) and avoids writing extras that we
    would only delete afterwards. ``None`` (uncapped "complete" detail) keeps
    every detected shot, as the user explicitly opted in.
    """
    if shutil.which("ffmpeg") is None:
        raise SystemExit("ffmpeg is not installed. Install with: brew install ffmpeg")

    out_dir.mkdir(parents=True, exist_ok=True)
    for existing in out_dir.glob("frame_*.jpg"):
        existing.unlink()

    output_pattern = str(out_dir / "frame_%04d.jpg")
    cmd: list[str] = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "info",
        "-y",
    ]
    if start_seconds is not None:
        cmd += ["-ss", f"{start_seconds:.3f}"]
    if end_seconds is not None:
        cmd += ["-to", f"{end_seconds:.3f}"]

    select = f"eq(n\\,0)+gt(scene\\,{threshold})"
    if floor_interval and floor_interval > 0:
        # Select-stage density floor (v2 engine): guarantee a candidate whenever
        # ``floor_interval`` elapses since the LAST SELECTED frame, so a static
        # stretch that never crosses the scene threshold still yields material —
        # a post-dedup gap-fill can only reinstate candidates that exist. The L3
        # ablation proved the post-hoc-only variant leaves multi-minute holes
        # (480s on the 43-min corpus talk). ``prev_selected_t`` needs no fps math.
        select += f"+gte(t-prev_selected_t\\,{floor_interval:.2f})"
    vf = f"select='{select}',{_scale_filter(resolution)},showinfo"
    cmd += [
        "-i", str(Path(video_path).resolve()),
        "-vf", vf,
        *_vfr_args(),
    ]
    if max_frames is not None:
        cmd += ["-frames:v", str(max_frames)]
    cmd += [
        "-q:v", "4",
        output_pattern,
    ]
    result = run_bounded(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                         timeout=ffmpeg_timeout(_extract_span_seconds(video_path, start_seconds, end_seconds)))
    if result.returncode != 0:
        raise SystemExit(f"ffmpeg scene extraction failed: {result.stderr.strip()}")

    offset = start_seconds or 0.0
    timestamps = [round(offset + float(match.group(1)), 2) for match in SHOWINFO_TS_RE.finditer(result.stderr)]
    frames = sorted(out_dir.glob("frame_*.jpg"))
    out: list[dict] = []
    for i, path in enumerate(frames):
        ts = timestamps[i] if i < len(timestamps) else offset
        out.append({
            "index": i,
            "timestamp_seconds": ts,
            "path": str(path),
            "reason": "first-frame" if i == 0 else "scene-change",
        })
    return out


def _even_indices(count: int, n: int) -> list[int]:
    """Indices of ``n`` evenly-spaced items out of ``count`` (first + last kept).

    ``n >= count`` returns every index; ``n == 1`` returns just the first.
    """
    if n >= count:
        return list(range(count))
    if n <= 1:
        return [0]
    return [round(i * (count - 1) / (n - 1)) for i in range(n)]


def parse_timestamps(value: str | None) -> list[float]:
    """Parse a comma-separated list of times (SS, MM:SS, HH:MM:SS) into a
    sorted, de-duplicated list of seconds. Empty/blank tokens are skipped;
    an unparseable token raises (via :func:`parse_time`)."""
    if not value:
        return []
    out: list[float] = []
    for token in value.split(","):
        token = token.strip()
        if not token:
            continue
        seconds = parse_time(token)
        if seconds is not None:
            out.append(float(seconds))
    return sorted(set(out))


# Defense-in-depth scan bound: a real caption track has at most a few thousand
# cues; a pathological file claiming millions is stopped here. The transcript is
# already fully parsed and resident (that O(N) read predates --text-anchors and
# serves the transcript itself); this bound and the single-pass thinning below
# keep the anchor derivation's OWN auxiliary memory O(kept) (kept is the thinned
# list; the cap is applied AFTER the scan), never a second full copy of the cue
# list.
_MAX_ANCHOR_SCAN = 200_000


def text_anchor_limit(max_frames: int | None, manual_count: int) -> int:
    """How many frames --text-anchors may claim, with explicit --timestamps
    keeping precedence: the exact 30% floor of the frame cap (0 for caps 1-3),
    never more than the budget left after the manual cues, so an automatic anchor
    can never evict a moment the user pinned by hand. Uncapped modes get 100. A
    return of 0 means 'no room — add no anchors'.

    (Named 'limit', not 'budget', to avoid confusion with the domain's Evidence
    budget in CONTEXT.md.)
    """
    if max_frames is None:
        return 100
    share = (3 * max_frames) // 10          # exact integer floor(0.30*cap); 0 for caps 1-3
    return min(share, max(0, max_frames - manual_count))


def caption_anchor_timestamps(
    segments: list[dict],
    *,
    lo: float = 0.0,
    hi: float | None = None,
    min_spacing: float = 1.0,
    max_anchors: int = 100,
) -> list[float]:
    """Bounded frame anchors from transcript-SEGMENT starts, for --text-anchors.

    Segments are the post-normalization transcript units (rolling-duplicate
    caption cues are already collapsed upstream by ``dedupe_rolling``), so each
    start is a distinct on-screen moment — exactly what we want to anchor, and
    strictly fewer than the raw cue count. Caption TEXT is DATA, never read here;
    only the numeric ``start``.

    Contract (security-reviewed, Codex gpt-5.6-sol):
      * only finite starts inside ``[lo, hi]`` survive (``hi=None`` → +inf);
      * thinned to at most one per ``min_spacing`` seconds, on the UNROUNDED time;
      * then capped to ``max_anchors`` (computed by the caller: the exact 30%
        floor of the frame budget, or 100 uncapped) with an over-count EVENLY
        down-sampled (first + last kept), never head-truncated;
      * returns a chronological list of absolute seconds (rounded 2dp), possibly
        empty — an empty result means the caller fails open to normal extraction.

    Segments are assumed chronological (parse_vtt/dedupe_rolling and the STT
    Adapters emit them in order); a non-monotonic straggler is skipped by the
    spacing gate rather than reordered, so no full re-sort is needed. Auxiliary
    memory is O(kept) (the cap is applied AFTER the scan, so peak is the kept
    list, not the final cut); ``kept <= min((hi-lo)/min_spacing, _MAX_ANCHOR_SCAN)``
    is bounded by video duration and the scan limit. The cue list is never
    copied or set-ified.
    """
    if max_anchors <= 0:
        return []
    hi_val = float("inf") if hi is None else float(hi)
    kept: list[float] = []
    last: float | None = None
    for i, seg in enumerate(segments):
        if i >= _MAX_ANCHOR_SCAN:
            break
        raw = seg.get("start")
        if raw is None:
            continue
        try:
            t = float(raw)
        except (TypeError, ValueError):
            continue
        if not math.isfinite(t) or t < lo or t > hi_val:
            continue
        if last is not None and t < last + min_spacing:
            continue  # within the spacing window (also rejects non-monotonic)
        kept.append(round(t, 2))
        last = t
    if len(kept) > max_anchors:
        kept = [kept[j] for j in _even_indices(len(kept), max_anchors)]
    return kept


def merge_frames(primary: list[dict], pinned: list[dict]) -> list[dict]:
    """Combine two frame lists into one chronological list and reindex 0..n-1.

    ``pinned`` frames (transcript cues) are never dropped — this is a plain
    union, so the cap is enforced upstream by reserving budget for the cues.
    """
    merged = sorted([*primary, *pinned], key=lambda f: f["timestamp_seconds"])
    for i, frame in enumerate(merged):
        frame["index"] = i
    return merged


def extract_at_timestamps(
    video_path: str,
    out_dir: Path,
    timestamps: list[float],
    resolution: int = 512,
    max_frames: int | None = None,
    start_seconds: float | None = None,
    end_seconds: float | None = None,
    reason="transcript-cue",  # str, or a callable timestamp -> str
) -> tuple[list[dict], dict]:
    """Grab exactly one frame at each requested timestamp (transcript cues).

    Timestamps are absolute source seconds. Any falling outside an active
    ``[start, end]`` focus window are dropped. Files use a ``cue_*.jpg`` prefix
    so they sit alongside detail-engine ``frame_*.jpg`` output without either
    clobbering the other. When more cues than ``max_frames`` survive, they are
    even-sampled (first + last kept) before extraction.
    """
    if shutil.which("ffmpeg") is None:
        raise SystemExit("ffmpeg is not installed. Install with: brew install ffmpeg")

    out_dir.mkdir(parents=True, exist_ok=True)
    for existing in out_dir.glob("cue_*.jpg"):
        existing.unlink()

    lo = start_seconds or 0.0
    hi = end_seconds if end_seconds is not None else float("inf")
    requested = sorted(set(round(float(t), 2) for t in timestamps))
    in_window = [t for t in requested if lo <= t <= hi]
    dropped = len(requested) - len(in_window)

    if max_frames is not None and len(in_window) > max_frames:
        points = [in_window[i] for i in _even_indices(len(in_window), max_frames)]
    else:
        points = in_window

    out: list[dict] = []
    for t in points:
        path = out_dir / f"cue_{len(out):04d}.jpg"
        cmd = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel", "error",
            "-y",
            "-ss", f"{t:.3f}",
            "-i", str(Path(video_path).resolve()),
            "-frames:v", "1",
            "-vf", _scale_filter(resolution),
            "-q:v", "4",
            str(path),
        ]
        result = run_bounded(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                             timeout=FRAME_TIMEOUT)
        if result.returncode == 0 and path.exists():
            out.append({
                "index": len(out),
                "timestamp_seconds": t,
                "path": str(path),
                "reason": reason(t) if callable(reason) else reason,
            })

    meta = {
        "engine": "timestamps",
        "candidate_count": len(requested),
        "selected_count": len(out),
        "dropped_out_of_window": dropped,
        "fallback": False,
    }
    return out, meta


def _even_sample(candidates: list[dict], n: int) -> list[dict]:
    """Pick ``n`` evenly-spaced candidates (always including first and last),
    delete the JPEGs we drop, and reindex the survivors 0..len-1.

    Shared by every capped engine so all detail modes sample the same way:
    detect all candidates across the full range, then thin down to the cap.
    ``n >= len(candidates)`` keeps everything (the uncapped / under-cap case).
    """
    selected = [candidates[i] for i in _even_indices(len(candidates), n)]

    keep_paths = {sel["path"] for sel in selected}
    for cand in candidates:
        if cand["path"] not in keep_paths:
            try:
                Path(cand["path"]).unlink()
            except OSError:
                pass
    for i, frame in enumerate(selected):
        frame["index"] = i
    return selected


def _frame_delta(a: bytes, b: bytes) -> float:
    """Mean absolute per-pixel difference (0-255) between two grayscale
    thumbnails. Mismatched lengths are treated as maximally different so a
    decode hiccup never collapses distinct frames."""
    if not a or len(a) != len(b):
        return float("inf")
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def _thumb_frames(paths: list[Path], pixel_format: str = "gray") -> list[bytes]:
    """Decode every frame in ``paths`` to a small thumbnail via one ffmpeg pass
    over the JPEG sequence (``gray`` for the v1 engine, ``rgb24`` for v2).

    ffmpeg does the pixel decode (keeps us pure-stdlib); we slice the raw
    grayscale stream into one ``DEDUP_THUMB``-square thumbnail per frame.
    Fail-open: any ffmpeg error, an unrecognized name, or a byte-count mismatch
    returns ``[]`` so the caller skips dedup rather than breaking extraction.
    """
    if not paths:
        return []
    paths = [Path(p) for p in paths]
    m = re.match(r"(.*?)(\d+)(\.[A-Za-z0-9]+)$", paths[0].name)
    if m is None:
        return []
    prefix, digits, ext = m.group(1), m.group(2), m.group(3)
    pattern = str(paths[0].parent / f"{prefix}%0{len(digits)}d{ext}")

    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "error",
        "-start_number", str(int(digits)),
        "-i", pattern,
        "-vf", f"scale={DEDUP_THUMB}:{DEDUP_THUMB},format={pixel_format}",
        "-f", "rawvideo",
        "-",
    ]
    result = run_bounded(cmd, capture_output=True, timeout=ffmpeg_timeout())
    if result.returncode != 0:
        return []

    chunk = DEDUP_THUMB * DEDUP_THUMB * (3 if pixel_format == "rgb24" else 1)
    data = result.stdout
    if len(data) != chunk * len(paths):
        return []
    return [data[i * chunk:(i + 1) * chunk] for i in range(len(paths))]


def dedupe_perceptual(
    candidates: list[dict], threshold: float = DEDUP_THRESHOLD
) -> tuple[list[dict], int]:
    """Drop near-identical frames from a chronological candidate list.

    Thumbnails the extracted JPEGs and greedily removes frames whose mean
    per-pixel difference from the last kept one is within ``threshold``. Returns
    ``(survivors, dropped_count)``; a no-op (unchanged list) when thumbnails are
    unavailable or there are fewer than two candidates.
    """
    if len(candidates) <= 1:
        return candidates, 0
    thumbs = _thumb_frames([Path(c["path"]) for c in candidates])
    return _dedupe_by_deltas(candidates, thumbs, threshold)


def _dedupe_by_deltas(
    candidates: list[dict], thumbs: list[bytes], threshold: float = DEDUP_THRESHOLD
) -> tuple[list[dict], int]:
    """Greedily drop frames within ``threshold`` mean per-pixel difference of the
    last *kept* frame. Deletes dropped JPEGs and reindexes survivors 0..n-1 (same
    cleanup contract as :func:`_even_sample`). Fail-open: if ``thumbs`` does not
    line up 1:1 with ``candidates``, return them unchanged.
    """
    if len(thumbs) != len(candidates) or len(candidates) <= 1:
        return candidates, 0

    kept = [candidates[0]]
    last = thumbs[0]
    dropped: list[dict] = []
    for cand, thumb in zip(candidates[1:], thumbs[1:]):
        if _frame_delta(thumb, last) <= threshold:
            dropped.append(cand)
        else:
            kept.append(cand)
            last = thumb

    for cand in dropped:
        try:
            Path(cand["path"]).unlink()
        except OSError:
            pass
    for i, frame in enumerate(kept):
        frame["index"] = i
    return kept, len(dropped)


# --- v2 engine mechanisms ------------------------------------------------------

def _changed_cell_pct(a: bytes, b: bytes) -> float:
    """% of rgb24 thumbnail cells whose max-channel delta exceeds the tolerance.

    Replaces v1's grayscale mean for the v2 engine: a mean is blind to
    equal-luma color cuts and averages a caption swap (few very-changed cells)
    down to ~zero. Counting decisively-changed cells sees both. Mismatched or
    non-rgb24 lengths are maximally different (fail-open: a decode hiccup must
    never collapse distinct frames — same contract as :func:`_frame_delta`)."""
    if not a or len(a) != len(b) or len(a) % 3:
        return float("inf")
    changed = 0
    for i in range(0, len(a), 3):
        delta = max(abs(a[i] - b[i]), abs(a[i + 1] - b[i + 1]), abs(a[i + 2] - b[i + 2]))
        if delta > V2_CELL_TOLERANCE:
            changed += 1
    return changed * 100.0 / (len(a) // 3)


def _cell_delta_duplicate(a: bytes, b: bytes) -> bool:
    """Binary form of ``_changed_cell_pct(a, b) <= V2_CHANGED_PCT_THRESHOLD``
    with an early exit: the decision only needs the changed count to cross the
    duplicate allowance, so counting stops there instead of scanning every cell.
    Must stay in lockstep with :func:`_changed_cell_pct` (same tolerance, same
    fail-open: mismatched or non-rgb24 lengths are never duplicates)."""
    if not a or len(a) != len(b) or len(a) % 3:
        return False
    # duplicate iff changed * 100 / total <= threshold  ⇔  changed <= allowance
    allowance = V2_CHANGED_PCT_THRESHOLD * (len(a) // 3) / 100.0
    changed = 0
    for i in range(0, len(a), 3):
        delta = max(abs(a[i] - b[i]), abs(a[i + 1] - b[i + 1]), abs(a[i + 2] - b[i + 2]))
        if delta > V2_CELL_TOLERANCE:
            changed += 1
            if changed > allowance:
                return False
    return True


def _window_partition(
    candidates: list[dict], thumbs: list[bytes]
) -> tuple[list[dict], list[dict]]:
    """Partition chronological candidates into (kept, dropped) using a memory of
    the last ``V2_WINDOW_SIZE`` kept thumbnails bounded by a time horizon.

    v1 compared against the single last-kept frame, so an A-B-A cutaway re-sent
    A every time. The window catches the return-to-A; the horizon keeps a
    *later* return (revisited slide, new segment) from being suppressed forever."""
    if len(thumbs) != len(candidates) or len(candidates) <= 1:
        return list(candidates), []
    kept = [candidates[0]]
    window: list[tuple[bytes, float]] = [(thumbs[0], float(candidates[0]["timestamp_seconds"]))]
    dropped: list[dict] = []
    for cand, thumb in zip(candidates[1:], thumbs[1:]):
        ts = float(cand["timestamp_seconds"])
        duplicate = any(
            (ts - seen_ts) <= V2_WINDOW_HORIZON_SECONDS
            and _cell_delta_duplicate(thumb, seen)
            for seen, seen_ts in window
        )
        if duplicate:
            dropped.append(cand)
        else:
            kept.append(cand)
            window.append((thumb, ts))
            if len(window) > V2_WINDOW_SIZE:
                window.pop(0)
    return kept, dropped


def _dedupe_windowed(
    candidates: list[dict], thumbs: list[bytes], *, delete: bool = True
) -> list[dict]:
    """v2 dedup entry: window partition, then the same cleanup contract as
    :func:`_dedupe_by_deltas` (delete dropped JPEGs, reindex survivors)."""
    kept, dropped = _window_partition(candidates, thumbs)
    if delete:
        for cand in dropped:
            if cand.get("path"):
                try:
                    Path(cand["path"]).unlink()
                except OSError:
                    pass
        for i, frame in enumerate(kept):
            frame["index"] = i
    return kept


def _gap_fill(
    survivors: list[dict], dropped: list[dict], floor_interval: float, max_fill: int
) -> list[dict]:
    """Density floor: reinstate dropped frames into gaps wider than
    ``floor_interval`` so slow screencasts keep coverage, hard-bounded by
    ``max_fill`` so the floor can never starve scene selection. Fills the
    widest-first equivalent greedily (nearest-to-gap-middle pick)."""
    if not survivors or floor_interval <= 0 or max_fill <= 0:
        return survivors
    # Single left-to-right pass. A fill splits the current gap; the left half is
    # re-examined at the same index (identical to the old re-sort-and-rescan,
    # because earlier gaps only ever shrink and the pool only ever drains).
    out = sorted(survivors, key=lambda c: float(c["timestamp_seconds"]))
    out_ts = [float(c["timestamp_seconds"]) for c in out]
    pool = sorted(dropped, key=lambda c: float(c["timestamp_seconds"]))
    pool_ts = [float(c["timestamp_seconds"]) for c in pool]
    fills = 0
    i = 0
    while fills < max_fill and i < len(out) - 1:
        a_ts, b_ts = out_ts[i], out_ts[i + 1]
        if b_ts - a_ts > floor_interval:
            lo = bisect.bisect_right(pool_ts, a_ts)  # strictly inside the gap
            hi = bisect.bisect_left(pool_ts, b_ts)
            if lo < hi:
                mid = (a_ts + b_ts) / 2
                j = min(range(lo, hi), key=lambda k: abs(pool_ts[k] - mid))
                out.insert(i + 1, pool.pop(j))
                out_ts.insert(i + 1, pool_ts.pop(j))
                fills += 1
                continue
        i += 1
    return out


def _dedupe_v2_pipeline(
    candidates: list[dict],
    max_frames: int | None,
    start_seconds: float | None,
    end_seconds: float | None,
    floor_interval: float | None = None,
) -> tuple[list[dict], int]:
    """v2 scene-path dedup: window partition, then the density floor gap-fill
    (full-video runs only — focused ranges are already dense), then the shared
    cleanup contract. The floor has two halves: select-stage candidates
    (``floor_interval`` passed to :func:`extract_scene_candidates` guarantees
    material exists even in static stretches) and this gap-fill (reinstates
    window-collapsed floor candidates where coverage demands it).
    Returns ``(survivors, dropped_count)`` like :func:`dedupe_perceptual`."""
    thumbs = _thumb_frames([Path(c["path"]) for c in candidates], "rgb24")
    kept, dropped = _window_partition(candidates, thumbs)
    if dropped and floor_interval and start_seconds is None and end_seconds is None:
        budget = max_frames if max_frames else len(candidates)
        max_fill = int(V2_FLOOR_CAP_SHARE * budget)
        if max_fill > 0:
            kept = _gap_fill(kept, dropped, floor_interval, max_fill)
    reinstated = {id(c) for c in kept}
    removed = 0
    for cand in dropped:
        if id(cand) in reinstated:
            continue
        removed += 1
        if cand.get("path"):
            try:
                Path(cand["path"]).unlink()
            except OSError:
                pass
    for i, frame in enumerate(kept):
        frame["index"] = i
    return kept, removed


def extract_scene_or_uniform(
    video_path: str,
    out_dir: Path,
    fps: float,
    target_frames: int,
    resolution: int = 512,
    max_frames: int | None = 100,
    start_seconds: float | None = None,
    end_seconds: float | None = None,
    dedup: bool = True,
    output_cap: int | None = None,
) -> tuple[list[dict], dict]:
    """Prefer scene selection, falling back to uniform only when the video is
    effectively static (fewer than ``SCENE_MIN_FRAMES`` detected shots).

    ``max_frames`` is the CANDIDATE budget: it sizes the coverage floor
    (``floor_interval``), the gap-fill allowance and the uniform fallback's
    extraction, so lowering it changes which moments the selector ever looks at.
    ``output_cap`` is the DELIVERY cap: it trims the survivors and nothing else,
    so the frames it returns are always a subset of what the same ``max_frames``
    would have returned on its own. Shrinking reader cost belongs here; the
    council rejected doing it with ``max_frames`` precisely because that moves
    the candidate grid (see
    docs/benchmarks/2026-12-summary-coverage/COUNCIL-BUDGET-28.md).

    Scene cuts are detected across the *whole* range (uncapped), near-identical
    frames are dropped (:func:`dedupe_perceptual`, unless ``dedup`` is False),
    and the survivors are even-sampled down to ``max_frames`` via
    :func:`_even_sample`, exactly like the keyframe engine. This costs a full
    decode, but it guarantees coverage spans the entire clip — capping detection
    with ``-frames:v`` instead would keep only the first ``max_frames`` cuts and
    drop the tail of long videos (and could even fall below ``SCENE_MIN_FRAMES``
    and misfire the uniform fallback on a cut-heavy clip).
    """
    frame_engine = resolve_engine()
    floor_interval: float | None = None
    if frame_engine == "v2" and dedup and start_seconds is None and end_seconds is None:
        try:
            duration = float(get_metadata(video_path).get("duration_seconds") or 0)
        except Exception:
            duration = 0.0
        budget = max_frames if max_frames else target_frames
        max_fill = int(V2_FLOOR_CAP_SHARE * budget) if budget else 0
        if duration > 0 and max_fill > 0:
            floor_interval = max(V2_FLOOR_INTERVAL_SECONDS, duration / max_fill)
    scene_frames = extract_scene_candidates(
        video_path,
        out_dir,
        resolution=resolution,
        max_frames=None,
        start_seconds=start_seconds,
        end_seconds=end_seconds,
        floor_interval=floor_interval,
    )
    scene_count = len(scene_frames)
    # Floor-injected candidates must not defeat the static-video fallback (L6
    # review): a fully static long clip yields duration/floor_interval floor
    # candidates and zero real scene cuts — v1 gave it dense uniform sampling.
    # Gate on the count with the floor's contribution estimated out.
    effective_scene_count = scene_count
    if floor_interval:
        try:
            effective_scene_count = scene_count - int(duration / floor_interval)
        except Exception:
            pass
    if effective_scene_count >= SCENE_MIN_FRAMES:
        if dedup and frame_engine == "v2":
            deduped, n_dropped = _dedupe_v2_pipeline(
                scene_frames, max_frames, start_seconds, end_seconds,
                floor_interval=floor_interval,
            )
        elif dedup:
            deduped, n_dropped = dedupe_perceptual(scene_frames)
        else:
            deduped, n_dropped = scene_frames, 0
        cap = len(deduped) if max_frames is None else max_frames
        selected = _even_sample(deduped, cap)
        # Trim the SELECTION, never re-sample the candidates. Even-sampling is
        # not nested: over nine survivors n=5 gives [0,2,4,6,8] and n=4 gives
        # [0,3,5,8], so a single min(max_frames, output_cap) pass would hand
        # back moments the uncapped run never chose. The cap must only remove.
        if output_cap is not None and output_cap < len(selected):
            selected = _even_sample(selected, output_cap)
        selected = stamp_frame_names(selected)
        return selected, {
            "engine": "scene",
            "frame_engine": frame_engine,
            "candidate_count": scene_count,
            "deduped_count": n_dropped,
            "selected_count": len(selected),
            "fallback": False,
        }

    fallback_cap = target_frames if max_frames is None else min(max_frames, target_frames)
    frames = extract(
        video_path,
        out_dir,
        fps=fps,
        resolution=resolution,
        max_frames=fallback_cap,
        start_seconds=start_seconds,
        end_seconds=end_seconds,
    )
    n_dropped = 0
    if dedup and frame_engine == "v2":
        thumbs = _thumb_frames([Path(c["path"]) for c in frames], "rgb24")
        before = len(frames)
        frames = _dedupe_windowed(frames, thumbs)
        n_dropped = before - len(frames)
    elif dedup:
        frames, n_dropped = dedupe_perceptual(frames)
    # Population BEFORE the delivery trim: candidate_count must describe what
    # this pass actually looked at, or an output_cap run would report a smaller
    # candidate population than the same extraction without one, which is the
    # exact confusion the cap exists to avoid.
    population = len(frames) + n_dropped
    if output_cap is not None:
        frames = _even_sample(frames, min(len(frames), output_cap))
    frames = stamp_frame_names(frames)
    return frames, {
        "engine": "uniform",
        "frame_engine": frame_engine,
        # candidate_count describes THIS pass's population (uniform frames before
        # dedup), not scene_count (the rejected scene candidates) — otherwise the
        # report prints "N selected from <N candidates". (fork-watch: asktonybrown.)
        "candidate_count": population,
        "deduped_count": n_dropped,
        "selected_count": len(frames),
        "fallback": True,
    }


def extract_keyframes(
    video_path: str,
    out_dir: Path,
    resolution: int = 512,
    max_frames: int | None = 50,
    start_seconds: float | None = None,
    end_seconds: float | None = None,
    dedup: bool = True,
) -> tuple[list[dict], dict]:
    """Decode only keyframes (I-frames) — the cheap, near-instant tier.

    ``-skip_frame nokey`` makes ffmpeg reconstruct only keyframes, skipping all
    P/B frames. Encoders emit keyframes at scene cuts, so these already
    approximate "distinct moments". Near-identical frames are dropped
    (:func:`dedupe_perceptual`, unless ``dedup`` is False); over-cap →
    even-sample first→last; too few keyframes → uniform fallback.
    """
    if shutil.which("ffmpeg") is None:
        raise SystemExit("ffmpeg is not installed. Install with: brew install ffmpeg")

    out_dir.mkdir(parents=True, exist_ok=True)
    for existing in out_dir.glob("frame_*.jpg"):
        existing.unlink()

    output_pattern = str(out_dir / "frame_%04d.jpg")
    cmd: list[str] = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "info",
        "-y",
    ]
    if start_seconds is not None:
        cmd += ["-ss", f"{start_seconds:.3f}"]
    if end_seconds is not None:
        cmd += ["-to", f"{end_seconds:.3f}"]
    cmd += [
        "-skip_frame", "nokey",
        "-i", str(Path(video_path).resolve()),
        "-vf", f"{_scale_filter(resolution)},showinfo",
        *_vfr_args(),
        "-q:v", "4",
        output_pattern,
    ]
    result = run_bounded(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                         timeout=ffmpeg_timeout(_extract_span_seconds(video_path, start_seconds, end_seconds)))
    files = sorted(out_dir.glob("frame_*.jpg"))
    # A range holding no keyframes makes some ffmpeg builds fail at mjpeg
    # encoder init ("No filtered frames for output stream") instead of exiting
    # 0 empty — which put this raise BEFORE the `len(candidates) < KEYFRAME_MIN`
    # uniform fallback below, making that fallback unreachable in exactly the
    # case it exists for. Easy to hit: encoders space keyframes seconds apart,
    # so any short --start/--end window can land between two. A non-zero exit
    # that DID write frames still raises, so a genuine mid-run failure is not
    # swallowed. Observed on ffmpeg 8.1.1/Windows; this ffmpeg exits 0 for the
    # same input, so the guard is defensive here and load-bearing there.
    # Idea: sainbayare-net (upstream PR #97).
    if result.returncode != 0 and files:
        raise SystemExit(f"ffmpeg keyframe extraction failed: {result.stderr.strip()}")
    if result.returncode != 0:
        print("[watch] no keyframes decoded in this range — falling back to uniform sampling",
              file=sys.stderr)

    offset = start_seconds or 0.0
    timestamps = [round(offset + float(m.group(1)), 2) for m in SHOWINFO_TS_RE.finditer(result.stderr)]
    candidates: list[dict] = []
    for i, path in enumerate(files):
        ts = timestamps[i] if i < len(timestamps) else offset
        candidates.append({
            "index": i,
            "timestamp_seconds": ts,
            "path": str(path),
            "reason": "keyframe",
        })

    # Too few keyframes → uniform fallback over the same range.
    if len(candidates) < KEYFRAME_MIN:
        for cand in candidates:
            try:
                Path(cand["path"]).unlink()
            except OSError:
                pass
        meta = get_metadata(video_path)
        full_duration = meta["duration_seconds"]
        eff_start = start_seconds or 0.0
        eff_end = end_seconds if end_seconds is not None else full_duration
        eff_duration = max(0.0, eff_end - eff_start)
        budget = max_frames if max_frames is not None else 100
        fps, _ = auto_fps(eff_duration, max_frames=budget)
        frames_out = extract(
            video_path,
            out_dir,
            fps=fps,
            resolution=resolution,
            max_frames=budget,
            start_seconds=start_seconds,
            end_seconds=end_seconds,
        )
        n_dropped = 0
        if dedup:
            frames_out, n_dropped = dedupe_perceptual(frames_out)
        frames_out = stamp_frame_names(frames_out)
        return frames_out, {
            "engine": "uniform",
            # THIS pass's population, not the discarded keyframes: the
            # candidates above were unlinked, so reporting their count printed
            # nonsense like "12 selected from 1 candidates". Same fix v1.5.12
            # made for the SCENE fallback; this keyframe path was missed.
            # Found by running the real command, not by a unit test.
            # (Independently reported upstream as dsp407 PR #224.)
            "candidate_count": len(frames_out) + n_dropped,
            "deduped_count": n_dropped,
            "selected_count": len(frames_out),
            "fallback": True,
        }

    # Detect-all, drop near-duplicates, then even-sample down to the cap (first +
    # last always kept). ``max_frames is None`` (uncapped) keeps every keyframe.
    candidate_count = len(candidates)
    deduped, n_dropped = dedupe_perceptual(candidates) if dedup else (candidates, 0)
    cap = len(deduped) if max_frames is None else max_frames
    selected = stamp_frame_names(_even_sample(deduped, cap))
    return selected, {
        "engine": "keyframe",
        "candidate_count": candidate_count,
        "deduped_count": n_dropped,
        "selected_count": len(selected),
        "fallback": False,
    }


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(
            "usage: frames.py <video-path> <out-dir> [--fps F] [--resolution W] "
            "[--max-frames N] [--start T] [--end T] [--no-dedup]",
            file=sys.stderr,
        )
        raise SystemExit(2)

    video = sys.argv[1]
    out = Path(sys.argv[2])
    args = sys.argv[3:]

    fps_override = None
    resolution = 512
    max_frames = 100
    start_arg = None
    end_arg = None
    dedup = True
    i = 0
    while i < len(args):
        if args[i] == "--fps":
            fps_override = float(args[i + 1]); i += 2
        elif args[i] == "--resolution":
            resolution = int(args[i + 1]); i += 2
        elif args[i] == "--max-frames":
            max_frames = int(args[i + 1]); i += 2
        elif args[i] == "--start":
            start_arg = args[i + 1]; i += 2
        elif args[i] == "--end":
            end_arg = args[i + 1]; i += 2
        elif args[i] == "--no-dedup":
            dedup = False; i += 1
        else:
            i += 1

    meta = get_metadata(video)
    start_sec = parse_time(start_arg)
    end_sec = parse_time(end_arg)
    full_duration = meta["duration_seconds"]

    effective_start = start_sec if start_sec is not None else 0.0
    effective_end = end_sec if end_sec is not None else full_duration
    effective_duration = max(0.0, effective_end - effective_start)

    focused = start_sec is not None or end_sec is not None
    if focused:
        fps, target = auto_fps_focus(effective_duration, max_frames=max_frames)
    else:
        fps, target = auto_fps(effective_duration, max_frames=max_frames)
    if fps_override is not None:
        try:
            fps = resolve_user_fps(fps_override)
        except ValueError as exc:
            raise SystemExit(str(exc))
        fps = coverage_bounded_fps(fps, effective_duration, max_frames)
        target = max(1, int(round(fps * effective_duration)))

    frames = extract(
        video, out,
        fps=fps,
        resolution=resolution,
        max_frames=max_frames,
        start_seconds=start_sec,
        end_seconds=end_sec,
    )
    deduped_count = 0
    if dedup:
        frames, deduped_count = dedupe_perceptual(frames)
    frames = stamp_frame_names(frames)
    print(json.dumps(
        {
            "meta": meta, "fps": fps, "target": target, "focused": focused,
            "deduped_count": deduped_count, "frames": frames,
        },
        indent=2,
    ))
