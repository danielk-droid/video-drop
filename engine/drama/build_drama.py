"""Build a mini-drama episode with free local voices (Kokoro).
usage: python3 build_drama.py episode.json out.mp4   (model files: see README.md)"""
import json, math, os, random, subprocess, sys, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw
from kokoro_onnx import Kokoro
import characters as C
from characters import W, H, FPS, sprite, put, tag, banner, bubble, BG, PINK, RED, SLATE

SR = 24000
CAST = {  # kind, sprite extras, name tag, colour, voice, speed
    "egg":    ("egg",   {},                      "EGG",       PINK,           "af_bella",   1.05),
    "brick":  ("brick", {},                      "BRICK",     RED,            "am_michael", 1.0),
    "phone":  ("phone", {},                      "OLD PHONE", SLATE,          "bm_george",  1.08),
    "sister": ("egg",   {"bow": (60, 140, 235)}, "SISTER",    (50, 110, 200), "af_nicole",  1.05),
}

def spr(who, scale, mood, op=0, crack=0):
    kind, extra = CAST[who][:2]
    kw = dict(extra, mood=mood, op=op)
    if kind == "egg": kw["crack"] = crack
    if kind == "brick" and mood == "nervous": kw["sweat"] = 1
    return sprite(kind, scale, **kw)

def card(shot):
    im = Image.new("RGBA", (900, 1000), (250, 246, 238, 255))
    d = ImageDraw.Draw(im)
    d.rectangle((40, 40, 860, 850), fill=(255, 196, 150))
    d.ellipse((-100, 700, 1000, 1100), fill=(240, 150, 120))
    d.rectangle((0, 850, 900, 1000), fill=(250, 246, 238))
    who = shot["people"]
    xs = [450] if len(who) == 1 else [300, 620]
    for w, x in zip(who, xs):
        put(im, spr(w, .72, "happy"), x, 805, shadow=False)
    d = ImageDraw.Draw(im)
    d.text((450, 920), shot.get("label", "last night  11:47 PM"), font=C.font(54), fill=C.INK, anchor="mm")
    d.rectangle((0, 0, 899, 999), outline=C.INK, width=10)
    return im

