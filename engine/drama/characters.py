import math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DUR = 1080, 1920, 30, 19.8
FONT = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
if not os.path.exists(FONT): FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Poppins-Bold.ttf")
S = 3  # supersample for sprites
INK = (35, 22, 30)
random.seed(4)

def font(n): return ImageFont.truetype(FONT, n)

# ---------- characters (600x700 design units) ----------
def canvas():
    im = Image.new("RGBA", (600 * S, 700 * S), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)

def P(*v): return [x * S for x in v]

def eyes(d, cx, cy, gap, mood, look=0, r=42):
    for sx in (-1, 1):
        x = cx + sx * gap
        if mood == "blink":
            d.line(P(x - r, cy, x + r, cy), fill=INK, width=10 * S); continue
        rr = r * (1.25 if mood == "shock" else 1)
        d.ellipse(P(x - rr, cy - rr, x + rr, cy + rr), fill="white", outline=INK, width=7 * S)
        pr = rr * (0.28 if mood == "shock" else 0.55)
        px, py = x + look * rr * 0.35, cy + (4 if mood != "nervous" else 8)
        d.ellipse(P(px - pr, py - pr, px + pr, py + pr), fill=INK)
        d.ellipse(P(px - pr * .45, py - pr * .65, px, py - pr * .2), fill="white")
        if mood == "angry":
            d.line(P(x - sx * rr, cy - rr + 6, x + sx * rr, cy - rr - 30), fill=INK, width=16 * S)
        if mood in ("nervous", "sad", "shock"):
            lift = 24 if mood == "shock" else 6
            d.line(P(x - sx * rr, cy - rr - 28 - lift, x + sx * rr, cy - rr - 4 - lift), fill=INK, width=11 * S)
        if mood == "smug":
            d.rectangle(P(x - rr - 6, cy - rr - 6, x + rr + 6, cy - 12), fill=(52, 58, 70))
            d.line(P(x - rr, cy - 12, x + rr, cy - 12), fill=INK, width=9 * S)

def mouth(d, cx, cy, mood, op):
    if mood == "shock":
        d.ellipse(P(cx - 38, cy - 20, cx + 38, cy + 70), fill=INK)
    elif op:
        d.ellipse(P(cx - 40, cy - 8, cx + 40, cy + 40), fill=INK)
        d.ellipse(P(cx - 24, cy + 18, cx + 24, cy + 40), fill=(230, 100, 120))
    elif mood in ("nervous",):
        d.line(P(cx - 50, cy + 14, cx - 25, cy, cx, cy + 14, cx + 25, cy, cx + 50, cy + 14), fill=INK, width=10 * S, joint="curve")
    elif mood in ("sad", "angry"):
        d.arc(P(cx - 45, cy, cx + 45, cy + 60), 200, 340, fill=INK, width=11 * S)
    elif mood == "smug":
        d.arc(P(cx - 40, cy - 40, cx + 55, cy + 22), 20, 120, fill=INK, width=11 * S)
    else:
        d.arc(P(cx - 45, cy - 35, cx + 45, cy + 28), 25, 155, fill=INK, width=11 * S)

def legs(d, x1, x2, y):
    for x in (x1, x2):
        d.line(P(x, y - 30, x, y + 38), fill=INK, width=20 * S)
        d.ellipse(P(x - 38, y + 24, x + 38, y + 58), fill=INK)

def egg(mood, op=0, crack=0, bow=(235, 60, 110), tint=(255, 244, 222), blink=0, tear=0):
    im, d = canvas()
    legs(d, 245, 355, 630)
    pts = []
    for i in range(120):
        a = i / 120 * math.tau
        x, y = math.cos(a), math.sin(a)
        pts += [(300 + 205 * x * (1 + 0.13 * y)) * S, (370 + 250 * y) * S]
    d.polygon(pts, fill=tint)
    d.line(pts + pts[:2], fill=INK, width=11 * S, joint="curve")
    d.ellipse(P(165, 190, 215, 285), fill=(255, 253, 246))
    # bow
    d.polygon(P(330, 135, 440, 75, 440, 195), fill=bow, outline=INK, width=8 * S)
    d.polygon(P(330, 135, 225, 75, 225, 195), fill=bow, outline=INK, width=8 * S)
    d.ellipse(P(302, 107, 358, 163), fill=bow, outline=INK, width=8 * S)
    eyes(d, 300, 345, 78, "blink" if blink else mood)
    if tear:
        for x in (190, 412):
            d.polygon(P(x, 385, x - 17, 425, x + 17, 425), fill=(120, 195, 255))
            d.ellipse(P(x - 18, 408, x + 18, 444), fill=(120, 195, 255), outline=INK, width=4 * S)
    for x in (165, 435):
        d.ellipse(P(x - 34, 420, x + 34, 455), fill=(250, 165, 160))
    mouth(d, 300, 455, mood, op)
    if crack:
        d.line(P(430, 190, 395, 240, 440, 270, 400, 320, 448, 350)[: 4 + 2 * crack], fill=INK, width=10 * S, joint="curve")
    return im

