# Strange Logic: the one process

This is the only current description of how the channel runs. Older instructions are in archive/ and don't apply.

Idea > Make > Check > Reviewer > Post > Learn

| Step | What happens | Where |
|---|---|---|
| 1. Idea | One question per video, or one short story script | drama/STORY_CRAFT.md |
| 2. Make | 3D test videos are rendered with Blender on Dan's PC. Stories: drama/README.md | PC, drama/ |
| 3. Check | Watch the final file in full, picture and sound, and answer every quality question. One NO = fix or drop | review.py and QUALITY.md, in real3d/ |
| 4. Reviewer | A fresh agent follows REVIEWER.md. FIX = repair and review again. PASS = schedule it. Nobody waits for a yes from Dan (rule since Dec 31) | real3d/REVIEWER.md |
| 5. Post | Schedule on TikTok, Instagram and YouTube, then write state/next-day-plan.md | below |
| 6. Learn | 48 hours after posting: keep or drop, and the next test | state/daily-review.md, state/log.md |

## Slots (Eastern)
7:30 AM format test | 12:30 PM one standalone story, about 30 seconds | 5:30 PM format test.
Always three posts a day. If a slot is missed, spread the remaining posts over the rest of the day, at least two hours apart.
Six videos per format. Keep it if one passes 10,000 YouTube views or the median passes 3,000. Otherwise drop it.

## Hard rules
- Accounts: TikTok and Instagram @strangelogic.hq, YouTube Strange Logic (@evidencerecordz). Never the personal Daniel Krintzman account; stop if it appears.
- Honest hooks, captions and comments. Say it is an animation or simulation. No fake numbers, no fake engagement, no copied videos or songs.
- No likes on any video, ours included. One first comment per video, no hashtags or links, not pinned.
- Every video must be really different from the last ones, not the same template again.
- Never type passwords. Keep the small character credit on photo-real stories; the licence requires it.
- Use only free vidIQ tools. Three YouTube uploads a day.

## How to post
1. Never put a video on main. Make a branch `drop-NAME`, copy the file to `drops/`, commit and push that branch.
2. Import it with `vidiq_video_upload` from https://raw.githubusercontent.com/danielk-droid/video-drop/drop-NAME/drops/FILE.mp4, then delete the branch.
3. `vidiq_social_post_draft_create` for all three: TikTok `_000XtzUep2llOcYWEGGr28YLqOe8MbBCQmE` (public, comments on, music confirmed), Instagram `29083535844674620`, YouTube `UCO8gawRoPUN8mwW5tKqdRlA` (public, publishAt = the slot).
4. Check `vidiq_social_post_list` first so nothing is posted twice, then `vidiq_social_post_publish` and check the status.
5. Write the day into state/next-day-plan.md. The first-comment job reads that exact path on main at 7:36 AM, 12:36 PM and 5:36 PM, so never move or rename it.

## What is where
- drama/: story engine. extras/: optional hook check. build_survive.py + survive_art/: "Which one survives?", kept only as a backup.
- state/: the day's plan, reviews and log. archive/: everything retired.
