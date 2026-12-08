# Mini drama: object soap opera

Cast: Egg (dating Brick), Brick (hiding things), Old Phone (knows everything), Sister (Egg's sister, blue bow).
Each episode follows from the last one, has a new turn about every 8 seconds, ends on a cliffhanger, and is 30-45 s from Ep. 2 on.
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
New characters or sets: add them in characters.py / CAST.

## Posting
Caption: `<hook line> Ep. N | Part P #drama #animation #story #fyp`

## Story so far
- Ep. 1 (Part 82, posts 2026-12-09): Egg asks where Brick was. Brick says the wall. Old Phone saw him at the park and has a photo: Brick with Egg's sister.
