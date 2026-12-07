# 2026-12 default-mode bake-off — preregistered protocol

Status: **FROZEN AT COMMIT TIME.** The commit that introduces this file is the
preregistration timestamp. No comparative run may start before this file is
committed; git history proves the order. Amendments follow the rule in
`../2026-07-bakeoff/PROTOCOL.md` section 10.

## 0. Question under test

Our shipped default (`WATCH_DETAIL=balanced`) spends frames on every video,
including single-speaker talks where the visual record is speaker close-ups that
contribute nothing to the answer. A pilot run on one 20-minute talk measured our
default at 2.2x the reader tokens of an external transcript-only baseline for an
identical blind score, while our own `evidence` mode answered the same question
for 38% fewer tokens than that baseline.

Estimand: **reader tokens per correctly answered question**, on captioned
videos, with cloud transcription disabled in every arm. Secondary: whether any
token reduction costs blind answer accuracy, and whether visual-family questions
survive a mode that withholds frames.

## 1. Corpus

The frozen corpus-9 from `../2026-07-bakeoff/PROTOCOL.md` section 1, unchanged:
7 scored videos (talk, screencast, fast-cut, short) plus 2 unscored music
canaries. Reusing it is deliberate: the question text and answer keys in
`../2026-07-bakeoff/corpus9/QUESTIONS-FROZEN.md` were committed in 2026-07,
months before this protocol, so no key can have been authored to favor the
change under test.

## 2. Arms

| Arm | What it is | Invocation |
|---|---|---|
| `ours-balanced` | the shipped default at the pinned release | documented default, no flags |
| `ours-evidence` | question-aware retrieval | `--detail evidence --question "<frozen question text>"` |
| `ours-candidate` | the change under test, once implemented | documented default, no flags |
| `baseline-transcript` | an external transcript-only importer, pinned release, documented defaults | its own documented default import |

Rules carried over from the 2026-07 protocol: documented defaults only, cloud
transcription disabled in every arm, per-arm argv recorded verbatim in each run
receipt, no arm reconfigured after its first scored run.

## 3. Metrics

1. **Blind accuracy**, 0/1/2 against the frozen key, two graders per answer,
   arm labels withheld from graders. Disagreement is reported, never averaged
   away silently.
2. **Reader tokens**: text characters / 4, plus image tokens as
   (width x height) / 750 summed over every frame the arm hands the reader.
   Frame dimensions are measured with `ffprobe`, not assumed.
3. **Wall-clock** per run, same machine, captions warm or cold as recorded.
4. **Frames handed to the reader**, and how many the answering agent reported
   reading.
5. **Completion**: exit code, plus any warning the arm printed.

## 4. Visual-family guard (preregistered stop condition)

Any candidate that reduces frames must still answer a visual-family question.
The guard: at least one scored question per run set must be answerable only from
what is on screen. A candidate that scores 2/2 on spoken questions while scoring
0 on the visual question is a **regression**, not a token win, and the change
does not ship. Declining to answer with an explicit "no visual evidence
available" is scored correct; inventing on-screen content scores 0.

## 5. What would falsify the change

- Blind accuracy on any scored question drops versus `ours-balanced`.
- The visual-family guard in section 4 fails.
- Token reduction on substantive videos is under 20%, which would not justify
  touching default behavior.
- Any arm fails to complete on a canary video.

## 6. Disclosure

Published results state every loss, every retired case with its reason, and the
exact argv per arm. The external baseline is reported as a capability and token
reference point only; no claim is made about its internals beyond what its own
documented default invocation produced on this machine.
