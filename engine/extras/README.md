# Extras (optional; added 2026-12-11)

Two stand-alone checks from Dan's saved-reels review. They only read files and print a report.
Nothing in the nightly run, the Like + Comment run, RUNBOOK.md or drama/README.md calls them,
so the current workflow runs exactly as before. They start being used only if Dan says yes.

## hook_check.py: score the opening line before rendering
Idea from a reel: score each hook against hook formulas before recording.
Five rules: short, makes sense to a first-time viewer, has tension, names something on screen, no slow start.
For drama it also checks that the last line is a question or a shock (the cliffhanger).

    python3 engine/extras/hook_check.py --episode engine/drama/ep06.json
    python3 engine/extras/hook_check.py --survive "EGG, BRICK OR JELLY? / WHO SURVIVES?"
    python3 engine/extras/hook_check.py "any line"

Checked on Ep. 1-5: only Ep. 3 ("Surprise! I am your OTHER sister.") fails the opener, and that is the
episode that held only 30% on YouTube. Five episodes is a tiny sample: treat it as a guide.

## review_frames.py: the video reviews its own frames for slow parts
Idea from a reel: the engine looks at its own output and fixes slow parts.
Reads a finished MP4 (ffmpeg + numpy only) and flags: a still or silent first second, frozen
stretches, silent stretches, and long gaps with no new shot (drama: aim for a turn under 8 s).

    python3 engine/extras/review_frames.py /tmp/ep06.mp4 --kind drama
    python3 engine/extras/review_frames.py /tmp/part91.mp4 --kind survive

Checked on Parts 85-90: no frozen or silent stretches, longest drama stretch without a cut 6.2 s.
So the drama's steady drop-off is about the story, not dead air; this mainly catches broken renders.

## How they would plug in (only with Dan's yes)
One sentence in the nightly prompt, step 3b/3c: "Before rendering, run engine/extras/hook_check.py on
the episode or hook and rewrite any line it flags; after rendering, run engine/extras/review_frames.py
and fix anything it flags once. Never block publishing on either."
