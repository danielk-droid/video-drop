"""Build a mini-drama episode with free local voices (Kokoro).
usage: python3 build_drama.py episode.json out.mp4   (model files: see README.md)"""
import json, math, os, random, subprocess, sys, tempfile, wave
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter
from scipy.signal import butter, lfilter
from scipy.ndimage import uniform_filter1d
from kokoro_onnx import Kokoro
import characters as C
from characters import W, H, FPS, sprite, put, tag, banner, bubble, BG, PINK, RED, SLATE

SR = 24000
CAST = {  # kind, sprite extras, name tag, colour, voice, speed
    "egg":    ("egg",   {},                      "EGG",       PINK,           "af_bella",   1.05),
    "brick":  ("brick", {},                      "BRICK",     RED,            "am_michael", 1.0),
    "phone":  ("phone", {},                      "OLD PHONE", SLATE,          "bm_george",  1.08),
    "sister": ("egg",   {"bow": (60, 140, 235)}, "SISTER",    (50, 110, 200), "af_nicole",  1.12),
    "third":  ("egg",   {"bow": (250, 190, 30)}, "???",       (150, 100, 10), "bf_emma",    0.98),
    "goldie": ("egg",   {"bow": (250, 190, 30)}, "GOLDIE",    (150, 100, 10), "bf_emma",    1.05),
    "stranger": ("hen", {},                     "???",       (150, 40, 50),  "af_sarah",   0.98),
    "hen":    ("hen",   {},                      "MAMA HEN",  (170, 40, 50),  "af_sarah",   0.98),
    "chick":  ("chick", {},                      "BABY",      (200, 140, 10), "af_nova",    1.12),
    "toaster": ("toaster", {},                   "TOASTER",   (180, 80, 20),  "bf_isabella", 0.95),
    # story series "The Other Daughter" (people, added 2026-12-20)
    "maya":   ("person", {},                     "MAYA",      (60, 100, 185), "af_bella",   0.96),
    "chloe":  ("person", {"style": "pigtails", "hair": (214, 150, 60), "shirt": (232, 90, 150)}, "CHLOE", (200, 60, 120), "af_nova", 1.08),
    "mom":    ("person", {"style": "bob", "hair": (60, 34, 30), "shirt": (60, 150, 130)},        "MOM",   (40, 120, 105), "af_sarah", 1.02),
    "dad":    ("person", {"style": "short", "hair": (70, 56, 48), "shirt": (112, 118, 132), "glasses": 1}, "DAD", (90, 92, 110), "am_michael", 0.95),
    # added 2026-12-22 (Ep. 5+)
    "grandma": ("person", {"style": "bob", "hair": (178, 178, 190), "shirt": (150, 90, 170), "glasses": 1}, "GRANDMA", (120, 70, 140), "bf_emma", 0.94),
    "banker": ("person", {"style": "short", "hair": (120, 120, 130), "shirt": (40, 60, 110), "glasses": 1}, "MR. REYES", (40, 60, 110), "am_adam", 0.98),
    # added 2026-12-23 (Ep. 7+)
    "rick": ("person", {"style": "short", "hair": (200, 150, 60), "shirt": (230, 120, 30)}, "RICK", (200, 100, 20), "am_eric", 1.0),
    # added 2026-12-25 (second storyline "The New Girl", Ep. 11+)
    "zoe": ("person", {"style": "ponytail", "hair": (92, 52, 30), "shirt": (70, 150, 120)}, "ZOE", (50, 130, 100), "af_heart", 0.98),
    "brianna": ("person", {"style": "bob", "hair": (230, 190, 90), "shirt": (235, 90, 150)}, "BRIANNA", (200, 60, 130), "af_jessica", 1.02),
    "hale": ("person", {"style": "bob", "hair": (90, 90, 100), "shirt": (110, 70, 150), "glasses": 1}, "MS. HALE", (100, 60, 140), "bf_emma", 0.96),
    "lee": ("person", {"style": "short", "hair": (130, 130, 135), "shirt": (60, 110, 170), "glasses": 1}, "MR. LEE", (50, 100, 160), "am_michael", 0.93),
    "lily": ("person", {"style": "pigtails", "hair": (60, 40, 30), "shirt": (240, 170, 50)}, "LILY", (200, 130, 20), "af_nova", 1.04),
    # added 2026-12-29 (third storyline "The Goodbye Party", Ep. 19+); played by maya's and chloe's pictures for the whole storyline
    "ava": ("person", {"style": "long", "hair": (70, 44, 30), "shirt": (90, 120, 200), "kid": True, "rig": "maya"}, "AVA", (60, 90, 180), "af_bella", 0.98),
    "jess": ("person", {"style": "curls", "hair": (40, 28, 22), "shirt": (220, 120, 60), "kid": True, "rig": "chloe"}, "JESS", (190, 100, 40), "af_kore", 1.02),
}

def spr(who, scale, mood, op=0, crack=0, blink=0, tear=0, hold=None):
    kind, extra = CAST[who][:2]
    kw = dict(extra, mood=mood, op=op)
    if kind == "person" and hold: kw["hold"] = hold
    if kind == "egg": kw.update(crack=crack, tear=tear)
    if kind != "phone": kw["blink"] = blink
    if kind == "brick" and mood == "nervous": kw["sweat"] = 1
    return sprite(kind, scale, **kw)

def crack_of(shot, kk):
    """true: the crack spreads during the shot (with sound); a number: already cracked to that stage"""
    c = shot.get("crack", 0)
    return min(4, int(kk / .15)) if c is True else int(c)