def brick(mood, op=0, sweat=0, blink=0):
    im, d = canvas()
    legs(d, 210, 390, 630)
    d.rounded_rectangle(P(75, 150, 525, 615), radius=34 * S, fill=(196, 78, 52), outline=INK, width=12 * S)
    d.rounded_rectangle(P(100, 170, 500, 215), radius=18 * S, fill=(220, 105, 74))
    for x, y in ((120, 250), (470, 540), (140, 560), (455, 245), (300, 580)):
        d.ellipse(P(x - 12, y - 8, x + 12, y + 8), fill=(160, 56, 40))
    eyes(d, 300, 345, 90, "blink" if blink else mood, look=-0.9 if mood == "nervous" else 0)
    mouth(d, 300, 460, mood, op)
    if sweat:
        for x, y in ((495, 230), (95, 300)):
            d.polygon(P(x, y - 45, x - 22, y + 5, x + 22, y + 5), fill=(130, 205, 255))
            d.ellipse(P(x - 23, y - 14, x + 23, y + 30), fill=(130, 205, 255))
    return im

def phone(mood, op=0):
    im, d = canvas()
    legs(d, 240, 360, 630)
    d.rounded_rectangle(P(130, 60, 470, 620), radius=75 * S, fill=(52, 58, 70), outline=INK, width=12 * S)
    d.rounded_rectangle(P(172, 120, 428, 395), radius=18 * S, fill=(166, 204, 128), outline=INK, width=8 * S)
    d.rounded_rectangle(P(255, 85, 345, 100), radius=7 * S, fill=INK)
    for r in range(3):
        for c in range(3):
            x, y = 215 + c * 85, 440 + r * 55
            d.rounded_rectangle(P(x - 30, y - 18, x + 30, y + 18), radius=14 * S, fill=(205, 210, 220))
    # face on the screen
    for sx in (-1, 1):
        x = 300 + sx * 58
        d.ellipse(P(x - 22, 205, x + 22, 255), fill=INK)
        d.rectangle(P(x - 30, 198, x + 30, 224), fill=(166, 204, 128))
        d.line(P(x - 32, 224, x + 32, 224), fill=INK, width=9 * S)
    d.line(P(205, 170, 275, 190), fill=INK, width=9 * S)
    d.line(P(330, 172, 400, 150), fill=INK, width=9 * S)
    mouth(d, 300, 310, "smug", op)
    return im

def toaster(mood, op=0, blink=0):
    im, d = canvas()
    legs(d, 215, 385, 630)
    d.rounded_rectangle(P(490, 330, 560, 372), radius=14 * S, fill=(60, 60, 70), outline=INK, width=8 * S)   # lever
    d.rounded_rectangle(P(80, 190, 520, 610), radius=110 * S, fill=(186, 196, 210), outline=INK, width=12 * S)
    for x in (200, 340):                                                                                      # glowing slots
        d.rounded_rectangle(P(x - 62, 162, x + 62, 222), radius=26 * S, fill=INK)
        d.rounded_rectangle(P(x - 44, 180, x + 44, 202), radius=11 * S, fill=(255, 120, 40))
    d.rounded_rectangle(P(118, 245, 158, 470), radius=20 * S, fill=(238, 243, 250))                           # chrome shine
    d.rounded_rectangle(P(80, 540, 520, 610), radius=34 * S, fill=(70, 74, 88), outline=INK, width=10 * S)
    d.ellipse(P(410, 555, 450, 595), fill=(255, 150, 60))
    eyes(d, 300, 340, 80, "blink" if blink else mood)
    mouth(d, 300, 450, mood, op)
    return im

