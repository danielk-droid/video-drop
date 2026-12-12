# Story craft for the drama (read before writing ANY episode; added 2026-12-12 after the user said the stories were nonsensical and confusing, and the sound effects too default)

## The failure to avoid (Ep.5-6 as first written)
Too many threads at once: ring, map, buried box, Old Phone's secret, Toaster, Mom. Every episode added a new clue instead of answering the last one.
A stranger could not say what the story was about. Fix: ONE question per episode, answered with cause and effect.

## Rules (a script that breaks one is rewritten before it is rendered)
1. One-sentence test: write "In this episode, [who] wants [what], but [obstacle]". If it needs "and also", cut something.
2. Each episode ANSWERS the question the last one ended on (plainly, in the first third), then raises ONE new question. Never leave two questions open.
3. Every reveal needs a visible reason: a clue the viewer already saw, or a rule stated earlier in the same episode (example: brown spot on every egg the Toaster warmed, so three spots = three eggs). No reveal because "a character secretly knew".
4. Max 4 named characters in an episode, and at most ONE new fact about a character per episode. Do not use Old Phone as a secret-keeper twist again; the phone is the deadpan joke-teller.
5. The first line makes sense to someone who never saw the show (Ep.6 opens "The Toaster says she is my MOM. Prove it!").
6. Emotion beats gags: one real emotional beat per episode (a tear, a hug, a betrayal) and a joke right after it, never a joke on every line.
7. The vote episode (the day's last) offers two choices a child could describe in five words (A: the park at sunrise. B: the old farm).
8. Reread as a stranger: for each line ask "do I know why this is being said?" If not, fix the line.

## What the viral accounts do (measured numbers in creators.md; reasons are guesses until verified)
- viral_fruitdrama (8.2M plays, 101s): characters are objects with one plain relationship (cheater, betrayal, forgiveness); no explanation needed. It runs 85-100s, so a clear story is allowed to take time. Caption is only hashtags.
- hashu_clips (253K-473K, 94-106s): a single dilemma and a closing question to the viewer ('Would you have paid the $20?').
- Technique to borrow, not copy: ONE clear dilemma + a question to the audience at the end. Do not copy any story, character or video.
- The scraper returns numbers and captions only, no story text. If a human or tool can watch a top video, write the 3-line story shape into creators.md.

## Sound (the default pop on every line and whoosh on every cut made it sound generic)
- Episodes use "auto": false so only sounds written in each shot play. Place a sound only where it means something: a stinger on a reveal, a spring on the toast, a thud for Brick, a rimshot right after a joke, silence before a reveal.
- Never use the same effect more than twice in an episode; mix in foley (bonk, thud, spring, clunk, squeak, tick, boing, slide_up, slide_down, womp, rimshot, ding).
- Real recorded clips: put WAV files in engine/drama/sfx/<name>.wav (same names as the effects) and the build uses them instead of the synthesized sound. vidIQ's free library (vidiq_sound_effect_search, 0 credits) has them, but the clip files sit on s3.us-east-1.amazonaws.com, which this session's network settings block; allow that domain in Settings > Capabilities to use them. Never use generate (credits).
