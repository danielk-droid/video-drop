# Story series (from 2026-12-21): "The Other Daughter"

Short, believable family stories with simple 2D cartoon people. The object soap opera is retired (see "Retired" at the bottom); never build or post it again.
Files: engine/drama/storyNN.json (NN = Ep. number of the new series). Characters: maya (18, narrator, af_bella), chloe (little sister), mom, dad.
Shots: "close", "scene" (cam "scene", "people": [[who, x, scale, mood, hold?]], "who" = speaker), "photo" (item "tendollar" or "statement" with "rows": [[left, right]] and "label").
Sets: living, kitchen, hallway, bedroom. Extra sfx: paper, tv, vibrate, clink, creak. Shot "vol": 0.7 for a whisper. Spec "banner" = top title; first shot "title" = whole situation in one line.

## 3D LOOK (built 2026-12-27; NIGHTLY: nothing extra to do, keep writing the same story JSON)
Same command, same JSON: `python3 build_drama.py storyNN.json out.mp4`. look3d.py turns it into sculpted characters, rendered sets, camera cuts and mixed sound. STATUS: see `LOOK = ...` near the end of build_drama.py ("3d" = on for people stories, "classic" = the flat cartoon). One episode: `"look": "3d"` or `"look": "classic"` in the JSON, or `LOOK=classic python3 build_drama.py ...`. Object episodes (epNN.json) always stay classic.
- It does by itself: blinking, mouths that follow the voice, expressions and poses from "mood", listeners who look at the speaker, slow push-ins, wide/medium/close cuts on every line (cuts land between words), room tone per set, music ducked under the voice. Do NOT describe cameras or poses in the JSON.
- Bubble and title banner (3d and classic looks only; the NEW LOOK has film subtitles) and Kokoro voices are the same code as before. Never change the voices.
- "set": living, kitchen, hallway (home, night), bedroom (night), school (school hallway), classroom, office (principal), bank, door (front door, night). Use `bank` for bank scenes and `classroom` for lessons; keep one place for a whole scene, because a new set gets its own wide shot.
- "mood": happy, sad, nervous, angry, shock, smug. Give every person in a "scene" their own mood; it drives their face and pose. "hold": "phone" or "card" puts it in the hand.
- "scene" people: 2 or 3, about 300 px apart (x 200 / 540 / 880). Lines under about 90 letters leave the most room for faces.
- "sfx" (new or re-recorded for this look): knock, door_open, door_close, creak, footsteps, vibrate (phone on a table), buzz, gasp, crowd (a whole room gasps), paper, clink, tick, thud, clunk, locker, bell, whoosh, shutter, scratch, heart, boom, sting, riser, sparkle, ding, womp, rimshot, tv, birds. Place them on the moment they happen (door_open when somebody enters, vibrate before a phone line). The other names still work. "auto" is ignored here: only the sounds you write are played, plus small built-in ones for bank letters and cards (slide, click, a tick per row, a soft ding on the last row).
- HIDDEN CLUE (Dan's rule, one per episode): a small background detail that hints at the twist, so viewers comment "did anyone notice...?". Add to the top level of the JSON: `"clues": [{"set": "office", "item": "photo", "who": ["lee", "brianna"]}]`. Items: photo (framed portrait of 1-2 characters, needs "who"), note (needs "text", 1-4 words), key, letter, cap, bracelet, lockbox, phone, trophy, money. Pick a set that is used in a "scene" line early in the episode; the engine finds the free spot by itself and prints how many seconds it is in clear view (0.0 = pick another set). Never point at it in the dialogue; the caption may ask "Did you spot it?".
- Satisfying by design: every line and cut sits on the music beat, the camera lands softly, cards slide in and click. Write bank letters as 2-4 short rows (they arrive one by one) and end on the strongest line; the video cuts hard right after it.
- New character: add one line to CAST as always (style, hair, skin, shirt, glasses); that is enough. Styles: ponytail, pigtails, bob, short, and new long, bun, spiky, curls (these four look like "short" in the classic look). Give everyone ONE signature look viewers remember, as extras in the same CAST line: "sig" (bow, star, hoops, flower, headphones, shades, pins, bowtie) with "accent" (its colour), or "build": "coat" (raincoat), or a striking hair colour. Keep the cast diverse in skin tone, hair and age. Never make weight, skin colour or a disability the thing to notice or joke about. Optional extras go in LOOK in look3d.py: build (kid, teen, woman, man, suit, coat), pants, eyes, age 0-2, extra (freckles, stubble, mustache). Dan's rule: every character looks attractive (stylish hair and clothes colours that go well together, bright eye colour), unless the story needs somebody unappealing; children and teens cute and age-appropriate. age 1 = grown-up with a soft lip tint, 2 = light laughter lines; leave both off for children and teens.
- Not drawn in this look: crack, smoke, pile, walk, silhouette (a note is printed). Use classic for those.
- Quick look without a full render: `STILLS=1.0,8.5 python3 build_drama.py storyNN.json /tmp/x` saves those moments. Self-check without voices: `python3 check_look3d.py /tmp/check storyNN.json`.
- Needs only the usual packages (kokoro-onnx, opencv-python-headless, scipy, pillow, numpy) and ffmpeg. No Blender, no GPU.
### Art (only when Dan wants new sets, poses or hair; never in the nightly run)
Everything in assets/ was made once on Dan's PC (Blender 5.3, free) by the scripts in art/: `blender -b --python-exit-code 1 -P art/bl_sets.py -- RENDERS [set]`, `... -P art/bl_people.py -- RENDERS [body:teen:idle | head:bob:0 | acc:bow:bob:0 | neck:pins:woman | prop:key]`, then `python art/pack.py RENDERS`. DRAFT=1 gives a fast rough version. People are neutral clay plus a colour-code picture, so one render serves every character. Sounds: `python art/make_sfx.py [name]`; all are made by that script (nothing downloaded). A recorded CC0 clip may replace a file in assets/sfx/ (48 kHz stereo 16-bit WAV, same name).

## Rules
- The first on-screen text and first spoken line (within 3 s) state the whole situation for a brand-new viewer. Ep. 2+: one quick recap line, no "Story so far".
- One clear everyday conflict per episode: setup, escalation, twist, cliffhanger. A new turn about every 8 s. 45-60 s. Hard cut at the end.
- Friendly for all ages, no violence, nothing graphic or surreal. Caption and end banner invite a follow for the next part.
- ONE tested change per episode, chosen from the newest review; let comments and stats steer. Arc of about 8-10 episodes, then a new common storyline.
- Caption: `<hook line> Ep. N | Part P #storytime #family #drama #fyp`; YouTube title also has "Ep. N | Part P"; description starts "Animated story."

CHECKS (advice only): `python3 engine/extras/hook_check.py --episode engine/drama/storyNN.json` before rendering and `python3 engine/extras/review_frames.py <mp4> --kind drama` after; fix a flag once, never block publishing.

## Story so far
- Ep. 1 (Part 119, posts 2026-12-21 12:30): Chloe gets a new phone, Maya got $10. Mom makes Maya drive Chloe and pay the gas. Dad, on the phone with the bank: an account in Maya's name, she can never find out where the money went. Maya has known about the account for two years.
- Ep. 2 (Part 120, posts 2026-12-21 5:30): Grandma opened it for college; $12,000 two years ago, $40 tonight; $900 went to the phone store yesterday. Maya says she is going to the bank; Mom demands her card. Chloe: the phone is not the big problem, Dad borrowed money in Maya's name, first bill Friday. "Borrowed how much?"
- Ep. 3 (Part 122, 2026-12-22 12:30): Dad lost his job in March, took a $9,000 loan in Maya's name, tells Maya Mom thinks the phone came from his bonus. Mom walks in; the bank letter says $19,000. (37.7s)
- Ep. 4 (Part 123, 2026-12-22 5:30): Mom learns, apologises to Maya (she thought Maya was wasting money); Chloe offers back the phone. The bank says Maya can report the unsigned loan by Friday (Dad in trouble) or pay it herself: 'What would you do?' Someone knocks at midnight. (37.2s)
- Ep. 5 (Part 125, 2026-12-23 12:30): Grandma (Dad's mother, new cast `grandma`, voice bf_emma) knocks: the bank told her the college account is empty. Dad: lost it in a business with 'Rick'. Grandma gives Maya Grandpa's key and note, Box 214. Note: there were always TWO accounts. (43.6s)
- Ep. 6 (Part 126, 2026-12-23 5:30): Box 214 holds a letter and $20,000 (new cast `banker` Mr. Reyes). Loan is canceled if whoever signed Maya's name comes forward: Dad confesses; the bank must report it unless Maya signs. She holds the pen. (46.7s)
- Ep. 7 (Part 128, 2026-12-24 12:30 PM ET): Maya signs; banker finds a second forged loan ($6,000) with co-signer Rick Dunn (new cast `rick`, voice am_eric). Chloe saw Rick (orange jacket). He comes to the bank at nine. (36s)
- Ep. 8 (Part 129, 5:30 PM slot): Rick walks in, claims Dad promised the house as backup; deed signed March 3. $30,000 by New Year's or the house is his. Maya remembers Grandpa's letter has a second page. (36s)
- Ep. 9 (Part 131, 2026-12-25 12:30): page two: the house is half Grandma's, the sale needs both signatures; notary on Rick's deed died in February; Rick threatens to blame Maya; Grandma walks in: 'I signed something in March.' (39.5s)
- Ep. 10 (Part 132, 5:30 PM): Grandma's paper was a food-drive donation form; Rick forged her name; banker calls police; Dad and Mom apologise, Chloe gives her savings; a college letter paid in full by an unknown person. (43s) ARC ENDS.
- SECOND STORYLINE "The New Girl" (from Ep. 11, 2026-12-26): cast zoe (narrator), brianna (popular), hale (principal), lee (janitor), lily (Zoe's only friend); sets school, office; sfx bell, locker.
- Ep. 11 (Part 134, 12/26 12:30): Zoe accused of stealing Brianna's bracelet on day one; it is in her locker; janitor Mr. Lee: I saw who put it there, not Brianna. (31.8s)
- Ep. 12 (Part 135, 5:30 PM): it was Lily, forced by Brianna; Brianna brings the principal; Lily presses play on a recording: "Put it in her locker." (31s)
- Ep. 13 (Part 137, 12/27 12:30, 33s): Hale asks Brianna about the recording; she says it is fake; Lily shows the threatening text; Brianna suspended a week; Brianna: my dad runs the school board. Mr. Lee smiles at the door.
- Ep. 14 (Part 138, 5:30 PM, 41s): Hale scared; Mr. Lee takes off his cap: his family built the school; Hale: you own it?; Brianna's dad Greg arrives and says 'Dad?' (Lee is Brianna's grandfather).
- Ep. 15 (Part 140) Greg/Lee; Ep. 16 (Part 141) lunch fund money; Ep. 17 (Part 143, 12/29 12:30, 40s): Lee makes Zoe+Lily secret helpers, Brianna must serve lunch in an apron; a kid yells 'your dad stole our lunch', tray drops; ending = 'help or walk away?'. Ep. 18 (Part 144, 5:30 PM, 42s): Zoe helps Brianna, cafeteria claps, Lee: someone will run this school by kindness, picks one name. ARC ENDS; Ep. 19 = new storyline.
- THIRD STORYLINE "The Goodbye Party" (from Ep. 19, 2026-12-30; written by a cloud stand-in run): cast ava (16, narrator, af_bella, played by maya's pictures), jess (her best friend, af_kore, played by chloe's pictures; so maya and chloe must never appear in this storyline), mom, dad, grandma (Mom's mother here). Sets kitchen, school, living, door.
- Ep. 19 (Part 146, 12/30 12:30): Ava catches Mom's phone at dinner: 'Jess: Don't tell Ava yet.' Mom hides it, Dad knew too. Jess at her locker breaks her promise: the chat is called 'Ava's Goodbye Party'. 'Goodbye? Where am I going?' Clue: note 'MISS YOU AVA' at school.
- Ep. 20 (Part 147, 12/30 5:30 PM): Dad got a job three states away, they leave in two weeks; everyone knew but Ava. Jess and Grandma at the front door; Grandma: Ava can live with me until summer; Mom: we already said no. Ending = choice: stay with Grandma or move? Clue: a key at the door.
- Next (Ep. 21): why Mom said no to Grandma (believable, kind reason), Ava's choice, keep each episode readable alone. Arc about 8-10 episodes.
- (old) Next (Ep. 15): Greg's reaction and what Lee does about Brianna's framing (consequence + kindness for Lily and Zoe); arc ends about Ep.18, then a new storyline. (old note:) payoff of the recording and Brianna's reaction, then a new turn; keep each episode readable alone. Arc about 8-10 episodes.
- (done) Ep. 11 NEW standalone storyline (answer who paid for college only briefly if at all); an Ep.1-style opener that needs no earlier episodes.
- (old plan, done) Ep. 3: answer how much and what it was for (believable, e.g. a loan Dad took to cover lost work), keep Chloe's side open, new cliffhanger before Friday.

## Setup (free, local, no account or credits)
    pip install --break-system-packages kokoro-onnx
    B=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
    curl -sSfL -O $B/kokoro-v1.0.onnx -O $B/voices-v1.0.bin      # ~350 MB, never commit these

## Build
Copy ep01.json to epNN.json, write the new shots, then
    python3 build_drama.py epNN.json /tmp/epNN.mp4
Look at the .preview.png before posting. Shot types: "two" (who + with), "close", "photo" (people, label).
Moods: happy, sad, nervous, angry, shock, smug (phone is always smug). "crack": true cracks an egg.
Also: cam "silhouette" (who stands in a lit doorway); "set": room|park|door|sunrise; "music": tense (default)|soft|off;
"sfx": [["name", seconds]] (negative = before the shot ends): boom, whoosh, pop, shutter, scratch, knock, buzz, sparkle,
heart, riser, sting, gasp, rimshot (after a joke), womp (let-down), ding (Toaster), crack (whoosh, pop, shutter and crack are added automatically). Shot "crack": true spreads a crack (with sound), a number 1-4 keeps it. Prop "ring", sfx "peep" (added 12/16). Also "lead" (silence before
the line), "tear": 1, "title" (replaces the EP. banner), photo "item": "box", "ring" or up to 3 "people". A photo shot may have a spoken line.
Photo items also: "propose", "engraving"; "ring" takes "wearer"; "numbers": true puts 1 2 3 under three people (guess-who).
Shot extras (added 12/13): "set": "barn" (night barn), "prop": "suitcase"|"bread" (+"prop_x"), "walk": true (two-shot: second character walks off, prop follows), "smoke": x (puffs rising).
Characters: egg, brick, phone, sister, goldie, toaster, hen (stranger = unnamed hen); third = Goldie before she was named (Ep. 2 only).
New characters or sets: add them in characters.py / CAST.

# Retired: object soap opera (Ep. 1-23, Parts 82-117, ended 2026-12-20). Old text kept for reference only.

READ engine/drama/STORY_CRAFT.md FIRST (story rules, viral-creator lessons, sound rules). Episodes use "auto": false (only hand-placed sounds).

CHECKS (added 2026-12-14 at the user's request; advice only, see engine/extras/README.md): after writing each new epNN.json, run `python3 engine/extras/hook_check.py --episode engine/drama/epNN.json` and rewrite a flagged opener or cliffhanger once (a vote ending counts as a good cliffhanger). After rendering, run `python3 engine/extras/review_frames.py <episode.mp4> --kind drama` and fix anything it flags once. Never block, delay or skip publishing because of a check; if a check script errors, note it in one log line and continue.

Mama Hen (cast `hen`): Goldie's mom, laid exactly one egg.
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
Also: cam "silhouette" (who stands in a lit doorway); "set": room|park|door|sunrise; "music": tense (default)|soft|off;
"sfx": [["name", seconds]] (negative = before the shot ends): boom, whoosh, pop, shutter, scratch, knock, buzz, sparkle,
heart, riser, sting, gasp, rimshot (after a joke), womp (let-down), ding (Toaster), crack (whoosh, pop, shutter and crack are added automatically). Shot "crack": true spreads a crack (with sound), a number 1-4 keeps it. Prop "ring", sfx "peep" (added 12/16). Also "lead" (silence before
the line), "tear": 1, "title" (replaces the EP. banner), photo "item": "box", "ring" or up to 3 "people". A photo shot may have a spoken line.
Photo items also: "propose", "engraving"; "ring" takes "wearer"; "numbers": true puts 1 2 3 under three people (guess-who).
Shot extras (added 12/13): "set": "barn" (night barn), "prop": "suitcase"|"bread" (+"prop_x"), "walk": true (two-shot: second character walks off, prop follows), "smoke": x (puffs rising).
Characters: egg, brick, phone, sister, goldie, toaster, hen (stranger = unnamed hen); third = Goldie before she was named (Ep. 2 only).
New characters or sets: add them in characters.py / CAST.

## Posting
Caption: `<hook line> Ep. N | Part P #drama #animation #story #fyp`

## Story so far
- Ep. 1 (Part 82, posts 2026-12-09): Egg asks where Brick was. Brick says the wall. Old Phone saw him at the park and has a photo: Brick with Egg's sister.
- Ep. 2 (Part 85, posts 2026-12-10 12:30): Brick says he was buying a ring. Sister: "Is that what he told you?" They were digging in the park: a box with a hatch-day photo of THREE eggs. Knock at the door: "Hi, sis."
- Ep. 3 (Part 87, posts 2026-12-10 5:30): The visitor is Goldie, who rolled off the table on hatch day. Brick says the box had her address and he found her for Egg. The ring is missing; it is hanging on Goldie's bow. Goldie: "Ask Brick who he gave it to FIRST." Brick sweats.
- Ep. 4 (Part 89, posts 2026-12-11 12:30): Brick practised proposing on Old Phone ("I would think about it"). Goldie: he dug the ring out of the dirt. Sister: don't put it on. Engraved inside: PROPERTY OF TOASTER. A ding; Toaster at the door: "Somebody has my ring."
- Ep. 5 (Part 90, posts 2026-12-11 5:30): "Give me my ring or someone gets TOASTED." Guess which sister has it: Sister took it to protect Egg. Egg: "Take ME." Toaster: "Who do you think kept you warm on hatch day?" Egg: "MOM?!"
- Ep. 6 (Part 92, posts 2026-12-12 12:30; rewritten 12/12 for clarity): Egg: "The Toaster says she is my MOM. Prove it!" Toaster: look at your back; a brown spot. Goldie and Sister have one too (three slots, three eggs); Brick's is rust. Phone: a spot proves she kept them warm, not that she is their mother. Toaster: "I did not lay you. I raised you." Egg: where is my real mom? Toaster: a letter in her crumb tray says the ring opens.
- Ep. 7 (Part 93, posts 2026-12-12 5:30, VOTE): The ring opens and holds a tiny note: "Park at sunrise. Or the old farm." Toaster: Mom wrote both, one is real. Phone knows and will not tell. Egg: we go together. Brick asks for snacks. Vote: A: the park at sunrise. B: the old farm.
- Ep. 8 (Part 95, posts 2026-12-13 12:30; vote on Ep. 7 got 0 real answers, so no winner was claimed): at the park at sunrise (Mom's hatch-day box was buried there). Toaster: "If she wants you back, I will let you go." Mom is a CHICKEN (Mama Hen, new character `hen`, `stranger` = same hen before she is named; new set "sunrise", sfx cluck and birds). Toaster is jealous. "Sisters? I only laid ONE egg."
- Ep. 9 (Part 96, posts 2026-12-13 5:30, VOTE): Mama Hen's egg rolled away on hatch day; Goldie rolled off the table (clue from Ep. 3), so Goldie is hers. "Come home to the farm with me." Egg: "We only just found you." Vote: A: the farm with Mom. B: home with my sisters.
- Ep. 10 (Part 98, posts 2026-12-14 12:30; Ep.9 vote got 0 real answers, no winner claimed): Goldie leaves for the farm with a suitcase holding only a photo of her sisters. Egg: then we ALL come. Mama Hen: "Not the toaster." Toaster: "Go on, girls. I will be fine."
- Ep. 11 (Part 99, posts 2026-12-14 5:30, VOTE): Egg: "If Toaster stays, we ALL stay!" Hen: toast burned her old barn. Goldie shows her brown spot; one night, no toasting. In the barn Brick brings bread, a DING, smoke. Vote: A: the Toaster did it. B: Brick did it.
- Ep. 12 (Part 101, posts 2026-12-15 12:30; Ep.11 vote got 0 A/B answers, no winner claimed): Hen throws Toaster out. Egg: Brick gave her the BREAD (he wanted her to make Egg breakfast so she could stay). Hen: the brick sleeps outside; Egg: "We are DONE." Sister takes Brick to her place. Egg: "Not with my SISTER!"
- Ep. 13 (Part 102, posts 2026-12-15 5:30, VOTE): Sister found Brick crying, not stealing him. Brick apologises to Toaster and is forgiven; Egg is hurt. Vote: A: forgive Brick. B: dump him.
- Ep. 14 (Part 104, posts 2026-12-16 12:30; Ep.13 vote: 1 real comment picked A, 0 B): Egg forgives Brick with one rule, no more secrets. Toaster celebrates. Sister spots a suitcase behind Brick; he says it is a secret.
- Ep. 15 (Part 105, posts 2026-12-16 5:30, VOTE): the suitcase is because Hen said bricks sleep outside. Egg will sleep outside with him; Toaster gives Brick her ring; Brick proposes. Vote: A: yes. B: not yet.
- Ep. 16 (Part 107, posts 2026-12-17 12:30; Ep.15 vote got 0 real answers, no winner claimed): Egg says YES, Brick hugs too hard and CRACKS her. Toaster bans the wedding (she cannot lose her girl). Goldie: get some tape. The crack grows and says PEEP.
- Ep. 17 (Part 108, posts 2026-12-17 5:30, VOTE): Mama Hen listens: Egg is HATCHING; one more warm hug and it comes out. Brick says he will never hug her again. Vote: A: he hugs her. B: he stays back.
- Ep. 18 (Part 110, posts 2026-12-18 12:30; Ep.17 vote got 0 real answers, no winner claimed): Brick waves from across the barn, keeping his promise. Egg shivers (a cold egg cracks faster). Brick: "I am a brick." Toaster at setting one warms her; the crack stops growing. Something inside moves and says MAMA. Hen and Toaster: "Which one of us is MAMA?!"
- Ep. 19 (Part 111, posts 2026-12-18 5:30, VOTE): Hen and Toaster both claim it. Both have a sad reason (Hen waited all winter; Toaster stood in a kitchen hoping). Egg: "I am RIGHT HERE." Vote: A: the little voice calls the Hen. B: it calls the Toaster.
- Ep. 20 (Part 113, posts 2026-12-19 12:30; Ep.19 vote: 1 real answer, B = Toaster, so the voice "calls the Toaster"): the voice said TOAST (it is hungry, not calling anyone). Toaster celebrates, Hen is crushed ("I only sit"), Egg: "the sitting was the whole job". Hen walks out. The crack starts to GLOW.
- Ep. 21 (Part 114, posts 2026-12-19 5:30, VOTE): Brick fetches Mama Hen (falls down the hill twice); she brings corn. Toaster asks her to stay: two mamas. Countdown, Egg is coming OUT. Vote: A: a baby chick. B: a tiny toaster.
- Ep. 22 (Part 116, posts 2026-12-20 12:30; Ep.21 vote got 0 real answers, no winner claimed): Egg hatches a BABY CHICK (new character `chick`, eggshell hat, pink bow, voice af_nova). She says TOAST because it is the only word she knows; she wants CORN. Mama, grandma (Hen), "warm lady" (Toaster), "a very good rock" (Brick). She walks out the door to see the world.
- Ep. 23 (Part 117, posts 2026-12-20 5:30, VOTE): Brick finds her at the sunrise. She has no name; the sun will decide. Vote: A: Peep. B: Crumb.
- Next (Ep. 24): follow the winning name (real comments only; if none, pick the stronger story and do not claim a vote). Then a new chapter question.

## NEW LOOK: photo-real rooms, professional characters (Dan's visual standard for ALL video types)
- SUBTITLES (Dan, 2026-12-28: "captions like it's a real drama"): no speech bubbles, name tags or yellow banner in this look. Plain white film subtitles, one short phrase at a time, always in the same place above the app buttons; the engine splits and times them from "say" (or "show"). Write lines as short spoken sentences with normal punctuation: every . ! ? starts a new subtitle, and a long sentence is split near its middle or at a comma. Viewers no longer see a name on screen, so let people call each other by name when someone new appears. The first shot's "title" is shown as a small clean title.

NIGHTLY: nothing extra to do. Same JSON, same commands. This replaces every older note that says the people are "simple 2D cartoon".
STATUS: `LOOK = "new"` near the end of build_drama.py (stories) and at the top of engine/build_survive.py (survival videos) = on; `"classic"` = off.
- A video needs ALL its pictures or it is made in the old look from start to end (a line starting with `note: classic look` says what was missing). It never mixes looks and never stops.
- Characters with their own pictures: zoe, brianna, lily, lee, hale, maya, chloe, mom, dad, grandma, banker, rick.
- NEW CHARACTER: add the usual CAST line. The engine then lends one of the twelve that is not in the episode: kids and teens (`"kid": true` in the extras) get a girl's look, adults go by voice (af/bf = woman, am/bm = man). Choose who plays them with `"rig": "mom"` in the CAST extras, and do so for a whole storyline so they always look the same. Never put a character and the one lending the look in the same episode. There is no boy yet: do not write one in without asking Dan.
- Movement is automatic: gestures follow the words of each phrase (a question opens the hands, "I / sorry / please" brings them to the chest, an angry "you" points), close-ups face the way the person stands in the last `people` shot, and a line with `"tear": 1` runs tears down the cheeks. Punctuation splits a line into phrases, so write it the way it is spoken.
- Rooms: living, kitchen, hallway, bedroom, school, classroom, office, bank, door.
- Time: a 41 second episode took 4 to 7 minutes on Dan's PC (7 = held to two cores). A slower computer can need more than 10, so start the render in the background and wait for it to finish.
- The tiny credit on the last half second is required by the licence of the characters. Do not remove it.
- Survival videos: all objects and all three traps have pictures. A new object or trap has none, so that video uses the old look until Dan adds one.

### Making the art (on Dan's PC only, never in the nightly run)
Blender 5.3. Finished pictures live in `assets/real` and `../survive_art`.
- Characters: `WHO=lee SKIP=1 SCALE=.8 SPP=48 blender -b --disable-autoexec RIG.blend -P art/bl_rig.py -- OUT body:idle swing:open head:happy:0 ...`, then `python art/pack_rig.py OUT assets/real`. RIG = ellie, snow or rain from studio.blender.org (CC BY, not in this repo); assets/rigs.json says who uses which and the sizes. One Blender at a time.
- Rooms: `PH=folder with polyhaven.com models blender -b -P art/bl_rooms.py -- OUT school` (the office: bl_real.py). Layouts come from bl_sets.py.
- Survival art: `PH=... blender -b -P art/bl_survive.py -- OUT [melon ...]`, then `python art/pack_survive.py OUT ../survive_art`.
- Try art from another folder: `REAL=FOLDER LOOK=new python3 build_drama.py story.json out.mp4`.
- Satisfying clips (`"clip": "vase"` or `"key"`): art/bl_clips.py. They show the office. Best on a shot without a line, with "pause" as long as the clip, at most one or two per episode.

The film is made in pieces on up to 4 processor cores, each core drawing and saving its own stretch, then joined (`WORKERS=1` turns that off; the pictures drawn are the same, the compression differs a little). More than 4 was not faster on the PC.
