"""The "3d" look for the people stories: sculpted characters, rendered sets, camera cuts, mixed sound.
Called by build_drama.py; reads the same story JSON. All pictures and sounds come ready-made from assets/ (see "Art" in README.md)."""
import colorsys, json, math, multiprocessing, os, random, subprocess, tempfile, wave
from collections import OrderedDict
from concurrent.futures import ProcessPoolExecutor
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter1d
from scipy.signal import fftconvolve, resample_poly
import characters as C, real_faces
from characters import W, H, FPS

A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
REAL = os.environ.get("REAL", "")                     # folder with photo-real art (art/bl_real*.py); empty = off. Anything missing there falls back to assets/
PPU = 450                                           # asset pixels per unit
SR = 48000
FOOT = 1545                                         # where feet stand in a wide shot
STYLES = ("ponytail", "pigtails", "bob", "short", "long", "bun", "spiky", "curls")
BUILDS = {"kid": .86, "teen": .97, "coat": .97, "woman": 1.03, "man": 1.10, "suit": 1.10}

# Optional extras per character on top of CAST in build_drama.py. A character that is not listed still works:
# the body follows the hair style (pigtails = kid, ponytail/long/curls = teen, bob/bun = woman, short/spiky = man).
# build: kid teen woman man suit coat (raincoat) | style: see STYLES | pants, eyes: colours | age 0-2 | extra: freckles stubble mustache
# sig: the one thing viewers remember: bow star hoops flower headphones shades (on the head), pins bowtie (on the chest) | accent: its colour
LOOK = {
    "maya":    dict(build="teen", eyes=(110, 68, 40), pants=(66, 82, 126), sig="star", accent=(255, 204, 60)),
    "chloe":   dict(build="kid", eyes=(70, 130, 170), pants=(96, 110, 160), extra="freckles", sig="bow", accent=(120, 86, 214)),
    "mom":     dict(build="woman", eyes=(106, 72, 46), pants=(70, 66, 84), age=1, sig="hoops"),
    "dad":     dict(build="man", eyes=(96, 74, 54), pants=(84, 78, 74), age=1, sig="bowtie", accent=(226, 150, 40)),
    "grandma": dict(build="woman", style="bun", eyes=(84, 128, 168), pants=(96, 82, 110), age=2, sig="flower", accent=(244, 96, 120)),
    "banker":  dict(build="suit", eyes=(84, 58, 42), skin=(214, 160, 118), hair=(74, 70, 76), pants=(36, 48, 84), age=1),
    "rick":    dict(build="man", style="spiky", eyes=(86, 124, 76), pants=(70, 66, 70), extra="stubble", sig="shades", accent=(40, 40, 48)),
    "zoe":     dict(build="teen", style="curls", hair=(206, 74, 36), eyes=(70, 138, 84), pants=(64, 84, 130), extra="freckles", sig="headphones", accent=(255, 214, 92)),
    "brianna": dict(build="woman", style="long", eyes=(66, 128, 188), pants=(238, 232, 226), height=.95, sig="pins", accent=(120, 214, 255)),
    "hale":    dict(build="woman", eyes=(98, 62, 38), skin=(150, 98, 68), hair=(52, 40, 42), pants=(58, 54, 72), age=1, sig="hoops"),
    "lee":     dict(build="man", eyes=(122, 74, 40), pants=(62, 66, 84), extra="mustache", age=2, sig="bowtie", accent=(206, 44, 52)),
    "lily":    dict(build="coat", eyes=(84, 54, 36), skin=(204, 146, 104), hair=(44, 30, 28), shirt=(255, 204, 32), pants=(80, 104, 150)),
}
RIGS = json.load(open(os.path.join(A, "rigs.json")))    # sizes of the characters rendered by art/bl_rig.py, and which base each one is built on
ON_HEAD, ON_CHEST = ("bow", "star", "hoops", "flower", "headphones", "shades"), ("pins", "bowtie")
# hidden clues: where a small thing can stand in each set (x, y of its foot in video pixels); the engine takes the spot viewers see longest
SPOTS = {"kitchen": ((478, 1146), (960, 1146), (270, 1146)), "office": ((600, 1162), (345, 1162), (262, 1162)), "living": ((560, 1238), (120, 990), (690, 1238)), "bedroom": ((636, 1232), (890, 990), (960, 990)),
         "hallway": ((165, 1186), (545, 1450)), "school": ((540, 1452), (250, 1452), (830, 1452)), "classroom": ((800, 1136), (1000, 1136), (290, 1266)), "bank": ((540, 1124), (200, 1124), (880, 1124)), "door": ((842, 1190), (235, 1190), (540, 1450))}
if REAL: SPOTS["school"] = ((150, 1292), (930, 1292), (300, 1292))        # by the lockers: the middle of the floor is where the subtitles are
CLUES = ("key", "letter", "cap", "bracelet", "lockbox", "phone", "trophy", "money", "photo", "note")
BEAT = .3                                           # the music plucks every .3 s; cuts and line starts sit on it
# per set: light colour on the characters, room tone, blur anchor (how far the close-up background may slide, px)
SETS = {"living": ((1.04, 1.0, .95), "home"), "kitchen": ((1.02, 1.01, .98), "home"), "hallway": ((.94, .88, .95), "night"),
        "entry": ((.94, .88, .95), "night"), "bedroom": ((.92, .86, .95), "night"), "school": ((1.02, 1.02, 1.0), "school"), "classroom": ((1.02, 1.01, .97), "school"),
        "office": ((1.0, .97, .92), "office"), "bank": ((1.03, 1.02, 1.0), "bank"), "door": ((.88, .82, .92), "night")}
SUNNY = ("office", "kitchen", "living", "classroom")   # photo-real sets with low sun from a window on the left
REAL_LIGHT = {"office": (.98, .945, .90), "kitchen": (.98, .95, .91), "living": (.97, .93, .87), "classroom": (.98, .95, .91), "school": (.95, .94, .92), "bank": (.97, .955, .93), "hallway": (.80, .74, .74), "entry": (.86, .77, .73), "bedroom": (.74, .72, .84), "door": (.84, .77, .74)}            # light on the characters in the photo-real sets
REAL_KEY = {"office": ("L", .52, (1.16, .98, .78))}   # window side, how much of the soft front light stays, colour of the window light (needs the .L/.R pictures)
POSES = {   # mood: (poses while speaking, poses while listening)
    "happy": (("gesture", "open", "idle"), ("idle", "clasp")), "sad": (("clasp", "idle", "gesture"), ("clasp", "idle")),
    "nervous": (("clasp", "gesture", "open"), ("clasp",)), "angry": (("point", "hips", "crossed"), ("crossed", "hips")),
    "shock": (("shock", "open"), ("shock",)), "smug": (("crossed", "hips", "gesture"), ("crossed", "hips"))}
# upper lid, lower lid, eye tilt, brow height, brow tilt, second-brow lift, iris size, mouth corners
FACE = {"happy": (.96, .74, 0, .012, .0, 0, 1.0, .052), "sad": (.80, .95, -.022, .010, -.052, 0, 1.0, -.040), "nervous": (1.02, 1.0, -.010, .034, -.044, 0, .92, -.012),
        "angry": (.72, .84, .034, -.048, .062, 0, .96, -.044), "shock": (1.22, 1.14, 0, .078, -.010, 0, .78, -.010), "smug": (.60, .84, .006, -.012, .016, .058, 1.0, .040)}

def rnd(*key):
    return random.Random("|".join(map(str, key)))

def ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

class LRU(OrderedDict):
    def __init__(s, n): super().__init__(); s.n = n
    def memo(s, key, make):
        if key in s: s.move_to_end(key); return s[key]
        v = s[key] = make()
        while len(s) > s.n: s.popitem(last=False)
        return v

# ---------- pictures ----------
def find(name):
    p = os.path.join(REAL, name + ".webp"); return p if REAL and os.path.exists(p) else os.path.join(A, name + ".webp")
def is_real(name): return bool(REAL) and os.path.exists(os.path.join(REAL, name + ".webp"))
def load(name):
    return np.asarray(Image.open(find(name))).astype(np.float32) / 255

def tint(name, skin, shirt, third, key=None):
    """neutral clay + colour codes -> coloured, premultiplied uint8 RGBA, cropped: (picture, x offset, y offset)"""
    s, ids = load(name), load(name + ".id")[..., :3]
    if key and is_real(f"{name}.{key[0]}"):                          # add the window light of this room, as light adds up: in linear values
        s = s.copy(); q = s[..., :3] ** 2.2 * key[1] + load(f"{name}.{key[0]}")[..., :3] ** 2.2 * np.array(key[2], np.float32); s[..., :3] = np.minimum(q, 1.3) ** (1 / 2.2)
    ys, xs = np.nonzero(s[..., 3] > .01); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    s, ids = s[y0:y1, x0:x1], ids[y0:y1, x0:x1]
    rgb, a = s[..., :3], s[..., 3:]
    known = np.clip(ids.sum(-1, keepdims=True), 0, 1)
    lum = rgb / .80
    out = rgb * (1 - known)
    for k, (col, warm, lift) in enumerate(((skin, (.60, .90, 1.02), .20), (shirt, (.95, 1.03, 1.03), .04), (third, (.95, 1.03, 1.03), .04))):
        c = np.array(col, np.float32) / 255                       # shadows keep their colour instead of going grey
        out = out + ids[..., k:k + 1] * (c * np.minimum(lum * (1 - lift) + lift, 1) ** np.array(warm, np.float32) + np.clip(lum - 1, 0, 1) * .55)
    out = np.clip(np.concatenate([out * a, a], -1), 0, 1)
    return (out * 255 + .5).astype(np.uint8), int(x0), int(y0)

