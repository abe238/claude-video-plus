#!/usr/bin/env python3
"""Autoresearch harness: run arms over a corpus, count reader tokens, emit a leaderboard.

Why this exists: every optimization claim in this repo has to be measured, not
argued (AGENTS.md). Doing that by hand is how a claim ends up resting on one
video and a good feeling. This runs the arms, measures what the reading agent
actually receives, and writes a receipt so any number can be traced back to the
run that produced it.

What it does NOT do: grade answers. Grading needs a model, and a model belongs
on the far side of a process boundary from a measurement tool. This writes the
cases out in a stable shape (`--emit-grading-plan`) and an agent grades them
blind.

Reader-token convention, matching docs/benchmarks/2026-12-default-mode/PROTOCOL.md:

    tokens = len(report_text) / 4 + sum((w * h) / 750 for each frame image)

Frame dimensions are measured with ffprobe, never assumed, because the frame
scaler auto-scales by duration and an assumed 512px would overstate a 320px
frame by 2.5x.

Usage:
    tools/autoresearch.py --corpus corpus9.json --arms ours-balanced,ours-evidence
    tools/autoresearch.py --rerun-dir <dir> --leaderboard
    tools/autoresearch.py --sweep necessity --values 0.5,0.7,0.9 --corpus corpus9.json
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass, asdict, field

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WATCH = os.path.join(REPO, "skills", "watch", "scripts", "watch.py")

CHARS_PER_TOKEN = 4.0
PIXELS_PER_IMAGE_TOKEN = 750.0


@dataclass
class RunResult:
    arm: str
    video_id: str
    mode: str
    argv: list = field(default_factory=list)
    rc: int = 0
    wall_s: float = 0.0
    text_chars: int = 0
    text_tokens: int = 0
    frames: int = 0
    image_tokens: int = 0
    total_tokens: int = 0
    report_path: str = ""
    work_dir: str = ""
    warnings: list = field(default_factory=list)

    def finalize(self) -> "RunResult":
        self.text_tokens = round(self.text_chars / CHARS_PER_TOKEN)
        self.total_tokens = self.text_tokens + self.image_tokens
        return self


def ffprobe_dims(path: str) -> tuple[int, int] | None:
    """Measured, not assumed. Returns None when ffprobe cannot read the file."""
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
            capture_output=True, text=True, timeout=30,
        ).stdout.strip()
        parts = [p for p in out.replace("\n", ",").split(",") if p.strip().isdigit()]
        if len(parts) >= 2:
            return int(parts[0]), int(parts[1])
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    return None


def image_tokens_under(root: str) -> tuple[int, int, list]:
    """Sum image tokens over every frame a reader would be handed.

    Known ceiling: this walks the whole work dir, so a frame written but never
    referenced in the report still counts. That is deliberate and conservative
    while frames.py writes only what it reports; if that changes, parse the
    report's frame list instead.
    """
    total = 0
    count = 0
    unreadable = []
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in sorted(filenames):
            if not name.lower().endswith((".jpg", ".jpeg", ".png")):
                continue
            path = os.path.join(dirpath, name)
            dims = ffprobe_dims(path)
            if dims is None:
                unreadable.append(os.path.relpath(path, root))
                continue
            w, h = dims
            total += round(w * h / PIXELS_PER_IMAGE_TOKEN)
            count += 1
    return total, count, unreadable


def run_ours(video: dict, mode: str, out_root: str, extra: list | None = None) -> RunResult:
    vid = video["id"]
    work = os.path.join(out_root, f"{vid}.{mode}")
    os.makedirs(work, exist_ok=True)
    report = os.path.join(out_root, f"{vid}.{mode}.txt")
    errlog = os.path.join(out_root, f"{vid}.{mode}.err")

    argv = [sys.executable, WATCH, video["url"], "--detail", mode, "--out-dir", work]
    if mode == "evidence":
        question = video.get("question")
        if not question:
            # Evidence mode requires a question; refusing loudly beats a silent
            # fallback to balanced, which would make the arm a lie.
            res = RunResult(arm="ours", video_id=vid, mode=mode, argv=argv, rc=2)
            res.warnings.append("skipped: evidence mode needs a question and the corpus entry has none")
            return res.finalize()
        argv += ["--question", question]
    if extra:
        argv += list(extra)

    t0 = time.monotonic()
    with open(report, "w", encoding="utf-8") as out, open(errlog, "w", encoding="utf-8") as err:
        proc = subprocess.run(argv, stdout=out, stderr=err)
    wall = time.monotonic() - t0

    text_chars = os.path.getsize(report) if os.path.exists(report) else 0
    img_tokens, frames, unreadable = image_tokens_under(work)
    res = RunResult(
        arm="ours", video_id=vid, mode=mode, argv=argv, rc=proc.returncode,
        wall_s=round(wall, 1), text_chars=text_chars, frames=frames,
        image_tokens=img_tokens, report_path=report, work_dir=work,
    )
    if unreadable:
        res.warnings.append(f"{len(unreadable)} image(s) unreadable by ffprobe, excluded from the count")
    if proc.returncode != 0:
        res.warnings.append(f"non-zero exit {proc.returncode}; see {errlog}")
    return res.finalize()


def leaderboard(rows: list) -> str:
    by_video: dict = {}
    for r in rows:
        by_video.setdefault(r["video_id"], {})[f"{r['arm']}-{r['mode']}"] = r
    arms = sorted({f"{r['arm']}-{r['mode']}" for r in rows})

    width = max([len(v) for v in by_video] + [5])
    head = f"{'video':<{width}}" + "".join(f"{a:>18}" for a in arms)
    lines = [head, "-" * len(head)]
    totals = {a: 0 for a in arms}
    for vid, got in by_video.items():
        line = f"{vid:<{width}}"
        for a in arms:
            r = got.get(a)
            if not r:
                line += f"{'-':>18}"
                continue
            line += f"{r['total_tokens']:>12,}/{r['frames']:<5}"
            totals[a] += r["total_tokens"]
        lines.append(line)
    lines.append("-" * len(head))
    line = f"{'TOTAL':<{width}}"
    for a in arms:
        line += f"{totals[a]:>12,}      "
    lines.append(line)
    lines.append("")
    lines.append("cell = reader tokens / frames handed to the reader")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus", help="JSON file: [{id, url, question?, type?}, ...]")
    ap.add_argument("--arms", default="ours-balanced", help="comma-separated, e.g. ours-balanced,ours-evidence")
    ap.add_argument("--out-dir", default=None, help="where runs land (default: a timestamped dir under /tmp)")
    ap.add_argument("--rerun-dir", help="skip running; load results.json from this dir")
    ap.add_argument("--leaderboard", action="store_true", help="print the table")
    ap.add_argument("--emit-grading-plan", action="store_true",
                    help="write grading-plan.json: one case per (arm, question) for a blind grader")
    ap.add_argument("--sweep", help="env var to sweep, e.g. WATCH_NECESSITY")
    ap.add_argument("--values", help="comma-separated values for --sweep")
    ap.add_argument("--repeats", type=int, default=1,
                    help="run each (video, arm) N times and report the spread. "
                         "Measured run-to-run variance on one short video was 7%% "
                         "(5,678 vs 6,093 tokens), so a claim under ~10%% needs repeats "
                         "before it means anything.")
    args = ap.parse_args()

    if args.rerun_dir:
        with open(os.path.join(args.rerun_dir, "results.json"), encoding="utf-8") as fh:
            rows = json.load(fh)
        out_dir = args.rerun_dir
    else:
        if not args.corpus:
            ap.error("--corpus is required unless --rerun-dir is given")
        with open(args.corpus, encoding="utf-8") as fh:
            corpus = json.load(fh)
        out_dir = args.out_dir or os.path.join("/tmp", f"autoresearch-{int(time.time())}")
        os.makedirs(out_dir, exist_ok=True)

        sweep_values = args.values.split(",") if (args.sweep and args.values) else [None]
        rows = []
        for value in sweep_values:
            if value is not None:
                os.environ[args.sweep] = value
                print(f"[sweep] {args.sweep}={value}", file=sys.stderr)
            for video in corpus:
                for arm in args.arms.split(","):
                    mode = arm.split("-", 1)[1] if "-" in arm else arm
                    reps = []
                    for rep in range(max(1, args.repeats)):
                        sub = out_dir if args.repeats == 1 else os.path.join(out_dir, f"rep{rep}")
                        os.makedirs(sub, exist_ok=True)
                        res = run_ours(video, mode, sub)
                        row = asdict(res)
                        row["repeat"] = rep
                        if value is not None:
                            row["sweep"] = {args.sweep: value}
                        rows.append(row)
                        reps.append(res)
                        note = f" [{'; '.join(res.warnings)}]" if res.warnings else ""
                        print(f"{res.video_id:<14}{mode:<10}rep{rep} rc={res.rc} {res.wall_s:>6.1f}s "
                              f"{res.total_tokens:>8,} tok {res.frames:>4} frames{note}", file=sys.stderr)
                    if len(reps) > 1:
                        tok = sorted(r.total_tokens for r in reps)
                        spread = (tok[-1] - tok[0]) / tok[0] * 100 if tok[0] else 0.0
                        print(f"{'':<14}{'':<10}spread over {len(tok)} runs: "
                              f"{tok[0]:,} to {tok[-1]:,} ({spread:+.1f}%)", file=sys.stderr)

        with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
            json.dump(rows, fh, indent=1)
        with open(os.path.join(out_dir, "receipt.json"), "w", encoding="utf-8") as fh:
            json.dump({
                "corpus": os.path.abspath(args.corpus),
                "arms": args.arms,
                "sweep": {args.sweep: args.values} if args.sweep else None,
                "git_head": subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"],
                                           capture_output=True, text=True).stdout.strip(),
                "git_dirty": bool(subprocess.run(["git", "-C", REPO, "status", "--porcelain"],
                                                 capture_output=True, text=True).stdout.strip()),
                "python": sys.version.split()[0],
                "convention": {"chars_per_token": CHARS_PER_TOKEN,
                               "pixels_per_image_token": PIXELS_PER_IMAGE_TOKEN},
            }, fh, indent=1)
        print(f"\nrun dir: {out_dir}", file=sys.stderr)

    failures = [r for r in rows if r["rc"] != 0]
    if failures:
        print(f"\n{len(failures)} run(s) failed: "
              + ", ".join(f"{r['video_id']}/{r['mode']}(rc={r['rc']})" for r in failures),
              file=sys.stderr)

    if args.leaderboard:
        print(leaderboard(rows))

    if args.emit_grading_plan:
        plan = [{
            "case_id": f"{r['video_id']}-{r['arm']}-{r['mode']}",
            "arm_hidden_label": None,
            "report_path": r["report_path"],
            "work_dir": r["work_dir"],
            "total_tokens": r["total_tokens"],
            "frames": r["frames"],
        } for r in rows if r["rc"] == 0]
        path = os.path.join(out_dir, "grading-plan.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(plan, fh, indent=1)
        print(f"grading plan: {path} ({len(plan)} cases)", file=sys.stderr)

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
