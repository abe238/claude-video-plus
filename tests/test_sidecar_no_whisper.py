"""A caption file the user already has is not Whisper.

``--no-whisper`` is documented as "Disable Whisper fallback. Report frames-only
if no captions available." A local video with an exact-basename ``.vtt`` beside
it DOES have captions available, and reading them costs nothing and calls no
API. Before the fix, the flag gated the whole transcription pipeline, so the
sidecar Adapter never ran and the report said "none available" while the
captions sat next to the file. That failure exits 0 and looks like success.

A sidecar also needs no audio stream, so a silent screen recording with
captions must still get its transcript.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WATCH = ROOT / "skills" / "watch" / "scripts" / "watch.py"

VTT = """WEBVTT

00:00:00.000 --> 00:00:01.500
sidecar captions reached the reader

00:00:01.500 --> 00:00:03.000
second cue from the caption file
"""


@pytest.fixture
def silent_clip_with_sidecar(tmp_path: Path) -> Path:
    clip = tmp_path / "clip.mp4"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
         "-f", "lavfi", "-t", "3", "-i", "color=c=blue:s=320x240:r=10",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", str(clip)],
        check=True,
    )
    clip.with_suffix(".vtt").write_text(VTT, encoding="utf-8")
    return clip


def _run(clip: Path, out_dir: Path, *extra: str) -> str:
    result = subprocess.run(
        [sys.executable, str(WATCH), str(clip), "--detail", "balanced",
         "--out-dir", str(out_dir), *extra],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr[-2000:]
    return result.stdout


def test_no_whisper_still_reads_a_sidecar(
    silent_clip_with_sidecar: Path, tmp_path: Path
) -> None:
    report = _run(silent_clip_with_sidecar, tmp_path / "out", "--no-whisper")
    assert "via sidecar" in report, report
    assert "sidecar captions reached the reader" in report, report
    assert "Transcript:** none available" not in report, report


def test_no_whisper_without_a_sidecar_still_reports_frames_only(
    tmp_path: Path
) -> None:
    """The documented behavior for the no-captions case must not change."""
    clip = tmp_path / "bare.mp4"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
         "-f", "lavfi", "-t", "3", "-i", "color=c=red:s=320x240:r=10",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", str(clip)],
        check=True,
    )
    report = _run(clip, tmp_path / "out2", "--no-whisper")
    assert "none available" in report, report
