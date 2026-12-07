#!/usr/bin/env bash
# Run the 83da59f control that the 2026-12 series could not complete.
#
# Two things block it, and this script handles the first:
#
#   1. The control cannot run untouched on ffmpeg 9.x, which removed -vsync
#      ("Unrecognized option 'vsync'", zero frames, exit 1). HEAD probes for
#      -fps_mode at skills/watch/scripts/frames.py:71-83; the control predates
#      that. This script applies the minimum patch, two occurrences, and says
#      so, because the result is a PATCHED control and must be labeled one.
#
#   2. Executing it was denied twice by the sandbox classifier on 2026-12-07.
#      Nothing here can or should work around that. Run it yourself, or
#      approve it when an agent retries.
#
# Usage:  bash docs/benchmarks/2026-12-default-mode/run-upstream-control.sh <video> <out-dir>
#
# Afterwards, compute reader tokens the same way the series does: image tokens
# are ffprobe width * height / 750 per real extracted frame, text tokens are
# report characters / 3.6. Do NOT compare frame counts or printed timestamps
# between builds: a budget change moves the candidate grid, so the same printed
# second can be a different picture (see FRAME-DENSITY.md).
set -euo pipefail

CONTROL_REF="83da59f"
VIDEO="${1:?usage: run-upstream-control.sh <video> <out-dir>}"
OUT="${2:?usage: run-upstream-control.sh <video> <out-dir>}"

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
WORK="$(mktemp -d)"
trap 'git -C "$REPO" worktree remove --force "$WORK" >/dev/null 2>&1 || true' EXIT

git -C "$REPO" worktree add --detach "$WORK" "$CONTROL_REF" >/dev/null
echo "control checkout: $(git -C "$WORK" rev-parse --short HEAD)"

FRAMES="$WORK/skills/watch/scripts/frames.py"
if grep -q '"-vsync", "vfr",' "$FRAMES"; then
    python3 -I - "$FRAMES" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
n = s.count('"-vsync", "vfr",')
open(p, "w").write(s.replace('"-vsync", "vfr",', '"-fps_mode", "vfr",'))
print(f"PATCHED CONTROL: replaced {n} -vsync occurrence(s) for ffmpeg >= 9")
PY
else
    echo "no -vsync found; control is unpatched"
fi

cd "$WORK"
python3 skills/watch/scripts/watch.py "$VIDEO" --detail balanced --no-whisper --out-dir "$OUT"
