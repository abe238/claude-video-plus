# Summary coverage claim keys (2026-12-07)

> **Corrections after blind grading (same day).** The claims below are left as
> they were frozen and graded; these two defects were found by the blind
> graders and are recorded rather than edited away. `FREEZE.sha256` carries the
> hash of the file as graded, under `KEYS.md.as-graded`, plus the hash of this
> corrected file. Neither defect changes any verdict.
>
> 1. **V3 C4 over-claims.** "40% off Fireship Pro" is partly spoken: the
>    narration says "everything will be 40 off". My caption probe searched for
>    `40%` with the symbol and for `fireship pro`, and both are genuinely
>    absent, but the spoken form carries the same fact. Only the promo code
>    `mbus5Kcj` is cleanly screen-only. The claim should have been the code
>    alone.
> 2. **V1 C6 over-specifies a count.** The slide shows three candidate haikus;
>    the narration says "a few candidate" haikus, so "three" was never
>    establishable from the transcript and should not have been in the claim.
>    The screen-only part is "haikus about paperclips", which stands.
>
> Both are the same family of error as the cue-tag bug described below:
> comparing a written form against a spoken one. The lesson for the next key
> set is to probe the spoken form of every number and symbol, not just the
> rendering on screen.

Authored under `PROTOCOL.md` sections 4 and 5, **before any arm was run and
before any default-path report for these videos was read by the author**. The
SCREEN stratum comes from the uniform sweep in `sweep.py`, never from our
selector's frames.

Hash of this file at authoring time is in `FREEZE.sha256`. A later edit that
does not update that file invalidates the result.

## How absence from the captions was established

A claim is SCREEN only if its distinguishing term is absent from the caption
track. The caption track is matched **after stripping WebVTT cue tags**, and
with word boundaries:

```
re.sub(r"<[^>]*>", " ", vtt)                 # <00:01:59.320> and <c> between words
re.sub(r"^\s*\d\d:\d\d:\d\d\.\d+.*$", " ", vtt, flags=re.M)
re.search(rf"\b{term}\b", cleaned)
```

Both halves of that are load-bearing, and skipping either one inflates the
SCREEN stratum in our favor:

- **Cue tags split phrases.** On the raw VTT, `12 days`, `140 gigabytes` and
  `100,000` all read as absent. They are spoken. YouTube writes
  `140<00:01:59.320><c> gigabytes</c>`, so a raw substring search finds nothing.
  Three false SCREEN claims were caught this way and removed before this file
  was written.
- **Substrings match other words.** `elo` matches "models", `mpt` matches
  "attempt". Both read as screen-only without `\b`, and both are spoken.

## How the frames were read

Every swept frame was read for videos with 20 or fewer frames
(`rBpaUICxEhk` 13, `zQnBQ4tB3ZA` 8). For `zjkBMFhNj_g`, which swept 120 frames
at a 29.9s interval, every second swept frame was read, an effective 59.8s
spacing, 60 frames. The rule is uniform and content-independent: no frame was
chosen for being interesting.

---

## V1 `zjkBMFhNj_g` — Karpathy, "Intro to Large Language Models" (59.8m, slide talk)

### SPOKEN (8)

- S1. An LLM is described as essentially two files: a parameters file and a
  small amount of run code.
- S2. The parameters file for the Llama-2-70B example is about 140 gigabytes.
- S3. Pretraining is described as compressing a large chunk of the internet,
  costing roughly $2 million and about 12 days on a GPU cluster.
- S4. Fine-tuning swaps in a dataset of high-quality question-and-answer
  conversations written by human labelers, on the order of 100,000 of them.
- S5. The leaderboard section separates proprietary closed models at the top
  from open-weights models below.
- S6. LLMs today have only "System 1" thinking; the talk argues for converting
  time into accuracy with a System 2 process.
- S7. AlphaGo is used as the self-improvement analogy, learning first by
  imitating humans and then by self-play against a reward.
- S8. Security section covers jailbreaks (including the grandmother/napalm
  roleplay and the stop-sign refusal), prompt injection (the Sephora offer
  hidden in a page), and data poisoning with a trigger phrase.

### SCREEN (6)

- C1. The training slide states the compute as **~1e24 FLOPS**. "FLOPS" and
  "1e24" are never spoken.
- C2. The Chatbot Arena leaderboard slide has an **MMLU** column and a
  **License** column; neither word is spoken.
- C3. The license values on that leaderboard include **Apache-2.0**, **MIT**
  and **CC-BY-NC-SA-4.0**; no license name is spoken.
- C4. The leaderboard lists **WizardLM** and **Vicuna-33B** among the open
  models; neither name is spoken.
- C5. The "network dreams internet documents" slide shows a fabricated
  Wikipedia article about the **blacknose dace**, a fish. The narration says
  only "kind of fish".
- C6. The comparison-labeling slide uses three candidate **haikus about
  paperclips** as its example. Neither "haiku" nor "paperclip" is spoken.

Also present and deliberately excluded, because they are close calls rather
than clean ones: the Ruth Handler Wikipedia slide (she is named aloud, only
"Mattel" is screen-only), the Kahneman book cover (the title is spoken, the
author is not), and the Scale AI demo valuations (the slide reads $192 trillion
for end of 2025 while the narration says "$2 trillion", a conflict this
protocol is not set up to adjudicate).

---

## V2 `rBpaUICxEhk` — Alan Watts, "Life is NOT a Journey" (4.0m, short)

### SPOKEN (4)

- S1. Life is best understood by analogy with music and dancing.
- S2. The point of playing or dancing is the playing itself, not arriving at an
  end; one does not play to reach the final chord.
- S3. Schooling is criticized as a conveyor that keeps promising the thing that
  is coming, grade by grade.
- S4. The person reaches the end, the quota and the success, and feels nothing
  much different.

### SCREEN (2)

- C1. The video is a **hand-drawn whiteboard animation**, with the narration
  lettered on the board and illustrated as it is spoken; a visible hand draws
  and places the figures. Nothing in the captions indicates the format.
- C2. The closing frame is channel branding for **After Skool** with a "Please
  Subscribe" card. "After Skool" never appears in the captions.

This stratum is small, and that is the finding for this video: the on-screen
text is largely a transcription of the narration, so the frames carry format
and almost no unique content. Under PROTOCOL.md section 7 that is the case
where the default path's frames are hardest to justify.

---

## V3 `zQnBQ4tB3ZA` — "TypeScript in 100 Seconds" (2.4m, short explainer)

### SPOKEN (4)

- S1. TypeScript is a superset of JavaScript that adds static types.
- S2. It compiles to plain JavaScript.
- S3. Types are checked at compile time, catching errors before the code runs.
- S4. Interfaces describe the shape of an object.

### SCREEN (4)

- C1. The editor shows the compiler error **`Cannot find name 'someObject'.
  ts(2304)`** with a "DOES NOT EXIST" overlay. The error code is never spoken.
- C2. A graphic places **ES1, ES3, ES5, ES6 and then TypeScript** along an
  evolution-of-man illustration. None of the ES version labels are spoken.
- C3. The concrete interface example on screen is
  **`interface Car { year: number; model: string; electric: boolean }`**. The
  word "electric" never appears in the captions.
- C4. The video ends on a promo card reading **`mbus5Kcj`** and **40% off
  Fireship Pro**. Neither the code nor the offer is spoken.

This is the opposite case to V2: a 2.4-minute video with four clean
screen-only facts, three of them things a reader would plausibly want from a
summary.