def hen(mood, op=0, blink=0):
    im, d = canvas()
    for x in (235, 365):                                                    # yellow feet
        d.line(P(x, 590, x, 668), fill=(236, 160, 30), width=20 * S)
        for dx in (-42, 0, 42): d.line(P(x, 662, x + dx, 684), fill=(236, 160, 30), width=15 * S)
    d.polygon(P(470, 400, 575, 270, 560, 420, 590, 470, 500, 520), fill=(250, 240, 224), outline=INK, width=10 * S)   # tail
    for cx, cy, r in ((252, 128, 46), (305, 98, 54), (360, 130, 44)):       # comb
        d.ellipse(P(cx - r, cy - r, cx + r, cy + r), fill=(222, 48, 52), outline=INK, width=9 * S)
    d.ellipse(P(85, 140, 515, 625), fill=(255, 250, 238), outline=INK, width=12 * S)
    for x0, x1 in ((62, 170), (430, 538)):                                  # wings
        d.ellipse(P(x0, 385, x1, 545), fill=(244, 232, 212), outline=INK, width=9 * S)
    eyes(d, 300, 290, 76, "blink" if blink else mood)
    for x in (168, 432):
        d.ellipse(P(x - 30, 352, x + 30, 386), fill=(250, 165, 160))
    if op or mood == "shock":
        d.polygon(P(252, 362, 348, 362, 300, 402), fill=(245, 172, 36), outline=INK, width=8 * S)
        d.polygon(P(270, 424, 330, 424, 300, 466), fill=(225, 140, 30), outline=INK, width=8 * S)
    else:
        d.polygon(P(252, 366, 348, 366, 300, 436), fill=(245, 172, 36), outline=INK, width=9 * S)
    d.ellipse(P(276, 444 if not op else 468, 324, 508 if not op else 525), fill=(222, 48, 52), outline=INK, width=7 * S)  # wattle
    return im


def chick(mood, op=0, blink=0):
    im, d = canvas()
    for x in (250, 350):
        d.line(P(x, 585, x, 655), fill=(236, 160, 30), width=18 * S)
        for dx in (-34, 0, 34): d.line(P(x, 650, x + dx, 672), fill=(236, 160, 30), width=13 * S)
    d.ellipse(P(105, 190, 495, 610), fill=(255, 218, 70), outline=INK, width=12 * S)
    for x0, x1 in ((82, 160), (440, 518)):
        d.ellipse(P(x0, 380, x1, 500), fill=(250, 205, 55), outline=INK, width=9 * S)
    d.ellipse(P(150, 225, 300, 300), fill=(255, 238, 150))
    # eggshell hat (zigzag edge)
    hat = [(150, 235), (190, 185), (225, 235), (265, 175), (300, 235), (340, 175), (375, 235), (410, 185), (450, 235)]
    top = [(450, 235), (430, 130), (300, 80), (170, 130)]
    d.polygon(P(*[v for p in hat + top for v in p]), fill=(255, 252, 244), outline=INK, width=9 * S)
    d.polygon(P(405, 215, 475, 168, 470, 262), fill=(235, 60, 110), outline=INK, width=7 * S)
    d.polygon(P(405, 215, 335, 168, 340, 262), fill=(235, 60, 110), outline=INK, width=7 * S)
    eyes(d, 300, 350, 70, "blink" if blink else mood, r=36)
    for x in (170, 430):
        d.ellipse(P(x - 28, 410, x + 28, 440), fill=(250, 165, 160))
    if op or mood in ("shock", "happy"):
        d.polygon(P(262, 420, 338, 420, 300, 455), fill=(245, 130, 30), outline=INK, width=7 * S)
        d.polygon(P(272, 462, 328, 462, 300, 492), fill=(225, 110, 25), outline=INK, width=7 * S)
    else:
        d.polygon(P(262, 420, 338, 420, 300, 478), fill=(245, 130, 30), outline=INK, width=8 * S)
    return im

