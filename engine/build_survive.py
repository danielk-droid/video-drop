#!/usr/bin/env python3
"""'Which one survives?' - a press (or drop weight) tests a row of objects. 1080x1920, 30 fps.

Brittle things crack along their own fracture lines, then burst into textured shards that are real
rigid bodies (pymunk). Soft things squash and rebound; hard things beat the press.

usage: build_survive.py --objects melon,glass,jelly --part 58 --out out.mp4
       [--hook1 "ONLY ONE" --hook2 "SURVIVES"] [--trap press|weight|roller] [--seed 1] [--bg 0..3]
       [--preview 0.5,2.0]   (writes PNG frames to --out as a folder)
Exactly one object should be a survivor (jelly, rubber, steel); the script refuses otherwise.
"""
import argparse, json, math, os, subprocess, wave
import numpy as np, cv2, pymunk
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import lfilter, butter, fftconvolve

W, H, FPS, SR = 1080, 1920, 30, 44100
FLOOR = 1370
OW = 300                       # object size
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'drama', 'fonts', 'Poppins-Bold.ttf')
# kind: strain at which it bursts (fraction of height), gravity bounce, friction
MAT = dict(melon=(0.20, 'wet'), glass=(0.05, 'glass'), jelly=(None, 'soft'), egg=(0.07, 'egg'),
           brick=(0.06, 'stone'), steel=(None, 'steel'), can=(0.55, 'metal'), ice=(0.09, 'ice'),
           wood=(0.13, 'wood'), rubber=(None, 'soft'), phone=(None, 'steel'))
HARD = ('steel', 'phone')      # survivors that do not squash and crack the press
NEON = [(255, 140, 60), (40, 190, 255), (255, 60, 150), (50, 240, 170)]
BGS = [((52, 44, 40), (26, 22, 20)), ((38, 46, 58), (16, 20, 28)), ((60, 40, 46), (28, 18, 22)), ((40, 54, 44), (18, 26, 20))]


# ------------------------------------------------------------ photo look: pictures rendered once by drama/art/bl_survive.py
LOOK = 'new'               # 'classic' (drawn here) or 'new' (pictures in survive_art); SURVIVE_LOOK=... overrides for a test
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'survive_art')
photo = False                  # set in main: the new look, and every picture this video needs is there


def art(name):
    return os.path.join(ART, name + '.webp')


def pic(name, size=None):
    if name not in pic.cache:
        im = Image.open(art(name))
        pic.cache[name] = np.asarray(im if size is None or im.size == size else im.resize(size, Image.LANCZOS))
    return pic.cache[name]


pic.cache = {}


def use_photo(args):
    if os.environ.get('SURVIVE_LOOK', LOOK) != 'new':
        return False
    need = ['obj_' + n for n in args.objects.split(',')] + [f'bg_{args.bg % 4}', 'rail'] + \
        (['fork'] + [f'drum_{k:02d}' for k in range(24)] if args.trap == 'roller' else ['head', 'rod'])
    gone = [n for n in need if not os.path.exists(art(n))]
    if gone:
        print('note: classic look, because the new one has no', ', '.join(gone))
    return not gone


