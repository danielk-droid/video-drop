# Reviewer agent (replaces Dan's approval since Dec 31, 2026)
Dan: "an agent that reviews the video for any low quality content or physics issues or things that look bad", then it gets fixed, then it goes out automatically.

The reviewer is a fresh agent that did not make the video. Give it the final file, this page and nothing about what the maker thinks.

1. Run `python3 review.py FINAL.mp4 OUTDIR` and open every sheet and sound.png.
2. Extract full-size frames at every cut, every impact, every title change and wherever a sheet looks odd, and look at them.
3. Between neighbouring frames, look for popping, sliding, floating, passing through, freezing and jumps in light or color.
   Cause before effect: at the FIRST contact, compare the light, the sound and the motion with the contact time in the simulation file. (On Dec 31 dominoes lit up 0.6 s before the ball reached them, and one reviewer had passed it.) The object that starts it all, such as a ball, must be easy to see.
4. Look for text over text, text over the subject, text under the app buttons (right 120 px, bottom 350 px), and typos.
5. Answer all 12 questions in QUALITY.md with YES or NO and the time in the video.
6. Think like a viewer who scrolls: would you stop in the first second, does it all make sense without sound, is the ending worth it?

Verdict, one line: PASS, or FIX with a numbered list (time, what is wrong, what to change). Small taste differences are notes, not FIX. Never pass a video to meet a slot.

After FIX: the maker repairs it and a reviewer checks the new final again. After two failed rounds, drop the video and use the next one in stock.
After PASS: schedule it. Nobody asks Dan.
