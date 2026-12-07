"""Selector-independent uniform frame sweep for authoring SCREEN-stratum claims.

This exists so the answer key cannot be written from the frames our own selector
chose. It shares no code with skills/watch/scripts/frames.py on purpose: no
scene detection, no dedup, no scoring, no budget. One frame every interval,
nothing else.

Interval and width are fixed by PROTOCOL.md section 4 and are not flags:

    interval = max(20.0, duration / 120)      seconds
    width    = 640                            analysis width

Changing either one invalidates a frozen key set authored under the old values,
so they are constants here rather than arguments.

Usage: python3 -I sweep.py <video> <out-dir>
"""
import json
import subprocess
import sys
from pathlib import Path

MAX_FRAMES = 120
MIN_INTERVAL_SECONDS = 20.0
ANALYSIS_WIDTH = 640


def probe_duration(video: str) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", video],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    # A video whose duration cannot be probed is refused, not guessed at: the
    # interval is derived from duration, so a guess silently changes the key set.
    return float(out)


def sweep(video: str, out_dir: Path) -> dict:
    duration = probe_duration(video)
    interval = max(MIN_INTERVAL_SECONDS, duration / MAX_FRAMES)
    out_dir.mkdir(parents=True, exist_ok=True)

    stamps, index = [], 0
    t = 0.0
    while t < duration:
        stamps.append(round(t, 3))
        t += interval

    written = []
    for index, ts in enumerate(stamps):
        dest = out_dir / f"sweep_{index:04d}_t{int(ts) // 60:02d}m{int(ts) % 60:02d}s.jpg"
        proc = subprocess.run(
            ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
             "-ss", f"{ts:.3f}", "-i", video, "-frames:v", "1",
             "-vf", f"scale={ANALYSIS_WIDTH}:-2", "-q:v", "3", "-y", str(dest)],
            capture_output=True, text=True,
        )
        # A missing frame at the tail is normal (seek past the last keyframe).
        # A missing frame in the middle is not, so record which stamps produced
        # nothing rather than letting a short sweep read as a complete one.
        if proc.returncode == 0 and dest.exists() and dest.stat().st_size > 0:
            written.append({"index": index, "seconds": ts, "path": dest.name})

    manifest = {
        "video": video,
        "duration_seconds": duration,
        "interval_seconds": interval,
        "analysis_width": ANALYSIS_WIDTH,
        "stamps_planned": len(stamps),
        "frames_written": len(written),
        "frames": written,
    }
    (out_dir / "sweep.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: sweep.py <video> <out-dir>")
    m = sweep(sys.argv[1], Path(sys.argv[2]))
    print(f"duration {m['duration_seconds']:.1f}s  interval {m['interval_seconds']:.1f}s  "
          f"planned {m['stamps_planned']}  written {m['frames_written']}")
    if m["frames_written"] < m["stamps_planned"] - 1:
        raise SystemExit(
            f"sweep incomplete: {m['stamps_planned'] - m['frames_written']} stamps "
            "produced no frame; a short sweep must not read as a complete one"
        )


if __name__ == "__main__":
    main()
