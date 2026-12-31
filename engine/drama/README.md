# Story videos: how to build one

Each story stands alone: it makes sense to a new viewer and it finishes. No "Ep. N / Part N" in titles. About 30 seconds.
Read STORY_CRAFT.md before writing. The process around this step is in ../RUNBOOK.md. Old serial stories are in ../archive/drama.

## Setup (free, local, no account or credits)
    pip install --break-system-packages kokoro-onnx
    B=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
    curl -sSfL -O $B/kokoro-v1.0.onnx -O $B/voices-v1.0.bin      # ~350 MB, never commit these

## Build
Copy the shape of story20.json (its serial ending is the old style), write the new shots, then
    python3 build_drama.py storyNN.json /tmp/storyNN.mp4
Look at the .preview.png, then run the full check in ../RUNBOOK.md.

## What the JSON can say
- "set": living, kitchen, hallway (home, night), bedroom (night), school (school hallway), classroom, office (principal), bank, door (front door, night). Use `bank` for bank scenes and `classroom` for lessons; keep one place for a whole scene, because a new set gets its own wide shot.
- "mood": happy, sad, nervous, angry, shock, smug. Give every person in a "scene" their own mood; it drives their face and pose. "hold": "phone" or "card" puts it in the hand.
- "scene" people: 2 or 3, about 300 px apart (x 200 / 540 / 880). Lines under about 90 letters leave the most room for faces.
- "sfx" (new or re-recorded for this look): knock, door_open, door_close, creak, footsteps, vibrate (phone on a table), buzz, gasp, crowd (a whole room gasps), paper, clink, tick, thud, clunk, locker, bell, whoosh, shutter, scratch, heart, boom, sting, riser, sparkle, ding, womp, rimshot, tv, birds. Place them on the moment they happen (door_open when somebody enters, vibrate before a phone line). The other names still work. "auto" is ignored here: only the sounds you write are played, plus small built-in ones for bank letters and cards (slide, click, a tick per row, a soft ding on the last row).
- HIDDEN CLUE (Dan's rule, one per episode): a small background detail that hints at the twist, so viewers comment "did anyone notice...?". Add to the top level of the JSON: `"clues": [{"set": "office", "item": "photo", "who": ["lee", "brianna"]}]`. Items: photo (framed portrait of 1-2 characters, needs "who"), note (needs "text", 1-4 words), key, letter, cap, bracelet, lockbox, phone, trophy, money. Pick a set that is used in a "scene" line early in the episode; the engine finds the free spot by itself and prints how many seconds it is in clear view (0.0 = pick another set). Never point at it in the dialogue; the caption may ask "Did you spot it?".
- Not drawn in this look: crack, smoke, pile, walk, silhouette (a note is printed). Use classic for those.
- Quick look without a full render: `STILLS=1.0,8.5 python3 build_drama.py storyNN.json /tmp/x` saves those moments. Self-check without voices: `python3 check_look3d.py /tmp/check storyNN.json`.
- Needs only the usual packages (kokoro-onnx, opencv-python-headless, scipy, pillow, numpy) and ffmpeg. No Blender, no GPU.

## NEW LOOK: photo-real rooms, professional characters (Dan's visual standard for ALL video types)
- SUBTITLES (Dan, 2026-12-28: "captions like it's a real drama"): no speech bubbles, name tags or yellow banner in this look. Plain white film subtitles, one short phrase at a time, always in the same place above the app buttons; the engine splits and times them from "say" (or "show"). Write lines as short spoken sentences with normal punctuation: every . ! ? starts a new subtitle, and a long sentence is split near its middle or at a comma. Viewers no longer see a name on screen, so let people call each other by name when someone new appears. The first shot's "title" is shown as a small clean title.

STATUS: `LOOK = "new"` near the end of build_drama.py (stories) and at the top of engine/build_survive.py (survival videos) = on; `"classic"` = off.
- A video needs ALL its pictures or it is made in the old look from start to end (a line starting with `note: classic look` says what was missing). It never mixes looks and never stops.
- Characters with their own pictures: zoe, brianna, lily, lee, hale, maya, chloe, mom, dad, grandma, banker, rick.
- NEW CHARACTER: add the usual CAST line. The engine then lends one of the twelve that is not in the episode: kids and teens (`"kid": true` in the extras) get a girl's look, adults go by voice (af/bf = woman, am/bm = man). Choose who plays them with `"rig": "mom"` in the CAST extras, and do so for a whole storyline so they always look the same. Never put a character and the one lending the look in the same episode. There is no boy yet: do not write one in without asking Dan.
- Movement is automatic: gestures follow the words of each phrase (a question opens the hands, "I / sorry / please" brings them to the chest, an angry "you" points), close-ups face the way the person stands in the last `people` shot, and a line with `"tear": 1` runs tears down the cheeks. Punctuation splits a line into phrases, so write it the way it is spoken.
- Rooms: living, kitchen, hallway, bedroom, school, classroom, office, bank, door.
- Time: a 41 second episode took 4 to 7 minutes on Dan's PC (7 = held to two cores). A slower computer can need more than 10, so start the render in the background and wait for it to finish.
- The tiny credit on the last half second is required by the licence of the characters. Do not remove it.
- Survival videos: all objects and all three traps have pictures. A new object or trap has none, so that video uses the old look until Dan adds one.

### Making the art (on Dan's PC only)
Blender 5.3. Finished pictures live in `assets/real` and `../survive_art`.
- Characters: `WHO=lee SKIP=1 SCALE=.8 SPP=48 blender -b --disable-autoexec RIG.blend -P art/bl_rig.py -- OUT body:idle swing:open head:happy:0 ...`, then `python art/pack_rig.py OUT assets/real`. RIG = ellie, snow or rain from studio.blender.org (CC BY, not in this repo); assets/rigs.json says who uses which and the sizes. One Blender at a time.
- Rooms: `PH=folder with polyhaven.com models blender -b -P art/bl_rooms.py -- OUT school` (the office: bl_real.py). Layouts come from bl_sets.py.
- Survival art: `PH=... blender -b -P art/bl_survive.py -- OUT [melon ...]`, then `python art/pack_survive.py OUT ../survive_art`.
- Try art from another folder: `REAL=FOLDER LOOK=new python3 build_drama.py story.json out.mp4`.
- Satisfying clips (`"clip": "vase"` or `"key"`): art/bl_clips.py. They show the office. Best on a shot without a line, with "pause" as long as the clip, at most one or two per episode.

The film is made in pieces on up to 4 processor cores, each core drawing and saving its own stretch, then joined (`WORKERS=1` turns that off; the pictures drawn are the same, the compression differs a little). More than 4 was not faster on the PC.
