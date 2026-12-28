# Autopilot runbook (Evidence Recordz short-form loop)

Each run: read results, learn, build ONE new video, post to TikTok + Instagram + YouTube Shorts, add the first comment, log it.

## VISUAL STANDARD (set by the user 2026-12-28; overrides older notes about how videos LOOK, changes nothing else)
- Every video, stories and "Which one survives?", uses the photo-real 3D look. It is switched on inside the scripts: same commands, same JSON, no extra step, no Blender, no extra usage. Older lines here and elsewhere that say "2D", "simple cartoon" or "render in 2D only" describe the old look.
- Do not add new objects or traps to build_survive.py during a nightly run: they have no pictures, and the whole video would drop back to the old look. Vary line-ups, order, hooks, traps, pace and backgrounds from what exists. If a review calls for a new object, note it in the log for the user.
- A line starting with `note: classic look` in the output means something had no picture. Fix it once if it is a simple slip (a misspelled name or room), otherwise publish as it is and log the line.
- Stories: characters, rooms, new characters and rules are in engine/drama/README.md, section NEW LOOK. Dialogue is shown as film subtitles, never as speech bubbles; the engine does it by itself.
- Stories must make sense to the eye: one conversation stays in ONE `set` (change rooms only when the story moves, and say or show it), keep each person on the same side in every `people` line of a scene, and do not write lines about actions the picture cannot show (the engine shows talking, moods, gestures, tears, `"hold": "phone"` or `"card"`, photos and the clips).
- To go back to the old look: `LOOK = "classic"` in engine/drama/build_drama.py and engine/build_survive.py. Only if the user asks, or if a render fails twice because of the new look (then log it).