# ---------- people (story series, added 2026-12-20) ----------
def person(mood, op=0, blink=0, style="ponytail", hair=(92, 52, 30), skin=(246, 200, 164), shirt=(70, 110, 190), hold=None, glasses=0):
    im, d = canvas()
    legs(d, 252, 348, 630)
    if style == "ponytail":
        d.ellipse(P(395, 190, 520, 460), fill=hair, outline=INK, width=10 * S)
    if style == "pigtails":
        for x in (70, 420):
            d.ellipse(P(x, 230, x + 115, 420), fill=hair, outline=INK, width=10 * S)
    if style == "bob":
        d.rounded_rectangle(P(130, 95, 470, 470), radius=130 * S, fill=hair, outline=INK, width=10 * S)
    for x in (-1, 1):                                                   # arms
        d.line(P(300 + x * 105, 465, 300 + x * 160, 565), fill=shirt, width=48 * S)
        d.ellipse(P(300 + x * 160 - 28, 545, 300 + x * 160 + 28, 601), fill=skin, outline=INK, width=8 * S)
    d.rounded_rectangle(P(180, 420, 420, 615), radius=70 * S, fill=shirt, outline=INK, width=11 * S)
    d.ellipse(P(150, 110, 450, 440), fill=skin, outline=INK, width=11 * S)   # head
    if style in ("ponytail", "pigtails", "bob"):
        d.chord(P(145, 100, 455, 360), 180, 360, fill=hair, outline=INK, width=10 * S)
        d.polygon(P(160, 225, 300, 140, 440, 225, 440, 190, 300, 105, 160, 190), fill=hair)
    else:                                                               # short
        d.chord(P(148, 104, 452, 320), 185, 355, fill=hair, outline=INK, width=10 * S)
    if style in ("ponytail", "pigtails"):
        for x in ((405, 190),) if style == "ponytail" else ((150, 235), (450, 235)):
            d.ellipse(P(x[0] - 24, x[1] - 24, x[0] + 24, x[1] + 24), fill=(235, 60, 110), outline=INK, width=7 * S)
    m = "happy" if mood == "smug" else mood
    eyes(d, 300, 275, 62, "blink" if blink else m, r=34)
    if glasses:
        for x in (238, 362):
            d.ellipse(P(x - 48, 227, x + 48, 323), outline=INK, width=8 * S)
        d.line(P(286, 268, 314, 268), fill=INK, width=8 * S)
    for x in (190, 410):
        d.ellipse(P(x - 24, 320, x + 24, 345), fill=(240, 150, 140))
    mouth(d, 300, 358, mood, op)
    if hold == "phone":
        d.rounded_rectangle(P(425, 455, 525, 625), radius=20 * S, fill=(40, 44, 60), outline=INK, width=9 * S)
        d.rounded_rectangle(P(440, 475, 510, 598), radius=8 * S, fill=(120, 220, 255))
    if hold == "card":
        d.rounded_rectangle(P(400, 495, 545, 600), radius=8 * S, fill=(255, 250, 235), outline=INK, width=8 * S)
        d.text((472 * S, 548 * S), "$10", font=font(52 * S), fill=(30, 130, 70), anchor="mm")
    return im

CACHE = {}
def sprite(kind, scale, **kw):
    key = (kind, round(scale, 3), tuple(sorted(kw.items())))
    if key not in CACHE:
        im = {"egg": egg, "brick": brick, "phone": phone, "toaster": toaster, "hen": hen, "chick": chick, "person": person}[kind](**kw)
        CACHE[key] = im.resize((int(600 * scale), int(700 * scale)), Image.LANCZOS)
    return CACHE[key]

# ---------- background ----------
def background():
    y = np.linspace(0, 1, H)[:, None]
    top, bot = np.array([38, 22, 78]), np.array([122, 46, 112])
    arr = (top * (1 - y[..., None]) + bot * y[..., None]).repeat(W, 1).astype(np.uint8)
    im = Image.fromarray(arr).convert("RGBA")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((620, 700, 990, 1090), 20, fill=(20, 24, 62), outline=(235, 220, 200), width=18)
    d.line((805, 700, 805, 1090), fill=(235, 220, 200), width=12)
    d.line((620, 895, 990, 895), fill=(235, 220, 200), width=12)
    d.ellipse((850, 745, 940, 835), fill=(255, 236, 170))
    for _ in range(14):
        x, yy = random.randint(640, 970), random.randint(720, 1070)
        d.ellipse((x, yy, x + 6, yy + 6), fill="white")
    d.rectangle((0, 1410, W, H), fill=(92, 52, 46))
    d.rectangle((0, 1400, W, 1450), fill=(214, 160, 110))
    for x in range(40, W, 270):
        d.rounded_rectangle((x, 1500, x + 230, 1860), 18, outline=(130, 80, 66), width=10)
    return im