def card(shot):
    im = Image.new("RGBA", (900, 1000), (250, 246, 238, 255))
    d = ImageDraw.Draw(im)
    d.rectangle((40, 40, 860, 850), fill=(255, 196, 150))
    d.ellipse((-100, 700, 1000, 1100), fill=(240, 150, 120))
    d.rectangle((0, 850, 900, 1000), fill=(250, 246, 238))
    who = shot.get("people", [])
    item = shot.get("item")
    if item == "tendollar":             # a birthday card with a ten dollar bill
        d.rectangle((40, 40, 860, 850), fill=(120, 170, 215))
        d.rounded_rectangle((180, 120, 720, 800), 24, fill=(255, 250, 238), outline=C.INK, width=9)
        d.text((450, 220), "Happy Birthday", font=C.font(62), fill=(200, 60, 120), anchor="mm")
        d.text((450, 310), "Maya", font=C.font(62), fill=C.INK, anchor="mm")
        d.rounded_rectangle((235, 420, 665, 640), 16, fill=(170, 215, 160), outline=C.INK, width=8)
        d.text((450, 530), "$10", font=C.font(120), fill=(30, 110, 60), anchor="mm")
        d.text((450, 725), "- Mom & Dad", font=C.font(44), fill=C.INK, anchor="mm")
    if item == "statement":             # a bank screen; rows: [text, amount]
        d.rectangle((40, 40, 860, 850), fill=(28, 44, 78))
        d.rounded_rectangle((110, 90, 790, 810), 40, fill=(246, 248, 252), outline=C.INK, width=10)
        d.text((450, 170), "FIRST TOWN BANK", font=C.font(48), fill=(40, 70, 130), anchor="mm")
        d.text((450, 250), "Account: MAYA", font=C.font(62), fill=C.INK, anchor="mm")
        for k, (left, right) in enumerate(shot.get("rows", [])):
            y = 370 + k * 120
            d.line((150, y - 55, 750, y - 55), fill=(200, 206, 220), width=5)
            d.text((160, y), left, font=C.font(44), fill=C.INK, anchor="lm")
            d.text((740, y), right, font=C.font(56), fill=(190, 40, 50) if right.startswith("-") else (30, 120, 70), anchor="rm")
    if shot.get("item") == "box":       # night, a dug hole and an old tin box
        d.rectangle((40, 40, 860, 850), fill=(24, 30, 66))
        d.ellipse((650, 90, 770, 210), fill=(255, 236, 170))
        d.rectangle((40, 560, 860, 850), fill=(70, 46, 38))
        d.ellipse((170, 560, 730, 800), fill=(30, 18, 16))
        for x, r in ((140, 80), (215, 55), (760, 95)):
            d.ellipse((x - r, 600 - r // 2, x + r, 600 + r // 2), fill=(110, 74, 54))
        d.rounded_rectangle((290, 520, 610, 720), 22, fill=(176, 150, 96), outline=C.INK, width=9)
        d.rounded_rectangle((290, 500, 610, 570), 22, fill=(206, 182, 122), outline=C.INK, width=9)
        d.rounded_rectangle((425, 550, 475, 615), 10, fill=(240, 205, 80), outline=C.INK, width=6)
        d.line((120, 260, 330, 590), fill=(150, 105, 60), width=24)
        d.polygon((300, 540, 360, 560, 375, 650, 320, 640), fill=(150, 156, 170), outline=C.INK)
    if shot.get("item") == "ring":      # close-up: a ring hanging from the yellow bow
        d.rectangle((40, 40, 860, 850), fill=(58, 30, 90))
        put(im, spr(shot.get("wearer", "goldie"), 1.45, "smug"), 450, 1080, shadow=False)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 850, 900, 1000), fill=(250, 246, 238))
        d.ellipse((505, 225, 665, 385), outline=C.INK, width=36)
        d.ellipse((512, 232, 658, 378), outline=(255, 205, 50), width=22)
        d.polygon((585, 150, 645, 205, 585, 270, 525, 205), fill=(190, 240, 255), outline=C.INK)
        d.line((525, 205, 645, 205), fill=C.INK, width=5)
        for x, y, r in ((690, 150, 40), (480, 330, 28), (700, 340, 22)):
            d.polygon((x, y - r, x + r // 4, y - r // 4, x + r, y, x + r // 4, y + r // 4, x, y + r, x - r // 4, y + r // 4, x - r, y, x - r // 4, y - r // 4), fill=(255, 255, 255))
    if shot.get("item") == "propose":   # night: Brick holds a ring up to Old Phone
        d.rectangle((40, 40, 860, 850), fill=(36, 24, 74))
        d.ellipse((120, 90, 220, 190), fill=(255, 236, 170))
        d.rectangle((40, 690, 860, 850), fill=(40, 90, 60))
        put(im, spr("brick", .66, "nervous"), 255, 835, shadow=False)
        put(im, spr("phone", .72, "smug"), 665, 835, shadow=False)
        d = ImageDraw.Draw(im)
        d.ellipse((398, 470, 502, 574), outline=C.INK, width=28)
        d.ellipse((404, 476, 496, 568), outline=(255, 205, 50), width=16)
        d.polygon((450, 410, 490, 448, 450, 490, 410, 448), fill=(190, 240, 255), outline=C.INK)
        for x, y, r in ((330, 230, 34), (480, 150, 50), (620, 250, 28)):
            d.ellipse((x - r, y - r, x, y), fill=(255, 90, 130)); d.ellipse((x, y - r, x + r, y), fill=(255, 90, 130))
            d.polygon((x - r, y - r // 2, x + r, y - r // 2, x, y + r), fill=(255, 90, 130))
    if shot.get("item") == "engraving":  # huge ring with words cut into the band
        d.rectangle((40, 40, 860, 850), fill=(24, 18, 44))
        d.ellipse((90, 150, 810, 830), outline=C.INK, width=190)
        d.ellipse((102, 162, 798, 818), outline=(255, 205, 50), width=166)
        d.polygon((450, 55, 545, 140, 450, 225, 355, 140), fill=(190, 240, 255), outline=C.INK)
        d.rounded_rectangle((130, 385, 770, 600), 30, fill=(255, 224, 110), outline=C.INK, width=8)
        d.text((450, 445), "PROPERTY OF", font=C.font(62), fill=C.INK, anchor="mm")
        d.text((450, 535), "TOASTER", font=C.font(100), fill=(180, 60, 20), anchor="mm")
    if item in ("tendollar", "statement"):
        d.text((450, 920), shot.get("label", ""), font=C.font(54), fill=C.INK, anchor="mm")
        d.rectangle((0, 0, 899, 999), outline=C.INK, width=10)
        return im
    xs = {0: [], 1: [450], 2: [300, 620], 3: [210, 450, 690]}[len(who)]
    for w, x in zip(who, xs):
        put(im, spr(w, .72 if len(who) < 3 else .55, "happy"), x, 805 if len(who) < 3 else 780, shadow=False)
    d = ImageDraw.Draw(im)
    if shot.get("numbers"):             # a big 1 2 3 right under the faces, for guess-who shots
        for k, x in enumerate(xs): d.text((x, 920), str(k + 1), font=C.font(90), fill=C.INK, anchor="mm")
    else:
        d.text((450, 920), shot.get("label", "last night  11:47 PM"), font=C.font(54), fill=C.INK, anchor="mm")
    d.rectangle((0, 0, 899, 999), outline=C.INK, width=10)
    return im

def park():
    y = np.linspace(0, 1, H)[:, None]
    arr = (np.array([12, 18, 48]) * (1 - y[..., None]) + np.array([46, 70, 104]) * y[..., None]).repeat(W, 1)
    im = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
    d, r = ImageDraw.Draw(im), random.Random(7)
    for _ in range(90):
        x, yy, s = r.randint(0, W), r.randint(0, 900), r.choice((3, 4, 6))
        d.ellipse((x, yy, x + s, yy + s), fill=(235, 238, 255))
    d.ellipse((760, 230, 950, 420), fill=(255, 240, 180))
    for x in (60, 330, 1030):
        d.rectangle((x - 22, 1050, x + 22, 1420), fill=(30, 24, 30))
        for dx, dy, rr in ((0, 960, 150), (-100, 1050, 105), (100, 1050, 105)):
            d.ellipse((x + dx - rr, dy - rr, x + dx + rr, dy + rr), fill=(18, 44, 46))
    d.rectangle((0, 1400, W, H), fill=(28, 70, 48))
    for x in range(0, W, 38):
        d.polygon((x, 1402, x + 19, 1360 - r.randint(0, 22), x + 38, 1402), fill=(40, 96, 62))
    return im

def door():
    im = Image.new("RGBA", (W, H), (22, 14, 30, 255))
    d = ImageDraw.Draw(im)
    d.rectangle((250, 560, 830, 1410), fill=(255, 214, 140), outline=(120, 80, 60), width=34)
    d.polygon((250, 1410, 830, 1410, 1010, H, 70, H), fill=(96, 66, 52))
    return im

def sunrise():                              # the same park as the sun comes up
    y = np.linspace(0, 1, H)[:, None]
    arr = (np.array([88, 72, 150]) * (1 - y[..., None]) + np.array([255, 168, 104]) * y[..., None]).repeat(W, 1)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    d, r = ImageDraw.Draw(im), random.Random(7)
    d.ellipse((330, 830, 750, 1250), fill=(255, 226, 130))
    for x, yy in ((160, 760), (840, 640), (520, 560)):                        # clouds
        for dx, dy, rr in ((0, 0, 70), (80, 14, 55), (-78, 18, 50)):
            d.ellipse((x + dx - rr, yy + dy - rr * .7, x + dx + rr, yy + dy + rr * .7), fill=(255, 190, 170))
    for x in (40, 1040):
        d.rectangle((x - 22, 1050, x + 22, 1420), fill=(74, 44, 52))
        for dx, dy, rr in ((0, 960, 150), (-100, 1050, 105), (100, 1050, 105)):
            d.ellipse((x + dx - rr, dy - rr, x + dx + rr, dy + rr), fill=(70, 92, 80))
    d.rectangle((0, 1400, W, H), fill=(96, 138, 72))
    for x in range(0, W, 38):
        d.polygon((x, 1402, x + 19, 1360 - r.randint(0, 22), x + 38, 1402), fill=(128, 170, 80))
    return im

def barn():                                 # inside Mama Hen's barn at night
    im = Image.new("RGBA", (W, H), (96, 38, 40, 255))
    d, r = ImageDraw.Draw(im), random.Random(5)
    for x in range(0, W, 120):
        d.line((x, 0, x, 1400), fill=(62, 22, 28), width=10)
    d.ellipse((380, 560, 700, 880), fill=(24, 30, 66), outline=(230, 205, 160), width=22)
    d.ellipse((530, 610, 620, 700), fill=(255, 236, 170))
    d.line((540, 570, 540, 870), fill=(230, 205, 160), width=12); d.line((390, 720, 690, 720), fill=(230, 205, 160), width=12)
    for y in (980, 1010):
        d.line((0, y, W, y), fill=(132, 66, 52), width=14)
    d.rectangle((0, 1400, W, H), fill=(178, 132, 50))
    for _ in range(520):                    # straw
        x, y = r.randint(0, W), r.randint(1375, H)
        d.line((x, y, x + r.randint(-55, 55), y - r.randint(4, 30)), fill=r.choice(((230, 190, 80), (210, 165, 60), (246, 212, 112))), width=6)
    return im

def prop(name):
    """hand-drawn object on the floor, returned with its bottom centre at the bottom centre of the image"""
    im = Image.new("RGBA", (300, 280), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if name == "suitcase":
        d.rounded_rectangle((105, 40, 195, 110), 22, outline=C.INK, width=16)
        d.rounded_rectangle((35, 85, 265, 265), 30, fill=(150, 92, 52), outline=C.INK, width=10)
        for x in (90, 195): d.rectangle((x, 90, x + 24, 260), fill=(222, 178, 96), outline=C.INK, width=5)
        d.ellipse((128, 135, 178, 185), fill=(250, 240, 224), outline=C.INK, width=5)
        d.polygon((140, 160, 168, 150, 162, 172), fill=(222, 48, 52))
    elif name == "bread":
        d.rounded_rectangle((60, 110, 240, 265), 26, fill=(238, 196, 126), outline=(150, 92, 40), width=18)
        d.ellipse((50, 65, 160, 165), fill=(238, 196, 126), outline=(150, 92, 40), width=18)
        d.ellipse((140, 65, 250, 165), fill=(238, 196, 126), outline=(150, 92, 40), width=18)
        d.rectangle((72, 120, 228, 200), fill=(238, 196, 126))
    elif name == "ring":
        d.ellipse((75, 105, 225, 265), outline=C.INK, width=38)
        d.ellipse((82, 112, 218, 258), outline=(255, 205, 50), width=24)
        d.polygon((150, 40, 205, 92, 150, 148, 95, 92), fill=(190, 240, 255), outline=C.INK)
    else:
        raise SystemExit("unknown prop " + name)
    return im

def home(kind):
    """living room, kitchen, hallway at night, bedroom at night (story series)"""
    wall, floor = {"living": ((236, 196, 150), (150, 100, 70)), "kitchen": ((180, 216, 210), (168, 128, 92)),
                   "hallway": ((50, 46, 82), (40, 30, 40)), "bedroom": ((70, 72, 128), (72, 52, 62)),
                   "school": ((196, 214, 232), (178, 168, 150)), "office": ((226, 210, 178), (120, 90, 70))}[kind]
    im = Image.new("RGBA", (W, H), wall + (255,))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 1400, W, H), fill=floor)
    d.rectangle((0, 1390, W, 1420), fill=C.INK)
    if kind == "living":
        d.rounded_rectangle((90, 1060, 990, 1330), 60, fill=(172, 82, 70), outline=C.INK, width=10)
        d.rounded_rectangle((60, 1240, 1020, 1400), 40, fill=(196, 98, 82), outline=C.INK, width=10)
        d.rounded_rectangle((110, 760, 330, 920), 12, fill=(250, 240, 220), outline=C.INK, width=9)
        d.ellipse((190, 800, 250, 860), fill=(255, 190, 80))
        for x, col in ((820, (255, 100, 120)), (900, (90, 170, 255)), (975, (255, 205, 60))):    # birthday balloons
            d.line((x, 800, 905, 1080), fill=C.INK, width=4)
            d.ellipse((x - 55, 670, x + 55, 810), fill=col, outline=C.INK, width=7)
    elif kind == "kitchen":
        for x in range(0, W, 270):
            d.rounded_rectangle((x + 15, 620, x + 255, 900), 14, fill=(244, 228, 196), outline=C.INK, width=8)
            d.ellipse((x + 205, 840, x + 230, 865), fill=C.INK)
        d.rectangle((0, 1180, W, 1400), fill=(232, 214, 180), outline=C.INK, width=8)
    elif kind == "school":                      # lockers along the wall
        for x in range(0, W, 180):
            d.rectangle((x + 8, 560, x + 172, 1380), fill=(70, 120, 190) if (x // 180) % 2 else (86, 140, 205), outline=C.INK, width=8)
            for y in (640, 700): d.line((x + 40, y, x + 140, y), fill=C.INK, width=6)
            d.rounded_rectangle((x + 118, 960, x + 142, 1010), 6, fill=(230, 230, 235), outline=C.INK, width=4)
    elif kind == "office":                      # principal's office: window, diploma, desk
        d.rectangle((90, 560, 420, 900), fill=(170, 220, 250), outline=C.INK, width=10); d.line((255, 560, 255, 900), fill=C.INK, width=8)
        d.rectangle((640, 640, 960, 820), fill=(250, 244, 226), outline=C.INK, width=9)
        d.rounded_rectangle((60, 1250, 1020, 1400), 20, fill=(140, 96, 64), outline=C.INK, width=10)
    else:
        d.rectangle((700, 640, 980, 1400), fill=(255, 214, 140) if kind == "hallway" else (20, 24, 62), outline=C.INK, width=14)
        if kind == "hallway":                  # door left half open, light inside
            d.polygon((700, 640, 870, 700, 870, 1350, 700, 1400), fill=(96, 66, 72), outline=C.INK)
        else:
            d.line((840, 640, 840, 1400), fill=(235, 220, 200), width=12); d.ellipse((860, 700, 940, 780), fill=(255, 236, 170))
            d.rounded_rectangle((60, 1200, 520, 1400), 40, fill=(120, 90, 160), outline=C.INK, width=10)
    return im

SETS = {"living": home("living"), "kitchen": home("kitchen"), "hallway": home("hallway"), "bedroom": home("bedroom"), "school": home("school"), "office": home("office"), "room": BG, "park": park(), "door": door(), "sunrise": sunrise(), "barn": barn()}
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = np.clip(1.1 - .5 * (((_xx - W / 2) / (W * .72)) ** 2 + ((_yy - 1000) / (H * .6)) ** 2), .4, 1.04)[..., None]

# ---------- sound (all synthesised, free) ----------
rs = np.random.RandomState(3)

def tone(f, d, decay=0.0, harm=0.3):
    x = np.arange(int(d * SR)) / SR
    return (np.sin(math.tau * f * x) + harm * np.sin(math.tau * 2 * f * x)) * np.exp(-decay * x) * np.minimum(1, x / .006) * np.clip((d - x) / .02, 0, 1)

def noise(d, lo, hi):
    n = int(d * SR)
    b, a = butter(2, [lo / (SR / 2), hi / (SR / 2)], "band")
    y = lfilter(b, a, rs.randn(n))
    return y / (np.abs(y).max() + 1e-9)

def mix(buf, at, sig, g=1.0):
    i = max(0, int(at * SR)); m = min(len(sig), len(buf) - i)
    if m > 0: buf[i:i + m] += sig[:m] * g

SFX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sfx")

def sample(name):
    """real recorded clip engine/drama/sfx/<name>.wav (mono or stereo, any rate) overrides the synthesized sound"""
    p = os.path.join(SFX_DIR, name + ".wav")
    if not os.path.exists(p): return None
    from scipy.io import wavfile
    from scipy.signal import resample_poly
    sr, d = wavfile.read(p); d = d.astype(np.float32)
    if d.ndim > 1: d = d.mean(1)
    d /= max(1.0, float(np.abs(d).max()))
    if sr != SR: g = math.gcd(int(sr), SR); d = resample_poly(d, SR // g, int(sr) // g)
    return d * .8

def sfx(name):
    smp = sample(name)
    if smp is not None: return smp
    z = np.zeros(int(2.2 * SR))
    x = lambda d: np.arange(int(d * SR)) / SR
    if name == "bonk":                          # wooden-hollow head bonk
        t = x(.35); mix(z, 0, np.sin(math.tau * np.cumsum(260 * np.exp(-t * 9) + 90) / SR) * np.exp(-t * 11), .9)
        mix(z, 0, noise(.04, 800, 3500) * np.exp(-x(.04) * 90), .4)
    elif name == "boing":                       # springy wobble
        t = x(.7); mix(z, 0, np.sin(math.tau * np.cumsum(180 + 140 * np.sin(math.tau * 11 * t) * np.exp(-t * 4) + 60 * np.exp(-t * 3)) / SR) * np.exp(-t * 4), .5)
    elif name == "thud":
        t = x(.4); mix(z, 0, np.sin(math.tau * np.cumsum(90 * np.exp(-t * 7) + 40) / SR) * np.exp(-t * 9), .95)
        mix(z, 0, noise(.12, 80, 900) * np.exp(-x(.12) * 40), .35)
    elif name == "slide_up":                    # slide whistle up (surprise)
        t = x(.45); mix(z, 0, np.sin(math.tau * np.cumsum(500 + 1700 * (t / .45) ** 1.5) / SR) * np.minimum(1, t / .02) * np.clip((.45 - t) / .05, 0, 1), .22)
    elif name == "slide_down":                  # slide whistle down (let-down, lighter than womp)
        t = x(.6); mix(z, 0, np.sin(math.tau * np.cumsum(2000 - 1600 * (t / .6) ** .8) / SR) * np.minimum(1, t / .02) * np.clip((.6 - t) / .08, 0, 1), .22)
    elif name == "squeak":
        t = x(.18); mix(z, 0, np.sin(math.tau * np.cumsum(1800 + 900 * t / .18) / SR) * np.exp(-t * 10), .25)
    elif name == "clunk":                       # toaster lever down
        mix(z, 0, tone(110, .18, 22, .6), .8); mix(z, .02, noise(.05, 500, 4000) * np.exp(-x(.05) * 70), .5)
        mix(z, .11, tone(70, .2, 18), .6)
    elif name == "spring":                      # toast popping up: clack then boing
        mix(z, 0, noise(.03, 1500, 7000) * np.exp(-x(.03) * 120), .6)
        t = x(.5); mix(z, .02, np.sin(math.tau * np.cumsum(300 + 120 * np.sin(math.tau * 16 * t) * np.exp(-t * 7)) / SR) * np.exp(-t * 7), .35)
    elif name == "tick":
        mix(z, 0, noise(.02, 2500, 8000) * np.exp(-x(.02) * 160), .5)
    elif name == "whoosh":
        t = x(.28); mix(z, 0, noise(.28, 400, 5000) * np.sin(math.pi * t / .28) ** 3, .22)
    elif name == "pop":
        t = x(.09); mix(z, 0, np.sin(math.tau * np.cumsum(500 + 5000 * t) / SR) * np.exp(-t * 45), .22)
    elif name == "boom":
        t = x(1.3); mix(z, 0, np.sin(math.tau * np.cumsum(42 + 90 * np.exp(-t * 18)) / SR) * np.exp(-t * 3.2), .85)
        mix(z, 0, noise(.35, 60, 2500) * np.exp(-x(.35) * 14), .4)
    elif name == "shutter":
        for at in (0, .09): mix(z, at, noise(.045, 1500, 9000) * np.exp(-x(.045) * 90), .55)
    elif name == "scratch":
        t = x(.5); mix(z, 0, noise(.5, 500, 4000) * (.5 + .5 * np.sin(math.tau * (28 - 30 * t) * t)) * np.exp(-t * 3), .55)
    elif name == "knock":
        for at in (0, .26, .52):
            mix(z, at, tone(130, .16, 30, .7), .8); mix(z, at, noise(.05, 300, 2500) * np.exp(-x(.05) * 80), .5)
    elif name == "buzz":
        for at in (0, .22): mix(z, at, np.sign(np.sin(math.tau * 155 * x(.14))) * .5 + noise(.14, 100, 600) * .3, .22)
    elif name == "sparkle":
        for k, f in enumerate((1318, 1568, 1976, 2637, 3136)): mix(z, k * .07, tone(f, .6, 7, .15), .13)
    elif name == "heart":
        for at in (0, .22, .85, 1.07): mix(z, at, tone(55, .2, 20), .9)
    elif name == "riser":
        t = x(1.2); mix(z, 0, (noise(1.2, 800, 7000) * .5 + np.sin(math.tau * np.cumsum(200 + 700 * (t / 1.2) ** 2) / SR) * .4) * (t / 1.2) ** 2, .34)
    elif name == "sting":
        for f in (207.7, 246.9, 293.7, 415.3): mix(z, 0, tone(f, 1.6, 2.0, .6), .13)
    elif name == "gasp":
        t = x(.45); mix(z, 0, noise(.45, 700, 3500) * (t / .45) ** 2 * np.clip((.45 - t) / .05, 0, 1), .3)
    elif name == "rimshot":                    # ba-dum-tss after a joke
        mix(z, 0, tone(190, .14, 28, .5), .55); mix(z, .15, tone(135, .16, 24, .5), .6)
        mix(z, .36, noise(.8, 3500, 11000) * np.exp(-x(.8) * 5.5), .35)
    elif name == "womp":                       # sad trombone
        for k, (f, d) in enumerate(((233, .22), (220, .22), (196, .7))):
            t = x(d); ph = math.tau * np.cumsum(f * (1 + .02 * np.sin(math.tau * 6 * t) * (k == 2))) / SR
            mix(z, k * .24, (np.sin(ph) + .5 * np.sin(2 * ph) + .33 * np.sin(3 * ph)) * np.minimum(1, t / .03) * np.clip((d - t) / .08, 0, 1), .16)
    elif name == "ding":                       # toaster lever pop and bell
        mix(z, 0, noise(.06, 200, 2500) * np.exp(-x(.06) * 60), .6)
        for f, g in ((2093, .3), (4186, .1), (5600, .06)): mix(z, .07, tone(f, 1.5, 3.2, 0), g)
    elif name == "cluck":                      # two short clucks and a squawk
        for at, f0, d_ in ((0, 520, .09), (.14, 500, .09), (.3, 700, .24)):
            t = x(d_); ph = math.tau * np.cumsum(f0 * (1 + .35 * np.sin(math.pi * t / d_))) / SR
            mix(z, at, (np.sin(ph) + .6 * np.sin(2 * ph) + .4 * np.sin(3 * ph)) * np.minimum(1, t / .008) * np.clip((d_ - t) / .03, 0, 1), .2)
    elif name == "birds":                      # morning chirps
        for k, at in enumerate((0, .16, .55, .7, .84)):
            t = x(.11); mix(z, at, np.sin(math.tau * np.cumsum(3200 + 900 * np.sin(math.pi * t / .11) + 120 * (k % 3)) / SR) * np.sin(math.pi * t / .11) ** 2, .14)
    elif name == "peep":                       # a tiny chick voice from inside
        for at in (0, .28):
            t = x(.16); mix(z, at, np.sin(math.tau * np.cumsum(2300 + 1100 * np.sin(math.pi * t / .16)) / SR) * np.sin(math.pi * t / .16) ** 2, .3)
    elif name == "paper":                      # a card or envelope opening
        for at in (0, .12, .2): mix(z, at, noise(.09, 2000, 9000) * np.exp(-x(.09) * 40), .22)
    elif name == "tv":                         # muffled TV chatter
        t = x(1.6); mix(z, 0, noise(1.6, 250, 1400) * (.55 + .45 * np.sin(math.tau * 5.3 * t) * np.sin(math.tau * 1.7 * t)) * np.minimum(1, t / .1) * np.clip((1.6 - t) / .3, 0, 1), .09)
    elif name == "vibrate":                    # a phone buzzing on a table
        for at in (0, .55): mix(z, at, np.sin(math.tau * 170 * x(.35)) * (.6 + .4 * np.sign(np.sin(math.tau * 32 * x(.35)))) * np.minimum(1, x(.35) / .02), .2)
    elif name == "clink":                      # a fork dropped on a plate
        for at, g in ((0, .28), (.13, .18), (.22, .1)):
            for f in (2900, 4350, 6100): mix(z, at, tone(f, .35, 14, 0), g / 2)
    elif name == "creak":                      # a door or floorboard
        t = x(.7); ph = math.tau * np.cumsum(230 + 190 * t + 30 * np.sin(math.tau * 9 * t)) / SR
        mix(z, 0, np.sign(np.sin(ph)) * (.5 + .5 * np.sin(math.tau * 23 * t)) * np.sin(math.pi * t / .7), .07)
    elif name == "bell":                       # school bell
        for at in (0, .09, .18, .27, .36, .45): mix(z, at, np.sign(np.sin(math.tau * 2200 * x(.08))) * .25 + tone(3300, .08, 30, 0), .2)
    elif name == "locker":                     # metal locker door clang
        for f in (310, 523, 1170): mix(z, 0, tone(f, .5, 9, 0), .3)
        mix(z, 0, noise(.04, 600, 5000) * np.exp(-x(.04) * 90), .6)
    elif name == "crack":
        for at in sorted(rs.rand(14) * .45): mix(z, at, noise(.025, 1800, 9000) * np.exp(-x(.025) * 150), .55)
    else:
        raise SystemExit("unknown sfx " + name)
    return z

def score(shots, dur, n):
    """music bed per shot: tense (plucks + low drone), soft (warm chords), off (silence before a reveal)"""
    music = np.zeros(n)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    at, i = 0.0, 0
    while at < dur - .3:
        s = next(s for s in shots if s["start"] <= at < s["end"])
        mood = s.get("music", "tense")
        if mood == "tense":
            ch = ((45, 57, 60, 64), (41, 53, 57, 60), (38, 50, 53, 57), (40, 52, 56, 59))[(i // 8) % 4]
            mix(music, at, tone(hz(ch[1 + (0, 1, 2, 1)[i % 4]]), .5, 7), .5)
            if i % 4 == 0: mix(music, at, tone(hz(ch[0]), 1.2, 2.2, .5), .9)
        elif mood == "soft" and i % 4 == 0:
            for m in (60, 64, 67, 72): mix(music, at + (m - 60) * .012, tone(hz(m), 1.5, 1.8, .12), .32)
        i += 1; at += .3
    return music * .075

def voices(spec):
    """speak every line; returns the shots with timing and audio"""
    k = Kokoro(os.environ.get("KOKORO_MODEL", "kokoro-v1.0.onnx"), os.environ.get("KOKORO_VOICES", "voices-v1.0.bin"))
    t, shots = 0.0, []
    for s in spec["shots"]:
        s = dict(s, start=t, speech=0.0, audio=None, lead=s.get("lead", 0.0))
        if s.get("say"):
            v, sp = CAST[s["who"]][4:]
            a, sr = k.create(s["say"], voice=v, speed=sp, lang="en-gb" if v.startswith("b") else "en-us")
            assert sr == SR
            nz = np.nonzero(np.abs(a) > .008)[0]
            a = a[max(0, nz[0] - 600): nz[-1] + 1800]
            s["audio"] = a * (.85 * s.get("vol", 1.0) / np.abs(a).max())
            s["speech"] = len(a) / SR
        t += s["lead"] + s["speech"] + s.get("pause", .2)
        s["end"] = t
        shots.append(s)
    return shots

def build(spec, out):
    shots = voices(spec)
    dur = shots[-1]["end"]
    cards = {}
    r = random.Random(11)
    dots = [(r.uniform(0, W), r.uniform(0, H), r.uniform(3, 9), r.uniform(20, 70)) for _ in range(26)]

    def frame(t):
        i, s = next(((i, x) for i, x in enumerate(shots) if x["start"] <= t < x["end"]), (len(shots) - 1, shots[-1]))
        cam, who, kk = s["cam"], s.get("who"), t - s["start"]
        mood = s.get("mood", "happy")
        sk = kk - s["lead"]                       # time since the line began
        amp = 0.0
        if s["audio"] is not None and sk >= 0:
            j = int(sk * SR); seg = s["audio"][max(0, j - 500): j + 500]
            amp = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
        op = int(amp > .07)
        talk = -min(.05, amp * .16)               # stretch up on loud syllables
        blink = int((t + i * .7) % 2.9 < .12)
        bob = .01 * math.sin(t * 4.2)
        hop = -60 * abs(math.sin(math.pi * min(1, kk / .3))) if kk < .3 else 0
        im = SETS[s.get("set", "room")].copy()
        tail = 540
        if cam == "photo":
            im = im.filter(ImageFilter.GaussianBlur(10))
            im.alpha_composite(Image.new("RGBA", (W, H), (10, 4, 18, 170)))
            if i not in cards: cards[i] = card(s)
            z = (1.5 - .5 * min(1, kk / .16)) * (1 + .035 * kk) * .96
            c = cards[i].resize((int(900 * z), int(1000 * z)), Image.BICUBIC).rotate(-4 + 1.2 * kk, Image.BICUBIC, expand=True)
            low = s.get("item") in ("tendollar", "statement")     # keep bank/card text clear of the bubble
            if low: c = c.resize((int(c.width * .88), int(c.height * .88)), Image.BICUBIC)
            im.alpha_composite(c, (int(W / 2 - c.width / 2), int((1300 if low else 1030) - c.height / 2)))
        elif cam == "scene":                      # several people in a room; "who" is the speaker
            nb = 0
            for p_ in s["people"]:
                name, x, scale, md = p_[:4]
                hold = p_[4] if len(p_) > 4 else None
                me = name == who
                nb += 1
                put(im, spr(name, scale, mood if me else md, op if me else 0, blink=int((t + nb * .9) % 3.1 < .12), hold=hold),
                    x, 1420 + (hop if me else 0), (bob + talk) if me else -bob * .5)
                if me: tail = max(200, min(880, x))
            d = ImageDraw.Draw(im)
            for p_ in s["people"]:
                tag(d, CAST[p_[0]][2], p_[1], 1470, CAST[p_[0]][3])
        elif cam == "two":
            other = s["with"]
            ox, ohop = 790, 0
            if s.get("walk"):                 # the second character is on the way out
                ox = int(690 + 150 * min(1, kk / max(.1, s["end"] - s["start"])))
                ohop = -34 * abs(math.sin(kk * 9))
            put(im, spr(other, .8, s.get("with_mood", "nervous"), blink=int((t + 1.3) % 3.3 < .12)), ox, 1400 + ohop, -bob)
            put(im, spr(who, .9, mood, op, crack=crack_of(s, kk), blink=blink, tear=int(s.get("tear", 0))), 300, 1400 + hop, bob + talk)
            d = ImageDraw.Draw(im)
            tag(d, CAST[who][2], 300, 1455, CAST[who][3]); tag(d, CAST[other][2], ox, 1455, CAST[other][3])
            tail = 300
        elif cam == "silhouette":                 # someone in the lit doorway
            sh = spr(who, .92, "happy")
            flat = Image.new("RGBA", sh.size, (14, 8, 20, 255)); flat.putalpha(sh.getchannel("A"))
            reveal = min(1, max(0, (kk - s["lead"]) / .5))
            put(im, flat, 540, 1410 + int((1 - reveal) * 30), bob + talk)
            d = ImageDraw.Draw(im)
            for ex in (470, 610):                 # only the eyes show
                if not blink: d.ellipse((ex - 20, 1015, ex + 20, 1065), fill=(255, 250, 220))
        else:  # close
            shake = 22 * max(0, 1 - kk / .6) if mood == "shock" else 0
            crack = crack_of(s, kk)
            scale = {"phone": 1.18, "person": 1.15}.get(CAST[who][0], 1.27)
            put(im, spr(who, scale, mood, op, crack, blink, int(s.get("tear", 0)), s.get("hold")), 540 + random.uniform(-shake, shake),
                (1560 if CAST[who][0] == "person" else 1500) + hop + random.uniform(-shake, shake), 0 if shake else bob + talk)
        if s.get("prop") and cam != "photo":
            p_ = prop(s["prop"])
            px = s.get("prop_x", 905 if cam == "two" else 850)
            if s.get("walk"): px += int(150 * min(1, kk / max(.1, s["end"] - s["start"]))) - 110
            im.alpha_composite(p_, (int(px - 150), 1400 + 45 - 265))
        if s.get("pile"):                     # suitcases that keep multiplying: 1, 2, 4, 8 ... until they bury the floor
            case = prop("suitcase"); rr = random.Random(5)
            count = min(64, int(2 ** (kk * 3.2)))
            for j in range(count):
                side = -1 if j % 2 else 1
                px = 540 + side * rr.randint(230, 520) if j % 3 else rr.randint(60, 1020)
                py = 1560 - (rr.randint(0, 140) if not j % 3 else rr.randint(0, 120 + 7 * j))
                born = math.log2(j + 1) / 3.2
                drop = int(900 * max(0, 1 - (kk - born) / .22) ** 2)
                c_ = case.rotate(rr.uniform(-24, 24), Image.BICUBIC)
                im.alpha_composite(c_, (int(px - 150), max(0, int(py - 265 - drop))))
        if s.get("smoke"):                    # puffs rising from the given x
            puff = Image.new("RGBA", (W, H), (0, 0, 0, 0)); pd = ImageDraw.Draw(puff)
            for j in range(14):
                a_ = (kk * .8 + j / 14) % 1
                cx = s["smoke"] + 90 * math.sin(j * 2.4 + kk * 2) * a_
                cy, rad = 1050 - 520 * a_, 34 + 110 * a_
                pd.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(196, 196, 204, int(190 * (1 - a_) * min(1, kk / .25))))
            im.alpha_composite(puff.filter(ImageFilter.GaussianBlur(9)))
        # camera: punch in on the cut, then a slow push
        a = np.asarray(im.convert("RGB"))
        zoom = 1 + .075 * max(0, 1 - kk / .2) + (.028 if cam != "photo" else 0) * kk
        zoom = min(zoom, 1.14)
        M = cv2.getRotationMatrix2D((W / 2 if cam != "two" else W * .44, 1150), 0, zoom)
        a = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        a *= VIG
        if mood == "shock" and cam == "close":    # red alarm light and speed lines
            a = a * np.array([1.12, .86, .9]) + max(0, 1 - kk / .18) * 120
        elif mood == "sad":
            a = a * np.array([.86, .93, 1.14])
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
        fx = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(fx)
        if mood == "shock" and cam == "close":
            rr = random.Random(int(t * 15))
            for _ in range(34):
                ang = rr.uniform(0, math.tau); r0 = rr.uniform(620, 800)
                p0 = (540 + math.cos(ang) * r0, 1130 + math.sin(ang) * r0 * 1.4)
                p1 = (540 + math.cos(ang) * 1500, 1130 + math.sin(ang) * 2100)
                d.line((p0, p1), fill=(255, 255, 255, 120), width=rr.randint(3, 9))
        if s.get("music") == "soft":
            for x0, y0, sz, v in dots:
                y = (y0 - v * t) % H
                d.ellipse((x0 - sz, y - sz, x0 + sz, y + sz), fill=(255, 225, 150, 150))
        if s.get("set") == "park" and cam != "photo":
            for x0, y0, sz, v in dots[:12]:
                y = 700 + (y0 % 650) + 14 * math.sin(t * 2 + x0)
                d.ellipse((x0 - sz / 2, y - sz / 2, x0 + sz / 2, y + sz / 2), fill=(250, 255, 150, int(120 + 100 * math.sin(t * 3 + v))))
        im.alpha_composite(fx)
        if s.get("say") and sk >= 0:
            text = s.get("show", s["say"])
            words = text.split()
            total, acc, shown = sum(len(w) + 2 for w in words), 0, 0
            for w in words:
                if sk >= acc / total * s["speech"] * .9: shown += 1
                acc += len(w) + 2
            bubble(im, CAST[who][2], CAST[who][3], text, shown, tail, min(1, sk / .12), sk < s["speech"])
        banner(ImageDraw.Draw(im), s.get("title") or spec.get("banner") or f"EP. {spec['ep']}", 160 if spec.get("banner") else 190,
               s.get("title_size", 60) if s.get("title") else (48 if spec.get("banner") else 60), fill=(255, 222, 70))
        return im.convert("RGB")

    n = int(dur * SR) + 1
    voice, fx = np.zeros(n), np.zeros(n)
    auto = spec.get("auto", True)          # "auto": false = no automatic pop/whoosh/shutter, only the sounds written in each shot
    for i, s in enumerate(shots):
        if s["audio"] is not None:
            mix(voice, s["start"] + s["lead"], s["audio"])
            if auto: mix(fx, s["start"] + s["lead"], sfx("pop"), .6)
        if i and auto: mix(fx, s["start"] - .1, sfx("whoosh"))
        if s["cam"] == "photo" and auto: mix(fx, s["start"], sfx("shutter"))
        if s.get("crack") is True: mix(fx, s["start"], sfx("crack"))
        for name, at in s.get("sfx", []):          # at < 0 counts back from the end of the shot
            mix(fx, (s["start"] if at >= 0 else s["end"]) + at, sfx(name))
    music = score(shots, dur, n)
    env = uniform_filter1d(np.abs(voice), int(.18 * SR))
    duck = 1 - .55 * np.clip(env / .08, 0, 1)
    a = voice + (music + fx * .8) * duck
    a = np.tanh(a / (np.abs(a).max() + 1e-9) * 1.4) * .9
    tmp = tempfile.mkdtemp()
    wav, vid = os.path.join(tmp, "a.wav"), out + ".part.mp4"
    with wave.open(wav, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((a * 32767).astype(np.int16).tobytes())
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
        "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-tune", "animation", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5", "-ar", "48000", "-movflags", "+faststart", vid], stdin=subprocess.PIPE)
    for i in range(int(dur * FPS)):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); assert p.wait() == 0
    os.replace(vid, out)
    cols = 5
    sheet = Image.new("RGB", (270 * cols, 480 * ((len(shots) + cols - 1) // cols)))
    for i, s in enumerate(shots):
        sheet.paste(frame(s["start"] + (s["end"] - s["start"]) * .8).resize((270, 480), Image.LANCZOS), (270 * (i % cols), 480 * (i // cols)))
    sheet.save(out + ".preview.png")
    print(f"{out}: {dur:.1f}s, preview {out}.preview.png")

LOOK = "new"      # look for people stories without a "look" of their own: "classic" (flat cartoon), "3d" (look3d.py) or "new" (look3d.py with the characters and rooms in assets/real)

def main(spec, out):
    who = {w for s in spec["shots"] for w in [s.get("who"), s.get("with")] + [p[0] for p in s.get("people", []) if isinstance(p, list)] if w}
    look = os.environ.get("LOOK") or spec.get("look", LOOK)
    if look == "new":                                              # everything it needs must be there, or the whole episode keeps the classic look
        os.environ.setdefault("REAL", os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "real")); import look3d
        gone = look3d.missing(spec, sys.modules[__name__]) if all(CAST[w][0] == "person" for w in who) else ["a story with people"]
        look = "classic" if gone else "3d"
        if gone: print("note: classic look, because the new one has no", ", ".join(gone))
    if look == "3d" and all(CAST[w][0] == "person" for w in who):      # the object episodes always keep their own look
        import look3d
        look3d.build(spec, out, sys.modules[__name__])
    else:
        build(spec, out)

if __name__ == "__main__":
    main(json.load(open(sys.argv[1])), sys.argv[2])
