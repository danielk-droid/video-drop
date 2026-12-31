#!/usr/bin/env python3
"""Escape-the-ring video generator (Part 25/26 template), 1080x1920 @ 60fps.

Each bounce plays one melody note. The ball draws a pentagram, near-misses a
spinning gap, and escapes through it on the last bounce.

usage: build_video.py --song camptown_races --part 34 --out out.mp4
       build_video.py ... --preview 0.1,3.0,6.0   (writes PNG frames, no video)
"""
import argparse, json, math, os, subprocess, sys, colorsys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.signal import fftconvolve

W, H, FPS, SR = 1080, 1920, 60, 44100
CX, CY = 540, 940
R, T, BALL = 400, 30, 34
RV = R - T // 2 - BALL - 2          # vertex radius (ball touches inner ring edge)
GH = 19.0                            # gap half-width, degrees
FONT = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
HERE = os.path.dirname(os.path.abspath(__file__))


def vertex(k):
    a = math.radians(90 + 72 * (k % 5))
    return np.array([CX + RV * math.cos(a), CY - RV * math.sin(a)])


def vertex_angle(k):
    return (90 + 72 * (k % 5)) % 360


def adist(a, b):
    d = (a - b + 180) % 360 - 180
    return abs(d)


# ---------------------------------------------------------------- timeline
def make_timeline(N, r0, r1, last_d):
    t = {1: 0.12}
    for i in range(1, N - 1):
        d = r0 + (r1 - r0) * ((i - 1) / max(1, N - 3))
        t[i + 1] = t[i] + d
    t[N] = t[N - 1] + last_d
    t[0] = t[1] - r0
    return t


def choose_gap(N, t, kT, margin=28.0):
    """gap angle g(t) = aN + dirn*w*(t - tN); gap must arrive at vertex kT at tN
    and stay clear of every earlier bounce vertex."""
    aN = vertex_angle(kT)
    best = None
    for dirn in (1, -1):
        for w in range(80, 261, 5):
            ok, near = True, 0
            for i in range(1, N):
                s = (kT - 2 * (N - i)) % 5
                g = aN + dirn * w * (t[i] - t[N])
                d = adist(g, vertex_angle(s))
                if d < margin:
                    ok = False
                    break
                if d < 55:
                    near += 1
            if ok:
                score = (near, -abs(w - 150))
                if best is None or score > best[0]:
                    best = (score, dirn, w)
    if best is None:
        if margin > 22:
            return choose_gap(N, t, kT, margin - 2)
        raise SystemExit('no gap speed found')
    return best[1], best[2], best[0][0]


# ---------------------------------------------------------------- textures
def hsv(h, s, v):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
    return (int(b * 255), int(g * 255), int(r * 255))


def ring_texture(hue_off):
    """2x supersampled ring, gap centred at angle 0, rainbow around the ring."""
    S = 2
    size = 864 * S
    c = size / 2
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    dx, dy = xx - c + 0.5, -(yy - c + 0.5)
    rr = np.hypot(dx, dy)
    ang = np.degrees(np.arctan2(dy, dx))
    Rr, hT = R * S, T * S / 2
    cov = np.clip(hT + 0.5 - np.abs(rr - Rr), 0, 1)
    cov = np.where(np.abs(ang) > GH, cov, 0)
    for sgn in (1, -1):
        ga = math.radians(sgn * GH)
        px, py = Rr * math.cos(ga), Rr * math.sin(ga)
        cap = np.clip(hT + 0.5 - np.hypot(dx - px, dy - py), 0, 1)
        cov = np.maximum(cov, cap)
    hue = ((ang % 360) / 360.0 + hue_off) % 1.0
    hsvimg = np.stack([hue * 179, np.full_like(hue, 215), np.full_like(hue, 255)], -1).astype(np.uint8)
    bgr = cv2.cvtColor(hsvimg, cv2.COLOR_HSV2BGR).astype(np.float32)
    core = np.clip(1 - np.abs(rr - Rr) / hT, 0, 1)
    bgr = bgr * (0.78 + 0.22 * core[..., None]) + 255 * 0.28 * (core ** 3)[..., None]
    bgr = np.clip(bgr, 0, 255)
    pre = (bgr * cov[..., None]).astype(np.float32)
    return pre, cov.astype(np.float32), S


