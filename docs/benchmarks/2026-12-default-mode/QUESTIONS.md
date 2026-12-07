# 2026-12 screen-evidence question set (frozen)

Status: **FROZEN AT COMMIT TIME.** Authored before any candidate run. These
questions exist because every question in the 2026-07 corpus was authored from
captions, so a tool that extracts zero frames scores 2/2 on all of them and the
corpus cannot measure screen reading at all.

Keys are published in the clear rather than hashed. The reason: the candidate in
this release is a documentation routing rule, which cannot read this file or
condition on it, and transparency is worth more here than a hash ceremony that
protects against nothing. Any future candidate that touches selection code must
freeze keys by hash instead.

## How these were authored (the fairness machinery)

1. **Neutral grid.** Frames were decoded straight from each source with
   `ffmpeg -vf fps=1/N,scale=1280:-2`, one frame every 60 to 150 seconds. No
   arm's frame selector chose these moments, so no arm's selection logic could
   influence which questions exist.
2. **Caption adversary.** Every candidate question was then handed to a reviewer
   holding ONLY the caption transcript, instructed to answer it and to default
   to "the transcript answers this" when close. Anything it could answer or
   nearly answer was dropped.
3. **What that removed**, recorded so the set cannot be accused of being tuned
   after the fact:
   - A repository slug question (`leonvanzyl/habitsforge`): the uploader
     description carries the owner handle and the speaker says the project name
     aloud, so a transcript-only reader assembles the key. Dropped.
   - A creator-name question (`Taoufik`): captions supply enough. Dropped.
   - Model pricing from a slide: the speaker reads the numbers verbatim.
     Dropped during authoring.
   - A CLI version string: legible only by squinting at roughly 6px. Dropped
     for legibility, not fairness.
4. **Strata.** Each question is labeled `deictic-cued` or `non-deictic`
   depending on whether the speaker verbally points at the moment. Without that
   split, a cue-driven frame picker could be credited for frames it would never
   have pinned.

## The oracle requirement

These keys were authored from 1280px frames. Readers receive frames at
`--resolution 512` by default (`watch.py:446`). A wrong answer could therefore
mean "the arm did not select this moment" OR "the moment was selected and the
text was unreadable at 512px". Those are different findings.

So every scored run is accompanied by an **oracle arm**: the exact keyed
timestamp extracted at the reader's own resolution and handed to a grader alone.
If the oracle cannot read it, the question is retired for that resolution and
disclosed, not counted against any arm.

## Questions

### V1 - `ZW6d_2rwcdk`, screencast 22m

**Q1 (visual, non-deictic)** at about 13:00
> This tutorial is split into numbered chapter title cards. What is the title shown on chapter card #8?

KEY: `Managing Multiple Projects`

Note for graders: the uploader's description contains a different 22-entry
chapter list whose 8th entry is "Git And GitHub Setup". That is a decoy. Only
the on-screen card title is correct.

**Q2 (numeric-on-screen, non-deictic)** at about 11:00
> When Claude spins up a local preview server for the tip calculator app, what port number does the preview URL use?

KEY: `4599` (the address bar reads `localhost:4599/tip-calculator.html`)

### V2 - `QacqRZ0vsD4`, screen-share show 43m

**Q3 (visual, non-deictic)** at about 14:00
> When the hosts cover the visual-RAG repo that turns web pages into screenshots, its README credits the project as the official codebase for a research paper. What is the full title of that paper?

KEY: `PIXELRAG: Web Screenshots Beat Text for Retrieval-Augmented Generation`

**Q4 (numeric-on-screen, non-deictic)** at about 30:00
> The hosts show a Hacker News discussion about the in-page AI agent having access to the logged-in user's security tokens. How many points and how many comments does that thread have?

KEY: `147 points and 76 comments`

### V3 - `zjkBMFhNj_g`, slide lecture 60m

**Q5 (visual, non-deictic)** at about 42:30
> In Karpathy's "LLM OS" diagram, which classic computer hardware component is the Browser and "Other LLMs" connected through?

KEY: `Ethernet`

**Q6 (numeric-on-screen, non-deictic)** at about 22:30
> On the Chatbot Arena LLM leaderboard shown in the talk, what Arena Elo rating does Claude-2 have?

KEY: `1125`

**Q7 (proper-noun, non-deictic)** at about 12:30
> In the hallucinated "Amazon product" sample that the base model generated, what is the listed author's name, spelled exactly?

KEY: `Maureen Fergus`

Legibility was marked medium by the author, so this question is the most likely
oracle retirement at 512px.

## Honest limits of this set

- **Seven questions over three videos.** The 2026-07 protocol requires eight
  question-bearing video families before any superiority language, so results on
  this set are **descriptive**, never a superiority claim.
- **Every surviving question is non-deictic.** The caption adversary removed the
  deictic-cued candidates for other reasons, so this set cannot measure whether
  verbal pointing helps a frame picker. That comparison needs its own questions.
- **The visual stratum structurally disadvantages any transcript-only tool.**
  That is the point: it measures screen reading, which is a real capability
  difference. It is reported separately from spoken-question accuracy and never
  averaged into a single headline score.
- Questions were authored by the same party that benefits. The neutral grid and
  the caption adversary constrain that, they do not eliminate it. An independent
  author on unseen videos remains the stronger design.
