"""Delivery cap: fewer frames handed to the reader, same moments considered.

The council rejected lowering ``max_frames`` to shrink reader cost because that
constant drives candidate generation and the v2 coverage floor, not just
delivery: ``floor_interval = max(30.0, duration / int(0.30 * budget))``, so a
smaller budget makes the selector look at a coarser grid and a moment that
existed at the old budget can simply never become a candidate. That is the same
mechanism that disqualified the frames-per-minute cap, where a frame printed as
``t03m30s`` was a title card in one arm and an IDE in the other.

``output_cap`` is the separated knob. It must change nothing before delivery,
which gives a property worth pinning: for the same video, an ``output_cap`` run
and an uncapped run must agree on every candidate the selector found, and the
capped run's frames must be a SUBSET of the uncapped run's frames by timestamp.
A subset cannot contain a moment the uncapped run never saw, so the grid-shift
failure is structurally impossible rather than merely unobserved.

See docs/benchmarks/2026-12-summary-coverage/COUNCIL-BUDGET-28.md.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/watch/scripts"))

from conftest import build_cut_clip  # noqa: E402
from frames import _even_indices, extract_scene_or_uniform  # noqa: E402


def _timestamps(frames: list[dict]) -> list[float]:
    return [round(float(f["timestamp_seconds"]), 3) for f in frames]


def test_output_cap_keeps_the_same_candidates_and_delivers_a_subset(tmp_path: Path):
    clip = tmp_path / "cuts.mp4"
    build_cut_clip(clip, n=20, seg=0.5)

    full, full_meta = extract_scene_or_uniform(
        clip, tmp_path / "full", fps=4.0, target_frames=20, max_frames=20,
    )
    capped, capped_meta = extract_scene_or_uniform(
        clip, tmp_path / "capped", fps=4.0, target_frames=20, max_frames=20,
        output_cap=5,
    )

    # Discovery is untouched: same engine, same candidate population, same dedup.
    assert capped_meta["engine"] == full_meta["engine"]
    assert capped_meta["candidate_count"] == full_meta["candidate_count"]
    assert capped_meta["deduped_count"] == full_meta["deduped_count"]

    # Delivery is smaller, and strictly a subset of what the uncapped run chose.
    assert len(capped) <= 5
    assert len(capped) < len(full)
    assert set(_timestamps(capped)).issubset(set(_timestamps(full)))

    # The cap spans the clip rather than truncating it.
    assert _timestamps(capped)[0] == _timestamps(full)[0]


def test_output_cap_is_a_subset_when_max_frames_also_binds(tmp_path: Path):
    """The subset property must hold when BOTH caps bind, not just one.

    Even-sampling is not nested: over nine survivors, n=5 picks [0,2,4,6,8] and
    n=4 picks [0,3,5,8], so collapsing the two caps into a single
    ``min(max_frames, output_cap)`` sample INTRODUCES timestamps 3 and 5 that
    the uncapped run never chose. The delivery cap would then be adding
    moments rather than only removing them, which is the one thing it exists
    not to do. Reported against the first implementation, which had exactly
    that bug; the earlier tests all ran with ``max_frames`` above the candidate
    count, where the uncapped arm keeps everything and any subset passes.
    """
    clip = tmp_path / "cuts.mp4"
    build_cut_clip(clip, n=24, seg=0.3)

    full, _ = extract_scene_or_uniform(
        clip, tmp_path / "full", fps=6.0, target_frames=24, max_frames=5, dedup=False,
    )
    capped, _ = extract_scene_or_uniform(
        clip, tmp_path / "capped", fps=6.0, target_frames=24, max_frames=5, dedup=False,
        output_cap=4,
    )
    assert len(full) <= 5 and len(capped) <= 4
    assert set(_timestamps(capped)).issubset(set(_timestamps(full))), (
        f"capped {_timestamps(capped)} is not a subset of full {_timestamps(full)}"
    )


def test_subset_property_holds_across_the_whole_parameter_grid():
    """Exhaustive, pure-arithmetic guard on the two caps interacting.

    The ffmpeg-backed tests above each pin ONE cell of a 2x2: does
    ``max_frames`` bind, and does ``output_cap`` bind. The shipped bug lived
    only in the cell where both bind, and a sweep of the grid shows why that
    was easy to miss: the broken implementation violated the subset property in
    about 9% of (candidates, max_frames, output_cap) combinations, **none of
    them in the region where max_frames exceeds the candidate count** — which
    is where every one of those ffmpeg tests happened to run, and where real
    runs sit too (a default budget of 100 against 41 or 70 candidates).

    This test needs no ffmpeg and covers all four cells thousands of times, so
    the next change to the sampling math cannot hide in an untested corner.
    """
    for n in range(2, 24):
        items = list(range(n))
        for max_frames in range(1, 25):
            full = [items[i] for i in _even_indices(n, max_frames)]
            for output_cap in range(1, 25):
                capped = full
                if output_cap < len(full):
                    capped = [full[i] for i in _even_indices(len(full), output_cap)]
                assert set(capped).issubset(set(full)), (
                    f"n={n} max_frames={max_frames} output_cap={output_cap}: "
                    f"{capped} is not a subset of {full}"
                )
                assert len(capped) <= min(len(full), output_cap)
                if full:
                    # A cap must never drop the opening frame: it anchors the
                    # report's timeline and every engine includes it.
                    assert capped[0] == full[0]


def test_output_cap_none_is_todays_behavior(tmp_path: Path):
    clip = tmp_path / "cuts.mp4"
    build_cut_clip(clip, n=12, seg=0.4)

    a, a_meta = extract_scene_or_uniform(
        clip, tmp_path / "a", fps=4.0, target_frames=12, max_frames=12,
    )
    b, b_meta = extract_scene_or_uniform(
        clip, tmp_path / "b", fps=4.0, target_frames=12, max_frames=12,
        output_cap=None,
    )
    assert _timestamps(a) == _timestamps(b)
    assert a_meta["selected_count"] == b_meta["selected_count"]


def test_output_cap_above_the_selection_changes_nothing(tmp_path: Path):
    """A cap larger than what the selector produced must not pad or reorder."""
    clip = tmp_path / "cuts.mp4"
    build_cut_clip(clip, n=12, seg=0.4)

    plain, _ = extract_scene_or_uniform(
        clip, tmp_path / "plain", fps=4.0, target_frames=12, max_frames=12,
    )
    wide, _ = extract_scene_or_uniform(
        clip, tmp_path / "wide", fps=4.0, target_frames=12, max_frames=12,
        output_cap=999,
    )
    assert _timestamps(plain) == _timestamps(wide)


def test_output_cap_applies_on_the_static_uniform_path(tmp_path: Path):
    """The uniform fallback must honor the cap too, and still span the clip.

    This path is where the rejected budget change did its damage: it shrank
    ``extract``'s own frame count, so the candidate grid itself got coarser.
    Here extraction stays put and only the survivors are trimmed.
    """
    clip = tmp_path / "static.mp4"
    from conftest import build_static_clip
    build_static_clip(clip, duration=6.0)

    full, full_meta = extract_scene_or_uniform(
        clip, tmp_path / "ufull", fps=4.0, target_frames=24, max_frames=24, dedup=False,
    )
    capped, capped_meta = extract_scene_or_uniform(
        clip, tmp_path / "ucap", fps=4.0, target_frames=24, max_frames=24, dedup=False,
        output_cap=4,
    )
    assert full_meta["engine"] == "uniform" and capped_meta["engine"] == "uniform"
    assert capped_meta["candidate_count"] == full_meta["candidate_count"]
    assert len(capped) <= 4
    assert set(_timestamps(capped)).issubset(set(_timestamps(full)))