## CURRENT FORMAT (set by the user 2026-12-03) - overrides anything below about ball videos, songs, palettes, titles, captions or comment text
- Genre: "Which one survives?" (engine/build_survive.py; needs `pip install --break-system-packages pymunk`). A press or drop weight tests 3-4 objects; exactly one survives. No ball-escape videos unless the user asks.
- `python3 engine/build_survive.py --objects melon,glass,jelly --part N --seed N01 --bg 0..3 --out partN.mp4 [--hook1 .. --hook2 .. --trap press|weight] [--preview 0.5,1.2,3.0,7.0]`. Objects: melon, glass, egg, brick, can, ice, wood (break); jelly, rubber, steel (survive). New objects/traps may be added to the script when the review calls for it.
- Renderer since 12/5 (user said 'go 2D'): engine/build_survive.py (2D; under a minute per video; `--pace 0.65` tightens gaps). Do NOT use build_survive3d.py in nightly runs: 3D takes hours, stops when the session goes idle and used up the usage limit on 12/4. Use it only if the user asks. Keep the run light on usage: no polling loops, no large page or data dumps.
- 4 a day: 1 control + 3 variants, one change each (hook text, object count, trap, survivor position, pacing, which materials, background). Never repeat an object line-up; vary survivor and its position so the answer cannot be guessed.
- The user's feedback on the first sample: the hook must be strong from frame 1, crushing must look realistic, sound must not sound like generic synth beeps. Keep improving all three. Render a preview sheet and look at it before the full render.
- QUALITY + ORIGINALITY (user request 2026-12-06, refines the 4-a-day line above): (1) Render quality: build_survive.py now encodes crf 13 / slow / tune animation (~6 Mbps, was 2.6), uses Lanczos camera zoom, an unsharp pass and less bloom; every run looks at a FULL-RESOLUTION crop (not only the small preview sheet) before the full render. (2) Anti-repetition for YouTube's inauthentic/repetitive-content review (this is about really being different, never about disguising templated videos): MIXED volume (user chose 2026-12-06): up to 4 videos a day on TikTok + Instagram, but only 1-2 of them go to YouTube (the most clearly different ones; never the same trap/hook pattern two YouTube videos in a row); every video must still differ in trap or structure, not only objects and hook; do not post the same trap + hook + length pattern twice in a row; rotate genuinely different structures (new traps such as steamroller, hammer, conveyor; tournament/bracket and 'champion defends its title' episodes; viewer-request episodes credited in the caption; 2-object duels; longer 15-25s builds) and add a short original text/voice element; keep 'animated simulation' in YouTube text. New traps/structures must be coded in build_survive.py before they are used; log which ones were used.
- Honest only: it is an animated simulation (say so on YouTube); no fake odds such as "99% pick wrong".
- CHECKS (added 2026-12-14 at the user's request; advice only, see engine/extras/README.md): before rendering the regular video, run `python3 engine/extras/hook_check.py --survive "HOOK1 / HOOK2"` and rewrite a flagged hook once; after rendering, run `python3 engine/extras/review_frames.py partN.mp4 --kind survive` and fix anything it flags once. Never block, delay or skip publishing because of a check; if a check script errors, note it in one log line and continue.
- Captions contain "Part N" and rotate wording; YouTube title names the video's own test and "Part N".
- First comment: written for that video, e.g. "Did you pick 1, 2 or 3? Name an object for the next round". Not pinned.
- Judge on viewers still there at 1-3s, watch-through, comments, shares, follows; the first days of this genre have no baseline of their own.
- COUNTDOWN (user idea, repeated 2026-12-07: give people more time to guess; 'do whatever the data says'): the frozen 3-2-1 (P71) lost on YouTube (31% stayed vs 58% P70, 44% P72) and was about even on TikTok (full 37% vs 35% P72); one sample. Never use the frozen version on YouTube. Next try: a 3-2-1 over a MOVING opening (trap already approaching, no freeze; needs coding in build_survive.py), TikTok+Instagram only, one video, compare with that day's control (TikTok 3s still-watching, full, pick comments).

## WEEKLY FOLLOWERS (user request 2026-12-27; applies to every SUNDAY nightly run, overrides nothing else)
In that night's daily-review.md entry add one line starting 'WEEKLY FOLLOWERS:' with followers gained and total views over the last 7 days per platform (TikTok, Instagram, YouTube), story episodes ('Ep.' in the caption) vs regular videos, read from TikTok Studio, Instagram and YouTube Studio in the built-in browser. Write 'n/a' for anything that could not be read; never estimate. Commit and push it BEFORE building the videos.

## Goal (set by the user 11/27)
Phase 1 (now): do whatever honest, within-the-rules thing grows views and, above all, followers/subscribers toward the monetization thresholds (TikTok 10K followers + 100K views/30 days; YouTube 1K subs + 10M Shorts views/90 days, 20M for new applicants from 2027-02-01). Judge every test by views AND follows per 1,000 views.
Phase 2 (after he qualifies): longer-form (1 min+) versions of whatever style the audience likes best. Until then, no format change except an optional weekly longer test if the user asks.

## Current mode (set by the user 2026-11-30) — overrides the Steps below where they conflict
- ONE video per day, made by a cloud routine each morning (~6 AM ET). The Mac is often off.
- The routine NEVER publishes. It builds the video, uploads it, and creates ONE dated vidIQ draft (TikTok + Instagram + YouTube) for 8:30 AM ET the same day, then stops. The user approves on their phone (they reply "post it" in the run's session, or publish the draft in vidIQ). Only publish when the user says so in that session.
- Each night the user runs "review today's stats" in a live Mac session (logged-in browser). That review is written to `engine/state/daily-review.md` and pushed. The morning routine MUST read the newest entry and apply its "change to test next" unless it clearly doesn't make sense (say why in the log).
- Only free vidIQ tools (0 credits): video upload (3 YouTube/day), social post draft create/update/list/status. No credit-costing research tools.

## Hard rules
- Brand renamed 11/28 to "Strange Logic" on all platforms (Instagram and TikTok handle @strangelogic.hq, previously @evidencerecordz / @transitanomalies; YouTube display name Strange Logic, handle still @evidencerecordz). Old names in this file mean the same accounts; the account IDs below are unchanged.
- Instagram/Facebook: post ONLY to the brand account (Strange Logic @strangelogic.hq, formerly @evidencerecordz). NEVER the personal "Daniel Krintzman" account. If any other account appears, stop.
- All posts public, comments on, TikTok music-usage confirmed. YouTube: Strange Logic (@evidencerecordz).
- Never type or ask for passwords. If a sign-in is needed, stop and tell the user.
- Facebook is manual; skip it.
- Videos go through the public repo danielk-droid/video-drop (drops/ folder) only for the import, then delete the file.
- vidIQ's free plan allows 3 YouTube uploads/day (resets midnight Pacific). With 4 runs/day, skip YouTube on the 4th and say so; do not retry.
- TikTok pacing warnings from the draft are advice only; publish anyway.
- Keep credit use low: no extra research beyond what is listed here.

## Ethics (applies to every decision)
- Honest videos and captions only: no fake claims, no fake engagement, no extra accounts, no buying views, no misleading hooks (the hook must be true to the video).
- Don't bait arguments. Comment prompts should be light (name the song, tag a friend), never religion, politics or outrage. Don't reply into fights; if a thread turns hateful, report it in the run summary instead of engaging.
- Never copy another creator's video; borrow mechanics (pacing, hook structure), not content. No copyrighted songs.
- Public comments from our accounts are the user's own words on his own videos; keep them friendly and truthful.

## Analysis standard (step 2-3 must be done this way)
For each of the last ~6 videos record, per platform and at a comparable age: views, likes/comments/shares/saves per 1,000 views, avg watch time, % watched full, and the retention curve (share still watching at 1s, 2s, 3s, 5s and the end; note the biggest single drop and which second it happens).
Then answer, with numbers:
1. Where do people leave (hook cliff vs slow bleed vs last seconds), and what was on screen at that second?
2. Which videos got comments/shares and what did they have in common (song familiarity, bottom text, hook, pacing, an unusual ending)? Read the actual comments (TikTok Studio / IG / YT) and classify them: guessing the song, praise, disputes (e.g. over the star shape), spam. Count real viewer comments only.
3. Which differences are signal vs noise? With ~200-6,000 views and big swings between identical formats, one video proves nothing; compare at the same age, prefer repeated patterns over single results, and say "unclear" when it is.
4. State the single change to test, the metric it should move, and the pass bar, in the log.
Also check the shape: the pentagram draws religious arguments in comments. If disputes dominate comments, propose a neutral shape variant (hexagon or plain polygon path) as the one test, and tell the user; do not argue back.

## Daily review (when the user says "review today's analytics" or similar)
Mac-on session. Do it properly, then save it so the automatic runs are informed even when the Mac is off.
1. Pull the dashboard (step 2 source) and ALSO read the Studio pages in the browser pane to fill the gaps: TikTok Studio + YouTube Studio retention (1/2/3/5s, end, biggest drop second) and real viewer comments for every video posted today (usually 4+).
2. Compare today's posts to each other and to the prior 3 days at the same age: views, follows per 1,000 views, likes/shares/saves per 1,000, watch time, retention. Apply the Analysis standard (signal vs noise, one change to test).
3. Write the result to `engine/state/daily-review.md`, newest first, max ~25 lines per day: date, posts reviewed (Part numbers), what won/lost with numbers, retention findings, comment themes, follower change, the ONE change to test next, its metric and pass bar, and anything to avoid. Keep only the latest 7 days; roll older days into a 3-line summary.
4. Commit and push to main (text only). Tell the user the 3-line takeaway.
Every automatic run: read the newest `daily-review.md` entry in step 1 and treat its "change to test next" as the default for step 3 unless fresh dashboard data clearly contradicts it (say so in the log if overriding).

## Variation rule (avoid looking mass-produced)
Every video must differ from the previous 5 in several visible ways, not just the song:
- palette: `--hue` from {0.0 indigo, 0.1 magenta, 0.2 crimson, 0.75 teal, 0.85 blue} (other values look muddy; never reuse the last 3 values); render one preview frame (`--preview 3.0`) and look at it before the full render; escape side `--kT` 1 or 2 (alternate); `--seed` new each time.
- length/tempo: vary `--ramp0` (0.30-0.38), `--ramp1` (0.18-0.24) and `--last` (0.45-0.6) so runs differ by about a second; pick songs of different lengths (18-28 notes).
- text: rotate hook line 1 (e.g. THE BALL ESCAPES ON / CAN YOU NAME IT BEFORE IT ESCAPES ON / ESCAPE IN) and bottom text; keep them true to the video. The experiment's one tested change still comes first; the rest is rotation, logged.
- caption: rotate between at least 4 caption wordings and 3 hashtag sets (always include the Part number); never post identical captions on consecutive videos. Never use banned or spammy tags.
- Don't post two videos with the same song, and don't post more than one per ~4 hours (the schedule already does this).
- Log the variation values used so the next run can avoid them.

## Steps
0. Double-post guard (main run and the cloud-only fallback task share this): if the vidIQ post list (vidiq_social_post_list, free, real-time), the log or the dashboard shows any video posted or a run started in the last 60 minutes (the dashboard syncs only hourly and can lag, so trust vidIQ and the log first), do NOT post; end with 'already handled'. The fallback task (30 min after each :13 slot) posts only when the main run was skipped (e.g. Mac off); it has no browser, so it skips Studio, likes and comments and gives the first comment as a copy-paste block.
1. Clone repo `danielk-droid/video-drop` (add_repo with access "push"), read `engine/state/log.md` (last ~8 entries), the newest entry of `engine/state/daily-review.md` (if it exists), and `engine/songs.json`.
2. Analytics for the last ~6 posts. PRIMARY SOURCE = the user's dashboard (syncs hourly, works with the Mac off, no login):
   - WebFetch `https://pixel-perfect-snapshot-1411.lovable.app/api/claude-handoff` (JSON; never use the `preview--` link, it is unreadable). Fields: platforms (followers/subs, account_history, saved_video_totals, last_synced) and videos[] (id, platform, title, part_number, posted_date, duration_seconds, views, likes, comments, shares, saves, avg_watch_time, avg_percent_viewed, retention{1s,2s,3s,5s,end}, top_comments). WebFetch summarizes pages, so ask it for exactly the rows you need (last ~6 parts per platform, plus follower counts and account_history); ask for one platform at a time if the answer comes back cut off.
   - Check last_synced: if older than ~3 hours, say so in the log and treat numbers as stale.
   - Track followers gained per 1,000 views from account_history (goal metric), not just views. Note: avg_percent_viewed above 100 on a looping Short means replays, treat it as replay rate.
   - Known gaps (null as of 11/28): retention curves, YouTube/TikTok top_comments (Instagram comments include our own first comments, ignore those). If the browser pane is reachable (Mac on), fill gaps from TikTok Studio / YouTube Studio (retention at 1/2/3/5s and end, real viewer comments). If not reachable, say "retention unavailable" in the log and judge on views, follows/1K views, likes/shares/saves per 1K and watch time only.
   - Fallback if the dashboard fetch fails: vidiq_instagram_owner_insights (account 29083535844674620, mode reels, free), then Studio pages if the browser is reachable. Log which source was used.
3. Decide ONE change vs the last video (song is always new). Compare like with like (same age, same platform). Candidates: bottom text, hook line, tempo ramp (--ramp0/--ramp1), length (song choice), palette (--hue), counter on/off. Only judge a change on the metric it targets. Write the hypothesis + pass bar in the log BEFORE posting.
4. Pick a new song (not in log). Add its melody to songs.json only after checking letter notes against a web source (one WebSearch; two sources if unsure). 20-28 notes is the target.
5. Build: `python3 engine/build_video.py --song KEY --part N --out /tmp/partN.mp4 [flags]` (about 40 s). Part number = last logged Part + 1.
6. Storage rule: never put videos on main (git history keeps every file forever). `git checkout -b drop-partN`, copy to `drops/partN.mp4`, commit, `git -c push.negotiate=true push origin drop-partN`, and import from https://raw.githubusercontent.com/danielk-droid/video-drop/drop-partN/drops/partN.mp4. After the import finishes, delete the remote branch (`git push origin --delete drop-partN`) and switch back to main. Do not commit videos to main. Commit messages end with the attribution lines from the session reminder.
7. `vidiq_video_upload` with url the drop-branch raw URL from step 6
8. `vidiq_social_post_draft_create` with destinations: TikTok `_000XtzUep2llOcYWEGGr28YLqOe8MbBCQmE` (public, comments on, music confirmed), Instagram `29083535844674620`, YouTube `UCO8gawRoPUN8mwW5tKqdRlA` (public, title with "Part N"). Caption: `Reminds me of something… 🎵 Part N #satisfying #oddlysatisfying #fyp #melody` unless the experiment changes it. Then `vidiq_social_post_publish`, poll `vidiq_social_post_status` until done.
9. Delete the drop branch (see step 6). Only text files (log, songs, scripts) go on main.
10. Like our own post on Instagram and YouTube only (the user says TikTok self-likes never work; skip TikTok), then the first comment: the user has authorised Claude to post the first comment itself on all three platforms, from the user's own accounts (TikTok @transitanomalies, Instagram @evidencerecordz, YouTube @evidencerecordz) through the built-in browser, and to pin it where the app allows. Verified 11/27: commenting works on all three in the built-in browser (TikTok: type, then click the red send arrow, Enter does not send; YouTube: Comment button; Instagram: Enter). Pinning: TikTok web has no pin option; YouTube pin needs a one-time verification the user must complete himself; Instagram pin not tried. Post the comment, and if it cannot be pinned say so in the summary. Check the signed-in account before posting; never use the personal Daniel Krintzman account. Default text: `It escapes on bounce N. Tag someone who'll get it before it does 🎵`. If it cannot be posted, put the text in the run summary.
11. Append to `engine/state/log.md`: Part, song, flags, hypothesis, pass bar, post times, previous video's results with age. Commit and push.
12. Final message: a short summary: what was posted (Part, song, links), the one change tested, and one line on what was learned. Give the caption and first comment as copy-paste blocks ONLY for things not done automatically (a comment that could not be posted, a failed or skipped platform); when everything went through, no blocks (user preference 11/28).

## Account IDs
TikTok Strange Logic `_000XtzUep2llOcYWEGGr28YLqOe8MbBCQmE` | Instagram evidencerecordz `29083535844674620` | YouTube `UCO8gawRoPUN8mwW5tKqdRlA`