def make_bg(seed):
    rng = np.random.RandomState(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot((xx - CX) / W, (yy - CY) / H * 0.8)
    top = np.array([46, 14, 24], np.float32)    # BGR deep indigo
    mid = np.array([30, 8, 14], np.float32)
    k = np.clip(d * 1.8, 0, 1)[..., None]
    bg = top * (1 - k) + mid * k
    glow = np.exp(-(d / 0.30) ** 2)[..., None] * np.array([40, 16, 22], np.float32)
    bg = bg + glow
    stars = []
    for _ in range(110):
        stars.append((rng.uniform(0, W), rng.uniform(0, H), rng.uniform(0.6, 1.9), rng.uniform(0, 6.28), rng.uniform(0.5, 1.5)))
    vig = np.clip(1 - 0.55 * np.clip((d - 0.28) * 1.6, 0, 1) ** 1.6, 0.35, 1)[..., None]
    return np.clip(bg, 0, 255).astype(np.uint8), stars, vig.astype(np.float32)


_text_cache = {}


def text_rgba(txt, size, fill, stroke=(10, 6, 24), sw=None, glow=None):
    key = (txt, size, fill, stroke, sw, glow)
    if key in _text_cache:
        return _text_cache[key]
    sw = sw if sw is not None else max(3, size // 14)
    f = ImageFont.truetype(FONT, size)
    pad = sw * 3 + 30
    l, tp, r, b = f.getbbox(txt, stroke_width=sw)
    im = Image.new('RGBA', (r - l + pad * 2, b - tp + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((pad - l, pad - tp + sw), txt, font=f, fill=(0, 0, 0, 170), stroke_width=sw, stroke_fill=(0, 0, 0, 170))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(sw * 1.2)))
    d.text((pad - l, pad - tp), txt, font=f, fill=fill + (255,), stroke_width=sw, stroke_fill=stroke + (255,))
    arr = np.array(im)
    _text_cache[key] = arr
    return arr


def blit_rgba(canvas, rgba, cx, cy, scale=1.0, alpha=1.0):
    if scale != 1.0:
        rgba = cv2.resize(rgba, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    h, w = rgba.shape[:2]
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xa >= xb or ya >= yb:
        return
    sub = rgba[ya - y0:yb - y0, xa - x0:xb - x0]
    a = (sub[..., 3:4].astype(np.float32) / 255.0) * alpha
    roi = canvas[ya:yb, xa:xb].astype(np.float32)
    canvas[ya:yb, xa:xb] = np.clip(roi * (1 - a) + sub[..., 2::-1].astype(np.float32) * a, 0, 255).astype(np.uint8)


def ball_sprite():
    S = 4
    n = (BALL * 2 + 16) * S
    c = n / 2
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    rr = np.hypot(xx - c, yy - c) / (BALL * S)
    cov = np.clip((1 - rr) * BALL * S + 0.5, 0, 1)
    lx, ly = (xx - c) / (BALL * S) + 0.35, (yy - c) / (BALL * S) + 0.4
    hl = np.clip(1 - np.hypot(lx, ly) * 1.5, 0, 1) ** 1.5
    body = np.stack([np.full_like(rr, 190), np.full_like(rr, 235), np.full_like(rr, 255)], -1) * (0.85 + 0.15 * (1 - rr))[..., None]
    body = body + 255 * hl[..., None] * 0.55
    sp = np.dstack([np.clip(body, 0, 255), cov * 255]).astype(np.float32)
    sp = cv2.resize(sp, (n // S, n // S), interpolation=cv2.INTER_AREA)
    return sp.astype(np.uint8)


# ---------------------------------------------------------------- audio
def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def synth_audio(notes, t, N, dur):
    n = int(dur * SR)
    L = np.zeros(n + SR * 2, np.float32)
    Rr = np.zeros_like(L)
    rng = np.random.RandomState(7)

    def add(buf, sig, at, gain):
        i = int(at * SR)
        buf[i:i + len(sig)] += sig[:len(buf) - i] * gain

    def bell(f, length=1.6):
        x = np.arange(int(length * SR)) / SR
        env = np.exp(-x / 0.55) * (1 - np.exp(-x / 0.003))
        s = (np.sin(2 * np.pi * f * x)
             + 0.42 * np.sin(2 * np.pi * 2 * f * x) * np.exp(-x / 0.30)
             + 0.18 * np.sin(2 * np.pi * 3 * f * x) * np.exp(-x / 0.18)
             + 0.10 * np.sin(2 * np.pi * 5.4 * f * x) * np.exp(-x / 0.06)
             + 0.22 * np.sin(2 * np.pi * 0.5 * f * x) * np.exp(-x / 0.35))
        return (s * env).astype(np.float32)

    for i in range(1, N + 1):
        f = hz(notes[i - 1])
        sig = bell(f)
        pan = 0.5 + 0.18 * math.sin(i * 1.7)
        g = 0.55 if i < N else 0.8
        add(L, sig, t[i], g * (1 - pan) * 1.4)
        add(Rr, sig, t[i], g * pan * 1.4)
        if i < N:   # soft tick on every bounce
            x = np.arange(int(0.05 * SR)) / SR
            tick = (rng.randn(len(x)) * np.exp(-x / 0.006) * 0.10).astype(np.float32)
            tick = np.convolve(tick, np.ones(4) / 4, 'same')
            add(L, tick, t[i], 0.9); add(Rr, tick, t[i], 0.9)
    tN = t[N]
    # riser into the escape, then sparkle + whoosh + sub boom
    rl = int(0.55 * SR)
    x = np.arange(rl) / SR
    noise = rng.randn(rl).astype(np.float32)
    k = np.ones(40) / 40
    riser = np.convolve(noise, k, 'same') * (x / 0.55) ** 2 * 0.10
    add(L, riser, tN - 0.55, 1.0); add(Rr, riser, tN - 0.55, 1.0)
    for j, m in enumerate([notes[-1] + 12, notes[-1] + 16, notes[-1] + 19, notes[-1] + 24]):
        s = bell(hz(m), 1.2)
        add(L, s, tN + 0.04 * j, 0.22); add(Rr, s, tN + 0.04 * j + 0.01, 0.22)
    wl = int(0.5 * SR)
    xw = np.arange(wl) / SR
    wh = np.convolve(rng.randn(wl), np.ones(12) / 12, 'same') * np.exp(-xw / 0.16) * 0.22
    add(L, wh.astype(np.float32), tN, 1.0); add(Rr, wh[::-1].astype(np.float32), tN, 1.0)
    xb = np.arange(int(0.7 * SR)) / SR
    boom = (np.sin(2 * np.pi * (46 + 40 * np.exp(-xb / 0.05)) * xb) * np.exp(-xb / 0.22) * 0.55).astype(np.float32)
    add(L, boom, tN, 1.0); add(Rr, boom, tN, 1.0)
    # reverb
    irn = int(1.3 * SR)
    xi = np.arange(irn) / SR
    irL = (rng.randn(irn) * np.exp(-xi / 0.32)).astype(np.float32)
    irR = (rng.randn(irn) * np.exp(-xi / 0.32)).astype(np.float32)
    wetL = fftconvolve(L, irL)[:len(L)] * 0.014
    wetR = fftconvolve(Rr, irR)[:len(Rr)] * 0.014
    L = L * 0.82 + wetL
    Rr = Rr * 0.82 + wetR
    out = np.stack([L[:n], Rr[:n]], 1)
    # loudness ~ -17 dB mean, soft limit
    act = out[: int(tN * SR)]
    rms = np.sqrt(np.mean(act ** 2)) + 1e-9
    out = out * (10 ** (-17 / 20) / rms)
    out = np.tanh(out * 1.1) / 1.1
    fade = int(0.03 * SR)
    out[-fade:] *= np.linspace(1, 0, fade)[:, None]
    return (out * 32767).astype(np.int16)


# ---------------------------------------------------------------- main render
def render(args):
    songs = json.load(open(os.path.join(HERE, 'songs.json')))
    song = songs[args.song]
    notes = song['notes']
    N = len(notes)
    kT = args.kT                              # escape vertex: 1 = upper-left (162 deg), 2 = lower-left (234 deg)
    t = make_timeline(N, args.ramp0, args.ramp1, args.last)
    dirn, omega, near = choose_gap(N, t, kT)
    aN = vertex_angle(kT)
    tN = t[N]
    dur = tN + args.tail
    nfr = int(math.ceil(dur * FPS))
    sv = lambda i: (kT - 2 * (N - i)) % 5
    V = {i: vertex(sv(i)) for i in range(0, N + 1)}
    V[-1] = vertex(sv(0) - 2)
    chord_dir = (V[N] - V[N - 1]) / np.linalg.norm(V[N] - V[N - 1])
    seglen = np.linalg.norm(V[N] - V[N - 1])
    A = 0.7
    v_arrive = seglen / args.last * (1 - A)
    print(f'N={N} dur={dur:.2f}s frames={nfr} gap w={dirn*omega}deg/s near-misses={near}', file=sys.stderr)

    ring_pre, ring_cov, RS = ring_texture(args.hue)
    ring_pre = ring_pre[..., ::1]
    bg, stars, vig = make_bg(args.seed)
    if args.hue:
        hh = cv2.cvtColor(bg, cv2.COLOR_BGR2HSV)
        hh[..., 0] = (hh[..., 0].astype(int) + int(args.hue * 180)) % 180
        bg = cv2.cvtColor(hh, cv2.COLOR_HSV2BGR)
    sprite = ball_sprite()
    noise_tile = (np.random.RandomState(3).randn(H + 64, W + 64) * 3.0).astype(np.float32)
    rng = np.random.RandomState(args.seed)

    def gap_angle(tt):
        return aN + dirn * omega * (tt - tN)

    def ball_at(tt):
        if tt >= tN:
            tau = tt - tN
            return V[N] + chord_dir * (v_arrive * tau + 0.5 * 9000 * tau * tau), True
        i = 1
        while i < N and tt >= t[i]:
            i += 1
        t0 = t[i - 1]
        u = (tt - t0) / (t[i] - t0)
        if i == N:
            u = (1 + A) * u - A * u * u
        return V[i - 1] + (V[i] - V[i - 1]) * u, False

    def seg_index(tt):
        i = 1
        while i < N and tt >= t[i]:
            i += 1
        return i

    # sparks, pre-generated per bounce
    sparks = []
    for i in range(1, N + 1):
        base = math.atan2(CY - V[i][1], CX - V[i][0])
        cnt = 9 if i < N else 70
        for _ in range(cnt):
            a = base + rng.uniform(-1.1, 1.1) if i < N else rng.uniform(0, 6.28)
            sp = rng.uniform(250, 650) if i < N else rng.uniform(300, 1500)
            hue = (vertex_angle(sv(i)) / 360.0 + args.hue + rng.uniform(-0.08, 0.08)) % 1
            sparks.append((t[i], V[i][0], V[i][1], math.cos(a) * sp, math.sin(a) * sp, rng.uniform(0.3, 0.6) if i < N else rng.uniform(0.5, 0.9), hue, rng.uniform(2, 5) if i < N else rng.uniform(3, 8)))

    hook1 = text_rgba(args.hook1, 62, (255, 255, 255))
    hook2 = text_rgba(f'BOUNCE {N}', 138, (255, 226, 110))
    bottom = text_rgba(args.bottom, 78, (255, 255, 255), stroke=(120, 20, 160))
    esc_txt = text_rgba('ESCAPED!', 150, (255, 255, 255), stroke=(170, 40, 200))

    pre_edges = {frozenset((sv(0), (sv(0) - 2) % 5))}
    trail = []

    def draw_frame(tt):
        canvas = bg.copy()
        small = np.zeros((H // 4, W // 4, 3), np.uint8)
        # stars
        for (sx, sy, sr, ph, sp) in stars:
            br = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(tt * sp * 3 + ph))
            c = int(120 * br)
            cv2.circle(canvas, (int(sx), int(sy)), 1 if sr < 1.4 else 2, (c + 40, c + 20, c), -1, cv2.LINE_AA)

        # ring (rotated texture, 2x -> 1x)
        ga = gap_angle(tt)
        M = cv2.getRotationMatrix2D((864, 864), ga, 1.0)
        pre = cv2.warpAffine(ring_pre, M, (1728, 1728), flags=cv2.INTER_LINEAR)
        cov = cv2.warpAffine(ring_cov, M, (1728, 1728), flags=cv2.INTER_LINEAR)
        pre = cv2.resize(pre, (864, 864), interpolation=cv2.INTER_AREA)
        cov = cv2.resize(cov, (864, 864), interpolation=cv2.INTER_AREA)
        x0, y0 = CX - 432, CY - 432
        roi = canvas[y0:y0 + 864, x0:x0 + 864].astype(np.float32)
        canvas[y0:y0 + 864, x0:x0 + 864] = np.clip(roi * (1 - cov[..., None]) + pre, 0, 255).astype(np.uint8)
        sm = cv2.resize(pre, (216, 216), interpolation=cv2.INTER_AREA)
        small[y0 // 4:y0 // 4 + 216, x0 // 4:x0 // 4 + 216] = np.clip(sm * 1.5, 0, 255).astype(np.uint8)

        # star lines
        ib = seg_index(tt)
        done = set(pre_edges)
        for i in range(1, N + 1):
            if t[i] <= tt:
                done.add(frozenset((sv(i - 1), sv(i))))
        flash = 0.0
        for i in range(1, N + 1):
            if t[i] <= tt < t[i] + 0.12:
                flash = max(flash, 1 - (tt - t[i]) / 0.12)
        lc = (255, 246, 232)
        for e in done:
            a_, b_ = tuple(e)
            p, q = vertex(a_), vertex(b_)
            cv2.line(canvas, (int(p[0] * 16), int(p[1] * 16)), (int(q[0] * 16), int(q[1] * 16)), lc, 5, cv2.LINE_AA, 4)
            cv2.line(small, (int(p[0] * 4), int(p[1] * 4)), (int(q[0] * 4), int(q[1] * 4)), tuple(int(c * (0.55 + 0.45 * flash)) for c in lc), 2, cv2.LINE_AA)
        pos, out = ball_at(tt)
        if not out and ib <= N:
            p = V[ib - 1]
            cv2.line(canvas, (int(p[0] * 16), int(p[1] * 16)), (int(pos[0] * 16), int(pos[1] * 16)), (255, 255, 255), 7, cv2.LINE_AA, 4)

        # ripples at bounces
        for i in range(1, N):
            dt = tt - t[i]
            if 0 <= dt < 0.4:
                u = dt / 0.4
                rad = BALL + 120 * u
                col = hsv(vertex_angle(sv(i)) / 360.0 + args.hue, 0.55, 1.0)
                col = tuple(int(c * (1 - u)) for c in col)
                cv2.circle(canvas, (int(V[i][0] * 16), int(V[i][1] * 16)), int(rad * 16), col, max(1, int(5 * (1 - u))), cv2.LINE_AA, 4)
                cv2.circle(small, (int(V[i][0] * 4), int(V[i][1] * 4)), int(rad * 4 * 0.95), tuple(int(c * 0.9) for c in col), 3, cv2.LINE_AA)
        # escape shockwave
        if tt >= tN:
            u = min(1, (tt - tN) / 0.5)
            col = tuple(int(255 * (1 - u)) for _ in range(3))
            for k2, rad in enumerate((60 + 380 * u, 30 + 220 * u)):
                cv2.circle(canvas, (int(V[N][0] * 16), int(V[N][1] * 16)), int(rad * 16), col, max(1, int(8 * (1 - u))), cv2.LINE_AA, 4)
            cv2.circle(small, (int(V[N][0] * 4), int(V[N][1] * 4)), int((60 + 380 * u) * 4 / 4), col, 4, cv2.LINE_AA)

        # trail
        trail.append((tt, pos.copy()))
        while trail and tt - trail[0][0] > 0.10:
            trail.pop(0)
        for j in range(1, len(trail)):
            a = j / len(trail)
            p, q = trail[j - 1][1], trail[j][1]
            cv2.line(canvas, (int(p[0] * 16), int(p[1] * 16)), (int(q[0] * 16), int(q[1] * 16)), (int(255 * a), int(235 * a), int(190 * a)), max(1, int(BALL * 1.1 * a)), cv2.LINE_AA, 4)
            cv2.line(small, (int(p[0] * 4), int(p[1] * 4)), (int(q[0] * 4), int(q[1] * 4)), (int(255 * a), int(200 * a), int(140 * a)), max(1, int(BALL * 1.5 * a / 4)), cv2.LINE_AA)

        # sparks
        for (ts, sx, sy, vx, vy, life, hue, rad) in sparks:
            dt = tt - ts
            if 0 <= dt < life:
                u = dt / life
                px, py = sx + vx * dt * (1 - 0.4 * u), sy + vy * dt * (1 - 0.4 * u)
                col = hsv(hue, 0.6 + 0.4 * u, 1.0)
                col = tuple(int(c * (1 - u) ** 0.7) for c in col)
                r_ = max(1, int(rad * (1 - 0.6 * u)))
                cv2.circle(canvas, (int(px), int(py)), r_, col, -1, cv2.LINE_AA)
                cv2.circle(small, (int(px / 4), int(py / 4)), max(1, r_ // 2 + 1), col, -1, cv2.LINE_AA)

        # ball with squash pulse at each hit
        pulse = 1.0
        for i in range(1, N):
            dt = tt - t[i]
            if 0 <= dt < 0.12:
                pulse = 1.0 + 0.28 * (1 - dt / 0.12)
        if tt < tN + 0.35:
            sc = pulse
            spr = cv2.resize(sprite, None, fx=sc, fy=sc, interpolation=cv2.INTER_LINEAR) if sc != 1.0 else sprite
            h_, w_ = spr.shape[:2]
            bx, by = int(round(pos[0] - w_ / 2)), int(round(pos[1] - h_ / 2))
            xa, ya, xb, yb = max(0, bx), max(0, by), min(W, bx + w_), min(H, by + h_)
            if xa < xb and ya < yb:
                s2 = spr[ya - by:yb - by, xa - bx:xb - bx]
                a = s2[..., 3:4].astype(np.float32) / 255
                r2 = canvas[ya:yb, xa:xb].astype(np.float32)
                canvas[ya:yb, xa:xb] = np.clip(r2 * (1 - a) + s2[..., :3].astype(np.float32) * a, 0, 255).astype(np.uint8)
            cv2.circle(small, (int(pos[0] / 4), int(pos[1] / 4)), int(BALL * sc / 4 * 1.7), (230, 215, 170), -1, cv2.LINE_AA)

        # bloom
        b1 = cv2.GaussianBlur(small, (0, 0), 3)
        b2 = cv2.GaussianBlur(small, (0, 0), 9)
        bloom = cv2.resize(cv2.addWeighted(b1, 0.9, b2, 1.1, 0), (W, H), interpolation=cv2.INTER_LINEAR)
        canvas = cv2.add(canvas, bloom)
        if tt >= tN and tt - tN < 0.22:
            fl = (1 - (tt - tN) / 0.22) * 0.65
            canvas = cv2.addWeighted(canvas, 1 - fl, np.full_like(canvas, 255), fl, 0)

        # zoom punch at start, push-in toward escape, shake after
        z = 1.0 + 0.07 * math.exp(-tt / 0.09)
        z += 0.10 * (max(0.0, tt - (tN - 0.55)) / 0.55) ** 2 if tt < tN else 0.0
        ox = oy = 0.0
        if tt >= tN:
            z = 1.08 - 0.05 * min(1, (tt - tN) / 0.3)
            amp = 16 * math.exp(-(tt - tN) / 0.12)
            ox, oy = amp * math.sin(tt * 90), amp * math.cos(tt * 77)
        if abs(z - 1) > 1e-4 or ox or oy:
            Mz = np.array([[z, 0, CX * (1 - z) + ox], [0, z, CY * (1 - z) + oy]], np.float32)
            canvas = cv2.warpAffine(canvas, Mz, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

        # text layers
        cnt = sum(1 for i in range(1, N) if t[i] <= tt) if tt < tN else N
        if args.counter and tt < tN:
            last_hit = max([t[i] for i in range(1, N + 1) if t[i] <= tt] or [-1])
            pop = 1.0 + 0.30 * max(0.0, 1 - (tt - last_hit) / 0.12) if last_hit >= 0 else 1.0
            numimg = text_rgba(str(max(cnt, 0)), 210, (255, 255, 255), stroke=(40, 20, 90))
            blit_rgba(canvas, numimg, CX, CY - 10, pop, 0.92)
        blit_rgba(canvas, hook1, CX, 215)
        blit_rgba(canvas, hook2, CX, 340)
        bs = 1.0 + 0.03 * math.sin(tt * 7)
        blit_rgba(canvas, bottom, CX, 1500, bs)
        if tt >= tN:
            u = min(1, (tt - tN) / 0.18)
            blit_rgba(canvas, esc_txt, CX, CY - 30, 0.6 + 0.5 * u if u < 1 else 1.1 - 0.1 * min(1, (tt - tN - 0.18) / 0.15))

        # vignette + grain
        canvas = (canvas.astype(np.float32) * vig)
        oy2, ox2 = rng.randint(0, 64), rng.randint(0, 64)
        g = noise_tile[oy2:oy2 + H, ox2:ox2 + W]
        canvas = np.clip(canvas + g[..., None], 0, 255).astype(np.uint8)
        return canvas

    if args.preview:
        os.makedirs(args.out, exist_ok=True)
        for s in args.preview.split(','):
            tt = float(s)
            trail.clear()
            for k in range(6, -1, -1):
                trail.append((tt - k / FPS, ball_at(max(0, tt - k / FPS))[0].copy()))
            fr = draw_frame(tt)
            cv2.imwrite(os.path.join(args.out, f'frame_{tt:05.2f}.png'), fr)
        return

    audio = synth_audio(notes, t, N, dur)
    wav = args.out + '.wav'
    import wave
    with wave.open(wav, 'wb') as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(audio.tobytes())
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-i', wav, '-c:v', 'libx264', '-preset', args.preset, '-crf', str(args.crf), '-pix_fmt', 'yuv420p', '-profile:v', 'high',
           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', args.out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(nfr):
        pr.stdin.write(draw_frame(f / FPS).tobytes())
    pr.stdin.close()
    pr.wait()
    os.remove(wav)
    print(json.dumps({'out': args.out, 'part': args.part, 'song': song['title'], 'bounces': N, 'duration': round(dur, 2),
                      'size_mb': round(os.path.getsize(args.out) / 1e6, 1)}))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--song', required=True)
    ap.add_argument('--part', type=int, default=0)
    ap.add_argument('--out', required=True)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--hue', type=float, default=0.0)
    ap.add_argument('--kT', type=int, default=1, choices=[1, 2])
    ap.add_argument('--hook1', default='THE BALL ESCAPES ON')
    ap.add_argument('--bottom', default='NAME THE SONG')
    ap.add_argument('--ramp0', type=float, default=0.34)
    ap.add_argument('--ramp1', type=float, default=0.21)
    ap.add_argument('--last', type=float, default=0.52)
    ap.add_argument('--tail', type=float, default=0.45)
    ap.add_argument('--crf', type=int, default=18)
    ap.add_argument('--preset', default='medium')
    ap.add_argument('--no-counter', dest='counter', action='store_false')
    ap.add_argument('--preview', default='')
    render(ap.parse_args())