def comp(frame, layer, M, gain=None):
    """draw a premultiplied layer through the 2x3 matrix M (layer pixels to screen pixels)"""
    h, w = layer.shape[:2]
    if math.hypot(M[0][0], M[1][0]) < .62:                       # shrink cleanly first
        layer = MIPS.memo(id(layer), lambda: (layer, cv2.resize(layer, (w // 2, h // 2), interpolation=cv2.INTER_AREA)))[1]
        M = M @ np.array([[w / (w // 2), 0, 0], [0, h / (h // 2), 0], [0, 0, 1]]); h, w = layer.shape[:2]
    p = M[:2, :2] @ np.array([[0, w, 0, w], [0, 0, h, h]], float) + M[:2, 2:3]
    x0, y0 = max(0, int(p[0].min())), max(0, int(p[1].min())); x1, y1 = min(W, int(p[0].max()) + 2), min(H, int(p[1].max()) + 2)
    if x1 <= x0 or y1 <= y0: return
    m = M[:2].copy(); m[0, 2] -= x0; m[1, 2] -= y0
    q = cv2.warpAffine(layer, m, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT).astype(np.float32)
    rgb = q[..., :3] * gain if gain is not None else q[..., :3]
    roi = frame[y0:y1, x0:x1]
    roi *= 1 - q[..., 3:] / 255; roi += rgb
MIPS = LRU(60)

def mat(sx, sy, rot, ax, ay, tx, ty):
    """scale and turn round the layer point (ax, ay), then put that point at (tx, ty)"""
    c, s = math.cos(rot), math.sin(rot)
    a = np.array([[c * sx, -s * sy, 0], [s * sx, c * sy, 0], [0, 0, 1.0]])
    a[0, 2] = tx - (a[0, 0] * ax + a[0, 1] * ay); a[1, 2] = ty - (a[1, 0] * ax + a[1, 1] * ay)
    return a

# ---------- faces, drawn in head units (x right, z up, head centre at 0, 0) ----------
S2 = 2                                                            # supersampling
FX, FZ, FW, FH = -.68, .50, 1.36, 1.20                            # face patch
def shade(c, k): return tuple(int(max(0, min(255, v * k))) for v in c)
def blendc(a, b, f): return tuple(int(x + (y - x) * f) for x, y in zip(a, b))

class Pen:
    """draws polygons that wrap round the head when it is turned"""
    def __init__(s, yaw):
        s.yaw = math.radians(yaw); s.k = PPU * S2
        s.im = Image.new("RGBA", (int(FW * s.k), int(FH * s.k)), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)
    def pt(s, x, z):
        r = .515 * math.sqrt(max(.2, 1 - (z / .62) ** 2)) if z > 0 else .53 * (1 - .2 * min(1, -z / .66) ** 2)
        t = math.asin(max(-1, min(1, x / r))) - s.yaw
        return ((r * math.sin(t) - FX) * s.k, (FZ - z) * s.k)
    def poly(s, pts, fill): s.d.polygon([s.pt(*p) for p in pts], fill=fill)
    def oval(s, x, z, rx, rz, fill, n=40): s.poly([(x + rx * math.cos(a), z + rz * math.sin(a)) for a in (math.tau * i / n for i in range(n))], fill)
    def stroke(s, pts, w0, w1, fill, w2=None):
        """tapered line: width w0 at the start, w1 in the middle, w2 at the end"""
        w2 = w0 if w2 is None else w2; n = len(pts); up, dn = [], []
        for i, (x, z) in enumerate(pts):
            f = i / (n - 1); w = w0 + (w1 - w0) * math.sin(math.pi * f / 1) if f < .5 else w2 + (w1 - w2) * math.sin(math.pi * f)
            a, b = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]; L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
            nx, nz = -(b[1] - a[1]) / L * w / 2, (b[0] - a[0]) / L * w / 2
            up.append((x + nx, z + nz)); dn.append((x - nx, z - nz))
        s.poly(up + dn[::-1], fill)
        for (x, z), w in ((pts[0], w0), (pts[-1], w2)): s.oval(x, z, w / 2, w / 2, fill, 14)
    def layer(s): return Pen(math.degrees(s.yaw))
    def clip(s, other, mask):
        a = np.asarray(other.im).copy(); a[..., 3] = (a[..., 3].astype(np.uint16) * np.asarray(mask.im)[..., 3] // 255).astype(np.uint8)
        s.im.alpha_composite(Image.fromarray(a)); s.d = ImageDraw.Draw(s.im)
    def soft(s, x, z, rx, rz, col, blur):
        o = s.layer(); o.oval(x, z, rx, rz, col); s.haze(o, col, blur)
    def haze(s, o, col, blur):
        """blur only the coverage, so the colour stays clean at the edges"""
        a = o.im.getchannel("A").filter(ImageFilter.GaussianBlur(blur * s.k)); q = Image.new("RGBA", s.im.size, (*col[:3], 255)); q.putalpha(a)
        s.im.alpha_composite(q); s.d = ImageDraw.Draw(s.im)
    def done(s):
        im = np.asarray(s.im.resize((s.im.width // S2, s.im.height // S2), Image.BOX).convert("RGBa"))
        return im

class Person:
    near = 1.0
    def __init__(s, name, cast):
        extra, look = dict(cast[1]), LOOK.get(name, {})
        look = {**extra, **look, **{k: extra[k] for k in ("build", "age", "extra", "pants", "eyes", "height", "sig", "accent") if k in extra}}
        s.name = name
        s.style = look.get("style", "ponytail")
        if s.style not in STYLES: s.style = "short"
        s.build = look.get("build") or {"pigtails": "kid", "ponytail": "teen", "long": "teen", "curls": "teen", "bob": "woman", "bun": "woman"}.get(s.style, "man")
        s.fem = s.style not in ("short", "spiky")
        s.hair, s.skin, s.shirt = (tuple(look.get(k, d)) for k, d in (("hair", (92, 52, 30)), ("skin", (246, 200, 164)), ("shirt", (70, 110, 190))))
        s.pants, s.iris = tuple(look.get("pants", (62, 74, 110))), tuple(look.get("eyes", (92, 66, 46)))
        s.sig = [q for q in str(look.get("sig", "")).replace(",", " ").split() if q in ON_HEAD + ON_CHEST]; s.accent = tuple(look.get("accent", (236, 78, 96)))
        s.age, s.extra, s.glasses, s.k = look.get("age", 0), look.get("extra", ""), look.get("glasses", 0), look.get("height", 1.0)
        s.hf = BUILDS[s.build]
        s.neck = 1.755 * s.hf                                     # head centre sits .56 above the neck
        s.line = blendc(shade(s.skin, .30), (50, 22, 28), .5)
        lum = sum(s.hair) / 3
        s.brow = shade(s.hair, .62 if lum > 90 else .85)
        s.real = all(is_real(f"{q}_{s.style}_{y}") for q in ("face", "hairf") for y in (-26, 0, 26))
        s.bodies, s.heads, s.eyes, s.mouths = LRU(5), LRU(3), LRU(260), LRU(260)

    def body(s, pose, key=None):
        def make():
            im, x, y = tint(f"body_{s.build}_{pose}", s.skin, s.shirt, s.pants, key)
            cy, cx = (2.28 - s.neck + .02) * PPU - y, 1.5 * PPU - x                   # soft shadow of the chin on neck and chest
            yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]].astype(np.float32); v = np.clip(1 - np.hypot((xx - cx - 14) / (.62 * PPU), (yy - cy) / (.36 * PPU)), 0, 1)
            return np.concatenate([(im[..., :3] * (1 - .58 * (v * v * (3 - 2 * v)))[..., None]).astype(np.uint8), im[..., 3:]], -1), x, y
        return s.bodies.memo((pose, key), make)
    def head(s, yaw, key=None):
        def make():
            back = tint(f"back_{s.style}_{yaw}", s.skin, s.shirt, s.hair, key) if s.style in ("bob", "long", "curls") else None
            im, x, y = tint(f"{'face' if s.real else 'head'}_{s.style}_{yaw}", s.skin, s.shirt, s.hair, key)
            glow = None
            if key:                                                       # the painted eyes and mouth must darken and brighten with the face
                flat = tint(f"{'face' if s.real else 'head'}_{s.style}_{yaw}", s.skin, s.shirt, s.hair)[0]; f, g = (cv2.GaussianBlur(q[..., :3].astype(np.float32).sum(-1), (0, 0), 14) + 8 for q in (flat, im)); glow = np.clip(g / f, .45, 1.25)[..., None]
            worn = [tint(f"acc_{q}_{s.style}_{yaw}", s.skin, s.accent, s.hair, key) for q in s.sig if q in ON_HEAD]
            if s.real: worn.insert(0, tint(f"hairf_{s.style}_{yaw}", s.skin, s.shirt, s.hair, key))
            im = im.copy(); s.paint(im, s.base(yaw), x, y, glow); return (im, x, y), back, worn, glow
        return s.heads.memo((yaw, key), make)
    @staticmethod
    def paint(im, patch, x, y, glow=None):
        """lay a face patch over the head picture (both premultiplied)"""
        px, py = int((FX + 1.3) * PPU) - x, int((1.15 - FZ) * PPU) - y
        h, w = patch.shape[:2]; x0, y0, x1, y1 = max(0, px), max(0, py), min(im.shape[1], px + w), min(im.shape[0], py + h)
        q = patch[y0 - py:y1 - py, x0 - px:x1 - px]; r = im[y0:y1, x0:x1]
        if glow is not None: q = np.concatenate([np.minimum(q[..., :3] * glow[y0:y1, x0:x1], 255).astype(np.uint8), q[..., 3:]], -1)
        a = r[..., 3:].astype(np.uint16)                          # never paint outside the head
        q = q.astype(np.uint16) * a // 255
        im[y0:y1, x0:x1] = np.minimum(q + r.astype(np.uint16) * (255 - q[..., 3:]) // 255, 255).astype(np.uint8)          # brightened paint may pass 255: clip, never wrap

    def base(s, yaw):
        """parts of the face that never move"""
        p = Pen(yaw); warm = blendc(s.skin, (232, 84, 84), .55)
        for x in (-.29, .29): p.soft(x, -.185, .085, .055, (*warm, 100 if s.fem else 50), .032)
        p.soft(0, -.152, .040, .013, (*shade(s.skin, .62), 90), .010)
        if "stubble" in s.extra:
            o = [(math.cos(a) * .42, -.14 + math.sin(a) * .47) for a in (math.radians(v) for v in range(190, 351, 8))]
            q = p.layer(); q.poly(o + [(.30, -.20), (.13, -.19), (0, -.175), (-.13, -.19), (-.30, -.20)], (*shade(s.hair, .7), 22))
            p.haze(q, shade(s.hair, .7), .022)
        if "freckles" in s.extra:
            for x, z in ((.25, -.125), (.31, -.105), (.29, -.155), (.36, -.14), (.22, -.16)):
                for q in (-1, 1): p.oval(q * x, z, .0085, .0085, (*blendc(s.skin, (150, 74, 40), .6), 190), 12)
        if s.age > 1:
            col = (*shade(s.skin, .70), 130)
            for q in (-1, 1):
                p.stroke([(q * (.15 + .13 * i / 8), -.128 - .020 * math.sin(math.pi * i / 8)) for i in range(9)], .002, .008, col)
                if s.age > 1:
                    p.stroke([(q * (.165 + .05 * math.sin(math.pi * i / 16)), -.17 - .10 * i / 8) for i in range(9)], .002, .009, col)
                    for dz in (-.02, .02): p.stroke([(q * (.375 + .05 * i / 5), .02 + dz * (1 + i / 3)) for i in range(6)], .006, .006, col, .002)
        return p.done()

    def eye_patch(s, yaw, mood, lid, look, lookz):
        if s.real and not s.glasses:
            p = Pen(yaw); real_faces.eyes(s, p, mood, lid, look, lookz, FACE, shade, blendc); return p.done()
        up, low, tilt, bh, bt, second, isz, _ = FACE[mood]
        p = Pen(yaw); ink = (*s.line, 255)
        for q in (-1, 1):
            cx, cz, rx = q * .204, .0, .126
            hu, hl = .176 * up * (1 - lid), .122 * low * (1 - .55 * lid)
            xs = [math.cos(math.pi * i / 26) for i in range(27)]                      # outer(+) to inner(-) for the right eye
            tl = lambda u: (tilt + .012) * u                                           # u: +1 = outer corner
            upper = [(cx + q * u * rx, cz + tl(u) + hu * (1 - abs(u) ** 2.4) ** .62) for u in xs]
            lower = [(cx + q * u * rx, cz + tl(u) - hl * (1 - abs(u) ** 2.4) ** .62) for u in xs]
            if hu > .020:
                m = p.layer(); m.poly(upper + lower[::-1], (255, 255, 255, 255))
                e = p.layer(); e.oval(cx, cz, rx * 1.3, .24, (253, 251, 250, 255))
                ix, iz, ir = cx + look * .034, cz + .014 + lookz * .03, .104 * isz
                e.oval(ix, iz, ir * 1.06, ir * 1.16, (*shade(s.iris, .42), 255)); e.oval(ix, iz, ir * .95, ir * 1.05, (*s.iris, 255))
                up_ = e.layer(); up_.oval(ix, iz + ir * .62, ir * .95, ir * .62, (*shade(s.iris, .45), 170)); e.haze(up_, shade(s.iris, .45), .016)       # darker at the top, glowing at the bottom
                gl = e.layer(); gl.oval(ix, iz - ir * .56, ir * .60, ir * .36, (*blendc(s.iris, (255, 236, 200), .55), 235)); e.haze(gl, blendc(s.iris, (255, 236, 200), .55), .012)
                e.oval(ix, iz, ir * .48, ir * .56, (22, 14, 20, 255))
                e.oval(ix - ir * .36, iz + ir * .46, ir * .29, ir * .33, (255, 255, 255, 255)); e.oval(ix + ir * .38, iz - ir * .40, ir * .13, ir * .14, (255, 255, 255, 230))
                sh = p.layer(); sh.poly([(x, z + .02) for x, z in upper] + [(x, z - .042) for x, z in upper][::-1], (60, 40, 70, 80))   # lid shadow
                e.haze(sh, (60, 40, 70), .010)
                p.clip(e, m)
                p.stroke(lower[2:-6], .003, .006, (*shade(s.skin, .50), 170))
                p.stroke([(x, z + .034) for x, z in upper[2:-5]], .002, .007, (*shade(s.skin, .62), 170))
            else:
                upper = [(cx + q * u * rx, cz - .035 - .030 * (1 - u * u)) for u in xs]
            p.stroke(upper, .016 if s.fem else .012, .032 if s.fem else .024, ink, .006)
            if s.fem:
                ox, oz = upper[0]
                for k_, (dx, dz) in enumerate(((.050, .026), (.040, .042), (.024, .046))):
                    bx, bz = upper[k_ * 3]; p.stroke([(bx, bz), (bx + q * dx * .65, bz + dz * .35), (bx + q * dx, bz + dz)], .017, .013, ink, .002)
            lift = bh + (second if q > 0 else 0) - lid * .012
            hw = .122
            pts = [(q * (.215 + hw * u), .285 + lift + bt * u + .024 * (1 - u * u)) for u in (i / 8 - 1 for i in range(17))]    # inner to outer
            p.stroke(pts, .024 if s.fem else .032, .032 if s.fem else .046, (*s.brow, 255), .006)
        if s.glasses:
            fr = (*blendc(shade(s.shirt, .45), (40, 34, 44), .6), 255)
            for q in (-1, 1):
                ring = lambda r: [(q * .215 + r * 1.08 * math.copysign(abs(math.cos(a)) ** .8, math.cos(a)), .0 + r * math.copysign(abs(math.sin(a)) ** .8, math.sin(a))) for a in (math.tau * i / 60 for i in range(61))]
                g = p.layer(); g.poly(ring(.168), (214, 236, 255, 34)); g.poly([(q * .215 - .10, .13), (q * .215 - .045, .15), (q * .215 - .11, -.10), (q * .215 - .15, -.04)], (255, 255, 255, 60)); p.im.alpha_composite(g.im); p.d = ImageDraw.Draw(p.im)
                r = ring(.170)
                for a, b in zip(r, r[1:]): p.d.line([p.pt(*a), p.pt(*b)], fill=fr, width=int(.016 * p.k)); p.oval(*a, .008, .008, fr, 10)
                p.stroke([(q * .39, .03), (q * .43, .035), (q * .47, .035)], .020, .020, fr)
            p.stroke([(-.040, .025), (0, .042), (.040, .025)], .018, .022, fr)
        return p.done()

    def mouth_patch(s, yaw, mood, op, wide, t_wave):
        if s.real:
            p = Pen(yaw * .74); real_faces.mouth(s, p, mood, op, wide, FACE, shade, blendc); return s.whisker(p)
        corner = FACE[mood][7]; p = Pen(yaw); ink = (*s.line, 255)
        cz = -.330
        corner *= 1 + .6 * min(0, wide); w = .124 * (1 + .30 * wide) * (1.10 if mood == "happy" else .92 if mood in ("sad", "nervous", "angry") else 1)
        us = [i / 12 - 1 for i in range(25)]
        side = lambda u: corner * u * u * ((.25 if u < 0 else 1.5) if mood == "smug" else 1)
        if op < .06:
            if mood == "shock": op = .55; w = .058; wide = -1
            elif mood == "nervous":
                p.stroke([(u * w, cz + .012 * math.sin(u * 7.5 + t_wave)) for u in us], .012, .020, ink)
            else:
                mid = [(u * w, cz - corner * .45 + side(u)) for u in us]
                if s.fem and s.age:
                    tone = blendc(s.skin, (188, 62, 80), .60)
                    p.poly([(x, z + .024 * (1 - u * u) * (1 - .30 * math.exp(-(u / .16) ** 2))) for (x, z), u in zip(mid, us)] + [(x, z - .036 * (1 - u * u) ** .8) for (x, z), u in zip(mid, us)][::-1], (*tone, 255))
                    p.soft(0, cz - corner * .45 - .018, .034, .006, (*blendc(tone, (255, 255, 255), .5), 150), .006)
                p.stroke(mid, .009, .016 if s.fem else .021, ink)
            if op < .06:
                p.soft(0, cz - .055 - max(0, corner) * .5, .05, .008, (*shade(s.skin, .62), 110), .008)
                return s.whisker(p)
        h = .200 * op
        base = [(u * w, cz + .012 + side(u) * .85) for u in us]
        upper = [(x, z + h * .22 * (1 - u * u) - max(0, corner) * .25 * (1 - u * u)) for (x, z), u in zip(base, us)]
        lower = [(x, z - h * .95 * (1 - abs(u) ** 2.6) ** .75) for (x, z), u in zip(base, us)]
        m = p.layer(); m.poly(upper + lower[::-1], (255, 255, 255, 255))
        e = p.layer(); e.oval(0, cz, .4, .4, (92, 24, 38, 255)); e.oval(0, cz - h * .92, w * .72, h * .46, (226, 96, 108, 255))
        if wide > -.45: e.poly([(x, z + .02) for x, z in upper] + [(x * .96, z - .010 - .17 * h) for x, z in upper][::-1], (252, 248, 244, 255))
        p.clip(e, m)
        lip = (*blendc(s.skin, (196, 62, 82), .62), 255) if s.fem else ink
        p.stroke(upper, .008, .017, lip); p.stroke(lower, .008, .019, lip)
        p.soft(0, cz - h * .95 - .045, .055, .008, (*shade(s.skin, .62), 100), .009)
        return s.whisker(p)

    def whisker(s, p):
        if "mustache" in s.extra:
            for q in (-1, 1):
                p.poly([(q * x, z) for x, z in ((0, -.196), (.03, -.186), (.07, -.182), (.11, -.192), (.15, -.216), (.18, -.248), (.205, -.292), (.17, -.290), (.13, -.284), (.09, -.278), (.05, -.270), (0, -.256))], (*s.hair, 255))
                p.stroke([(q * .03, -.196), (q * .10, -.210), (q * .17, -.252)], .003, .011, (*blendc(s.hair, (255, 255, 255), .45), 200))
        return p.done()

    def draw(s, frame, cx, foot, ppu, pose, flip, yaw, mood, lid, look, lookz, op, wide, bob, tilt, nod, squash, gain, tear=0, swing=0.0, key=None):
        """foot: screen y of the soles; bob/nod in units, tilt in radians"""
        k = ppu / PPU * s.k; g = np.array(gain, np.float32)
        (hd, hx, hy), back, worn, glow = s.head(yaw, key)
        neck_y = foot - s.neck * ppu * s.k * (1 + squash)
        hc = (cx + tilt * -.35 * ppu + bob * ppu, neck_y - .590 * ppu * s.k - nod * ppu)          # head centre on screen
        hm = lambda x, y: mat(k, k, tilt, 1.3 * PPU - x, (1.15 + .5) * PPU - y, cx + bob * ppu * .8, neck_y - .090 * ppu * s.k - nod * ppu)
        if back: comp(frame, sway(back[0], back[2], swing) if s.real else back[0], hm(back[1], back[2]), g * .86)
        side = (({"L": "R", "R": "L"}[key[0]], *key[1:]) if flip else key) if key else None          # a mirrored body needs the light from the other side
        b, bx, by = s.body(pose, side); sx = -k if flip else k
        comp(frame, b, mat(sx, k * (1 + squash), 0, 1.5 * PPU - bx, 2.28 * PPU - by, cx, foot) + np.array([[0, bob * .9 * ppu / max(1, 2.0 * PPU) * -1, bob * .9 * ppu * (2.28 * PPU - by) / (2.0 * PPU)], [0, 0, 0], [0, 0, 0]]), g)
        for q in s.sig:
            if q in ON_CHEST:
                c, qx, qy = s.bodies.memo(q, lambda: tint(f"neck_{q}_{s.build}", s.skin, s.accent, s.pants))
                comp(frame, c, mat(sx, k * (1 + squash), 0, 1.5 * PPU - qx, 2.28 * PPU - qy, cx + bob * .9 * ppu * .8, foot), g)
        im = hd.copy()
        lid, look, lookz, op, wide = round(lid * 5) / 5, round(look * 4) / 4, round(lookz * 2) / 2, round(op * 8) / 8, round(wide * 2) / 2
        s.paint(im, s.mouths.memo((yaw, mood, op, wide), lambda: s.mouth_patch(yaw, mood, op, wide, 0)), hx, hy, glow)
        s.paint(im, s.eyes.memo((yaw, mood, lid, look, lookz), lambda: s.eye_patch(yaw, mood, lid, look, lookz)), hx, hy, glow)
        if tear:
            p = Pen(yaw); f = tear % 1
            for q, o in ((-1, 0), (1, .45)):
                z = -.12 - .30 * ((f + o) % 1); p.oval(q * .25, z, .020, .028, (150, 210, 250, 230)); p.poly([(q * .25 - .016, z + .012), (q * .25 + .016, z + .012), (q * .25, z + .058)], (150, 210, 250, 230)); p.oval(q * .25 - .007, z - .004, .006, .009, (255, 255, 255, 240))
            s.paint(im, p.done(), hx, hy)
        comp(frame, im, hm(hx, hy), g)
        for n, (c, qx, qy) in enumerate(worn): comp(frame, sway(c, qy, swing) if s.real and n == 0 else c, hm(qx, qy), g)
        return hc

class Rig:
    """a character rendered in Blender in finished parts (art/bl_rig.py): body per pose, head per mood and turn, eye and mouth pieces.
    Same outside as Person. Sizes come from assets/rigs.json (metres)"""
    real, style, sig, k = True, "curls", (), 1.0
    def __init__(s, name):
        q = RIGS[RIGS["who"][name]]; s.HEAD, s.BODY, s.EYES, s.MOUTH, s.PIVOT, s.MID, s.U, s.near = (q[k] for k in ("HEAD", "BODY", "EYES", "MOUTH", "pivot", "mid", "unit", "near"))      # near: how much bigger in close shots
        s.name, s.base, s.neck, s.pics, s.faces, s.bodies = name, RIGS["who"][name].split("_")[0], s.MID / s.U - .59, LRU(40), LRU(24), LRU(24)
        s.reach = {p: [q for q in range(40, 120) if is_real(f"rig_{name}_body_{p}_{q:03d}")] for p in ARMS}
        s.RES = Image.open(find(f"rig_{name}_head_happy_0")).width / (s.HEAD[1] - s.HEAD[0])                      # picture pixels per metre
    def pic(s, part):
        def make():
            q = load(f"rig_{s.name}_{part}"); return (np.concatenate([q[..., :3] * q[..., 3:], q[..., 3:]], -1) * 255 + .5).astype(np.uint8)
        return s.pics.memo(part, make)
    def body(s, pose, reach):
        """(picture without its empty margins, x and y of its corner, pixels per metre)"""
        if not s.reach.get(pose) and not is_real(f"rig_{s.name}_body_{pose}"): pose = "idle"
        q = min(s.reach.get(pose, ()), key=lambda v: abs(v / 100 - reach), default=None)
        def make():
            im = s.pic(f"body_{pose}" + (f"_{q:03d}" if q else "")); x, y, w, h = cv2.boundingRect(im[..., 3]); return im[y:y + h, x:x + w].copy(), x, y, im.shape[1] / (s.BODY[1] - s.BODY[0])
        return s.bodies.memo((pose, q), make)
    @staticmethod
    def shapes(lid, look, op, wide):
        """which mouth and which eyes (None = as in the head picture)"""
        m = None if op < .07 else ("o1" if op < .4 else "o2") if wide < -.3 else ("e1" if op < .35 else "e2") if wide > .3 and op < .6 else "a1" if op < .3 else "a2" if op < .62 else "a3"
        e = "shut" if lid > .72 else "half" if lid > .45 else None if abs(look) < .2 else ("l" if look < 0 else "r") + ("1" if abs(look) < .6 else "2")
        return m, e
    def face(s, mood, yaw, mouth, eyes):
        def make():
            n = f"{mood}_{yaw}"; im = s.pic("head_" + n).copy()
            low = min(np.nonzero(im[:, round((x - s.HEAD[0]) * s.RES), 3] > 250)[0].max() for x in ((-.02, 0, .02) if s.base == "rain" else (0,))) - 3; im[low:low + 50] = im[low]                 # longer neck: no gap in the collar when the head lifts
            soft = mouth if isinstance(mouth, tuple) else (mouth, None)           # (old, new): the one film frame between two mouth shapes
            for kind, q, box, share in (("mouth", soft[0], s.MOUTH, 1), ("mouth2", soft[1], s.MOUTH, .5), ("eyes", eyes, s.EYES, 1)):
                kind = kind.rstrip("2")
                if share < 1 and isinstance(mouth, tuple) and not q:             # towards the closed mouth of the head picture
                    h, w = s.pic(f"mouth_{n}_{soft[0]}").shape[:2]; x, y = round((box[0] - s.HEAD[0]) * s.RES), round((s.HEAD[3] - box[3]) * s.RES)
                    z = im[y:y + h, x:x + w]; z[:] = ((z.astype(np.uint16) + s.pic("head_" + n)[y:y + h, x:x + w]) // 2).astype(np.uint8) if y + h < low else z; continue
                if not q or not is_real(f"rig_{s.name}_{kind}_{n}_{q}"): continue
                p = s.pic(f"{kind}_{n}_{q}"); h, w = p.shape[:2]; x, y = round((box[0] - s.HEAD[0]) * s.RES), round((s.HEAD[3] - box[3]) * s.RES)
                e = lambda n_: np.clip(np.minimum(np.arange(n_), np.arange(n_)[::-1]) / 26, 0, 1).astype(np.float32); m = (e(h)[:, None] * e(w)[None])[..., None]       # soft edge, so no seam shows
                m = m * share; r = im[y:y + h, x:x + w]; r[:] = (p * m + r * (1 - m) + .5).astype(np.uint8)
            return im
        return s.faces.memo((mood, yaw, mouth, eyes), make)
    def draw(s, frame, cx, foot, ppu, pose, flip, yaw, mood, lid, look, lookz, op, wide, bob, tilt, nod, squash, gain, tear=0, swing=0.0, key=None, reach=1.0, other=None, share=0.0, mouth=0):
        # never mirrored: the light in the pictures comes from the left, like the window
        k, g = ppu / s.U / s.RES, np.array(gain, np.float32); up = s.PIVOT * ppu / s.U * (1 + squash)
        side = lambda im, swing: hang(im, (s.HEAD[3] - 1.06) * s.RES, s.RES, swing, -s.HEAD[0] * s.RES) if s.base == "ellie" and abs(swing) > 1e-4 else im
        m, e = s.shapes(lid, look, op, wide); m = m if mouth == 0 else mouth
        hd = side(s.face(mood, yaw, m, e), swing); hm = mat(k, k, tilt, -s.HEAD[0] * s.RES, (s.HEAD[3] - s.PIVOT) * s.RES, cx + bob * ppu, foot - up + max(-.02, min(.02, -nod * .5)) * ppu); comp(frame, hd, hm, g)
        b, bx, by, res = s.body(pose, reach); k2 = ppu / s.U / res; sole = s.BODY[3] * res - by
        m = mat(k2, k2 * (1 + squash), 0, -s.BODY[0] * res - bx, sole, cx, foot); lean = bob * ppu / (s.PIVOT * res)     # feet stay, shoulders move with the head
        m[0, 1] -= lean; m[0, 2] += lean * sole
        if share > 0 and other:                                         # the film frame where one gesture becomes the next
            o, ox, oy, ores = s.body(other, .5); k3 = ppu / s.U / ores; so = s.BODY[3] * ores - oy; q = mat(k3, k3 * (1 + squash), 0, -s.BODY[0] * ores - ox, so, cx, foot)
            ln = bob * ppu / (s.PIVOT * ores); q[0, 1] -= ln; q[0, 2] += ln * so; f2 = frame.copy(); comp(frame, b, m, g); comp(f2, o, q, g); frame *= 1 - share; frame += f2 * share
        else: comp(frame, b, m, g)
        if tear:                                                          # a small drop wells up under the eye and runs down the cheek, always on the face
            q = np.zeros((60, 44, 4), np.uint8); cv2.ellipse(q, (22, 34), (8, 13), 0, 0, 360, (165, 196, 214, 215), -1, cv2.LINE_AA); cv2.circle(q, (19, 29), 3, (235, 244, 250, 235), -1, cv2.LINE_AA)
            deep, wide_ = (.036, .046) if s.base != "ellie" else (.034, .052)
            for d, o in ((1, 0), (-1, .5)):
                x = (tear + o) % 1.0; fall = max(0, x - .25) / .75; a = min(1, x / .12, (1 - x) / .18)
                if tear + (0 if o == 0 else -.5) < 0 or a <= 0: continue
                mx, mz = d * wide_ * (.86 if d * yaw > 0 else 1.0) + yaw / 26 * -.030, (s.EYES[2] + s.EYES[3]) / 2 - deep - .042 * fall ** 1.6
                X, Y, _ = hm @ np.array([(mx - s.HEAD[0]) * s.RES, (s.HEAD[3] - mz) * s.RES, 1.0]); z = k * (.55 + .45 * min(1, x / .25)); comp(frame, (q * a).astype(np.uint8), mat(z, z, tilt, 22, 34, X, Y), g)

def hang(im, y0, res, swing, mid):
    """the loose hair beside and below the face (from row y0 down) trails behind the head; face, neck and headphones stay"""
    h, w = im.shape[:2]; d = np.clip((np.arange(h, dtype=np.float32) - y0) / res, 0, None); x = np.abs(np.arange(w, dtype=np.float32) - mid) / res
    dx = (swing * res * 1.6 * d)[:, None] * np.clip((x - .055) / .05, 0, 1)[None]
    y = np.repeat(np.arange(h, dtype=np.float32)[:, None], w, 1); return cv2.remap(im, np.arange(w, dtype=np.float32)[None] - dx, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)

ARMS = ("gesture", "open", "clasp", "shock")
SAYS = (("open", {"why", "how", "what", "who", "where", "when", "everyone", "everybody", "everything", "nobody", "nothing", "all", "anyone", "whole", "really"}),
        ("clasp", {"i", "i'm", "i'll", "i've", "i'd", "me", "my", "mine", "sorry", "please", "family", "love", "heart", "promise", "miss", "trust"}))
def phrases(s):
    """[(start, words)] of a line, on the same clock as the captions"""
    words = s.get("show", s.get("say") or "").split(); total, acc, out = sum(len(w) + 2 for w in words) or 1, 0, []
    for k, w in enumerate(words):
        if k == 0 or words[k - 1][-1] in ".,!?:;" and words[k - 1][-2:] not in ("s.", "r."): out.append([s["start"] + s["lead"] + acc / total * s["speech"] * .9, []])
        out[-1][1].append(w); acc += len(w) + 2
    return out

KIDS = ("zoe", "maya")
def gestures(s, mood, cuts, who, i):
    """[(time, pose)] for the speaker: every phrase gets the gesture its words ask for. Poses that can swing change in the open;
    folded arms, hands on hips and pointing only change behind a camera cut. A cut alone never changes the pose."""
    if s.get("hold") in ("phone", "card"): return [(s["start"], s["hold"])]
    out, mine = [], [c[0] for c in cuts if c[2] == i and c[0] > s["start"] + .01]; k0 = rnd(who, i).randrange(2)
    for k, (at, words) in enumerate(phrases(s) or [[s["start"], []]]):
        w = {x.strip(".,!?\"'").lower() for x in words}; asks = words and words[-1][-1:] == "?"
        said = next((q for q, keys in SAYS if w & keys), None)
        if mood == "angry": want = "point" if w & {"you", "your", "you're", "she", "he", "they", "that", "this"} else ("hips", "crossed")[(k0 + k) % 2]
        elif mood == "smug": want = "gesture" if asks else ("crossed", "hips")[(k0 + k) % 2]
        elif mood == "shock": want = "shock" if k == 0 else "open"
        elif mood in ("sad", "nervous"): want = "open" if asks else said or "clasp"
        else: want = "open" if asks else said or "gesture"
        if k == 0: out = [(s["start"], want)]; continue
        now = out[-1][1]
        if at - out[-1][0] < 1.2 or s["start"] + s["lead"] + s["speech"] - at < .5: continue
        if want in ARMS and now in ARMS: out.append((at - .12, want))                     # the hands lead the words a little; the same pose again = a fresh beat
        elif want != now:
            c = min(mine, key=lambda q: abs(q - at), default=None)
            if c is not None and c - out[-1][0] > .8: out.append((c, want))
    return [(a, "open" if q == "clasp" and who in KIDS else q) for a, q in sorted(out)]      # the children's folded hands cut into each other: never use them

DOWN, UP = .15, .20
def arms_of(plan_, t, s, talk):
    """(pose, reach, other pose, its reach, share of the other): from one pose to the next the arms drop half way and come up again"""
    k = max(0, max((q for q, (at, _) in enumerate(plan_) if at <= t), default=0)); at, pose = plan_[k]; u = t - at
    alive = .95 + .018 * math.sin(t * 2.3) + .11 * min(1, talk * 5); rise = lambda x: 1 - .5 * math.exp(-x / .11) * math.cos(9 * x)
    free = pose in ARMS; before = plan_[k - 1][1] if k else None
    if before in ARMS and free:
        if u < DOWN: q = 1 - .5 * ease(u / DOWN); return before, alive * q if before != pose else alive * (1 - .22 * ease(u / DOWN)), None, 0
        x = u - DOWN; mix = max(0, 1 - x / .067) * .5
        return (pose, alive * rise(x), before, mix) if before != pose else (pose, alive * (1 - .22 * math.exp(-x / .11) * math.cos(9 * x)), None, 0)
    rest = 1 - .12 * ease((t - s["start"] - s["lead"] - s["speech"]) / .5)                # the line is over: hands ease down
    return pose, alive * (1 - .05 * math.exp(-u / .15) if k == 0 else 1) * rest, None, 0

def listens(t, u): return .95 + .012 * math.sin(t * 1.7)

def mouths(op, wd):
    """one mouth picture per film frame: small wobbles of the sound do not change it, and none shows for less than two frames"""
    steps = (.07, .30, .62); lvl, sh, out = 0, 0, []; held = 9; now = None
    for o, w in zip(op, wd):
        up = sum(o > q + .035 for q in steps); dn = sum(o > q - .035 for q in steps); lvl = max(up, min(lvl, dn))
        sh = -1 if w < (-.22 if sh == -1 else -.38) else 1 if w > (.22 if sh == 1 else .38) else 0
        want = None if lvl == 0 else ("o1", "o1", "o2")[lvl - 1] if sh < 0 else ("e1", "e2", "a3")[lvl - 1] if sh > 0 else ("a1", "a2", "a3")[lvl - 1]
        if want != now and held >= 2: now, held = want, 0
        held += 1; out.append(now)
    return out

def finished(name):
    """does this character have every picture it cannot do without?"""
    return name in RIGS["who"] and is_real(f"rig_{name}_body_idle") and all(is_real(f"rig_{name}_head_{m}_{y}") for m in POSES for y in (-26, 0, 26))
def stand_ins(names, E):
    """who plays whom: a character without pictures of their own is played by someone who is not in the episode. CAST can name one: {"rig": "mom"}"""
    out = {n: n for n in names if finished(n)}; free = [n for n in RIGS["who"] if finished(n) and n not in out]
    for n in sorted(set(names) - set(out)):
        x, voice = E.CAST[n][1], E.CAST[n][4]; kid = x.get("kid", x.get("style") in ("pigtails", "ponytail")); base = "ellie" if kid else "snow" if voice[1] == "m" else "rain"
        fit = [q for q in free if q == x.get("rig")] or [q for q in free if RIGS["who"][q].startswith(base)]
        if fit: out[n] = min(fit, key=lambda q: rnd(n, q).random()); free.remove(out[n])
    return out
def people_of(shots): return {q for s in shots for q in [s.get("who"), *(p[0] for p in s.get("people", []) if isinstance(p, list))] if q}
def missing(spec, E):
    """what keeps an episode from the new look (nothing = ready); one look per episode, never a mix"""
    names = people_of(spec["shots"]); sets = {s.get("set", "room") for s in spec["shots"]}
    return sorted(names - set(stand_ins(names, E))) + sorted("set " + q for q in sets if not is_real("set_" + q))

def human(name, E, cast=None):
    n = (cast or {}).get(name, name); return Rig(n) if finished(n) else Person(name, E.CAST[name])

def sway(layer, y0, swing):
    """loose hair swings: rows further below the crown slide further sideways"""
    if abs(swing) < 1e-4: return layer
    h, w = layer.shape[:2]; d = np.clip((np.arange(h, dtype=np.float32) + y0 - .95 * PPU) / PPU, 0, None); dx = swing * 1.1 * PPU * d ** 1.5
    mx = np.arange(w, dtype=np.float32)[None] - dx[:, None]; my = np.repeat(np.arange(h, dtype=np.float32)[:, None], w, 1)
    return cv2.remap(layer, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)

def blob(w, h, a):
    y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]; v = np.clip(1 - np.sqrt(x * x + y * y), 0, 1); v = v * v * (3 - 2 * v)
    out = np.zeros((h, w, 4), np.uint8); out[..., 3] = v * a * 255; return out
SHADOW = blob(900, 260, .85)
LONG = (SHADOW * .72).astype(SHADOW.dtype)

# ---------- cards ----------
def row_times(shot):
    """seconds after the start of the shot at which each line of a bank letter clicks into place"""
    n = len(shot.get("rows", [])) if shot.get("item") == "statement" else 0
    return [.42 + min(.27, (shot["end"] - shot["start"]) * .45 / max(1, n)) * k for k in range(n)]

def card(shot, E, rows_in=99):
    """bank letter and birthday card in the new look; every other item keeps its old drawing"""
    item = shot.get("item"); f, INK, navy, gold = C.font, (44, 40, 56), (32, 58, 104), (214, 168, 78)
    if item == "statement":
        im = Image.new("RGBA", (900, 1000), (252, 250, 245, 255)); d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 900, 172), fill=navy); d.rectangle((0, 172, 900, 180), fill=gold)
        d.polygon((62, 78, 116, 40, 170, 78), fill=gold); d.rectangle((66, 128, 166, 140), fill=gold)
        for x in (76, 108, 140): d.rectangle((x, 84, x + 16, 122), fill=gold)
        d.text((200, 88), "FIRST TOWN BANK", font=f(56), fill="white", anchor="lm")
        d.text((62, 256), "Account: MAYA", font=f(58), fill=INK, anchor="lm")
        rows = shot.get("rows", []); step = min(140, 540 / max(1, len(rows)))
        for k, (left, right) in enumerate(rows[:rows_in]):
            y = 392 + k * step; col = (196, 44, 56) if right.startswith("-") else (28, 128, 84)
            if k % 2 == 0: d.rounded_rectangle((36, y - step * .46, 864, y + step * .46), 16, fill=(240, 243, 249))
            size = 50
            while f(size).getlength(left) + f(60).getlength(right) > 760 and size > 28: size -= 2
            d.text((62, y), left, font=f(size), fill=INK, anchor="lm"); d.text((838, y), right, font=f(60), fill=col, anchor="rm")
        size = 50
        while f(size).getlength(shot.get("label", "")) > 800 and size > 26: size -= 2
        d.line((62, 880, 838, 880), fill=(214, 216, 226), width=4); d.text((450, 935), shot.get("label", ""), font=f(size), fill=(96, 92, 112), anchor="mm")
        return im
    if item == "tendollar":
        im = Image.new("RGBA", (900, 1000), (255, 246, 232, 255)); d = ImageDraw.Draw(im); r = rnd("confetti")
        d.rectangle((0, 0, 900, 1000), fill=(255, 246, 232))
        for _ in range(70):
            x, y = r.randint(0, 900), r.choice((r.randint(0, 120), r.randint(860, 1000))); d.ellipse((x, y, x + 20, y + 20), fill=r.choice(((236, 130, 120), (246, 196, 92), (120, 180, 200), (150, 190, 130))))
        d.text((450, 205), "Happy Birthday", font=f(78), fill=(208, 66, 112), anchor="mm"); d.text((450, 305), "Maya", font=f(78), fill=INK, anchor="mm")
        d.rounded_rectangle((180, 420, 720, 680), 20, fill=(176, 214, 170)); d.rounded_rectangle((200, 440, 700, 660), 14, outline=(72, 140, 92), width=6); d.ellipse((370, 470, 530, 630), fill=(206, 232, 200))
        d.text((450, 550), "$10", font=f(104), fill=(30, 106, 62), anchor="mm"); d.text((450, 765), "- Mom & Dad", font=f(52), fill=INK, anchor="mm")
        if shot.get("label"):
            w = d.textlength(shot["label"], font=f(44)) / 2 + 26; d.rectangle((450 - w, 890, 450 + w, 960), fill=(255, 246, 232))      # keep the confetti off the words
            d.text((450, 925), shot["label"], font=f(44), fill=(120, 110, 126), anchor="mm")
        return im
    return E.card(shot)

def card_layer(im):
    """rounded corners and a soft drop shadow, premultiplied"""
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), 34, fill=255); im.putalpha(m)
    out = Image.new("RGBA", (im.width + 200, im.height + 200), (0, 0, 0, 0)); sh = Image.new("L", out.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle((100, 140, 100 + im.width, 140 + im.height), 34, fill=150)
    out.putalpha(sh.filter(ImageFilter.GaussianBlur(34))); out.alpha_composite(im, (100, 100))
    return np.asarray(out.convert("RGBa"))

# ---------- hidden clues ----------
def clue_picture(c, E):
    """a small thing for the background, premultiplied, its foot at the bottom centre; None if the item is unknown"""
    item = c.get("item")
    if item in ("photo", "note"):                                      # framed portrait of one or two characters / a short handwritten note
        im = Image.new("RGBA", (300, 340), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        if item == "photo":
            who = c.get("who") or []; who = [w for w in ([who] if isinstance(who, str) else who) if w in E.CAST and E.CAST[w][0] == "person"][:2]
            if not who: return None
            d.rounded_rectangle((4, 24, 296, 336), 14, fill=(112, 70, 40)); d.rounded_rectangle((10, 30, 290, 330), 10, fill=(168, 112, 66)); d.rectangle((28, 48, 272, 312), fill=(250, 246, 236))
            f = np.full((H, W, 3), (150, 186, 204), np.float32)          # the portrait: the same character, smiling
            for n, w in enumerate(who):
                P = human(w, E); q = 560 if len(who) == 1 else 430; x = 540 if len(who) == 1 else (330, 750)[n]
                P.draw(f, x, 860 + (P.neck + .59) * P.k * q, q, "idle", False, 0 if len(who) == 1 else (26, -26)[n], "happy", 0, 0, 0, 0, 0, 0, 0, 0, 0, (1, 1, 1))
            side = 1080; pic = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).crop((0, 360, side, 360 + int(side * 240 / 220))).resize((220, 240), Image.LANCZOS); im.paste(pic, (40, 60))
        else:
            d.polygon(((14, 30), (282, 16), (292, 326), (22, 336)), fill=(255, 236, 150)); d.polygon(((120, 8), (180, 5), (182, 34), (122, 37)), fill=(232, 226, 208, 230))
            text = str(c.get("text", "?")); size = 74
            while size > 26 and (len(C.wrap(text, C.font(size), 230)) * size * 1.15 > 250 or max(C.font(size).getlength(w) for w in text.split() or ["?"]) > 230): size -= 3
            ls = C.wrap(text, C.font(size), 230)
            for n, l in enumerate(ls): d.text((153, 186 + (n - (len(ls) - 1) / 2) * size * 1.15), l, font=C.font(size), fill=(52, 48, 66), anchor="mm")
        return np.asarray(im.convert("RGBa")), .40
    p = os.path.join(A, f"prop_{item}.webp")
    if not os.path.exists(p): return None
    im = Image.open(p).convert("RGBA"); im = im.crop((0, 0, im.width, int(.92 * PPU) + 4))       # foot of the thing at z = 0
    return np.asarray(im.convert("RGBa")), {"cap": .34, "trophy": .40, "key": .32}.get(item, .32)

def place_clues(spec, shots, cuts, E):
    """{set: [(picture, x, foot y, scale)]}: every clue goes to the free spot that stays in view longest"""
    out, used = {}, set(); todo = spec.get("clues") or ([spec["clue"]] if spec.get("clue") else [])
    for c in todo:
        set_, pic = c.get("set"), clue_picture(c, E)
        if set_ not in SPOTS or pic is None: print(f"note: clue {c} skipped (set: {', '.join(SPOTS)}; item: {', '.join(CLUES)}; photo needs \"who\")"); continue
        def seen(p):
            total = 0.0
            for a, b, i, kind, n in cuts:
                s = shots[i]
                if s.get("set") != set_ or kind == "photo" or p[1] - 60 < lines_bottom(s) or REAL and s.get("say") and p[1] > 1330: continue
                if kind == "wide": total += (b - a) * all(abs(p[0] - q[1]) > 165 for q in s["people"])
                elif kind == "full": total += (b - a) * (abs(p[0] - 540) > 185)
            return total
        free = [p for p in SPOTS[set_] if (set_, p) not in used]
        if not free: print(f"note: no room for another clue in {set_}"); continue
        best = max(free, key=seen); used.add((set_, best)); out.setdefault(set_, []).append((pic[0], *best, pic[1]))
        print(f"clue: {c['item']} in {set_}, in clear view for {seen(best):.1f} s")
    return out

# ---------- satisfying moments: short films rendered by art/bl_clips.py, asked for with "clip": "NAME" on any shot ----------
def clip_info(name):
    """(film, {frames, marks}) or None; marks = sound name -> second of contact"""
    for d in (REAL, A):
        p = os.path.join(d, "clips", str(name)) if d else ""
        if p and os.path.exists(p + ".mp4") and os.path.exists(p + ".json"): return p + ".mp4", json.load(open(p + ".json"))

class Film:
    """pictures of a clip by number; reads forward when it can"""
    def __init__(s, path): s.v, s.at, s.im = cv2.VideoCapture(path), -1, None
    def __getitem__(s, k):
        if k < s.at or k > s.at + 12: s.v.set(cv2.CAP_PROP_POS_FRAMES, k); s.at = k - 1
        while s.at < k:
            ok, im = s.v.read(); s.at += 1
            if ok: s.im = im
        return cv2.cvtColor(s.im, cv2.COLOR_BGR2RGB)

# ---------- editing: which picture, when ----------
SUB_Y, SUB_W, SMALL = 1440, 800, {"a", "an", "the", "to", "of", "in", "on", "at", "my", "your", "our", "his", "her", "and", "but", "or", "for", "is", "was", "i", "with", "from", "that", "their", "this", "its", "we", "you", "he", "she", "they", "will", "are", "not", "very", "so", "if"}
OPENS = {"and", "but", "or", "because", "when", "if", "who", "that", "to", "for", "with", "from", "in", "on", "at", "so", "then", "before", "after", "until", "about"}        # a new phrase likes to start with these
def subtitles(s):
    """film subtitles for one line (new look): [(from, to, words)] in seconds of the shot. One short phrase at a time, changed in the gaps of the voice."""
    words = s.get("show", s.get("say") or "").split(); total, acc, at = sum(len(w) + 2 for w in words) or 1, 0, []
    for w in words: at.append(s["lead"] + acc / total * s["speech"] * .9); acc += len(w) + 2
    size = lambda a, b: len(" ".join(words[a:b])); bare = lambda w: w.rstrip("\"'\u201d\u2019")
    ends = [k + 1 for k, w in enumerate(words) if k == len(words) - 1 or bare(w)[-1:] in (".", "!", "?") and bare(w).lower() not in ("mr.", "ms.", "mrs.", "dr.")]
    def split(a, b):
        if size(a, b) <= 44 or b - a < 4: return [(a, b)]
        k = min(range(a + 1, b), key=lambda k: abs(size(a, k) - size(k, b)) - 18 * (words[k - 1][-1] in ",;:") + 16 * (words[k - 1].lower() in SMALL) - 12 * (words[k].lower() in OPENS and words[k + 1:k + 2] not in (["me"], ["I"], ["you"]))); return split(a, k) + split(k, b)
    out = []
    for a, b in zip([0] + ends, ends):
        for a, b in split(a, b):
            if out and (size(a, b) < 12 or size(*out[-1]) < 12) and size(out[-1][0], b) <= (50 if min(size(a, b), size(*out[-1])) < 8 else 40): out[-1] = (out[-1][0], b)       # a very short sentence shares the screen with its neighbour
            else: out.append((a, b))
    low = np.concatenate([[0], s["env"] < .12 * max(s["env"], default=0), [0]]).astype(int); gaps = [(a / FPS, b / FPS) for a, b in zip(np.where(np.diff(low) > 0)[0], np.where(np.diff(low) < 0)[0]) if b - a >= 3 and s["lead"] + .1 < a / FPS and b / FPS < s["lead"] + s["speech"] - .05]
    def snap(t, sentence):
        near = min(gaps, key=lambda g: max(g[0] - t, t - g[1], 0), default=None) if sentence else None         # a new sentence waits for the real pause in the voice
        if near and max(near[0] - t, t - near[1], 0) < .4: return min(max(t, near[0]), near[1])
        a, b = max(0, int((t - .16) * FPS)), min(len(s["env"]), int((t + .16) * FPS) + 1)
        return t if b - a < 2 else (a + int(np.argmin(s["env"][a:b] + .002 * np.abs(np.arange(a, b) - t * FPS)))) / FPS
    t = [max(0, s["lead"] - .05)] + [snap(at[a], a in ends) for a, b in out[1:]] + [min(s["end"] - s["start"], s["lead"] + s["speech"] + s.get("hush", 99))]        # "hush": the last words leave the screen this long after the voice
    return [(t[k], t[k + 1], [w for w in words[a:b] if any(c.isalnum() for c in w)]) for k, (a, b) in enumerate(out)] if words else []

def lettering(text, size, y, wide=SUB_W, track=0):
    """white film lettering with a soft shadow, at most two even lines around height y -> (picture ready to lay on top, its first row)"""
    while True:
        f = C.font(size); run = lambda x: f.getlength(x) + track * len(x); w = text.split()
        lines = [text] if run(text) <= wide * .84 or len(w) < 2 else min(([" ".join(w[:k]), " ".join(w[k:])] for k in range(1, len(w))), key=lambda q: max(map(run, q)) + 40 * (q[0].split()[-1].lower() in SMALL))
        if max(map(run, lines)) <= wide or size < 30: break
        size -= 2
    step = size * 1.24; h = int(step * len(lines) + 80); m = Image.new("L", (W, h)); d = ImageDraw.Draw(m)
    for n, l in enumerate(lines):
        cy, x = 40 + step * (n + .5), W / 2 - run(l) / 2 + track / 2
        if not track: d.text((W / 2, cy), l, font=f, fill=255, anchor="mm")
        else:
            for c in l: d.text((x, cy), c, font=f, fill=255, anchor="lm"); x += f.getlength(c) + track
    a = np.asarray(m, np.float32) / 255; dark = np.clip(cv2.GaussianBlur(a, (0, 0), 3) * .75 + cv2.GaussianBlur(a, (0, 0), 11) * .95, 0, .82); al = a + dark * (1 - a)
    return np.dstack([a * 255, a * 250, a * 242, al * 255]).astype(np.uint8), int(y - h / 2)

def lay(f, picture, k=1.0):
    q, y = picture; r = f[y:y + len(q)]; r[:] = np.clip(q[..., :3] * k + r * (1 - q[..., 3:] / 255.0 * k), 0, 255).astype(np.uint8)

def lines_bottom(shot):
    """lowest point of the speech bubble (tail included); the new look has subtitles instead, so the picture is free"""
    if REAL or not shot.get("say"): return 330
    n = len(C.wrap(shot.get("show", shot["say"]), C.font(72), 820)); return 340 + 130 + n * 92 + 80

def quiet(shot, t, reach=.35):
    """the calmest moment of the voice near t, so a cut never lands in the middle of a word"""
    env = shot["env"]; a, b = max(0, int((t - reach) * FPS)), min(len(env), int((t + reach) * FPS) + 1)
    if b - a < 2: return t
    at = shot["start"] + np.arange(a, b) / FPS; off = np.abs(at / BEAT - np.round(at / BEAT))          # a cut on the beat feels right
    seg = env[a:b] + .0015 * np.abs(np.arange(a, b) - t * FPS) + .030 * off; return (a + int(np.argmin(seg))) / FPS

def plan(shots):
    """cut list: [start, end, shot number, framing, variant]. Every line gets its own angles, from the normal story JSON."""
    cuts, last = [], (None, None); flip = 0
    for i, s in enumerate(shots):
        D, cam, here = s["end"] - s["start"], s["cam"], (s.get("set", "room"), s.get("who"))
        if cam == "photo": seq = [("photo", D)]
        elif cam == "scene":
            if D < 2.4: seq = [("wide", D)]
            elif D < 5.2: a = quiet(s, max(1.25, D * .48)); seq = [("wide", a), ("close", D)]
            else: a, b = quiet(s, D * .36), quiet(s, D * .70); seq = [("wide", a), ("medium", b), ("close", D)]
        elif i == 0 or D < 2.0: seq = [("close" if i == 0 or flip % 2 else "medium", D)]; flip += 1
        elif here != last or i == len(shots) - 1:
            first = "full" if here[0] != last[0] else "medium"
            if D < 4.6: a = quiet(s, max(1.0, D * .40)); seq = [(first, a), ("close", D)]
            else: a, b = quiet(s, 1.35), quiet(s, D * .62); seq = [(first, a), ("medium" if first == "full" else "close", b), ("close" if first == "full" else "tight", D)]
        else: a = quiet(s, D * .5); seq = [("medium", a), ("close", D)]
        if i == 0 and D > 3.2 and cam != "photo": seq = [(seq[0][0], quiet(s, D * .52)), ("medium" if seq[0][0] == "close" else "close", D)]
        if s.get("film"):                                                   # the clip plays first, the usual angles take over after it
            L = s["film"][1]["frames"] / FPS; seq = [("clip", D)] if D < L + .6 else [("clip", L)] + ([q for q in seq if q[1] > L + .5] or [("close", D)])
        t0 = 0.0
        for n, (kind, t1) in enumerate(seq):
            if t1 - t0 > .2: cuts.append([s["start"] + t0, s["start"] + t1, i, kind, n]); t0 = t1
        cuts[-1][1] = s["end"]; last = here
    return cuts

# ---------- sound ----------
def clip(name, E):
    """assets/sfx/NAME.wav (48 kHz stereo); a sound without a file falls back to the old synthesised one"""
    p = os.path.join(A, "sfx", name + ".wav")
    if os.path.exists(p):
        with wave.open(p) as w: return np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).astype(np.float32) / 32768
    x = resample_poly(E.sfx(name), 2, 1).astype(np.float32) * .8; return np.stack([x, x], 1)

def smooth(x, up, down):
    """one-pole follower at 200 Hz: quick to rise, slow to fall"""
    y = np.empty_like(x); v = 0.0
    for i, q in enumerate(x): v += (q - v) * (up if q > v else down); y[i] = v
    return y

def soundtrack(spec, shots, dur, E):
    n = int(dur * SR) + 1
    voice, fx, bed = np.zeros(n, np.float32), np.zeros((n, 2), np.float32), np.zeros((n, 2), np.float32)
    def lay(buf, at, x, g=1.0):
        i = int(at * SR)
        if i < 0: x, i = x[-i:], 0
        m = min(len(x), n - i)
        if m > 0: buf[i:i + m] += x[:m] * g
    for s in shots:
        if s["audio"] is not None: lay(voice, s["start"] + s["lead"], resample_poly(s["audio"], 2, 1).astype(np.float32))
        for name, at in s.get("sfx", []): lay(fx, (s["start"] if at >= 0 else s["end"]) + at, clip(name, E))
        for name, at in (s["film"][1]["marks"].items() if s.get("film") else ()):          # sounds sit on the exact picture of contact
            if at < s["end"] - s["start"]: lay(fx, s["start"] + at, clip(name, E))
        if s["cam"] == "photo":                                         # small tactile sounds that belong to the picture itself
            if not s.get("sfx"): lay(fx, s["start"], clip("paper", E), .7)
            lay(fx, s["start"] + .19, clip("clunk", E), .30); rows = row_times(s)
            for q in rows: lay(fx, s["start"] + q, clip("tick", E), .55)
            if rows and not any(x[0] in ("ding", "sting", "boom", "womp") for x in s.get("sfx", [])): lay(fx, s["start"] + rows[-1] + .02, clip("ding", E), .35)
    fade = int(.35 * SR); i = 0                                        # room tone, cross-faded when the place changes
    while i < len(shots):
        tone = SETS.get(shots[i].get("set"), (0, "home"))[1]; j = i
        while j + 1 < len(shots) and SETS.get(shots[j + 1].get("set"), (0, "home"))[1] == tone: j += 1
        x = clip("room_" + tone, E); a, b = max(0, int(shots[i]["start"] * SR) - fade // 2), min(n, int(shots[j]["end"] * SR) + fade // 2)
        off = (a // 7) % (len(x) // 3); y = np.take(x, np.arange(off, off + b - a), axis=0, mode="wrap").copy()
        e = np.minimum(1, np.minimum(np.arange(b - a), np.arange(b - a)[::-1]) / fade).astype(np.float32); bed[a:b] += y * e[:, None]; i = j + 1
    m0 = resample_poly(E.score(shots, dur, int(dur * E.SR) + 1), 2, 1)[:n]; m0 = np.pad(m0, (0, n - len(m0)))
    ir = clip("hall_ir", E); music = np.stack([m0 * .8 + .5 * fftconvolve(m0, ir[:, c])[:n] for c in (0, 1)], 1).astype(np.float32)
    # duck: the voice pushes the music well down, and effects under it
    hop = SR // 200; e = np.abs(voice[: n // hop * hop]).reshape(-1, hop).max(1); e = smooth(np.clip(e / .12, 0, 1), .30, .022)
    e = np.interp(np.arange(n), np.arange(len(e)) * hop, e).astype(np.float32)[:, None]
    mix = voice[:, None] + music * (1 - .72 * e) + fx * (1 - .62 * e) + bed * (1 - .35 * e)
    peak = np.abs(voice).max() or 1.0                                   # same loudness curve on the voice as the classic mix
    mix[-int(.012 * SR):] *= np.linspace(1, 0, int(.012 * SR), dtype=np.float32)[:, None]        # hard, clean end without a click
    return np.tanh(mix / peak * 1.4) * .9

# ---------- the film ----------
_x = np.arange(256) / 255; _c = _x + .10 * (_x - .5) * 4 * _x * (1 - _x)                 # a little more contrast, warm lights, cool shadows
GRADE = (np.clip(np.stack([_c + .018 * _x - .008 * (1 - _x), _c, _c - .022 * _x + .012 * (1 - _x) * np.minimum(1, _x * 6)], -1), 0, 1) * 255 + .5).astype(np.uint8)[None]
VIG = None
def vignette():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    return np.clip(1.06 - .34 * (((x - W / 2) / (W * .78)) ** 2 + ((y - 1060) / (H * .66)) ** 2), .62, 1.0)[..., None]

def on_beat(shots):
    """stretch or trim the pause after each line (never by more than .2 s) so that every new line starts on a music beat"""
    t = 0.0
    for s in shots:
        talk = s["lead"] + s["speech"]; D = s["end"] - s["start"]; end = t + D
        if s is not shots[-1]:
            end = round(end / BEAT) * BEAT
            if end < t + talk + .10: end += BEAT
        s["start"], s["end"] = t, end; t = end
    return shots

def painter(spec, shots, dur, cuts, E):
    """returns frame(t), the finished picture at time t: a pure function of t, so pictures can be made in any order"""
    folk, cast = {}, stand_ins(people_of(shots), E) if REAL else {}
    person = lambda w: folk[w] if w in folk else folk.setdefault(w, human(w, E, cast))
    sides, cast_order = {}, list(dict.fromkeys(q["who"] for q in shots if q.get("who")))
    for q in shots:                                                     # who stands left and who right: close-ups face the way the wide shots do
        for w in (p[0] for p in q.get("people", []) if isinstance(p, list)):
            x = {p[0]: p[1] for p in q["people"]}; rest = [v for n_, v in x.items() if n_ != w]
            if rest: sides.setdefault(w, []).append((q["start"], 1 if x[w] < np.mean(rest) else -1))
    def turned(who, t):
        """1 = looks to the right of the picture, -1 = to the left"""
        seen = sides.get(who)
        if not seen: return 1 if cast_order.index(who) % 2 == 0 else -1
        return max((q for q in seen if q[0] <= t), default=seen[0])[1]
    moves, talks = {}, {}
    def limbs(P, who, i, t, s, me, mood, hold):
        """pose, arms and mouth of a rigged character; one flowing movement per line, whatever the camera does"""
        if not me: return pose_of(who, i, 0, mood, False, hold), dict(reach=listens(t, 0))
        if i not in moves: moves[i] = gestures(s, mood, cuts, who, i); talks[i] = mouths(s["op"], s["wd"])
        j = max(0, int((t - s["start"]) * FPS + 1e-6)); tk = float(s["slow"][min(len(s["slow"]) - 1, max(0, j - 2))]); m = talks[i]; j = min(j, len(m) - 1)
        pose, reach, other, share = arms_of(moves[i], t, s, tk)
        if s.get("still"): pose, reach, other, share = moves[i][0][1], 1.0, None, 0        # calm close-ups: the hands rest, so the stepped arm pictures never show as jumps
        return pose, dict(reach=reach, other=other, share=share, mouth=m[j])               # mouths switch cleanly: a half-and-half frame looks like two mouths
    plates, layers, cards, films, voids = LRU(8), LRU(6), LRU(6), LRU(2), vignette(); clues = place_clues(spec, shots, cuts, E)

    subs = [subtitles(q) for q in shots] if REAL else []; scrim = 1 - .30 * np.exp(-((np.arange(H) - SUB_Y - 40) / 190.0) ** 2)[:, None, None].astype(np.float32)      # the picture gets a little darker behind the subtitles

    def plate(name, blur):
        def make():
            if os.path.exists(find(f"set_{name}")): im = np.asarray(Image.open(find(f"set_{name}")).convert("RGB"))
            else: im = cv2.resize(np.asarray(E.SETS[name].convert("RGB")), (1620, 2880), interpolation=cv2.INTER_CUBIC)
            for pic, x, y, z in clues.get(name, []):                     # part of the room: same light, same blur as the rest
                f = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32); e = f.copy(); w = pic.shape[1] * z
                comp(e, SHADOW, mat(w * 1.15 / 900, .10, 0, 450, 130, x + 6, y - 1), None); comp(e, pic, mat(z, z, 0, pic.shape[1] / 2, pic.shape[0], x, y), np.array(SETS[name][0], np.float32) * .90)
                im = np.clip(im + cv2.resize(e - f, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_CUBIC), 0, 255).astype(np.uint8)
            if blur > 3:                                                # lens blur: bright spots bloom a little
                q = cv2.resize(im, (810, 1440), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; k = int(blur) | 1
                y, x = np.mgrid[-1:1:k * 1j, -1:1:k * 1j]; disc = (x * x + y * y <= 1).astype(np.float32); disc /= disc.sum()
                q = np.maximum(cv2.GaussianBlur(cv2.filter2D(q ** 2.2, -1, disc), (0, 0), blur * .12), 0) ** (1 / 2.2); return (np.clip(q, 0, 1) * 255).astype(np.uint8)
            if is_real("set_" + name) and im.shape[1] > 1350: im = cv2.resize(im, (1350, im.shape[0] * 1350 // im.shape[1]), interpolation=cv2.INTER_AREA)      # near its size on screen: no shimmer in slow pushes
            return im
        return plates.memo((name, blur), make)

    def background(name, blur, zoom, px, py, sx, sy):
        """show the set so that its point (px, py), in video pixels, lands on the screen point (sx, sy)"""
        im = plate(name, blur); k = zoom * W / im.shape[1]
        sx = min(px * zoom, max(W - (W - px) * zoom, sx)); sy = min(py * zoom, max(H - (H - py) * zoom, sy))
        M = np.array([[k, 0, sx - px * zoom], [0, k, sy - py * zoom]])
        return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR if k > .8 else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)

    def acting(who, i, t, s, me, mood, kind_n, toward):
        """everything about one character at time t (a pure function of t)"""
        kk = t - s["start"]; r = rnd(who, "phase").random() * 9
        cell = int(t / 3.1); at = cell * 3.1 + .3 + 2.3 * rnd(who, "blink", cell).random(); q = (t - at) / .17
        lid = math.sin(math.pi * q) if 0 <= q <= 1 else 0.0
        if 0 <= kk < .10 and kind_n == 0: lid = max(lid, .4)
        j = min(len(s["op"]) - 1, int(kk * FPS)); op = float(s["op"][j]) if me else 0.0; wide = float(s["wd"][j]) if me else 0.0
        push = float(s["slow"][j]) if me else 0.0
        def gaze(t):
            g = rnd(who, "gaze", int((t + r) / 1.35)).random(); look = (toward * .8 if not me else 0) + ((.0 if g < .62 else .55 if g < .8 else -.55) if me or not toward else 0)
            if mood == "nervous": look += .5 * (1 if rnd(who, "dart", int((t + r) / .8)).random() < .5 else -1) * (g > .4)
            return g, look
        g, look = gaze(t)
        if person(who).real is True and isinstance(person(who), Rig): look = sum(gaze(max(s["start"], t - q / FPS))[1] for q in range(3)) / 3      # the eyes travel, they do not jump
        if mood == "smug" and me: look += .35
        lookz = -.6 if mood == "sad" and g > .5 else 0
        hop = max(0, 1 - kk / .42); jump = abs(math.sin(math.pi * min(1, kk / .28))) * .075 * hop if mood == "shock" and kind_n == 0 else 0
        tremble = .004 * math.sin(t * 46) if mood in ("angry", "shock") and me and push > .06 else 0
        lean = {"sad": .030, "smug": -.045, "nervous": .012}.get(mood, 0)
        return dict(lid=lid, look=max(-1, min(1, look)), lookz=lookz, op=op, wide=wide, bob=.014 * math.sin(t * 1.15 + r) + tremble,
                    tilt=lean + .022 * math.sin(t * .9 + r * 2) + .09 * push * math.sin(t * 3.3 + r), nod=jump + .10 * push * (.6 + .4 * math.sin(t * 5.1 + r)) - (.03 if mood == "sad" else 0),
                    squash=.0045 * math.sin(t * 2.1 + r) + .012 * push)

    def swing_of(who, i, t, u, s, me, mood, kind_n, toward):
        """how far loose hair trails behind the head: a damped spring fed with the last second of head movement, plus a settle after each cut"""
        tl = lambda q: (lambda a: a["tilt"] + .5 * a["bob"])(acting(who, i, max(s["start"], q), s, me, mood, kind_n, toward)); now, rel, dt = tl(t), 0.0, 1 / 24
        for n in range(1, 30): x = n * dt; rel += 8 * math.exp(-1.9 * x) * math.sin(7.8 * x) * dt * (tl(t - x) - now)
        return max(-.16, min(.16, 1.5 * rel + .050 * math.exp(-2.6 * u) * math.cos(8.5 * u)))

    def air(f, name, t):
        """sunlit dust in front of a real set and a soft glow round bright things"""
        ray = plates.memo(("ray", name), lambda: cv2.GaussianBlur(cv2.fillPoly(np.zeros((H // 4, W // 4), np.float32), [np.array(((0, 165), (72, 205), (270, 420), (270, 480), (120, 480), (0, 330)), np.int32)], 1.0), (0, 0), 22))
        if name in SUNNY: f += plates.memo(("shaft", name), lambda: cv2.resize(ray, (W, H))[..., None] * np.array((13, 10, 6), np.float32))              # the shaft itself is in the set picture; this bit falls in front of the character
        for k in range(46 if name in SUNNY else 0):
            r = rnd("mote", k); d = r.uniform(.5, 1.5); x = (r.uniform(0, W) + t * r.uniform(-16, 22) * d + 14 * math.sin(t * r.uniform(.4, 1.1) + k)) % W; y = (r.uniform(330, H) - t * r.uniform(-6, 16) * d + 10 * math.sin(t * .8 + k * 2)) % H
            lit = ray[min(H // 4 - 1, int(y / 4)), min(W // 4 - 1, int(x / 4))] * .8 + .10; a = lit * (.55 + .45 * math.sin(t * r.uniform(1, 2.4) + k)); R_ = int(3 + 5 * d); xi, yi = int(x), int(y)
            y0, y1, x0, x1 = max(0, yi - R_), min(H, yi + R_ + 1), max(0, xi - R_), min(W, xi + R_ + 1); yy, xx = np.mgrid[y0:y1, x0:x1]
            f[y0:y1, x0:x1] += (np.clip(1 - np.hypot(xx - x, yy - y) / R_, 0, 1) ** 1.6 * a * 170)[..., None] * np.array((1, .90, .70), np.float32)
        q = cv2.resize(np.minimum(f, 255), (W // 4, H // 4), interpolation=cv2.INTER_AREA); q = cv2.GaussianBlur(np.clip(q - 165, 0, None), (0, 0), 11); f += cv2.resize(q, (W, H)) * .42

    def pose_of(who, i, n, mood, me, hold):
        if hold in ("phone", "card"): return hold
        opts = POSES.get(mood, POSES["happy"])[0 if me else 1]
        if who in KIDS: opts = tuple(q for q in opts if q != "clasp") or ("idle",)
        return opts[(rnd(who, i).randrange(len(opts)) + n) % len(opts)]

    def frame(t):
        t = min(t, dur - 1e-4)
        a, b, i, kind, n = next((c for c in cuts if c[0] <= t < c[1]), cuts[-1]); s = shots[i]
        who, mood, kk, u = s.get("who"), s.get("mood", "happy"), t - s["start"], t - a
        if mood not in FACE: mood = "happy"
        set_ = s.get("set", "room"); gain = SETS.get(set_, ((1, 1, 1), 0))[0]; real = is_real("set_" + set_)
        if real: gain = REAL_LIGHT.get(set_, gain)
        glide = lambda land, drift: 1 + land * (1 - math.exp(-u / .22)) + drift * u                # quick soft landing, then a slow even push
        push = min(1.13, glide(.022, .026)) if kind != "wide" else min(1.09, glide(.014, .018))
        if mood == "shock" and n == 0 and kind != "photo": push *= 1 + .10 * (1 - ease(u / .22))
        low, tail = lines_bottom(s), 540
        window = REAL_KEY.get(set_) if real else None
        if kind == "clip":
            path, info = s["film"]; f = films.memo(path, lambda: Film(path))[min(info["frames"] - 1, int(u * FPS + 1e-6))].astype(np.float32)
        elif kind == "photo":
            f = background(set_, 21, 1.3 * push, 540, 1050, 540, 1050) * .42
            into = [q for q in row_times(s) if q <= u]; c = cards.memo((i, len(into)), lambda: card_layer(card(s, E, len(into))))
            e = 1 - math.exp(-11 * u) * math.cos(9 * u)                  # slides up, a hair too far, and settles
            fit = min(.92, (1810 - low) / 1040) if s.get("say") else .98
            cy = low + 30 + 500 * fit if s.get("say") else 1060
            if REAL and s.get("say"): fit, cy = .90, 820                 # the whole card above the subtitles
            z = fit * (.80 + .20 * e) * (1 + .018 * u) * (1 + (.014 * math.exp(-(u - into[-1]) / .07) if into else 0)); comp(f, c, mat(z, z, math.radians(-5 + 3.2 * e + .5 * u), c.shape[1] / 2, c.shape[0] / 2, 540, cy + 620 * (1 - e)), None)
        elif kind in ("wide", "full"):
            z = push * ((1.15 if len(s.get("people", [])) < 4 else 1.05) if REAL else 1)          # no bubble to leave room for: closer
            if kind == "wide": people = s["people"]
            else: people = [[who, 540, 1.0, mood, s.get("hold")]]
            foot = FOOT + max(0, min(150, (low - 830) * .75)); tags = []
            X = lambda x, y: (540 + (x - 540) * z, 1230 + (y - 1230) * z)
            f = background(set_, 0 if kind == "wide" else 5, z * (1.0 if kind == "wide" else 1.12), 540, 1230, 540, 1230)
            sp = next((p[1] for p in people if p[0] == who), 540)
            for p in sorted(people, key=lambda p: p[0] == who):        # the speaker stands in front
                name, x, scale = p[:3]; me = name == who; md = mood if me else (p[3] if len(p) > 3 and p[3] in FACE else "happy"); P = person(name)
                ppu = 236 * (.8 + (scale - .8) * .5) / .8 if kind == "wide" else 285
                room = (foot - low - 6) / (P.neck * P.k + (1.42 if P.style == "bun" or "bow" in P.sig else 1.26)); ppu = min(ppu, max(130, room))
                toward = 0 if me else (1 if sp > x else -1)
                others = [q[1] for q in people if q[0] != name]; face = toward if not me else (0 if not others or n % 2 else (1 if np.mean(others) > x else -1))
                act = acting(name, i, t, s, me, md, n, toward)
                px, py = X(x, foot); tags.append((name, px, py + .10 * ppu))
                comp(f, SHADOW, mat(ppu * z * 1.45 / 900, ppu * z * .34 / 260, 0, 450, 130, px + .10 * ppu, py - 2), None)
                if real and set_ in SUNNY:                                # low sun from the window: a long soft shadow to the front right
                    comp(f, LONG, mat(ppu * z * 1.9 / 900, ppu * z * .36 / 260, .27, 450, 130, px + .46 * ppu * z, py + .10 * ppu * z), None)
                if P.real: act["swing"] = swing_of(name, i, t, u, s, me, md, n, toward)
                pose, more = limbs(P, name, i, t, s, me, md, p[4] if len(p) > 4 else None) if isinstance(P, Rig) else (pose_of(name, i, n, md, me, p[4] if len(p) > 4 else None), {})
                P.draw(f, px, py + .03 * ppu, ppu * z, pose, face < 0, -26 * face, md, gain=gain, tear=(kk * .55 + .01) if me and s.get("tear") else 0, key=window if P.real else None, **act, **more)
            if s.get("prop"):
                pr = layers.memo(("prop", s["prop"]), lambda: np.asarray(E.prop(s["prop"]).convert("RGBa"))); px, py = X(s.get("prop_x", 880), foot + 30); comp(f, pr, mat(z * .8, z * .8, 0, 150, 270, px, py), None)
            tail = max(200, min(880, sp))
        else:
            P = person(who); ppu = {"medium": 385, "close": 500, "tight": 560}[kind]
            tall = .92 if P.style in ("bun", "spiky") or "bow" in P.sig else .76
            ppu = min(ppu, (1640 - low - 16) / (tall + .62)); z = push
            hy = max(1130 if kind != "medium" else 1060, low + 16 + tall * ppu * push)
            if REAL: ppu, hy = {"medium": (430, 800), "close": (590, 850), "tight": (680, 890)}[kind]
            side = ((-turned(who, s["start"]) if isinstance(P, Rig) else rnd(who, "side").choice((-1, 1))) if n % 2 == 0 else 0) * (0 if kind == "tight" else 1)
            px = {"-1": 300, "0": 540, "1": 780}[str(rnd(who, set_, "bg").choice((-1, 1)) if n % 2 == 0 else 0)]
            zz = {"medium": 1.42, "close": 1.75, "tight": 1.95}[kind] * (1 + (push - 1) * .55)
            f = background(set_, {"medium": 13, "close": 21, "tight": 25}[kind], zz, px, 1090, 540, hy + 40)
            foot = hy + (P.neck + .590) * P.k * ppu * z * P.near
            act = acting(who, i, t, s, True, mood, n, 0)
            if P.real: act["swing"] = swing_of(who, i, t, u, s, True, mood, n, 0)
            pose, more = limbs(P, who, i, t, s, True, mood, s.get("hold")) if isinstance(P, Rig) else (pose_of(who, i, n, mood, True, s.get("hold")), {})
            P.draw(f, 540 - side * 12, foot, ppu * z * P.near, pose, side < 0, 26 * side, mood, gain=gain, tear=(kk * .55 + .01) if s.get("tear") else 0, key=window if P.real else None, **act, **more)
        if real and kind not in ("photo", "clip"): air(f, set_, t)
        f *= voids
        if REAL: f *= scrim
        if mood == "sad" and kind not in ("photo", "clip"): f *= np.array([.93, .97, 1.05], np.float32)
        f = np.clip(f, 0, 255).astype(np.uint8)
        if real or kind == "clip": f = cv2.LUT(f, GRADE)                 # one colour grade over room, characters and clips
        # captions: the classic bubble and banner, drawn by the same code on top of the camera move
        sk = kk - s["lead"]
        if REAL:
            for q0, q1, words in subs[i]:
                if q0 <= kk < (min(q1, s["title_at"]) if s.get("title_at") else q1): lay(f, layers.memo((i, q0), lambda: lettering(" ".join(words), 60, SUB_Y)), min(1, (kk - q0) / .10 + .35))
            top = s.get("title") if kk >= s.get("title_at", 0) else None; ty = s.get("title_y", 372 if s.get("clip") else 235)
            if top or not s.get("clip"): lay(f, layers.memo(("top", top, ty), lambda: lettering(top, 56, ty) if top else lettering(spec.get("banner") or f"EP. {spec['ep']}", 32, 200, 900, 3)), 1 if top else .85)
        elif s.get("say") and sk >= 0:
            words = s.get("show", s["say"]).split(); total, acc, shown = sum(len(w) + 2 for w in words), 0, 0
            for w in words:
                if sk >= acc / total * s["speech"] * .9: shown += 1
                acc += len(w) + 2
            pop, live = round(min(1, sk / .12), 2), sk < s["speech"]
            def bub():
                im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); C.bubble(im, E.CAST[who][2], E.CAST[who][3], " ".join(words), shown, tail, pop, live); return np.asarray(im.convert("RGBa"))[:low + 20]
            q = layers.memo((i, shown, pop, live, tail), bub).astype(np.uint16); r = f[:low + 20]
            f[:low + 20] = q[..., :3] + r.astype(np.uint16) * (255 - q[..., 3:]) // 255
        im = Image.fromarray(f)
        if kind == "wide" and not REAL:
            d = ImageDraw.Draw(im)
            for name, px, py in tags: C.tag(d, E.CAST[name][2], max(130, min(950, px)), py, E.CAST[name][3])
        if not REAL:
            top = im.crop((0, 0, W, 330))
            C.banner(ImageDraw.Draw(top), s.get("title") or spec.get("banner") or f"EP. {spec['ep']}", 160 if spec.get("banner") else 190,
                     s.get("title_size", 60) if s.get("title") else (48 if spec.get("banner") else 60), fill=(255, 222, 70))
            im.paste(top, (0, 0))
        bases = sorted({q.base.title() for q in map(person, people_of(shots) & set(E.CAST)) if isinstance(q, Rig)}) if t > dur - .5 else ()
        if bases:                                                        # the rigs are CC-BY: this line must stay
            m = Image.new("L", (W, 40)); ImageDraw.Draw(m).text((540, 18), f"Characters adapted from {', '.join(bases)}, CC BY Blender Foundation, studio.blender.org", font=C.font(17), fill=80, anchor="mm"); im.paste((255, 255, 255), (0, H - 40), m)      # faint: a mask, because text drawn in RGBA mode comes out solid
        return im
    return frame

def _start(spec, shots, dur, cuts):
    global _frame
    import sys, build_drama
    sys.stdout = open(os.devnull, "w"); cv2.setNumThreads(1); _frame = painter(spec, shots, dur, cuts, build_drama)
def encoder(path, extra=(), tail=()):
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", *extra,
        "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", *tail, path], stdin=subprocess.PIPE)
def _film(job):
    """draw and save pictures a..b-1 as one piece of film"""
    a, b, path = job; p = encoder(path, tail=("-threads", "2"))
    for i in range(a, b): p.stdin.write(_frame(i / FPS).tobytes())
    p.stdin.close(); assert p.wait() == 0; return path

def pieces(n, cuts, w):
    """picture ranges for the cores: they end at camera cuts, and long shots are split so that no core is left waiting"""
    edge = sorted({0, n, *(min(n, math.ceil(c[0] * FPS - 1e-6)) for c in cuts)}); most = max(45, n // (w * 2)); out = []
    for a, b in zip(edge, edge[1:]):
        k = max(1, math.ceil((b - a) / most)); out += [(a + (b - a) * q // k, a + (b - a) * (q + 1) // k) for q in range(k)]
    return out

def film(spec, shots, dur, cuts, frame, tmp):
    """the silent film, made on several processor cores; WORKERS=1 turns that off"""
    n, vid = int(dur * FPS), os.path.join(tmp, "v.mp4"); w = int(os.environ.get("WORKERS") or min(4, os.cpu_count() or 1))
    if w > 1:
        try:
            slim = [{q: v for q, v in s.items() if q != "audio"} for s in shots]         # the voice itself is not needed for drawing
            jobs = [(a, b, os.path.join(tmp, f"{a:06d}.mp4")) for a, b in pieces(n, cuts, w)]
            with ProcessPoolExecutor(min(w, len(jobs)), mp_context=multiprocessing.get_context("spawn"), initializer=_start, initargs=(spec, slim, dur, cuts)) as ex: done = list(ex.map(_film, jobs))
            with open(os.path.join(tmp, "list.txt"), "w") as f: f.writelines(f"file '{os.path.basename(p)}'\n" for p in done)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-i", os.path.join(tmp, "list.txt"), "-c", "copy", vid], check=True)
            return vid
        except Exception as e: print(f"note: several cores did not work ({e!r}); starting again with one")
    p = encoder(vid)
    for i in range(n): p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); assert p.wait() == 0; return vid

def build(spec, out, E):
    shots = on_beat(E.voices(spec))
    dur = shots[-1]["end"]
    for i, s in enumerate(shots):                                       # voice -> mouth, 30 times a second
        n = int((s["end"] - s["start"]) * FPS) + 2; op, wd, env = np.zeros(n), np.zeros(n), np.zeros(n)
        if s["audio"] is not None:
            a = s["audio"] / s.get("vol", 1.0); L = E.SR // FPS; j0 = int(s["lead"] * FPS); win = np.hanning(1024); fr = np.fft.rfftfreq(1024, 1 / E.SR)
            for j in range(min(n - j0, len(a) // L + 1)):
                c = j * L + L // 2; seg = a[max(0, c - 512): c + 512]; seg = np.pad(seg, (0, 1024 - len(seg)))
                P = np.abs(np.fft.rfft(seg * win)) ** 2; lo, mid, hi = (P[(fr >= x) & (fr < y)].sum() + 1e-9 for x, y in ((150, 900), (900, 3200), (3200, 9000)))
                r = math.sqrt(np.mean(seg ** 2)); env[j0 + j] = r
                sib = hi / (lo + mid + hi)                              # s, sh, f: teeth together
                op[j0 + j] = min(1, max(0, (r - .022) / .20)) ** .7 * (1 - .75 * min(1, sib * 1.8))
                wd[j0 + j] = max(-1, min(1, math.log10(mid / lo) * 1.1 + .75))
            op, wd = np.convolve(op, (.2, .6, .2), "same"), gaussian_filter1d(wd, 1.2)
        s.update(op=op, wd=wd, env=env, slow=gaussian_filter1d(env, 3.0), film=clip_info(s["clip"]) if s.get("clip") else None)
        if s.get("clip") and not s["film"]: print(f"note: shot {i + 1}: there is no clip '{s['clip']}'; the shot plays without it")
        if s["cam"] == "two": s.update(cam="scene", people=[[s["who"], 300, .85, s.get("mood", "happy")], [s["with"], 790, .8, s.get("with_mood", "nervous")]])
        if s["cam"] == "silhouette": s["cam"] = "close"
        for k in ("pile", "smoke", "crack", "walk"):
            if s.get(k): print(f"note: shot {i + 1} uses '{k}', which the 3d look does not draw (use \"look\": \"classic\")")
    cuts = plan(shots); frame = painter(spec, shots, dur, cuts, E)
    if os.environ.get("STILLS"):                                        # STILLS=1.0,4.2: only save these moments (for a quick look)
        for t in os.environ["STILLS"].split(","): frame(float(t)).save(f"{out}.{float(t):05.2f}.png")
        return
    tmp = tempfile.mkdtemp(); wav, vid = os.path.join(tmp, "a.wav"), out + ".part.mp4"
    a = soundtrack(spec, shots, dur, E)
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", film(spec, shots, dur, cuts, frame, tmp), "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5", "-ar", "48000", "-movflags", "+faststart", vid], check=True)
    os.replace(vid, out)
    cols = 5; sheet = Image.new("RGB", (270 * cols, 480 * ((len(shots) + cols - 1) // cols)))
    for i, s in enumerate(shots):
        sheet.paste(frame(s["start"] + (s["end"] - s["start"]) * .8).resize((270, 480), Image.LANCZOS), (270 * (i % cols), 480 * (i // cols)))
    sheet.save(out + ".preview.png")
    print(f"{out}: {dur:.1f}s, {len(cuts)} camera shots, preview {out}.preview.png")
