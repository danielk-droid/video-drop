# Mini drama: object soap opera

Cast: Egg (dating Brick), Brick (hiding things), Old Phone (knows everything), Sister (Egg's sister, blue bow).
Each episode follows from the last one, has a new turn about every 8 seconds, ends on a cliffhanger, and is 30-60 s from Ep. 2 on. The surprise comes in the first second.
The user wants to push the drama more (12/8). The nightly task's daily mix has NOT been changed yet.
Viewer comments may steer the next episode. Keep it friendly for all ages. Every episode needs its own storyline.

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
heart, riser, sting, gasp, crack (whoosh, pop, shutter and crack are added automatically). Also "lead" (silence before
the line), "tear": 1, "title" (replaces the EP. banner), photo "item": "box" or up to 3 "people". A photo shot may have a spoken line.
Characters: egg, brick, phone, sister, third (yellow bow, unnamed so far).
New characters or sets: add them in characters.py / CAST.

## Posting
Caption: `<hook line> Ep. N | Part P #drama #animation #story #fyp`

## Story so far
- Ep. 1 (Part 82, posts 2026-12-09): Egg asks where Brick was. Brick says the wall. Old Phone saw him at the park and has a photo: Brick with Egg's sister.
- Ep. 2 (ep02.json, Part 85, built 12/8, NOT yet posted; use ep02.json as is for the next open drama slot, do not skip to Ep. 3): Brick says he was buying a ring. Sister: "Is that what he told you?" They were digging in the park: a box with a hatch-day photo of THREE eggs. Knock at the door: "Hi, sis."
