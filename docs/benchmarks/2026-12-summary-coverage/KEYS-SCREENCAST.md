# Summary coverage claim keys: the screencast case (2026-12-07)

The first run of this protocol had no screencast, which is the case the result
most needed and the one where the SCREEN stratum should be largest. YouTube
returned a 429 on the first fetch, so no new video could be downloaded. This
uses media already on the machine: the 240-second 1280x720 cut of `ZW6d_2rwcdk`
from 10:00 to 14:00 with its captions sliced to match, built for the
frames-per-minute cap experiment in `../2026-12-default-mode/FRAME-DENSITY.md`.

Authored from the 12-frame uniform sweep (`sweep.py`, 20.0s interval) and the
clip's caption track, before either arm ran. Hashed in `FREEZE.sha256`.

## How absence from the captions was established, corrected

The first key set used exact-term matching against the caption file. That has a
systematic false-positive mode which inflates the SCREEN stratum in our favor,
and it put two spoken facts into the screen stratum before an independent
grader caught them: the ASR spells "blacknose dace" as "black nose days" and
"haiku" as "ha cou" and "haus", so single-word probes found nothing.

**This key set does not use term matching.** The caption track was stripped of
cue tags, deduplicated, printed in full with timestamps, and read. A claim is
SCREEN only if the narration around and beyond that moment does not carry it,
judged by reading the text rather than by grepping it. The clip is 107 cues, so
reading all of it is cheap; this does not scale to a 60-minute video and the
next key set at that length needs a better answer than either method.

---

## V4 `ZW6d_2rwcdk` 10:00-14:00 — Claude Code desktop screencast (4.0m)

### SPOKEN (4)

- S1. Claude can create a GitHub repository and push the project, and it asks
  whether the repository should be private or public.
- S2. Claude Code in the desktop app has an integrated browser, so the agent
  can open the app, navigate it and take screenshots to test it itself, which
  is useful for end-to-end testing.
- S3. In plan mode the agent makes no changes to the project; it asks
  clarifying questions and produces a detailed plan, which can be revised or
  accepted.
- S4. The left sidebar holds several projects at once, so one can keep building
  while you switch to another, and a plus button opens multiple sessions in the
  same project.

### SCREEN (6)

- C1. The GitHub repository is **`leonvanzyl/tip-calculator`**, marked
  **Private**, with **1 Commit**. The narration says only "private or public"
  and "this project on GitHub"; neither the owner nor the repository name is
  ever spoken.
- C2. A numbered chapter card reads **"#6 Testing Apps With The Browser"**. The
  narration introduces the integrated browser in prose and never gives a
  section number or a card title.
- C3. The finished tip calculator shows a **bill amount of 100**, a **tip total
  of $15.00**, a **grand total of $115.00** and **$115.00 each person owes**.
  No figure in the app is ever spoken.
- C4. The composer's model indicator reads **Opus 4.8**. The model name is
  never spoken.
- C5. The preview pane is served from **localhost:4599**, and the app at
  `localhost:4599/tip-calculator.html`. No URL or port is ever spoken.
- C6. The agent's plan persists state in `localStorage` under the key
  **`habit-tracker-v1`**. The narration says only "I need to save my data".

This stratum is 6 claims on a 4-minute clip, against 4 on a 4-minute talking
head and 4 on the 59.8-minute slide talk. If that holds under grading, it is
the first direct evidence for the thing this series has assumed without
measuring: that frames pay on screencasts specifically.
