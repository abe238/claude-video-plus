# The decisive video, finally measured (2026-12-10)

`ZW6d_2rwcdk`, the full 22-minute screencast. The council named it first among
the three videos a frame cap would cut hardest and that no cap experiment had
ever included. It is now measured, on three arms, blind-graded against keys
frozen before any arm ran (`KEYS-FULL22.md`).

## How the rate limit was worked around

YouTube's subtitle endpoint still returns `HTTP Error 429` three days after the
first attempt, so it is a standing block rather than a transient limit. The
video endpoint serves normally. The transcript here therefore comes from the
skill's own on-device `yap` adapter, which means **this run also exercises the
local STT path end to end on a 22-minute video**, something the series had not
done. Nothing left the machine.

The cost is transcript quality: it writes "cloth code" for Claude Code, "get
up" for GitHub, "ball amount" for bill amount. Graders were told to read
through obvious ASR errors, and all three independently did.

## Result

| arm | frames | candidates | image | text | total | blind score |
|---|---|---|---|---|---|---|
| default | 63 | **70** | 12,386 | 11,509 | 23,895 | **7/10** |
| `--output-cap 32` | 32 | **70** | 6,291 (−49%) | 9,916 | 16,207 (**−32%**) | **7/10** |
| `--max-frames 28` | 28 | **55** | 5,505 (−56%) | 9,710 | 15,215 (−36%) | **7/10** |

Spoken 4/4 in every arm. Screen 3/6 in every arm. Zero contradictions
anywhere. **Not one verdict differs across the three arms**, and the three
absences are the same three claims in all of them.

## What this does and does not establish

**It does establish that the uncapped run's extra 31 frames bought nothing
here.** On the video chosen specifically because a cap cuts it hardest, half
the image tokens were removed and no graded fact moved. That is the first
direct evidence for a delivery cap on the content the council said would
expose it.

**It does not discriminate between the two mechanisms on accuracy**, because
the rejected budget ties as well. What separates them on this video is
structural and visible in the table: `--output-cap` leaves all **70**
candidates intact, while `--max-frames 28` leaves **55**. Fifteen moments were
destroyed before selection ran. They happened not to matter for these six
screen claims; the per-minute cap's documented failure is what happens when
they do.

**Low discriminating power is the honest caveat.** Three arms tying at 7/10
means this key set could not tell them apart. Two of its three failures look
unachievable at any budget rather than caused by sampling:

- **C2, the "#6 Testing Apps With The Browser" title.** Every arm, including
  the uncapped one, caught the card mid-typing-animation showing only the bare
  `#6`. Two graders noted the same thing on `#3`. The titles animate in, so a
  frame landing on the card is not enough; it has to land after the animation
  completes. That is a sharper statement of the interstitial problem than the
  earlier probes produced, and it was found by accident.
- **C6, the `habit-tracker-v1` storage key.** The uncapped run's plan frame
  reads "Persistence — everything survives a refresh via `localStorage`" with
  no key name. The key appears only in the expanded plan view, which no arm
  sampled. My claim asserted something the collapsed view never shows.
- **C1, the "#5" card**, was never sampled by any arm.

So three of six screen claims were unreachable or nearly so, which leaves the
comparison resting on the three that every arm got. A key set with more
achievable screen claims would be a stronger test.

## The legibility finding, restated at its strongest

Both the 28-frame and 32-frame graders wrote, unprompted, that the port digits
never resolved. One put it plainly: **"upscaling added no information"** — at
512 px the glyphs are about three pixels wide, and `4599` and `4173` are best
reads rather than certified ones. The third grader called its bill-amount
decimal separator unreadable and confirmed the value by arithmetic instead
(99.71 ÷ 5 = 19.94).

Three independent graders, three arms, the same conclusion: **on a screencast
the frame size, not the frame count, is what costs facts.** Halving the frames
changed nothing; the resolution limits every arm equally.

## Where this leaves the delivery cap

Better supported than before, still not a default. One video, single runs, and
a key set that could not separate the arms. The two remaining videos the
council named, the 43.5-minute screen-share and the 20.1-minute talk, are
still unmeasured, though the yt-dlp workaround above means they are now
reachable whenever the work is worth doing.