# ------------------------------------------------------------ textures (RGBA, shaded)
def noise(rng, h, w, scale):
    n = rng.rand(max(2, h // scale), max(2, w // scale)).astype(np.float32)
    return cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC) - 0.5


def sprite(name, rng):
    S = OW
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u, v = (xx - S / 2) / (S / 2), (yy - S / 2) / (S / 2)
    rgb = np.zeros((S, S, 3), np.float32)
    mask = np.zeros((S, S), np.uint8)

    def disc(rx, ry):
        cv2.ellipse(mask, (S // 2, S - int(ry * S / 2) - 1), (int(rx * S / 2), int(ry * S / 2)), 0, 0, 360, 255, -1, cv2.LINE_AA)
        cy = 1 - ry
        nx, ny = u / rx, (v - cy) / ry
        nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
        lam = np.clip(-0.45 * nx - 0.55 * ny + 0.7 * nz, 0, 1)
        spec = lam ** 18
        return nx, ny, nz, lam, spec

    def box(wf, hf, r=0.08):
        x0, x1, y0 = int(S * (1 - wf) / 2), int(S * (1 + wf) / 2), int(S * (1 - hf))
        rr = max(2, int(r * S))
        cv2.rectangle(mask, (x0 + rr, y0), (x1 - rr, S - 1), 255, -1)
        cv2.rectangle(mask, (x0, y0 + rr), (x1, S - 1 - rr), 255, -1)
        for cx_, cy_ in ((x0 + rr, y0 + rr), (x1 - rr, y0 + rr), (x0 + rr, S - 1 - rr), (x1 - rr, S - 1 - rr)):
            cv2.circle(mask, (cx_, cy_), rr, 255, -1, cv2.LINE_AA)
        return x0, x1, y0

    inner = None
    if name == 'melon':
        nx, ny, nz, lam, spec = disc(0.98, 0.9)
        lon = np.arctan2(nx, nz + 1e-3)
        st = (np.sin(lon * 11 + noise(rng, S, S, 12) * 3.5) > 0.35).astype(np.float32)
        base = np.array([62, 138, 56]) * (1 - st[..., None]) + np.array([24, 70, 30]) * st[..., None]
        rgb = base * (0.35 + 0.8 * lam[..., None]) + 120 * spec[..., None] + noise(rng, S, S, 3)[..., None] * 18
        inner = (214, 44, 62)
    elif name == 'glass':
        x0, x1, y0 = box(0.82, 0.86, 0.05)
        rgb[:] = (150, 205, 225)
        rgb += (-v * 30)[..., None] + (np.abs(u) ** 6 * 110)[..., None]
        band = np.clip(1 - np.abs(u + v * 0.5 + 0.35) * 7, 0, 1) + 0.6 * np.clip(1 - np.abs(u + v * 0.5 - 0.1) * 16, 0, 1)
        rgb += (band * 90)[..., None]
        edge = cv2.morphologyEx(mask, cv2.MORPH_GRADIENT, np.ones((9, 9)))
        rgb[edge > 0] = (232, 250, 255)
        inner = (175, 225, 240)
    elif name == 'jelly':
        x0, x1, y0 = box(0.86, 0.8, 0.22)
        d = cv2.distanceTransform((mask > 127).astype(np.uint8), cv2.DIST_L2, 5) / (S * 0.3)
        rgb = np.array([150, 40, 200]) + np.clip(d, 0, 1)[..., None] * np.array([70, 40, 35]) - v[..., None] * 25
        rgb += (np.exp(-(((u + 0.45) / 0.12) ** 2 + ((v + 0.25) / 0.28) ** 2)) * 170)[..., None]
        inner = (190, 80, 220)
    elif name == 'egg':
        nx, ny, nz, lam, spec = disc(0.68, 0.92)
        rgb = np.array([236, 205, 170]) * (0.45 + 0.65 * lam[..., None]) + 60 * spec[..., None] + noise(rng, S, S, 4)[..., None] * 14
        inner = (250, 238, 215)
    elif name == 'brick':
        box(0.96, 0.62, 0.02)
        rgb = np.array([168, 72, 52]) * (1 - v[..., None] * 0.18) + noise(rng, S, S, 5)[..., None] * 55 + noise(rng, S, S, 28)[..., None] * 40
        for cx_ in (0.3, 0.5, 0.7):
            cv2.ellipse(rgb, (int(S * cx_), int(S * 0.7)), (18, 28), 0, 0, 360, (96, 40, 30), -1, cv2.LINE_AA)
        inner = (190, 96, 70)
    elif name == 'steel':
        nx, ny, nz, lam, spec = disc(0.82, 0.82)
        env = 0.5 + 0.5 * np.sin(ny * 5.5 - 1.2 + nx * 1.5)
        rgb = np.array([150, 160, 175]) * (0.25 + 0.6 * lam[..., None] + 0.45 * env[..., None]) + 190 * spec[..., None] + (lam ** 80)[..., None] * 255
        inner = (170, 180, 190)
    elif name == 'can':
        box(0.58, 0.92, 0.05)
        c = np.clip(1 - (u / 0.58) ** 2, 0, 1)
        rgb = np.array([205, 40, 45]) * (0.3 + 0.8 * c[..., None]) + (np.exp(-((u + 0.2) / 0.07) ** 2) * 150)[..., None]
        top = (v < -0.72) | (v > 0.86)
        rgb[top] = (np.array([180, 186, 196]) * (0.35 + 0.75 * c[..., None]))[top]
        wave_ = np.abs(v - 0.05 - 0.14 * np.sin(u * 6)) < 0.11
        rgb[wave_] = (np.array([240, 240, 240]) * (0.4 + 0.65 * c[..., None]))[wave_]
        inner = (190, 195, 205)
    elif name == 'ice':
        box(0.84, 0.82, 0.12)
        rgb = np.array([170, 215, 240]) + noise(rng, S, S, 40)[..., None] * 80 + noise(rng, S, S, 8)[..., None] * 25
        rgb += (np.clip(1 - np.abs(u - v * 0.3 + 0.4) * 6, 0, 1) * 70)[..., None] - v[..., None] * 20
        inner = (215, 240, 252)
    elif name == 'wood':
        x0, x1, y0 = box(0.92, 0.82, 0.02)
        grain = np.sin(yy / 5.5 + noise(rng, S, S, 30) * 14) * 12
        rgb = np.array([176, 122, 66]) + grain[..., None] + noise(rng, S, S, 4)[..., None] * 16
        dark = (110, 72, 38)
        t = 26
        cv2.rectangle(rgb, (x0 + t, y0 + t), (x1 - t, S - t), dark, 5)
        cv2.line(rgb, (x0 + t, S - t), (x1 - t, y0 + t), dark, 22, cv2.LINE_AA)
        for p in ((x0 + 13, y0 + 13), (x1 - 13, y0 + 13), (x0 + 13, S - 13), (x1 - 13, S - 13)):
            cv2.circle(rgb, p, 5, (60, 55, 52), -1, cv2.LINE_AA)
        inner = (214, 170, 112)
    elif name == 'phone':      # generic push-button phone, no logo
        x0, x1, y0 = box(0.56, 0.98, 0.1)
        rgb = np.array([34, 52, 104]) * (0.75 + 0.5 * np.clip(1 - (u / 0.56) ** 2, 0, 1))[..., None] - v[..., None] * 14
        rgb += (np.exp(-((u + 0.44) / 0.04) ** 2) * 90)[..., None]
        rgb = np.ascontiguousarray(rgb.astype(np.float32))
        cv2.rectangle(rgb, (x0 + 20, y0 + 38), (x1 - 20, y0 + 136), (176, 186, 200), -1)
        cv2.rectangle(rgb, (x0 + 28, y0 + 46), (x1 - 28, y0 + 128), (150, 214, 112), -1)
        cv2.line(rgb, (S // 2 - 22, y0 + 22), (S // 2 + 22, y0 + 22), (8, 8, 10), 7, cv2.LINE_AA)
        cv2.ellipse(rgb, (S // 2, y0 + 158), (30, 11), 0, 0, 360, (200, 206, 216), -1, cv2.LINE_AA)
        for r_ in range(4):
            for c_ in range(3):
                cv2.ellipse(rgb, (S // 2 + (c_ - 1) * 44, y0 + 184 + r_ * 27), (17, 10), 0, 0, 360, (214, 220, 230), -1, cv2.LINE_AA)
        inner = (60, 80, 130)
    elif name == 'rubber':
        nx, ny, nz, lam, spec = disc(0.84, 0.84)
        rgb = np.array([40, 110, 230]) * (0.3 + 0.8 * lam[..., None]) + 130 * spec[..., None]
        inner = (60, 130, 235)
    else:
        raise SystemExit('unknown object ' + name)
    if photo:
        return pic('obj_' + name, (OW, OW)).copy(), inner
    return np.dstack([np.clip(rgb, 0, 255), mask]).astype(np.uint8), inner


def relight(spr, tint):
    a = spr[..., 3] > 127
    d = cv2.distanceTransform(np.pad(a.astype(np.uint8), 1), cv2.DIST_L2, 5)[1:-1, 1:-1]
    rim = np.exp(-d / 9.0) * a
    xx = np.linspace(-1, 1, OW)[None, :]
    yy = np.linspace(0, 1, OW)[:, None]
    rgb = spr[..., :3].astype(np.float32)
    if photo:                  # already lit: only a touch of the room's colour on the right edge
        rgb += (rim * np.clip(0.35 + xx, 0, 1))[..., None] * np.array(tint, np.float32) * 0.45
        out = spr.copy()
        out[..., :3] = np.clip(rgb, 0, 255)
        return out
    rgb = (rgb - 128) * 1.12 + 128
    rgb *= (1.06 - 0.42 * yy ** 3)[..., None]
    rgb += (rim * np.clip(0.35 + xx, 0, 1))[..., None] * np.array(tint, np.float32) * 0.95
    rgb += (rim * np.clip(0.25 - xx, 0, 1))[..., None] * 95
    out = spr.copy()
    out[..., :3] = np.clip(rgb, 0, 255)
    return out


def melon_flesh(spr, rng):
    """cut face of a melon: green skin, pale rind, red flesh with seeds"""
    m = (spr[..., 3] > 127).astype(np.uint8)
    d = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    out = spr.copy()
    flesh = np.array([222, 40, 62]) + noise(rng, OW, OW, 6)[..., None] * 50
    out[..., :3] = np.clip(flesh, 0, 255)
    out[d < 26, :3] = (225, 238, 200)
    out[d < 12, :3] = spr[d < 12, :3]
    ys, xs = np.nonzero(d > 45)
    for k in rng.choice(len(xs), 44, replace=False):
        img = np.ascontiguousarray(out[..., :3])
        cv2.ellipse(img, (int(xs[k]), int(ys[k])), (5, 9), float(rng.uniform(0, 180)), 0, 360, (35, 14, 12), -1, cv2.LINE_AA)
        out[..., :3] = img
    return out


def fracture(spr, rng, n):
    """Voronoi pieces of the sprite: list of (convex local polygon, centre, RGBA piece)."""
    a = spr[..., 3] > 127
    ys, xs = np.nonzero(a)
    # seeds denser near the top, where the press hits
    p = 1.6 - ys / OW
    idx = rng.choice(len(xs), n, replace=False, p=p / p.sum())
    seeds = np.stack([xs[idx], ys[idx]], 1).astype(np.float32)
    yy, xx = np.mgrid[0:OW, 0:OW].astype(np.float32)
    jx, jy = noise(rng, OW, OW, 14) * 18, noise(rng, OW, OW, 14) * 18
    lab = np.argmin((xx[..., None] + jx[..., None] - seeds[:, 0]) ** 2 + (yy[..., None] + jy[..., None] - seeds[:, 1]) ** 2, -1)
    pieces = []
    for k in range(n):
        m = (lab == k) & a
        if m.sum() < 80:
            continue
        py, px = np.nonzero(m)
        x0, x1, y0, y1 = px.min(), px.max() + 1, py.min(), py.max() + 1
        piece = spr[y0:y1, x0:x1].copy()
        piece[..., 3] = np.where(m[y0:y1, x0:x1], piece[..., 3], 0)
        hull = cv2.convexHull(np.stack([px, py], 1).astype(np.int32))[:, 0].astype(np.float32)
        c = np.array([px.mean(), py.mean()])
        pieces.append((hull - c, c, piece, np.array([x0, y0]) - c))
    edges = np.zeros((OW, OW), np.uint8)
    edges[1:] |= (lab[1:] != lab[:-1]).astype(np.uint8)
    edges[:, 1:] |= (lab[:, 1:] != lab[:, :-1]).astype(np.uint8)
    edges[~a] = 0
    return pieces, edges


def paste(canvas, rgba, M):
    """Draw RGBA with a 2x3 affine matrix (sprite px -> canvas px), working in a small region."""
    h, w = rgba.shape[:2]
    pts = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], np.float32) @ M.T
    x0, y0 = np.floor(pts.min(0)).astype(int) - 1
    x1, y1 = np.ceil(pts.max(0)).astype(int) + 1
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, canvas.shape[1]), min(y1, canvas.shape[0])
    if x1 <= x0 or y1 <= y0:
        return
    M2 = M.copy()
    M2[:, 2] -= (x0, y0)
    wr = cv2.warpAffine(rgba, M2, (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_LINEAR)
    al = wr[..., 3:4].astype(np.float32) / 255
    roi = canvas[y0:y1, x0:x1]
    roi[:] = (roi * (1 - al) + wr[..., :3] * al).astype(np.uint8)


def spawn_burst(space, rng, pieces, x, hy, sy, scale, size, kind, f, shards, juice, push=0.0):
    """turn an object into rigid shards plus liquid/dust; push = extra forward speed (roller)"""
    for poly, c, img, off in pieces:
        wx = x + (c[0] - OW / 2) * scale
        wy = FLOOR - (OW - c[1]) * scale * sy
        pts = [(float(a * scale), float(b * scale * sy)) for a, b in poly]
        mass = max(0.2, cv2.contourArea(np.array(pts, np.float32)) / 600)
        body = pymunk.Body(mass, pymunk.moment_for_poly(mass, pts, radius=1) + 1)
        body.position = (float(wx), float(wy))
        shp = pymunk.Poly(body, pts, radius=1)
        shp.friction, shp.elasticity = 0.7, 0.25
        spread = (c[0] - OW / 2) / (OW / 2)
        sp = {'wet': 700, 'glass': 1300, 'egg': 600, 'stone': 650, 'metal': 300, 'ice': 1100, 'wood': 900}[kind]
        body.velocity = (float(spread * sp + rng.uniform(-220, 220) + push), float(rng.uniform(-sp, -80) * 0.7))
        body.angular_velocity = float(rng.uniform(-9, 9))
        space.add(body, shp)
        shards.append((body, img, off, scale, sy, f))
    col, cnt = {'wet': ((214, 40, 60), 260), 'egg': ((255, 190, 30), 120), 'metal': ((150, 70, 30), 170),
                'glass': ((225, 248, 255), 130), 'ice': ((220, 244, 255), 130), 'stone': ((176, 110, 84), 220),
                'wood': ((206, 164, 108), 90)}[kind]
    for _ in range(cnt):
        a = rng.uniform(math.pi * 1.0, math.pi * 2.0)
        v = rng.gamma(2.2, 230)
        juice.append([x + rng.uniform(-size / 2, size / 2), hy + rng.uniform(0, FLOOR - hy), math.cos(a) * v * 1.4 + push,
                      math.sin(a) * v * 0.8, rng.uniform(2, 8), col, False])


def splash(rng, x, hy, size, juice, push=0.0):
    """a crushed can: nothing shatters, the drink sprays out low to both sides"""
    for _ in range(150):
        side = rng.choice((-1, 1))
        juice.append([x + side * rng.uniform(0, size * 0.45), rng.uniform(hy, FLOOR), side * rng.gamma(2.4, 230) + push,
                      -rng.gamma(2.0, 190), rng.uniform(2, 7), (150, 70, 30), False])


def crumple(spr, amount):
    """folds a metal can like an accordion: its sides bulge and pinch, the label creases"""
    h, w = spr.shape[:2]
    amount = np.float32(amount)
    y = np.arange(h, dtype=np.float32) / h
    wave_ = np.sin(y * math.pi * 7 + 0.6 * np.sin(y * 9))
    k = 1 - amount * 0.16 * wave_
    shift = amount * 10 * np.sin(y * math.pi * 5 + 1)
    mx = (np.arange(w, dtype=np.float32)[None] - w / 2 + shift[:, None]) * k[:, None] + w / 2
    out = cv2.remap(spr, mx.astype(np.float32), np.repeat(np.arange(h, dtype=np.float32)[:, None], w, 1), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    out[..., :3] = np.clip(out[..., :3] * (1 + amount * 0.30 * np.cos(y * math.pi * 7 + 0.6 * np.sin(y * 9)))[:, None, None], 0, 255).astype(np.uint8)
    return out


CRUSHED = {'can': 0.27}        # crushed flat (to this share of its height) instead of broken to pieces


def step_space(space, shards, n=8):
    """one picture of physics; a piece squeezed into the table by the press is put back on top of it"""
    for _ in range(n):
        space.step(1 / FPS / n)
        for body, *_ in shards:
            if body.position.y > FLOOR - 3 and -900 < body.position.x < W + 900:
                body.position = (body.position.x, FLOOR - 3)
                body.velocity = (body.velocity.x * 0.8, min(0.0, body.velocity.y))
                body.angular_velocity *= 0.8


def step_juice(juice):
    for d_ in juice:
        if not d_[6]:
            d_[2] *= 0.99
            d_[3] += 2600 / FPS
            d_[0] += d_[2] / FPS
            d_[1] += d_[3] / FPS
            if d_[1] > FLOOR - 2 + (d_[4] % 3) * 5:
                d_[1] = FLOOR - 2 + (d_[4] % 3) * 5
                d_[6] = True


# ------------------------------------------------------------ steam roller trap
RR = 165                       # drum radius


def simulate_roller(args):
    """A heavy drum sweeps left to right. Brittle things burst, soft ones flatten and pop back, hard ones are climbed over."""
    rng = np.random.RandomState(args.seed)
    names = args.objects.split(',')
    if len([n for n in names if MAT[n][0] is None]) != 1 or len(names) not in (3, 4):
        raise SystemExit('roller needs 3 or 4 objects with exactly one survivor')
    xs = [430.0, 685.0, 940.0] if len(names) == 3 else [385.0, 578.0, 771.0, 964.0]
    scale = 0.76 if len(names) == 3 else 0.60
    size = OW * scale
    spr, frac = prepare(names, rng, args)
    heights = [size - np.argmax(s[0][..., 3].max(1) > 127) * scale for s in spr]
    space = pymunk.Space()
    space.gravity = (0, 3200)
    space.iterations = 24
    fl = pymunk.Segment(space.static_body, (-900, FLOOR + 400), (W + 900, FLOOR + 400), 400)   # thick: nothing gets squeezed through
    fl.friction, fl.elasticity = 0.9, 0.25
    space.add(fl)
    # drum path: eases in, then steady
    path, x, t = [], 95.0, 0.0
    while x < 1290:
        path.append(x)
        x += (130 + 105 * min(1, t / 1.0) / args.pace) / FPS
        t += 1 / FPS
    path += [1290.0] * int(1.3 * FPS)
    nfr = len(path)

    def when(cond):
        return next((k / FPS for k, v in enumerate(path) if cond(v)), (nfr - 1) / FPS)

    plan = []
    for i, n in enumerate(names):
        left = xs[i] - size * 0.40
        touch = when(lambda v: v + RR >= left)
        if MAT[n][0] is not None:
            burst = when(lambda v: v + RR >= left + 42)
        else:
            burst = when(lambda v: v - xs[i] >= (1.95 * math.sqrt(RR * size / 2) if n not in HARD else RR * 1.05))   # soft: let go once the drum is clear of it
        plan.append(dict(i=i, n=n, kind=MAT[n][1], x=xs[i], move=touch, down=touch, touch=touch, burst=burst, end=burst, up=burst))
    frames, events, shards, juice = [], [('rumble', 0.0, when(lambda v: v >= 1280))], [], []
    state = [dict(broken=False, sq=1.0, crack=0.0) for _ in names]
    roll, prev_cy, air = 0.0, RR, False
    drum = pymunk.Body(body_type=pymunk.Body.KINEMATIC)    # presses the rubble down as it passes; small bits stay under it
    drum.position = (path[0], FLOOR - RR)
    ds = pymunk.Circle(drum, RR - 34)
    ds.friction, ds.elasticity = 0.1, 0.0
    space.add(drum, ds)
    for f in range(nfr):
        t = f / FPS
        x = path[f]
        cy = RR                                            # drum centre height above the floor
        for p in plan:
            i, n, st = p['i'], p['n'], state[p['i']]
            strain = MAT[n][0]
            if t >= p['touch'] and 'tc' not in st:
                st['tc'] = True
                events.append(('contact', t, p['kind']))
                if strain is not None:
                    events.append(('creak', t, p['kind'], max(0.06, p['burst'] - p['touch'])))
            if strain is not None:
                if p['touch'] <= t < p['burst']:
                    u = (t - p['touch']) / max(1e-3, p['burst'] - p['touch'])
                    st['crack'] = u ** 0.7
                    st['sq'] = 1 - min(0.22, strain + 0.08) * u
                elif st['broken'] and n in CRUSHED:        # flattened further while the drum rolls over it
                    u = np.clip((x + RR * 0.5 - xs[i]) / (RR * 0.8), 0, 1)
                    st['sq'] = min(st['sq'], float(0.78 + (CRUSHED[n] - 0.78) * u * u * (3 - 2 * u)))
                if t >= p['burst'] and not st['broken']:
                    st['broken'] = True
                    events.append(('burst', t, p['kind']))
                    if n in CRUSHED:
                        splash(rng, xs[i], FLOOR - heights[i] * 0.6, size, juice, 110.0)
                    else:
                        spawn_burst(space, rng, frac[i][0], xs[i], FLOOR - heights[i] * st['sq'], max(0.5, st['sq']), scale, size,
                                    p['kind'], f, shards, juice, push=110.0)
            else:
                if n not in HARD:
                    if t < p['burst']:
                        u = np.clip((x + RR + size * 0.10 - xs[i]) / (RR * 0.95), 0, 1)
                        st['sq'] = float(1 - 0.74 * u * u * (3 - 2 * u))
                        gone = np.clip((x - xs[i] - RR * 0.5) / (1.95 * math.sqrt(RR * size / 2) - RR * 0.5), 0, 1)
                        st['sq'] += float(0.24 * gone ** 2)            # swells into the space the drum leaves behind
                    else:
                        q = t - p['burst']
                        st['sq'] = float(1 - 0.50 * math.exp(-q * 4.0) * math.cos(q * 17))
                d = max(0.0, abs(x - xs[i]) - size * 0.22)
                if d < RR and (n in HARD or x < xs[i] + RR * 0.5):
                    cy = max(cy, heights[i] * min(1.0, st['sq']) + math.sqrt(RR * RR - d * d))
                if t >= p['burst'] and 'br' not in st:
                    st['br'] = True
                    events.append(('survive', t, p['kind']))
        if cy < prev_cy - 22:                              # gravity: the drum drops back, it does not teleport
            cy = prev_cy - 22
        if cy > RR + 30:
            air = True
        if air and cy <= RR + 1:
            air = False
            events.append(('contact', t, 'stone'))
        prev_cy = cy
        if f:
            roll += (x - path[f - 1]) / RR
        drum.velocity = (float((x - drum.position.x) * FPS), float((FLOOR - cy - drum.position.y) * FPS))
        step_space(space, shards)
        step_juice(juice)
        frames.append(dict(t=t, hx=x, hy=FLOOR - cy, roll=roll, state=[dict(s) for s in state], head_crack=0.0,
                           shards=[(s[0].position.x, s[0].position.y, s[0].angle) for s in shards],
                           juice=[(d_[0], d_[1], d_[2], d_[3], d_[4], d_[5], d_[6]) for d_ in juice]))
    return dict(names=names, xs=xs, scale=scale, spr=spr, frac=frac, plan=plan, dur=nfr / FPS, frames=frames,
                events=events, shards=shards, heights=heights)


def draw_roller(img, F, rng_seed=5):
    """steel drum on a yellow fork hanging from the rail; face details rotate, lighting stays put"""
    x, cy, roll = F['hx'], F['hy'], F['roll']
    if photo:                  # five-fold symmetric: 24 pictures cover a fifth of a turn
        d, k = pic('drum_%02d' % (int(round(math.degrees(roll) / 3)) % 24)), 2 * RR / 330
        paste(img, d, np.array([[k, 0, x - d.shape[1] * k / 2], [0, k, cy - d.shape[0] * k / 2]], np.float32))
        fk = pic('fork')
        top = cy + 40 - fk.shape[0]
        if top > 430:          # low position: lengthen the plain part of the arm up to the rail
            paste(img, fk[20:120], np.array([[1, 0, x - fk.shape[1] / 2], [0, (top - 404) / 100, 430]], np.float32))
            fk, top = fk[20:], top + 20
        paste(img, fk, np.array([[1, 0, x - fk.shape[1] / 2], [0, 1, top]], np.float32))
        return
    S2 = RR * 2 + 8
    if draw_roller.base is None:
        yy, xx = np.mgrid[0:S2, 0:S2].astype(np.float32)
        dx, dy = xx - S2 / 2, yy - S2 / 2
        rad = np.sqrt(dx * dx + dy * dy)
        ang = np.arctan2(dy, dx)
        rng = np.random.RandomState(rng_seed)
        light = 0.62 + 0.55 * np.clip((-dx * 0.55 - dy * 0.8) / RR, -0.6, 1) + 0.12 * np.sin(rad / 2.3)
        steel = np.dstack([light * 150, light * 158, light * 172]) + noise(rng, S2, S2, 3)[..., None] * 18
        spec = np.exp(-(((dx + RR * 0.45) / 26) ** 2 + ((dy + RR * 0.62) / 40) ** 2)) * 150
        steel += spec[..., None]
        face = rad < RR * 0.76
        yl = 0.78 + 0.34 * np.clip((-dx * 0.5 - dy * 0.8) / RR, -0.7, 1)
        steel[face] = np.dstack([yl * 244, yl * 180, yl * 34])[face]
        for r0, shade in ((RR * 0.76, 0.35), (RR - 3, 0.45)):
            ring = np.abs(rad - r0) < 4
            steel[ring] *= shade
        alpha = np.clip(RR - rad + 0.5, 0, 1) * 255
        draw_roller.base = np.dstack([np.clip(steel, 0, 255), alpha]).astype(np.uint8)
    # fork from the rail down to the hub
    for off, w_, col in ((0, 62, (70, 56, 20)), (0, 50, (232, 170, 30)), (-14, 8, (255, 214, 96))):
        cv2.line(img, (int(x - 40 + off), 440), (int(x + off), int(cy)), col, w_, cv2.LINE_AA)
    cv2.rectangle(img, (int(x - 130), 420), (int(x + 50), 486), (62, 66, 80), -1)
    paste(img, draw_roller.base, np.array([[1, 0, x - S2 / 2], [0, 1, cy - S2 / 2]], np.float32))
    for k in range(5):                                      # lightening holes and bolts turn with the drum
        a = roll + k * 2 * math.pi / 5
        hx_, hy_ = x + math.cos(a) * RR * 0.46, cy + math.sin(a) * RR * 0.46
        cv2.circle(img, (int(hx_), int(hy_)), 28, (120, 84, 12), -1, cv2.LINE_AA)
        cv2.circle(img, (int(hx_ + 3), int(hy_ + 4)), 22, (34, 28, 24), -1, cv2.LINE_AA)
        bx, by = x + math.cos(a + 0.63) * RR * 0.66, cy + math.sin(a + 0.63) * RR * 0.66
        cv2.circle(img, (int(bx), int(by)), 9, (90, 92, 104), -1, cv2.LINE_AA)
        cv2.circle(img, (int(bx - 2), int(by - 3)), 3, (235, 238, 245), -1, cv2.LINE_AA)
    cv2.circle(img, (int(x), int(cy)), 34, (74, 78, 92), -1, cv2.LINE_AA)
    cv2.circle(img, (int(x), int(cy)), 20, (176, 182, 196), -1, cv2.LINE_AA)
    cv2.circle(img, (int(x - 6), int(cy - 7)), 6, (250, 252, 255), -1, cv2.LINE_AA)


draw_roller.base = None


# ------------------------------------------------------------ simulation
def prepare(names, rng, args):
    spr = [sprite(n, rng) for n in names]
    spr = [(relight(a, NEON[args.bg % 4]), c) for a, c in spr]
    frac = [fracture(s[0], rng, {'glass': 34, 'ice': 26, 'egg': 18, 'melon': 24, 'brick': 16, 'wood': 14, 'can': 9}.get(n, 20))
            if MAT[n][0] is not None else None for s, n in zip(spr, names)]
    for i, n in enumerate(names):
        if n == 'melon':       # shards show the red inside
            pieces, edges = frac[i]
            fl_ = melon_flesh(spr[i][0], rng)
            new = []
            for poly, c, img, off in pieces:
                x0, y0 = np.round(off + c).astype(int)
                cut = fl_[y0:y0 + img.shape[0], x0:x0 + img.shape[1]].copy()
                cut[..., 3] = img[..., 3]
                new.append((poly, c, cut, off))
            frac[i] = (new, edges)
    return spr, frac


def simulate(args):
    rng = np.random.RandomState(args.seed)
    names = args.objects.split(',')
    surv = [n for n in names if MAT[n][0] is None]
    if len(surv) != 1:
        raise SystemExit('need exactly one survivor (jelly, rubber or steel)')
    N = len(names)
    xs = [W / 2 + (i - (N - 1) / 2) * {2: 470, 3: 352}.get(N, 264) for i in range(N)]
    scale = 1.0 if N <= 3 else 0.82
    size = OW * scale
    top = FLOOR - size
    spr, frac = prepare(names, rng, args)
    space = pymunk.Space()
    space.gravity = (0, 3200)
    space.iterations = 24
    fl = pymunk.Segment(space.static_body, (-900, FLOOR + 400), (W + 900, FLOOR + 400), 400)   # thick: nothing gets squeezed through
    fl.friction, fl.elasticity = 0.9, 0.25
    space.add(fl)
    head = pymunk.Body(body_type=pymunk.Body.KINEMATIC)
    head.position = (xs[0], 560)
    hs = pymunk.Poly.create_box(head, (size * 1.22, 110))
    hs.friction, hs.elasticity = 0.6, 0.1
    space.add(head, hs)
    REST = 640 if args.trap == 'press' else 600
    # schedule per object: move, descend to contact, load until burst, finish, lift
    plan, t = [], 0.0
    for i, n in enumerate(names):
        kind = MAT[n][1]
        move = 0.0 if i == 0 else 0.38 * args.pace
        if args.trap == 'press':
            down = 0.22 + args.lead if i == 0 else 0.55 * args.pace
            load = {'glass': 0.55, 'brick': 0.65, 'egg': 0.35, 'steel': 1.1, 'jelly': 0.7, 'rubber': 0.7, 'can': 0.8}.get(n, 0.6)
        else:                  # drop weight: pause, free fall
            down = 0.30 if i == 0 else 0.55 * args.pace
            load = 0.12 if MAT[n][0] is not None else 0.45
        after, lift = 0.45 * args.pace, 0.30 * args.pace
        plan.append(dict(i=i, n=n, kind=kind, x=xs[i], move=t, down=t + move, touch=t + move + down,
                         burst=t + move + down + load, end=t + move + down + load + after, up=t + move + down + load + after + lift))
        t = plan[-1]['up'] - 0.12 * args.pace
    dur = plan[-1]['up'] + 1.3
    nfr = int(dur * FPS)
    # y of the head's underside at the first frame of contact is the object top
    frames, events, shards, juice, dust = [], [], [], [], []
    hy_prev = REST
    state = [dict(broken=False, sq=1.0, crack=0.0) for _ in names]
    SUB = 8
    ph = size * (0.9 if N else 1)
    heights = [size - np.argmax(s[0][..., 3].max(1) > 127) * scale for s in spr]
    cracked_head = 0.0
    for f in range(nfr):
        t = f / FPS
        p = next((q for q in plan if t < q['up']), plan[-1])
        i, n = p['i'], p['n']
        objtop = FLOOR - heights[i]
        strain_b = MAT[n][0]
        bottom_end = {'can': FLOOR - heights[i] * 0.2, 'jelly': FLOOR - heights[i] * 0.28, 'rubber': FLOOR - heights[i] * 0.3,
                      'steel': objtop + 6, 'phone': objtop + 6}.get(n, FLOOR - heights[i] * 0.16)
        burst_y = objtop + heights[i] * (strain_b if strain_b is not None else 0)
        x = p['x']
        if t < p['down']:
            prev = xs[max(0, i - 1)]
            u = np.clip((t - p['move']) / max(1e-3, p['down'] - p['move']), 0, 1)
            x = prev + (p['x'] - prev) * u * u * (3 - 2 * u)
            hy = REST
        elif t < p['touch']:
            u = (t - p['down']) / (p['touch'] - p['down'])
            start = REST if i or args.lead else objtop - 90
            if args.trap == 'press':
                hy = start + (objtop - start) * (u ** 1.25 if i == 0 and args.lead else 1 - (1 - u) ** 1.6)
            else:
                start = REST
                hold = 0.5
                hy = start if u < hold else start + (objtop - start) * ((u - hold) / (1 - hold)) ** 2
        elif t < p['burst']:
            u = (t - p['touch']) / (p['burst'] - p['touch'])
            if strain_b is None:
                tgt = bottom_end
                hy = objtop + (tgt - objtop) * (u * u * (3 - 2 * u))
            else:                      # resistance: slows as the load builds
                hy = objtop + (burst_y - objtop) * (1 - (1 - u) ** 2.2)
        elif t < p['end']:
            u = min(1, (t - p['burst']) / 0.22)
            base = bottom_end if strain_b is None else burst_y
            hy = base + (bottom_end - base) * u
        else:
            u = (t - p['end']) / (p['up'] - p['end'])
            hy = bottom_end + (REST - bottom_end) * min(1, u) ** 1.4
        st = state[i]
        # events
        def once(key, when):
            if key not in st and t >= when:
                st[key] = True
                return True
            return False
        if once('mv', p['down']):
            events.append(('motor', t, p['burst'] - p['down']))
        if once('tc', p['touch']):
            events.append(('contact', t, p['kind']))
            if strain_b is not None:
                events.append(('creak', t, p['kind'], p['burst'] - p['touch']))
        if strain_b is not None and p['touch'] <= t < p['burst']:
            st['crack'] = ((t - p['touch']) / (p['burst'] - p['touch'])) ** 0.7
        if strain_b is None and n in HARD and p['touch'] <= t <= p['burst'] + 0.1:
            cracked_head = max(cracked_head, ((t - p['touch']) / (p['burst'] - p['touch'])) ** 2)
        if once('br', p['burst']):
            if strain_b is None:
                events.append(('survive', t, p['kind']))
            else:
                events.append(('burst', t, p['kind']))
                st['broken'] = True
                sy = max(0.35, (FLOOR - hy) / heights[i])
                if n in CRUSHED:
                    splash(rng, x, hy, size, juice)
                else:
                    spawn_burst(space, rng, frac[i][0], x, hy, sy, scale, size, p['kind'], f, shards, juice)
        if n in CRUSHED and st['broken']:
            st['sq'] = min(st['sq'], max(CRUSHED[n], (FLOOR - hy) / heights[i]))
        if strain_b is None:
            if p['touch'] <= t < p['end'] + 0.05 and n not in HARD:
                st['sq'] = min(1.0, (FLOOR - hy) / heights[i])
        for j, s2 in enumerate(state):
            if MAT[names[j]][0] is None and names[j] not in HARD and t > plan[j]['end'] + 0.05:
                q = t - plan[j]['end'] - 0.05
                s2['sq'] = 1 - 0.71 * math.exp(-q * 4.2) * math.cos(q * 17)
                if j == i:                             # never through the plate that is still lifting off
                    s2['sq'] = min(s2['sq'], (FLOOR - hy) / heights[j])
        vx = (x - head.position.x) * FPS
        vy = ((hy - 55) - head.position.y) * FPS
        head.velocity = (float(vx), float(vy))
        step_space(space, shards, SUB)
        for d_ in juice:
            if not d_[6]:
                d_[2] *= 0.99
                d_[3] += 2600 / FPS
                d_[0] += d_[2] / FPS
                d_[1] += d_[3] / FPS
                if d_[1] > FLOOR - 2 + (d_[4] % 3) * 5:
                    d_[1] = FLOOR - 2 + (d_[4] % 3) * 5
                    d_[6] = True
        frames.append(dict(t=t, hx=x, hy=hy, state=[dict(s) for s in state], head_crack=cracked_head,
                           shards=[(s[0].position.x, s[0].position.y, s[0].angle) for s in shards],
                           juice=[(d_[0], d_[1], d_[2], d_[3], d_[4], d_[5], d_[6]) for d_ in juice]))
        hy_prev = hy
    return dict(names=names, xs=xs, scale=scale, spr=spr, frac=frac, plan=plan, dur=dur, frames=frames,
                events=events, shards=shards, heights=heights)


# ------------------------------------------------------------ drawing
def text(img, s, y, size, fill, x=W // 2, k=1.0):
    key = (s, size, fill)
    if key not in text.cache:
        f = ImageFont.truetype(FONT, size)
        l, t, r, b = f.getbbox(s, stroke_width=10)
        im = Image.new('RGBA', (r - l + 20, b - t + 30), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.text((10 - l, 18 - t), s, font=f, fill=(0, 0, 0, 120), stroke_width=10, stroke_fill=(0, 0, 0, 120))
        d.text((10 - l, 10 - t), s, font=f, fill=fill + (255,), stroke_width=10, stroke_fill=(18, 14, 14, 255))
        text.cache[key] = np.array(im)
    a = text.cache[key]
    h, w = a.shape[:2]
    k = min(k, (W - 60) / w)
    x = min(max(x, w * k / 2 + 8), W - w * k / 2 - 8)
    paste(img, a, np.array([[k, 0, x - w * k / 2], [0, k, y - h * k / 2]], np.float32))


text.cache = {}


def background(i, rng):
    if photo:
        return pic(f'bg_{i % 4}', (W, H))[..., :3].copy()
    col = np.array(NEON[i % 4], np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    bg = np.zeros((H, W, 3), np.float32) + col * 0.045 + 7
    halo = np.exp(-(((xx - W / 2) / 520) ** 2 + ((yy - 1130) / 430) ** 2))
    bg += halo[..., None] * col * 0.50
    spread = 150 + (yy - 420) * 0.50
    beam = np.clip(1 - np.abs(xx - W / 2) / np.maximum(spread, 1), 0, 1) * ((yy > 420) & (yy < FLOOR))
    bg += (beam ** 1.5 * 0.22)[..., None] * (col * 0.5 + 128)
    lights = np.zeros((H, W, 3), np.float32)
    for _ in range(46):
        c = col if rng.rand() < 0.7 else np.array([255, 255, 255], np.float32)
        cv2.circle(lights, (int(rng.uniform(0, W)), int(rng.uniform(450, 1180))), int(rng.uniform(5, 26)),
                   tuple(float(v) for v in c * rng.uniform(0.15, 0.55)), -1, cv2.LINE_AA)
    bg += cv2.GaussianBlur(lights, (0, 0), 5)
    fy = (yy[FLOOR:] - FLOOR) / (H - FLOOR)
    floor = (np.array([26, 28, 36]) + col * 0.10) * (1 - fy * 0.7)[..., None]
    floor += (np.exp(-(((xx[FLOOR:] - W / 2) / 470) ** 2 + (fy / 0.35) ** 2)))[..., None] * (col * 0.30 + 20)
    bg[FLOOR:] = floor
    bg[FLOOR:FLOOR + 4] = col * 0.45 + 140
    bg += noise(rng, H, W, 3)[..., None] * 5
    return np.clip(bg, 0, 255).astype(np.uint8)


def finish(img, S, args, t):
    """reflection, impact light, bloom, vignette, camera punch (everything except the text)"""
    col = np.array(NEON[args.bg % 4], np.float32)
    depth = 330
    ref = cv2.GaussianBlur(img[FLOOR - depth:FLOOR][::-1], (0, 0), 3).astype(np.float32)
    k = (0.42 * (1 - np.linspace(0, 1, depth)) ** 1.3)[:, None, None]
    roi = img[FLOOR + 4:FLOOR + 4 + depth]
    if photo:                  # the bench picture already mirrors the room: add only what stands on it
        if finish.empty is None:
            finish.empty = cv2.GaussianBlur(pic(f'bg_{args.bg % 4}')[FLOOR - depth:FLOOR, :, :3][::-1], (0, 0), 3).astype(np.float32)
        roi[:] = np.clip(roi + (ref - finish.empty) * k * 0.8, 0, 255).astype(np.uint8)
    else:
        roi[:] = np.clip(roi * (1 - k) + ref * k, 0, 255).astype(np.uint8)
    punch, shake, flash = 0.0, 0.0, 0.0
    fx = np.zeros((H // 4, W // 4, 3), np.float32)
    for kind, te, *rest in S['events']:
        q = t - te
        if kind not in ('burst', 'survive') or not 0 <= q < 0.45:
            continue
        i = min(range(len(S['plan'])), key=lambda j: abs(S['plan'][j]['burst'] - te))
        x = S['xs'][i]
        punch = max(punch, 0.085 * math.exp(-q * 9))
        shake = max(shake, 20 * math.exp(-q * 13))
        flash = max(flash, math.exp(-q * 22))
        fade = (1 - q / 0.45) ** 2 * (0.55 if photo else 1)
        c = tuple(float(v) for v in (col * 0.5 + 128) * fade)
        r = 60 + q * 1500
        cv2.ellipse(fx, (int(x / 4), FLOOR // 4), (int(r / 4), int(r / 4 * 0.2)), 0, 0, 360, c, 3, cv2.LINE_AA)
        rs = np.random.RandomState(int(te * 1000) + 3)
        for _ in range(60):
            a = rs.uniform(math.pi, 2 * math.pi)
            sp = rs.uniform(500, 1900)
            px = x + math.cos(a) * sp * q
            py = FLOOR - 170 + math.sin(a) * sp * q + 1500 * q * q
            tail = 0.035
            p0 = (int(px / 4), int(py / 4))
            p1 = (int((px - math.cos(a) * sp * tail) / 4), int((py - (math.sin(a) * sp + 3000 * q) * tail) / 4))
            cv2.line(fx, p0, p1, tuple(float(v) for v in np.array([255, 215, 140]) * fade), 1, cv2.LINE_AA)
        if photo:              # a soft burst of light, no hard-edged disc
            fx += np.exp(-(((_x[::4, ::4] - x) / 190) ** 2 + ((_y[::4, ::4] - FLOOR + 110) / 150) ** 2))[..., None] * (col * 0.3 + 60) * 0.42 * math.exp(-q * 14)
        else:
            cv2.circle(fx, (int(x / 4), (FLOOR - 160) // 4), 30, tuple(float(v) for v in col * 0.35 * math.exp(-q * 14)), -1)
        fx = cv2.GaussianBlur(fx, (0, 0), 0.7)
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32)
    bloom = cv2.GaussianBlur(np.clip(small - 214, 0, None), (0, 0), 6) * 0.7
    glow = bloom + fx * 1.2 + cv2.GaussianBlur(fx, (0, 0), 5) * 1.6
    out = img.astype(np.float32) + cv2.resize(glow, (W, H)) + flash * 28
    out *= finish.vig
    out = np.clip((out - 120) * 1.07 + 120, 0, 255).astype(np.uint8)
    z = 1.015 + punch
    M = cv2.getRotationMatrix2D((W / 2, 1180), 0, z)
    M[0, 2] += shake * math.sin(t * 95)
    M[1, 2] += shake * math.cos(t * 71)
    out = cv2.warpAffine(out, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    # crispness: unsharp mask (the camera zoom and the platforms' re-encode both soften the frame)
    soft = cv2.GaussianBlur(out, (0, 0), 1.6)
    return cv2.addWeighted(out, 1.7, soft, -0.7, 0)


finish.empty = None
_y, _x = np.mgrid[0:H, 0:W].astype(np.float32)
finish.vig = np.clip(1.08 - 0.42 * (((_x - W / 2) / (W * 0.75)) ** 2 + ((_y - 1100) / (H * 0.62)) ** 2), 0.45, 1.05)[..., None]


def metal_block(w, h, rng):
    if photo:                  # the two metal parts: the wide one is the press plate, the tall one its rod
        return cv2.resize(pic('head' if w > h else 'rod'), (w, h), interpolation=cv2.INTER_AREA)
    u = np.linspace(-1, 1, w)[None, :]
    v = np.linspace(0, 1, h)[:, None]
    base = 118 + 70 * np.exp(-((u + 0.35) / 0.25) ** 2) + 35 * np.exp(-((u - 0.55) / 0.12) ** 2) - 45 * v
    base = base + noise(rng, h, w, 2) * 14 + cv2.resize(rng.rand(h, 1).astype(np.float32), (w, h)) * 10
    rgb = np.dstack([base * 0.97, base, base * 1.07])
    rgb[:5] += 60
    rgb[-5:] -= 45
    return np.dstack([np.clip(rgb, 0, 255), np.full((h, w), 255)]).astype(np.uint8)


def render_frame(S, args, bg, head_img, rod_img, f, plain=False, pre=None):
    F = pre or S['frames'][f]
    t = F['t']
    img = bg.copy()
    sc, size = S['scale'], OW * S['scale']
    # soft shadows
    sh = np.zeros((H // 4, W // 4), np.float32)
    for i, n in enumerate(S['names']):
        if not F['state'][i]['broken']:
            cv2.ellipse(sh, (int(S['xs'][i] / 4), FLOOR // 4 + 2), (int(size * 0.5 / 4), 6), 0, 0, 360, 0.55, -1)
    for (body, *_), (x, y, a) in zip(S['shards'], F['shards']):          # pieces near the table darken it
        if y > FLOOR - 90:
            cv2.ellipse(sh, (int(x / 4), FLOOR // 4 + 2), (9, 3), 0, 0, 360, 0.45 * (1 - (FLOOR - y) / 90) + 0.1, -1)
    sh = cv2.resize(cv2.GaussianBlur(sh, (0, 0), 3), (W, H))
    img = (img * (1 - sh[..., None])).astype(np.uint8)
    # whole objects: drawn after the pieces, so rubble flies past behind them
    front = []
    for i, n in enumerate(S['names']):
        st = F['state'][i]
        if st['broken'] and n not in CRUSHED:
            continue
        spr = S['spr'][i][0]
        p = S['plan'][i]
        sy = st['sq']
        if MAT[n][0] is not None and st['crack'] > 0 and args.trap != 'roller' and not st['broken']:
            sy = max(0.2, min(1.0, (FLOOR - F['hy']) / S['heights'][i]))
        if n in CRUSHED:
            spr = crumple(spr, min(1.0, (1 - sy) * 1.4)) if sy < 0.995 else spr
        elif st['crack'] > 0.12:
            edges = S['frac'][i][1]
            # cracks spread downward from the contact face
            reach = int(OW * min(1, st['crack'] * 1.15))
            m = cv2.dilate(edges, np.ones((3, 3))) > 0
            m[reach:] = False
            spr = spr.copy()
            light = n in ('brick', 'wood', 'egg', 'melon', 'can')
            spr[m, :3] = (40, 16, 12) if light else (250, 255, 255)
        sx = 1 + (1 - sy) * (0.75 if MAT[n][0] is None else 0.35)
        shake = 0
        if p['touch'] <= t < p['burst'] and MAT[n][0] is not None and n not in CRUSHED:
            shake = math.sin(t * 140) * 4 * st['crack']
        M = np.array([[sc * sx, 0, S['xs'][i] - OW * sc * sx / 2 + shake], [0, sc * sy, FLOOR - OW * sc * sy]], np.float32)
        front.append((spr, M))
    # shards
    drawn = []
    for (body, pimg, off, s_, sy, born), pos in zip(S['shards'], F['shards']):
        x, y, a = pos
        age = (f - born) / FPS
        k = 1 - (1 - sy) * math.exp(-age * 6)
        c, s = math.cos(a), math.sin(a)
        A = np.array([[c, -s], [s, c]]) @ np.diag([s_, s_ * k])
        tr = A @ off + (x, y)
        if f > born:
            prev = S['frames'][f - 1]['shards']
            j = len(drawn)
            if j < len(prev) and math.hypot(x - prev[j][0], y - prev[j][1]) > 14:
                ghost = pimg.copy()
                m_ = min(6, 1 + int(math.hypot(x - prev[j][0], y - prev[j][1]) / 12))        # a smooth streak, not separate copies
                ghost[..., 3] = (ghost[..., 3] * (1 - 0.5 ** (1.4 / m_))).astype(np.uint8)
                for u_ in np.linspace(0.85, 0.85 / m_, m_):
                    paste(img, ghost, np.array([[A[0, 0], A[0, 1], tr[0] - (x - prev[j][0]) * u_],
                                                [A[1, 0], A[1, 1], tr[1] - (y - prev[j][1]) * u_]], np.float32))
        drawn.append(1)
        paste(img, pimg, np.array([[A[0, 0], A[0, 1], tr[0]], [A[1, 0], A[1, 1], tr[1]]], np.float32))
    for spr_, M_ in front:
        paste(img, spr_, M_)
    # liquid and dust
    for x, y, vx, vy, r, col, stuck in F['juice']:
        if stuck:
            cv2.ellipse(img, (int(x), int(y)), (int(r * 1.8), max(1, int(r * 0.5))), 0, 0, 360, tuple(int(c * 0.85) for c in col), -1, cv2.LINE_AA)
        else:
            cv2.line(img, (int(x), int(y)), (int(x - vx * 0.012), int(y - vy * 0.012)), col, max(2, int(r)), cv2.LINE_AA)
    # press / weight
    hx, hy = F['hx'], F['hy']
    hw, hh = head_img.shape[1], head_img.shape[0]
    under = img.copy()

    def machine(canvas, hy, y0=0):
        if args.trap == 'press':
            paste(canvas, rod_img, np.array([[1, 0, hx - rod_img.shape[1] / 2], [0, (hy - hh - 430) / rod_img.shape[0], 430 - y0]], np.float32))
        elif args.trap == 'weight':
            cv2.line(canvas, (int(hx), 430 - y0), (int(hx), int(max(430, hy - hh)) - y0), (150, 150, 155), 8, cv2.LINE_AA)
        paste(canvas, head_img, np.array([[1, 0, hx - hw / 2], [0, 1, hy - hh - y0]], np.float32))

    dy = hy - S['frames'][f - 1]['hy'] if photo and f and not pre else 0
    if args.trap == 'roller':
        draw_roller(img, F)
    elif abs(dy) > 14:                                     # fast: real motion blur, the average of many positions
        x0, x1 = int(max(0, hx - hw / 2 - 2)), int(min(W, hx + hw / 2 + 2))
        y0, y1 = int(max(0, min(hy, hy - dy) - hh - 4)), int(min(H, max(hy, hy - dy) + 4))
        machine(img, hy - dy * 0.5 if dy > 0 else hy)      # rod above the blurred part
        img[y0:y1, x0:x1] = under[y0:y1, x0:x1]
        n_ = int(np.clip(abs(dy) * 0.5 / 3, 6, 28))
        acc = np.zeros((y1 - y0, x1 - x0, 3), np.float32)
        for u_ in np.linspace(0, 0.5, n_):
            q_ = under[y0:y1].copy()
            machine(q_, hy - dy * u_, y0)
            acc += q_[:, x0:x1]
        img[y0:y1, x0:x1] = acc / n_
    else:
        machine(img, hy)
    if photo:
        paste(img, pic('rail'), np.array([[1, 0, 0], [0, 1, 452 - pic('rail').shape[0]]], np.float32))
    else:
        cv2.rectangle(img, (0, 408), (W, 450), (44, 47, 58), -1)
        cv2.line(img, (0, 449), (W, 449), tuple(int(c) for c in NEON[args.bg % 4]), 4)
    for k in range(7 if args.trap != 'roller' and not photo else 0):
        x = hx - hw / 2 + 12 + k * (hw - 24) / 7
        cv2.fillConvexPoly(img, np.array([[x, hy - 8], [x + 18, hy - 8], [x + 36, hy - 32], [x + 18, hy - 32]], np.int32), (240, 188, 40), cv2.LINE_AA)
    if F['head_crack'] > 0.35:
        r = np.random.RandomState(11)
        for j in range(4):
            px, py = hx + (j - 1.5) * 28, hy - 2
            for q in range(int(6 * F['head_crack'])):
                nx_, ny_ = px + r.uniform(-22, 22) + (j - 1.5) * 7, py - r.uniform(8, 20)
                cv2.line(img, (int(px), int(py)), (int(nx_), int(ny_)), (28, 26, 30), 5, cv2.LINE_AA)
                px, py = nx_, ny_
    img = np.ascontiguousarray(finish(img, S, args, t))
    if plain:
        return img
    # text
    if pre:                                  # moving countdown: the weight is still working its way over the row
        text(img, args.hook1, 165, 92, (255, 255, 255))
        text(img, str(pre['num']), 310, 170, [(255, 80, 80), (255, 214, 60), (80, 255, 140)][min(pre['num'], 3) - 1],
             k=1 + 0.35 * math.exp(-pre['q'] * 9))
    else:
        text(img, args.hook1, 190, 100, (255, 255, 255))
        text(img, args.hook2, 316, 128, (255, 214, 60))
    n = len(S['names'])
    for i, x in enumerate(S['xs']):
        text(img, str(i + 1), 1465, 104, (255, 214, 60), x=int(x), k=1.45 if pre and pre['over'] == i else 1.0)
        p = S['plan'][i]
        q_ = t - p['burst'] - (0.15 if MAT[S['names'][i]][0] is not None else 0.75 if args.trap != 'roller' else 0.30)
        if q_ > 0:
            dead = MAT[S['names'][i]][0] is not None
            text(img, 'GONE' if dead else 'SURVIVED', 1565, (54 if n <= 3 else 46) if args.trap != 'roller' or not photo else 44 if n <= 3 else 36, (255, 92, 92) if dead else (110, 240, 130), x=int(x),
                 k=1 - 0.8 * math.exp(-q_ * 13) * math.cos(q_ * 20) if photo else 1.0)
    if not args.countdown and not args.moving and t < S['plan'][0]['burst'] + 0.1:
        text(img, 'PICK NOW', 1580, 70, (255, 255, 255), k=1 + 0.06 * math.sin(t * 14))
    if pre:
        text(img, 'LOCK IN 1, 2 OR 3', 1585, 70, (255, 255, 255))
    elif args.moving and t < S['plan'][0]['burst'] + 0.1:
        text(img, 'LOCKED IN', 1585, 70, (110, 240, 130))
    if t > S['plan'][-1]['burst'] + 0.9:
        q_ = t - S['plan'][-1]['burst'] - 0.9
        text(img, 'DID YOU PICK IT?', 1690, 70, (255, 255, 255), k=1 - 0.8 * math.exp(-q_ * 13) * math.cos(q_ * 20) if photo else 1.0)
    return img


def moving_frame(S, args, bg, head_img, rod_img, k, total):
    """guess time without a freeze: the weight travels from the last object to the first, feinting a drop on each"""
    t = k / FPS
    j = min(total - 1, int(t))
    q = t - j
    n = len(S['names'])
    order = [max(0, n - 1 - int(round(a * (n - 1) / max(1, total - 1)))) for a in range(total)]
    i = order[j]
    prev = S['xs'][order[max(0, j - 1)]]
    u = min(1.0, q / 0.28)
    x = prev + (S['xs'][i] - prev) * u * u * (3 - 2 * u)
    rest = S['frames'][0]['hy']
    v = q if j == 0 else max(0.0, (q - 0.28) / 0.72)
    low = FLOOR - S['heights'][i] - 70
    hy = rest + (low - rest) * math.sin(math.pi * min(1.0, v)) ** 1.5
    F = dict(S['frames'][0], t=t - total, hx=x, hy=hy, num=total - j, q=q, over=i)
    return render_frame(S, args, bg, head_img, rod_img, 0, pre=F)


def countdown_frame(S, args, still, k, total):
    """frozen opening: spotlight and ring on every object, big 3-2-1"""
    t = k / FPS
    left = total - t
    num = max(1, int(math.ceil(left - 1e-6)))
    q = (total - left) % 1.0                      # time since this number appeared
    col = tuple(int(c) for c in [(80, 255, 140), (255, 214, 60), (255, 80, 80)][3 - min(num, 3)]) if False else \
        [(255, 80, 80), (255, 214, 60), (80, 255, 140)][min(num, 3) - 1]
    centres = [(int(x), int(FLOOR - S['heights'][i] / 2)) for i, x in enumerate(S['xs'])]
    mask = np.full((H // 4, W // 4), 0.30, np.float32)
    for cx, cy in centres:
        cv2.circle(mask, (cx // 4, cy // 4), 178 // 4, 1.12, -1)
    mask = cv2.resize(cv2.GaussianBlur(mask, (0, 0), 5), (W, H))
    img = np.clip(still.astype(np.float32) * mask[..., None], 0, 255).astype(np.uint8)
    ring = np.zeros_like(img)
    for i, (cx, cy) in enumerate(centres):
        r = int(166 + 7 * math.exp(-q * 6) + 3 * math.sin(t * 9 + i * 2))
        cv2.circle(ring, (cx, cy), r, tuple(int(c * 0.45) for c in col), 4, cv2.LINE_AA)
        sweep = 360 * left / total                # ring drains as time runs out
        cv2.ellipse(ring, (cx, cy), (r, r), -90, 0, sweep, col, 11, cv2.LINE_AA)
        for d in range(3):
            a0 = t * 200 + d * 120 + i * 40
            cv2.ellipse(ring, (cx, cy), (r - 17, r - 17), 0, a0, a0 + 38, (255, 255, 255), 3, cv2.LINE_AA)
    glow = cv2.resize(cv2.GaussianBlur(cv2.resize(ring, (W // 4, H // 4)), (0, 0), 5), (W, H))
    img = cv2.add(cv2.add(img, glow), glow)
    m = ring.max(2, keepdims=True) > 40
    img = np.ascontiguousarray(np.where(m, ring, img))
    text(img, 'CAN YOU GUESS', 215, 106, (255, 255, 255))
    text(img, 'WHICH SURVIVES?', 350, 112, (255, 214, 60), k=1 + 0.03 * math.sin(t * 8))
    text(img, str(num), 800, 400, col, k=1 + 0.55 * math.exp(-q * 11))
    for i, x in enumerate(S['xs']):
        text(img, str(i + 1), 1465, 130, (255, 214, 60), x=int(x), k=1 + 0.12 * math.exp(-q * 7))
    text(img, 'LOCK IN 1, 2 OR 3', 1625, 76, (255, 255, 255))
    z = 1 + 0.035 * t / total + 0.018 * math.exp(-q * 12)
    return cv2.warpAffine(img, cv2.getRotationMatrix2D((W / 2, 1150), 0, z), (W, H), borderMode=cv2.BORDER_REPLICATE)


def countdown_audio(path, total):
    """deep drum hit and wood tick per number, rising air into the start"""
    with wave.open(path) as w:
        par = w.getparams()
        body = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32767
    rng = np.random.RandomState(4)
    n = int(total * SR)
    A = np.zeros(n, np.float32)

    def add(at, sig, g):
        i = int(at * SR)
        m = min(len(sig), n - i)
        A[i:i + m] += sig[:m] * g
    x = np.arange(int(0.55 * SR)) / SR
    drum = np.sin(2 * np.pi * np.cumsum(48 + 70 * np.exp(-x * 22)) / SR) * np.exp(-x * 7)
    b, a = butter(2, [900 / (SR / 2), 3200 / (SR / 2)], 'bandpass')
    tick = lfilter(b, a, rng.randn(int(0.07 * SR))) * np.exp(-np.arange(int(0.07 * SR)) / SR * 80)
    for k in range(int(total)):
        add(k, drum, 0.75 + 0.08 * k)
        add(k, tick, 0.9)
        add(k + 0.5, tick, 0.4)
    rise = np.arange(int(0.8 * SR)) / SR
    b, a = butter(2, [400 / (SR / 2), 5000 / (SR / 2)], 'bandpass')
    add(total - 0.8, lfilter(b, a, rng.randn(len(rise))) * (rise / 0.8) ** 3, 0.35)
    full = np.concatenate([np.clip(A * 0.8, -0.95, 0.95), body])
    with wave.open(path, 'wb') as w:
        w.setparams(par)
        w.writeframes((full * 32767).astype(np.int16).tobytes())


# ------------------------------------------------------------ sound
def synth(S, args, path):
    rng = np.random.RandomState(args.seed + 5)
    A = np.zeros(int(S['dur'] * SR) + SR)

    def add(at, sig, g=1.0):
        i = int(at * SR)
        n = min(len(sig), len(A) - i)
        if n > 0:
            A[i:i + n] += sig[:n] * g

    def band(dur, lo, hi, dec, attack=0.001):
        x = np.arange(int(dur * SR)) / SR
        b, a = butter(2, [lo / (SR / 2), hi / (SR / 2)], 'band')
        y = lfilter(b, a, rng.randn(len(x)))
        y /= np.abs(y).max() + 1e-9
        return y * np.exp(-x / dec) * np.minimum(1, x / attack)

    def modes(freqs, decs, dur):
        x = np.arange(int(dur * SR)) / SR
        y = sum(np.sin(2 * np.pi * f * x + rng.rand() * 6) * np.exp(-x / d) for f, d in zip(freqs, decs))
        return y / (len(freqs) ** 0.6) * np.minimum(1, x / 0.0007)

    def clicks(at, dur, count, lo, hi, g, power=1.0):
        for u in np.sort(rng.rand(count)) ** power:
            add(at + u * dur, band(0.03, lo * rng.uniform(0.7, 1.4), min(hi * rng.uniform(0.8, 1.3), 18000), 0.004), g * rng.uniform(0.3, 1))

    def tinkle(at, count, lo, hi, g, spread):
        for _ in range(count):
            f = rng.uniform(lo, hi)
            add(at + rng.exponential(spread), modes([f, f * 1.47, f * 2.09], [0.05, 0.03, 0.02], 0.2), g * rng.uniform(0.15, 1))

    def thud(at, g, f=70):
        x = np.arange(int(0.45 * SR)) / SR
        add(at, np.sin(2 * np.pi * (f * x + 25 * 0.03 * (1 - np.exp(-x / 0.03)))) * np.exp(-x / 0.1), g)
        add(at, band(0.2, 40, 400, 0.04), g * 0.8)

    for e in S['events']:
        kind, at = e[0], e[1]
        if kind == 'rumble':
            d = e[2]
            x = np.arange(int(d * SR)) / SR
            env = np.minimum(1, x / 0.15) * np.minimum(1, np.maximum(0, d - x) / 0.2)
            turn = 1 + 0.45 * np.sin(2 * np.pi * 3.1 * x)
            add(at, (band(d, 35, 220, 99) * 0.34 * turn + band(d, 500, 1600, 99) * 0.03
                     + np.sin(2 * np.pi * 47 * x) * 0.06) * env)
            for k_ in np.arange(0.05, d, 0.32):
                add(at + k_, band(0.06, 200, 1100, 0.012), 0.16)
        elif kind == 'motor' and args.trap == 'press':
            d = e[2]
            x = np.arange(int(d * SR)) / SR
            env = np.minimum(1, x / 0.08) * np.minimum(1, (d - x) / 0.05)
            hum = sum(np.sin(2 * np.pi * f * x * (1 + 0.04 * x / d)) / (j + 1) for j, f in enumerate((58, 117, 176, 351)))
            add(at, (hum * 0.07 + band(d, 600, 2600, 99) * 0.05) * env)
        elif kind == 'motor':
            add(at + e[2] * 0.4, band(0.45, 300, 1800, 9, 0.4), 0.18)
        elif kind == 'contact':
            thud(at, 0.35 if args.trap == 'press' else 0.8, 90)
            if e[2] == 'steel':
                add(at, modes([410, 1130, 2210, 3640], [0.5, 0.3, 0.2, 0.1], 1.2), 0.35)
        elif kind == 'creak' and args.trap != 'weight':
            k, d = e[2], e[3]
            if k in ('wood', 'stone', 'metal'):
                clicks(at, d, 46, 300, 2500, 0.45, 0.6)
                add(at, modes([180, 263, 397], [d, d, d], d) * band(d, 20, 90, 99) * 2, 0.25)
            elif k in ('glass', 'ice', 'egg'):
                clicks(at, d, 22, 3000, 9000, 0.4, 0.55)
            else:
                clicks(at, d, 26, 600, 3000, 0.35, 0.6)
        elif kind == 'burst':
            k = e[2]
            thud(at, 0.9)
            if k == 'wet':
                add(at, band(0.6, 150, 2200, 0.11, 0.008), 0.9)
                add(at, band(0.3, 2000, 7000, 0.05), 0.35)
                for _ in range(90):
                    add(at + rng.exponential(0.16), band(0.07, rng.uniform(250, 900), rng.uniform(1200, 4000), 0.012, 0.004), 0.22 * rng.rand())
                clicks(at, 0.1, 14, 800, 5000, 0.6)
            elif k in ('glass', 'ice'):
                add(at, band(0.25, 2500, 14000, 0.035), 1.0)
                tinkle(at, 110 if k == 'glass' else 60, 2600, 8800 if k == 'glass' else 6000, 0.2, 0.16)
                clicks(at, 0.5, 40, 3000, 12000, 0.35, 2.0)
            elif k == 'egg':
                add(at, band(0.1, 1500, 7000, 0.015), 0.8)
                clicks(at, 0.08, 18, 2000, 8000, 0.5)
                add(at + 0.03, band(0.35, 200, 1500, 0.08, 0.02), 0.6)
            elif k == 'stone':
                add(at, band(0.5, 200, 3500, 0.07), 1.0)
                clicks(at, 0.55, 90, 500, 4500, 0.5, 2.0)
            elif k == 'wood':
                for dt in (0, 0.035, 0.09):
                    add(at + dt, modes([230, 540, 910, 1600], [0.07, 0.05, 0.03, 0.02], 0.3) + band(0.3, 700, 5000, 0.02), 0.6)
                clicks(at, 0.45, 30, 600, 3500, 0.5, 1.8)
            elif k == 'metal':
                add(at, band(0.5, 900, 7000, 0.13), 0.55)
                clicks(at, 0.3, 80, 1500, 8000, 0.5)
                add(at, band(0.9, 3500, 12000, 0.25, 0.03), 0.3)
        elif kind == 'survive':
            if e[2] == 'steel':
                add(at, modes([320, 870, 1490, 2750, 4100], [0.9, 0.6, 0.45, 0.25, 0.15], 1.8), 0.6)
                add(at, band(0.2, 800, 6000, 0.03), 0.8)
                thud(at, 0.8, 55)
            else:
                x = np.arange(int(0.6 * SR)) / SR
                q = np.sin(2 * np.pi * np.cumsum(120 + 90 * np.sin(2 * np.pi * 9 * x) * np.exp(-x / 0.2)) / SR) * np.exp(-x / 0.18)
                add(at + 0.5, q, 0.35)
                add(at + 0.5, band(0.25, 200, 1400, 0.05, 0.01), 0.4)
    for e in [e for e in S['events'] if e[0] == 'burst']:   # debris landing
        for _ in range(26):
            thin = e[2] in ('glass', 'ice')
            add(e[1] + rng.uniform(0.18, 0.75), modes([rng.uniform(2500, 7000)], [0.025], 0.1) if thin else band(0.05, 120, 1800, 0.01), 0.12 * rng.rand())
    irn = int(0.55 * SR)
    ir = rng.randn(irn) * np.exp(-np.arange(irn) / SR / 0.12)
    A = A * 0.9 + fftconvolve(A, ir)[:len(A)] * 0.012
    A = A[:int(S['dur'] * SR)]
    A = np.tanh(A / (np.percentile(np.abs(A), 99.5) + 1e-9) * 0.9) * 0.89
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((A * 32767).astype(np.int16).tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--objects', default='melon,glass,jelly')
    ap.add_argument('--part', type=int, default=0)
    ap.add_argument('--out', required=True)
    ap.add_argument('--hook1', default='ONLY ONE')
    ap.add_argument('--hook2', default='SURVIVES')
    ap.add_argument('--trap', default='press', choices=['press', 'weight', 'roller'])
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--countdown', type=int, default=0)   # seconds of frozen guess-time before the start
    ap.add_argument('--moving', type=int, default=0)     # seconds of guess-time while the drop weight travels (weight only)
    ap.add_argument('--pace', type=float, default=1.0)   # <1 tightens the gaps between tests
    ap.add_argument('--bg', type=int, default=0)
    ap.add_argument('--lead', type=float, default=0.0)   # press only: extra seconds of visible, moving approach before the first test
    ap.add_argument('--preview', default='')
    args = ap.parse_args()
    if args.moving and (args.trap != 'weight' or args.countdown):
        raise SystemExit('--moving needs --trap weight and no --countdown')
    global photo
    photo = use_photo(args)
    S = simulate_roller(args) if args.trap == 'roller' else simulate(args)
    rng = np.random.RandomState(args.seed + 9)
    bg = background(args.bg, rng)
    head = metal_block(int(OW * S['scale'] * 1.22), 110, rng)
    rod = metal_block(96, 400, rng)
    if args.preview:
        os.makedirs(args.out, exist_ok=True)
        for s in args.preview.split(','):
            k = int(float(s) * FPS)
            if args.moving and k < args.moving * FPS:
                img = moving_frame(S, args, bg, head, rod, k, args.moving)
            else:
                img = render_frame(S, args, bg, head, rod, min(len(S['frames']) - 1, k - args.moving * FPS))
            cv2.imwrite(os.path.join(args.out, f'f{float(s):05.2f}.png'), img[..., ::-1])
        print(json.dumps({'duration': round(S['dur'], 2), 'bursts': [round(p['burst'], 2) for p in S['plan']]}))
        return
    wav = args.out + '.wav'
    synth(S, args, wav)
    if args.countdown or args.moving:
        countdown_audio(wav, args.countdown or args.moving)
    pr = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-i', wav, '-c:v', 'libx264', '-preset', 'slow', '-tune', 'animation', '-crf', '13', '-maxrate', '20M', '-bufsize', '40M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest',
                           '-movflags', '+faststart', args.out], stdin=subprocess.PIPE)
    if args.countdown:
        still = render_frame(S, args, bg, head, rod, 0, plain=True)
        for k in range(args.countdown * FPS):
            pr.stdin.write(countdown_frame(S, args, still, k, args.countdown).tobytes())
    for k in range(args.moving * FPS):
        pr.stdin.write(moving_frame(S, args, bg, head, rod, k, args.moving).tobytes())
    for f in range(len(S['frames'])):
        pr.stdin.write(render_frame(S, args, bg, head, rod, f).tobytes())
    pr.stdin.close()
    pr.wait()
    os.remove(wav)
    print(json.dumps({'part': args.part, 'objects': args.objects, 'duration': round(S['dur'] + args.moving + args.countdown, 2),
                      'size_mb': round(os.path.getsize(args.out) / 1e6, 1)}))


if __name__ == '__main__':
    main()
