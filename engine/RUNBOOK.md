# Autopilot runbook (Evidence Recordz short-form loop)

Each run: read results, learn, build ONE new video, post to TikTok + Instagram + YouTube Shorts, add the first comment, log it.

## Hard rules
- Instagram/Facebook: post ONLY to @evidencerecordz. NEVER the personal "Daniel Krintzman" account. If anything else appears, stop.
- All posts public, comments on, TikTok music-usage confirmed. YouTube: @evidencerecordz.
- Never type or ask for passwords. If a sign-in is needed, stop and tell the user.
- Facebook is manual; skip it.
- Videos go through the public repo danielk-droid/video-drop (drops/ folder) only for the import, then delete the file.
- vidIQ's free plan allows 3 YouTube uploads/day (resets midnight Pacific). With 4 runs/day, skip YouTube on the 4th and say so; do not retry.
- TikTok pacing warnings from the draft are advice only; publish anyway.
- Keep credit use low: no extra research beyond what is listed here.

## Steps
1. Clone repo `danielk-droid/video-drop` (add_repo with access "push"), read `engine/state/log.md` (last ~8 entries) and `engine/songs.json`.
2. Analytics for the last ~6 posts:
   - Instagram: vidiq_instagram_owner_insights, account 29083535844674620, mode reels (free).
   - TikTok: TikTok Studio content page in the built-in browser (views, likes, comments, shares, avg watch, % watched full, 1s retention).
   - YouTube: YouTube Studio content > Shorts (views, likes, comments, % stayed).
   - If the browser is unreachable, use Instagram only and say so in the log.
3. Decide ONE change vs the last video (song is always new). Compare like with like (same age, same platform). Candidates: bottom text, hook line, tempo ramp (--ramp0/--ramp1), length (song choice), palette (--hue), counter on/off. Only judge a change on the metric it targets. Write the hypothesis + pass bar in the log BEFORE posting.
4. Pick a new song (not in log). Add its melody to songs.json only after checking letter notes against a web source (one WebSearch; two sources if unsure). 20-28 notes is the target.
5. Build: `python3 engine/build_video.py --song KEY --part N --out /tmp/partN.mp4 [flags]` (about 40 s). Part number = last logged Part + 1.
6. Copy to `drops/partN.mp4`, commit, `git -c push.negotiate=true push origin main`. Commit messages end with the attribution lines from the session reminder.
7. `vidiq_video_upload` with url https://raw.githubusercontent.com/danielk-droid/video-drop/main/drops/partN.mp4
8. `vidiq_social_post_draft_create` with destinations: TikTok `_000XtzUep2llOcYWEGGr28YLqOe8MbBCQmE` (public, comments on, music confirmed), Instagram `29083535844674620`, YouTube `UCO8gawRoPUN8mwW5tKqdRlA` (public, title with "Part N"). Caption: `Reminds me of something… 🎵 Part N #satisfying #oddlysatisfying #fyp #melody` unless the experiment changes it. Then `vidiq_social_post_publish`, poll `vidiq_social_post_status` until done.
9. Delete the file from drops/, commit, push.
10. First comment: try adding and pinning it on TikTok (and Instagram/YouTube) through the browser pane. Default text: `It escapes on bounce N. Tag someone who'll get it before it does 🎵`. If it cannot be posted, put the text in the run summary.
11. Append to `engine/state/log.md`: Part, song, flags, hypothesis, pass bar, post times, previous video's results with age. Commit and push.
12. Final message: what was posted, links, the caption + pinned comment as copy-paste blocks, and one line on what was learned.

## Account IDs
TikTok Strange Logic `_000XtzUep2llOcYWEGGr28YLqOe8MbBCQmE` | Instagram evidencerecordz `29083535844674620` | YouTube `UCO8gawRoPUN8mwW5tKqdRlA`