def build(spec, out):
    k = Kokoro(os.environ.get("KOKORO_MODEL", "kokoro-v1.0.onnx"), os.environ.get("KOKORO_VOICES", "voices-v1.0.bin"))
    t, shots = 0.0, []
    for s in spec["shots"]:
        s = dict(s, start=t, speech=0.0, audio=None)
        if s.get("say"):
            v, sp = CAST[s["who"]][4:]
            a, sr = k.create(s["say"], voice=v, speed=sp, lang="en-gb" if v.startswith("b") else "en-us")
            assert sr == SR
            nz = np.nonzero(np.abs(a) > .008)[0]
            a = a[max(0, nz[0] - 600): nz[-1] + 1800]
            s["audio"] = a * (.8 / np.abs(a).max())
            s["speech"] = len(a) / SR
        t += s["speech"] + s.get("pause", .2)
        s["end"] = t
        shots.append(s)
    dur = t
    cards = {}

    def frame(t):
        i, s = next(((i, x) for i, x in enumerate(shots) if x["start"] <= t < x["end"]), (len(shots) - 1, shots[-1]))
        cam, who, kk = s["cam"], s.get("who"), t - s["start"]
        mood = s.get("mood", "happy")
        op = 0
        if s["audio"] is not None:
            j = int(kk * SR); seg = s["audio"][max(0, j - 400): j + 400]
            op = int(len(seg) > 0 and np.sqrt(np.mean(seg ** 2)) > .07)
        punch = 1 + .07 * max(0, 1 - kk / .22)
        bob = .01 * math.sin(t * 4.2)
        im = BG.copy()
        tail = 540
        if cam == "photo":
            im.alpha_composite(Image.new("RGBA", (W, H), (10, 4, 18, 170)))
            if i not in cards: cards[i] = card(s)
            z = (.6 + .4 * min(1, kk / .18)) * (1 + .04 * kk)
            c = cards[i].resize((int(900 * z), int(1000 * z)), Image.BILINEAR).rotate(-4, Image.BICUBIC, expand=True)
            im.alpha_composite(c, (int(W / 2 - c.width / 2), int(970 - c.height / 2)))
        elif cam == "two":
            other = s["with"]
            put(im, spr(other, .8, s.get("with_mood", "nervous")), 780, 1400, -bob)
            put(im, spr(who, .9 * punch, mood, op), 300, 1400, bob)
            d = ImageDraw.Draw(im)
            tag(d, CAST[who][2], 300, 1455, CAST[who][3]); tag(d, CAST[other][2], 780, 1455, CAST[other][3])
            tail = 300
        else:  # close
            shake = 14 * max(0, 1 - kk / .8) if mood == "shock" else 0
            crack = min(4, int(kk / .2)) if s.get("crack") else 0
            scale = 1.18 if CAST[who][0] == "phone" else 1.27
            put(im, spr(who, scale * punch, mood, op, crack), 540 + random.uniform(-shake, shake), 1500 + random.uniform(-shake, shake), 0 if shake else bob)
        if s.get("say"):
            text = s.get("show", s["say"])
            words = text.split()
            total, acc, shown = sum(len(w) + 2 for w in words), 0, 0
            for w in words:
                if kk >= acc / total * s["speech"] * .9: shown += 1
                acc += len(w) + 2
            bubble(im, CAST[who][2], CAST[who][3], text, shown, tail, min(1, kk / .15))
        banner(ImageDraw.Draw(im), f"EP. {spec['ep']}", 190, 60, fill=(255, 222, 70))
        return im.convert("RGB")

    n = int(dur * SR) + 1
    voice, music = np.zeros(n), np.zeros(n)
    for s in shots:
        if s["audio"] is not None:
            i = int(s["start"] * SR); voice[i:i + len(s["audio"])] += s["audio"][:n - i]
    def add(at, f, d, g, decay):
        x = np.arange(max(1, int(d * SR))) / SR
        w = (np.sin(math.tau * f * x) + .35 * np.sin(math.tau * 2 * f * x)) * np.exp(-decay * x) * np.minimum(1, x / .01) * np.clip((d - x) / .03, 0, 1)
        i = int(at * SR); music[i:i + len(w)] += g * w[:max(0, n - i)]
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    i, at = 0, 0.0
    while at < dur - 1.5:
        ch = ((57, 60, 64), (53, 57, 60), (50, 53, 57), (52, 56, 59))[(i // 8) % 4]
        add(at, hz(ch[(0, 1, 2, 1)[i % 4]]), .8, .035, 4)
        i += 1; at += .32
    for s in shots:
        if s["cam"] == "photo" or s.get("sting"):
            for m in (0, 3, 6, 12): add(s["start"], hz(56 + m), min(1.4, dur - s["start"]), .09, 2.2)
    a = voice + music
    a *= .9 / np.abs(a).max()
    tmp = tempfile.mkdtemp()
    wav, vid = os.path.join(tmp, "a.wav"), out + ".part.mp4"
    with wave.open(wav, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((a * 32767).astype(np.int16).tobytes())
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
        "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5", "-ar", "48000", "-movflags", "+faststart", vid], stdin=subprocess.PIPE)
    for i in range(int(dur * FPS)):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); assert p.wait() == 0
    os.replace(vid, out)
    sheet = Image.new("RGB", (270 * min(6, len(shots)), 480 * ((len(shots) + 5) // 6)))
    for i, s in enumerate(shots):
        sheet.paste(frame(s["start"] + (s["end"] - s["start"]) * .8).resize((270, 480)), (270 * (i % 6), 480 * (i // 6)))
    sheet.save(out + ".preview.png")
    print(f"{out}: {dur:.1f}s, preview {out}.preview.png")

if __name__ == "__main__":
    build(json.load(open(sys.argv[1])), sys.argv[2])
