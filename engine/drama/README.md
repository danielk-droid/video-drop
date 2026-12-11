# Mini drama: object soap opera

Cast: Egg (dating Brick), Brick (hiding things), Old Phone (knows everything), Sister (Egg's sister, blue bow), Goldie (Egg's other sister, yellow bow; cast key `goldie`), Toaster (warm, scary at first; kept the three eggs warm on hatch day; cast key `toaster`).
Each episode follows from the last one, has a new turn about every 8 seconds, ends on a cliffhanger, and is 30-60 s from Ep. 2 on. The surprise comes in the first second, and the first line + picture must make sense to someone who never saw the show (12/10 data: a stranger-dependent opener held only 30% on YouTube).
Daily mix (12/8 evening): 1 regular video 7:30 AM, 2 drama episodes 12:30 and 5:30 PM, in story order.
Viewer comments may steer the next episode. Keep it friendly for all ages. Every episode needs its own storyline.

## Viewer vote (test chosen by the user 2026-12-11)
Goal: get the first real viewer comments (none so far). One test, then judge it.
- The day's LAST episode (the 5:30 PM one) ends on a vote instead of a plain cliffhanger: two clear, short choices on screen,
  e.g. last shot with "title": "A or B?" and a line like "A: she really is Mom. B: it's a trick. You decide." Both choices must be
  story-worthy, friendly for all ages and possible to write. The earlier episode that day ends on a normal cliffhanger
  (the two episodes are built the same night, so only the last one can be steered by votes).
- Caption keeps the usual format and adds "Vote A or B 👇" before the hashtags. Its first comment in next-day-plan.md asks the same
  vote in one line (e.g. "A or B? The next episode follows the top answer 👇").
- Next night: count REAL viewer comments only (not ours) that pick A or B on TikTok, Instagram and YouTube; likes on a comment count
  as extra votes. The next episode follows the winner and says so in its first line or caption ("You voted A"). If there are no votes or
  a tie, pick the stronger story and do not claim viewers chose it. Log the counts in daily-review.md (votes per platform, comments per
  1K views vs the earlier episodes) and say whether the vote got more real comments than Ep. 1-5 (zero).

## Setup (free, local, no account or credits)
    pip install --break-system-packages kokoro-onnx
    B=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
    curl -sSfL -O $B/kokoro-v1.0.onnx -O $B/voices-v1.0.bin      # ~350 MB, never commit these

## Build
Copy ep01.json to epNN.json, write the new shots, then
    python3 build_drama.py epNN.json /tmp/epNN.mp4
Look at the .preview.png before posting. Shot types: "two" (who + with), "close", "photo" (people, label).
Moods: happy, sad, nervous, angry, shock, smug (phone is always smug). "crack": true cracks an egg.
Also: cam "silhouette" (who stands in a lit doorway); "set": room|park|door; "music": tense (default)|soft|off;
"sfx": [["name", seconds]] (negative = before the shot ends): boom, whoosh, pop, shutter, scratch, knock, buzz, sparkle,
heart, riser, sting, gasp, rimshot (after a joke), womp (let-down), ding (Toaster), crack (whoosh, pop, shutter and crack are added automatically). Also "lead" (silence before
the line), "tear": 1, "title" (replaces the EP. banner), photo "item": "box", "ring" or up to 3 "people". A photo shot may have a spoken line.
Photo items also: "propose", "engraving"; "ring" takes "wearer"; "numbers": true puts 1 2 3 under three people (guess-who).
Characters: egg, brick, phone, sister, goldie; third = Goldie before she was named (Ep. 2 only).
New characters or sets: add them in characters.py / CAST.

## Posting
Caption: `<hook line> Ep. N | Part P #drama #animation #story #fyp`

## Story so far
- Ep. 1 (Part 82, posts 2026-12-09): Egg asks where Brick was. Brick says the wall. Old Phone saw him at the park and has a photo: Brick with Egg's sister.
- Ep. 2 (Part 85, posts 2026-12-10 12:30): Brick says he was buying a ring. Sister: "Is that what he told you?" They were digging in the park: a box with a hatch-day photo of THREE eggs. Knock at the door: "Hi, sis."
- Ep. 3 (Part 87, posts 2026-12-10 5:30): The visitor is Goldie, who rolled off the table on hatch day. Brick says the box had her address and he found her for Egg. The ring is missing; it is hanging on Goldie's bow. Goldie: "Ask Brick who he gave it to FIRST." Brick sweats.
- Ep. 4 (Part 89, posts 2026-12-11 12:30): Brick practised proposing on Old Phone ("I would think about it"). Goldie: he dug the ring out of the dirt. Sister: don't put it on. Engraved inside: PROPERTY OF TOASTER. A ding; Toaster at the door: "Somebody has my ring."
- Ep. 5 (Part 90, posts 2026-12-11 5:30): "Give me my ring or someone gets TOASTED." Guess which sister has it: Sister took it to protect Egg. Egg: "Take ME." Toaster: "Who do you think kept you warm on hatch day?" Egg: "MOM?!"
- Next (Ep. 6): is Toaster really Mom (proof or a twist), why her ring was buried in the box, how Brick and Old Phone react. Open on a line a first-time viewer understands. Use any viewer theory from comments. The day's second episode (Ep. 7) ends on the viewer vote (see Viewer vote above).