BG = background()

# ---------- text ----------
def wrap(text, f, width):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if f.getlength(t) > width and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    return lines + [cur]

def banner(d, text, y, size, fill="white", hi=None):
    f = font(size)
    for i, line in enumerate(wrap(text, f, 940)):
        color = hi if (hi and i > 0) else fill
        d.text((W / 2, y + i * size * 1.18), line, font=f, fill=color, anchor="ma", stroke_width=10, stroke_fill=INK)

def bubble(im, name, color, text, shown, tail_x, pop, live=True):
    f = font(72)
    lines = wrap(text, f, 820)
    h = 130 + len(lines) * 92
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    top = 340 - int((1 - pop) * 40)
    d.polygon((tail_x - 45, top + h - 8, tail_x + 45, top + h - 8, tail_x, top + h + 80), fill="white", outline=INK, width=9)
    d.rounded_rectangle((70, top, 1010, top + h), 50, fill="white", outline=INK, width=9)
    d.rectangle((tail_x - 34, top + h - 14, tail_x + 34, top + h - 6), fill="white")
    tw = font(46).getlength(name)
    d.rounded_rectangle((110, top - 34, 160 + tw, top + 42), 30, fill=color, outline=INK, width=7)
    d.text((135, top + 4), name, font=font(46), fill="white", anchor="lm")
    idx = 0
    for i, line in enumerate(lines):
        x = W / 2 - f.getlength(line) / 2
        for w in line.split():
            if idx < shown:
                d.text((x, top + 72 + i * 92), w, font=f, fill=color if (live and idx == shown - 1) else INK)
            idx += 1
            x += f.getlength(w + " ")
    im.alpha_composite(layer)

def put(im, spr, cx, foot, sq=0.0, shadow=True):
    w, h = spr.size
    if sq:
        spr = spr.resize((int(w * (1 + sq)), int(h * (1 - sq))), Image.BILINEAR)
        w, h = spr.size
    if shadow:
        ImageDraw.Draw(im).ellipse((cx - w * .32, foot - 18, cx + w * .32, foot + 28), fill=(60, 30, 40))
    im.alpha_composite(spr, (int(cx - w / 2), int(foot - h * (688 / 700))))

def tag(d, name, cx, y, color):
    f = font(42); tw = f.getlength(name)
    d.rounded_rectangle((cx - tw / 2 - 26, y, cx + tw / 2 + 26, y + 66), 30, fill=color, outline=INK, width=6)
    d.text((cx, y + 33), name, font=f, fill="white", anchor="mm")

PINK, RED, SLATE = (220, 52, 104), (176, 62, 40), (60, 70, 92)

def photo_card(t):
    card = Image.new("RGBA", (900, 1000), (250, 246, 238, 255))
    d = ImageDraw.Draw(card)
    d.rectangle((40, 40, 860, 850), fill=(255, 196, 150))
    d.ellipse((-100, 700, 1000, 1100), fill=(240, 150, 120))
    d.rectangle((0, 850, 900, 1000), fill=(250, 246, 238))
    put(card, sprite("brick", .75, mood="happy"), 305, 805, shadow=False)
    put(card, sprite("egg", .7, mood="happy", bow=(60, 140, 235)), 620, 805, shadow=False)
    d = ImageDraw.Draw(card)
    for x, y, r in ((455, 190, 62), (555, 110, 34), (370, 105, 26)):
        d.ellipse((x - r, y - r, x, y), fill=(232, 40, 80)); d.ellipse((x, y - r, x + r, y), fill=(232, 40, 80))
        d.polygon((x - r, y - r / 2, x + r, y - r / 2, x, y + r * .75), fill=(232, 40, 80))
    d.text((450, 920), "last night  11:47 PM", font=font(54), fill=INK, anchor="mm")
    d.rectangle((0, 0, 899, 999), outline=INK, width=10)
    return card

