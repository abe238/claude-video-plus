# Claim keys: the full 22-minute screencast (2026-12-10)

The video the council named as decisive and that the rate limit had blocked:
`ZW6d_2rwcdk`, 1321.4s, 63 frames from 70 candidates at the default budget.
It is the substantive corpus video a frame cap cuts hardest (63 to 28 is
-56%), and until now every cap experiment had been run without it.

Media note: YouTube's subtitle endpoint still returns 429 three days on, while
the video endpoint serves normally. The transcript here is therefore produced
on-device by the skill's own `yap` adapter, not by YouTube captions. It is
visibly noisier ("cloth code", "clote", "get up" for GitHub), which makes an
exact-term absence test even less trustworthy than it was on the ASR captions
that already corrupted one key set. **Absence below was established by reading
the transcript window around each moment**, not by grepping.

Authored from the 67-frame uniform sweep (`sweep.py`, 20.0s interval) and that
transcript, before any arm ran. Hashed in `FREEZE.sha256`.

## SPOKEN (4)

- S1. Claude Code is described as Anthropic's coding agent: you say what you
  want in plain English and it scaffolds the project, runs the code and fixes
  bugs, without you writing code yourself.
- S2. There are two ways to run it, a CLI tool and the desktop app, and the
  desktop app is recommended for non-developers because it shows every project
  and every session in a single view.
- S3. The agent is asked to build a tip calculator that takes a bill amount,
  a tip percentage and a number of people, and reports the total and what each
  person owes.
- S4. The desktop app has an integrated browser, so the agent can open the app
  and test it itself rather than waiting for the user to report bugs.

## SCREEN (6)

- C1. A numbered chapter card reads **"#5 Building Your First Project"**.
  The narration around it is about GitHub setup and the tip-calculator prompt
  and never gives a section number or card title.
- C2. A numbered chapter card reads **"#6 Testing Apps With The Browser"**.
  The narration introduces the integrated browser in prose only.
- C3. The finished tip calculator shows a bill amount of **$84.50**, split
  between **5**, with **each person $19.94** (subtotal $84.50, tip $15.21,
  total $99.71). No figure in the app is ever spoken.
- C4. The tip calculator preview is served from **localhost:4599**. No URL or
  port is spoken.
- C5. The habit tracker app runs at **localhost:4173** under the name
  HabitsForge and lists a habit **"Read 20 minutes"**. The app name is spoken;
  the port and the habit text are not.
- C6. The implementation plan persists state in `localStorage` under the key
  **`habit-tracker-v1`**. Neither "localStorage" nor the key is spoken.

## Arms to be run against these keys

1. Default budget, no cap: 63 frames.
2. `--output-cap 32`: the delivery cap, discovery untouched.
3. `--max-frames 28`: the budget the council rejected, included so the two
   mechanisms are compared on the one video that was missing when the
   rejection was argued.
