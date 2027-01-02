"""Titles, physical sound and export. usage: finish.py domino|duel|gaps|tracks|pend|drop|spiral|smash|vortex|race FRAMES_DIR out.mp4 [--voice DIR] [--step 3 (draft frames)]"""
import re
import json, math, os, subprocess, sys, wave, argparse, glob
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
p = argparse.ArgumentParser(); p.add_argument('kind'); p.add_argument('dir'); p.add_argument('out'); p.add_argument('--voice'); p.add_argument('--step', type=int, default=1); A = p.parse_args()
H_ = os.path.dirname(os.path.abspath(__file__)); DR = os.environ.get('DRAMA', os.path.join(H_, '..', 'drama')); W, H, FPS, SR = 1080, 1920, 30, 48000; FONT = os.path.join(DR, 'fonts', 'Poppins-Bold.ttf'); R = np.random.RandomState(5)
ease = lambda u: (lambda v: v * v * (3 - 2 * v))(min(1, max(0, u)))
_c = {}
def words(s, size, col=(255, 252, 246), track=0):   # clean white lettering with a soft shadow, no outline
    k = (s, size, col, track)
    if k not in _c:
        f = ImageFont.truetype(FONT, size); lines = s.split('\n'); st = int(size * 1.22); w = int(max(f.getlength(l) + track * len(l) for l in lines)) + 120; h = st * len(lines) + 120; m = Image.new('L', (w, h)); d = ImageDraw.Draw(m)
        for n, l in enumerate(lines):
            x = w / 2 - (f.getlength(l) + track * (len(l) - 1)) / 2; y = 60 + st * (n + .5)
            if track:
                for c in l: d.text((x, y), c, font=f, fill=255, anchor='lm'); x += f.getlength(c) + track
            else: d.text((w / 2, y), l, font=f, fill=255, anchor='mm')
        a = np.asarray(m, np.float32) / 255; sh = np.clip(cv2.GaussianBlur(a, (0, 0), 4) * .55 + cv2.GaussianBlur(a, (0, 0), 18) * .8, 0, .7); al = a + sh * (1 - a); _c[k] = (a, al, np.array(col, np.float32))
    return _c[k]
def lay(im, s, x, y, size, alpha=1., col=(255, 252, 246), track=0, dy=0):
    if alpha <= .01: return
    a, al, c = words(s, size, col, track); h, w = a.shape; x0, y0 = int(round(x - w / 2)), int(round(y + dy - h / 2)); X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if X0 >= X1 or Y0 >= Y1: return
    q = np.s_[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; r = im[Y0:Y1, X0:X1]; r[:] = r * (1 - al[q][..., None] * alpha) + c * a[q][..., None] * alpha
def fade(t, a, b, i=.25, o=.25): return ease((t - a) / i) * ease((b - t) / o)
def panel(im, x0, y0, x1, y1, r, alpha):   # frosted dark glass
    if alpha <= .01: return
    m = Image.new('L', (W, H)); ImageDraw.Draw(m).rounded_rectangle((x0, y0, x1, y1), r, fill=255); k = (np.asarray(m, np.float32) / 255 * alpha)[y0:y1, x0:x1, None]; s = im[y0:y1, x0:x1]; b = cv2.GaussianBlur(s, (0, 0), 22) * .42 + np.array((10, 9, 12), np.float32); s[:] = s * (1 - k) + b * k
# ---------- sound: struck bodies as sums of decaying modes
def struck(f, ratios, decay, dur, click=.3, lo=400, hi=6000):
    t = np.arange(int(dur * SR)) / SR; x = sum(a * np.sin(2 * np.pi * f * r * t + R.rand() * 6) * np.exp(-t * decay * (1 + .7 * k)) for k, (r, a) in enumerate(ratios) if f * r < 18000); n = R.randn(len(t)); n = sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), n) * np.exp(-t * 180); x = x + click * n * 3; x[:24] *= np.linspace(0, 1, 24); return (x / (np.abs(x).max() + 1e-9)).astype(np.float32)
WOODM = [(1, 1), (2.57, .55), (4.95, .3), (7.6, .14)]; BRASS = [(1, .5), (2.76, 1), (5.4, .5), (8.9, .25)]; GLASS = [(1, 1), (2.32, .6), (4.25, .35)]
class Mix:
    def __init__(s, T): s.n = int(T * SR); s.a = np.zeros((s.n + SR * 4, 2), np.float32)
    def add(s, t, x, v=1., pan=0.):
        i = int(t * SR)
        if 0 <= i < s.n: x = x[:len(s.a) - i]; s.a[i:i + len(x), 0] += x * v * math.sqrt(.5 - pan * .4) * 1.41; s.a[i:i + len(x), 1] += x * v * math.sqrt(.5 + pan * .4) * 1.41
def noise(T, lo, hi): return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), R.randn(int(T * SR))).astype(np.float32)
def room(m, wet):
    with wave.open(os.path.join(DR, 'assets', 'sfx', 'hall_ir.wav')) as w: ir = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).astype(np.float32) / 32768
    ir = ir / np.sqrt((ir ** 2).sum()); m.a = m.a + wet * np.stack([fftconvolve(m.a[:, c], ir[:, min(c, ir.shape[1] - 1)])[:len(m.a)] for c in (0, 1)], 1).astype(np.float32)
def curve(t_pts, v_pts, n): return np.interp(np.arange(n) / SR, t_pts, v_pts).astype(np.float32)
def pan_(F, t, i, d): return F[min(len(F) - 1, int(t / d['dt'])), i, 0] / 8
def smash_off(d):   # blocks that have dropped below the top of their plinth, per lane and simulation step
    P = np.array(d['pos'], np.float32)[:, 3:, 2]; ln = np.array(d['lane'][3:]); o = np.stack([np.maximum.accumulate((P[:, ln == q] < d['P']['z0']).sum(1)) for q in range(3)]); assert o[:, -1].tolist() == d['off'], o[:, -1]; return o
if A.kind == 'domino':
    d = json.load(open(os.path.join(H_, 'domino.json'))); src = open(os.path.join(H_, 'domino_render.py')).read(); ns = {}
    exec('\n'.join(l for l in src.splitlines() if l.startswith(('KEYS', 'CUTS'))), ns); KEYS, CUTS, T = ns['KEYS'], ns['CUTS'], ns['END']; vt = lambda s: float(np.interp(s, [k[1] for k in KEYS], [k[0] for k in KEYS])); F, SZ = d['frames'], d['sizes']; N = len(SZ)
    st = [next(h[0] for h in d['hits'] if set(h[1:3]) == ({i - 1, i} if i else {99, 0})) for i in range(N)]; hit = {}
    for t, a, b, j in d['hits']:
        a, b = sorted((a, b))
        if a >= 0 and b == a + 1 and (a, b) not in hit: hit[a, b] = t
    slam = next(k * d['dt'] for k, q in enumerate(F) if abs(q[N - 1][2]) > 1.555); m = Mix(T); TS = vt(slam)
    m.add(0, noise(vt(.41), 500, 3800) * curve([0, .5, vt(.40), vt(.41)], [.5, .8, 1, 0], int(vt(.41) * SR)), .018, -.3); m.add(vt(.413), struck(3600, GLASS, 60, .25), .20, -.3)
    for (a, b), t in hit.items():
        h = SZ[b][1]; f = 2600 / (h / 1.5) ** .62; big = b / (N - 1); m.add(vt(t), struck(f, WOODM, 34 / (1 + 3.2 * big), .35 + .9 * big, .35, 300, 7000 - 4500 * big), .24 + .42 * big ** 1.3, -.25 + .5 * big)
        if b > 8: m.add(vt(t), struck(62 + 40 * (1 - big), [(1, 1), (1.6, .4)], 9, .7, .05, 60, 300), .30 * big)
    # wood creaking and air as the last one goes over
    a0 = vt(st[N - 1]); L = TS - a0; m.add(a0, noise(L, 90, 420) * curve([0, L * .5, L * .97, L], [0, .12, 1, 0], int(L * SR)), .30)
    m.add(TS, struck(41, [(1, 1), (1.7, .6), (2.9, .3)], 3.4, 2.2, .2, 60, 900), 1.25); m.add(TS, struck(118, WOODM, 9, 1.1, .8, 200, 5200), .85); m.add(TS + .012, noise(1.2, 80, 2600) * np.exp(-np.arange(int(1.2 * SR)) / SR * 7).astype(np.float32), .28); m.add(TS + .15, struck(150, WOODM, 14, .6, .3), .16, .2)
    room(m, .35); m.a[:m.n] += np.stack([noise(T, 60, 500), noise(T, 60, 500)], 1) * .004
    lab = ['%g cm' % (round(h, 1) if h < 10 else round(h)) for _, h in SZ]
    def titles(im, t, fr):
        lay(im, 'Can a 1 cm domino\nknock down a 2 meter one?', 540, 232, 60, 1 if t < .3 else fade(t, -1, CUTS[0]))
        s = float(np.interp(t, [k[0] for k in KEYS], [k[1] for k in KEYS])); i = max(q for q in range(N) if st[q] <= max(s, .67))     # .67: the first label is already the one that stays
        if CUTS[0] <= t < CUTS[3]: g = fade(t, CUTS[0], CUTS[3], .2, .2); k = min(1, (s - st[i]) / .10); X_ = 420 if t < CUTS[1] else 262 if t < CUTS[2] else 540; lay(im, 'NOW FALLING' if s < slam else 'DOWN', X_, 170, 34, g * .92, track=5); lay(im, lab[i], X_, 258, 92 if X_ == 262 else 112, g * (.35 + .65 * ease(k)), dy=16 * (1 - ease(k)))
        g = fade(t, CUTS[3] + .1, 99, .35); lay(im, 'Each one is only\n1.5x taller than the last', 540, 1440, 62, g, dy=14 * (1 - g))
elif A.kind == 'duel':
    d = json.load(open(os.path.join(H_, 'duel.json'))); src = open(os.path.join(H_, 'duel_render.py')).read(); ns = {}
    exec('\n'.join(l for l in src.splitlines() if l.startswith(('KEYS', 'CUTS'))), ns); KEYS, CUTS, T = ns['KEYS'], ns['CUTS'], ns['END']; vt = lambda s: float(np.interp(s, [k[1] for k in KEYS], [k[0] for k in KEYS])); sm, gi = d['lanes']; m = Mix(T); FS, FG = sm['finish'], gi['finish']
    HIT0 = vt(sm['struck'][0])                                 # the balls touch the first dominoes
    WARM, COOL = (255, 178, 84), (112, 190, 255)
    def tip(q):   # furthest point reached by a falling domino, in cm: this is what the counters show
        out = [0.]
        for f in q['frames'][1:]: out.append(max([out[-1]] + [x + q['w'] / 2 * math.cos(a) - q['h'] / 2 * math.sin(a) for x, y, a in f[:-1] if a < -.02]))
        return np.minimum(out, d['L'])
    PS, PG = tip(sm), tip(gi); PS, PG = np.minimum(PS, d['L'] - 8), np.minimum(PG, d['L'] - 8); PS[int(FS / d['dt']) + 1:] = d['L']; PG[int(FG / d['dt']) + 1:] = d['L']; led = np.nonzero((PS > PG) & (PS < d['L'] - 8))[0]; OV = led[-1] * d['dt']; LEAD = 100 * PS[led[-1]] / d['L']; print('last overtake at sim %.3f s, small lane at %.0f%% of the way, margin %.3f s' % (OV, LEAD, FS - FG))
    assert FG < FS and round(FS - FG, 2) == .14                # the end title states this number
    for r_, v, p_ in ((420, .012, -.3), (150, .03, .3)): m.add(0, noise(HIT0, r_, r_ * 6) * curve([0, HIT0 * .9, HIT0], [.5, 1, 0], int(HIT0 * SR)), v, p_)
    m.add(HIT0, struck(1500, WOODM, 40, .3, .4), .26, -.3); m.add(HIT0, struck(210, WOODM, 16, .7, .4, 150, 2500), .42, .3)
    PENT = [0, 2, 4, 7, 9]
    for i, t in enumerate(sm['struck']):                       # small lane: light wooden clicks that climb a five-note scale
        if i: m.add(vt(t), struck(620 * 2 ** ((PENT[i // 3 % 5] + 12 * (i // 15)) / 12), WOODM, 30, .4, .4, 500, 8000), .22, -.35 + .3 * i / sm['n'])
    for i, t in enumerate(gi['struck']):                       # giants: deep knocks with weight
        if i: m.add(vt(t), struck(150 + 9 * i, WOODM, 12, .9, .5, 120, 2600), .50, .3); m.add(vt(t), struck(58, [(1, 1), (1.6, .4)], 8, .8, .05, 50, 300), .38, .15)
    a0 = vt(gi['struck'][-1]); L = vt(FG) - a0; m.add(a0, noise(L, 90, 420) * curve([0, L * .5, L * .97, L], [0, .12, 1, 0], int(L * SR)), .24)
    m.add(vt(FG), struck(41, [(1, 1), (1.7, .6), (2.9, .3)], 3.4, 2.2, .2, 60, 900), 1.2); m.add(vt(FG), struck(118, WOODM, 9, 1.1, .8, 200, 5200), .85); m.add(vt(FG) + .012, noise(1.2, 80, 2600) * np.exp(-np.arange(int(1.2 * SR)) / SR * 7).astype(np.float32), .26); m.add(vt(FG), struck(523, BRASS, 3.2, 2.2, .1, 800, 6000), .20)
    m.add(vt(FS), struck(620, WOODM, 22, .5, .5, 400, 7000), .50, -.2); m.add(vt(FS), struck(392, BRASS, 4, 1.6, .1, 800, 6000), .10, -.2)
    for q, f_ in enumerate((261.6, 329.6, 392)): m.add(CUTS[3] + .15 + .06 * q, struck(f_, [(1, 1), (2, .22), (3, .06)], 1.3, 3, 0), .06, -.2 + .2 * q)   # soft closing chord
    room(m, .32); m.a[:m.n] += np.stack([noise(T, 60, 500), noise(T, 60, 500)], 1) * .004
    def titles(im, t, fr):
        g = 1 if t < .3 else fade(t, -1, CUTS[0], .25, .2); lay(im, '40 small or 7 giants:', 540, 196, 66, g); lay(im, 'who finishes first?', 540, 280, 66, g)
        s = float(np.interp(t, [k[0] for k in KEYS], [k[1] for k in KEYS])); k = s / d['dt']; g = fade(t, CUTS[0], CUTS[3], .2, .2)
        if g > .01:                                            # race bars, straight from the simulation
            panel(im, 110, 150, 970, 372, 36, g * .85)
            for y, n, P, c, F_ in ((214, 'SMALL', PS, WARM, FS), (308, 'GIANTS', PG, COOL, FG)):
                v = float(np.interp(k, np.arange(len(P)), P)); u = v / d['L']; lay(im, n, 250, y, 40, g, c); x0, x1 = 370, 740
                for a, b, col, al in ((x0, x1, (70, 72, 84), .8), (x0, int(x0 + (x1 - x0) * u), c, 1.)):
                    if b > a: r = im[y - 11:y + 11, a:b]; r[:] = r * (1 - al * g) + np.array(col, np.float32) * al * g
                lay(im, 'DONE' if s >= F_ else '%.1f m' % (v / 100), 850, y, 44, g)
        g = fade(t, vt(FG), CUTS[3], .10, .2); lay(im, 'GIANTS WIN!', 540, 480, 96, g, COOL, dy=18 * (1 - ease((t - vt(FG)) / .25)))
        g = fade(t, CUTS[3] + .1, 99, .3); lay(im, 'Giants win by 0.14 s (real time)', 540, 220, 56, g, dy=14 * (1 - g)); g = fade(t, CUTS[3] + .45, 99, .3); lay(im, 'Which one did you pick?', 540, 308, 54, g, (255, 214, 150), dy=14 * (1 - g))
elif A.kind == 'gaps':
    d = json.load(open(os.path.join(H_, 'gaps.json'))); src = open(os.path.join(H_, 'gaps_render.py')).read(); ns = {}
    exec('\n'.join(l for l in src.splitlines() if l.startswith(('KEYS', 'CUTS'))), ns); KEYS, CUTS, T = ns['KEYS'], ns['CUTS'], ns['END']; vt = lambda s: float(np.interp(s, [k[1] for k in KEYS], [k[0] for k in KEYS])); LN = d['lanes']; m = Mix(T); FN = [q['finish'] for q in LN]
    HIT0 = vt(LN[0]['struck'][0])
    COLS = [(255, 168, 78), (96, 226, 232), (222, 130, 255)]; NAMES = ('TIGHT', 'MIDDLE', 'WIDE')
    def tip(q):   # furthest point reached by a falling domino, in cm
        out = [0.]
        for f in q['frames'][1:]: out.append(max([out[-1]] + [x + q['w'] / 2 * math.cos(a) - q['h'] / 2 * math.sin(a) for x, y, a in f[:-1] if a < -.02]))
        out = np.minimum(out, d['L'] - 8); out[int(q['finish'] / d['dt']) + 1:] = d['L']; return out
    PR = [tip(q) for q in LN]; assert FN[1] < FN[0] < FN[2] and round(FN[0] - FN[1], 2) == .22      # the end title states this
    for r_, v, p_ in ((420, .012, -.3), (150, .03, .3)): m.add(0, noise(HIT0, r_, r_ * 6) * curve([0, HIT0 * .9, HIT0], [.5, 1, 0], int(HIT0 * SR)), v, p_)
    m.add(HIT0, struck(520, WOODM, 22, .6, .4, 200, 4000), .45)
    PENT = [0, 2, 4, 7, 9]
    for l, (q, base, v, p_) in enumerate(zip(LN, (392, 262, 175), (.20, .30, .36), (.35, 0, -.35))):   # tight: light and quick, wide: slow and deep; every lane climbs the same scale
        for i, t in enumerate(q['struck']):
            if i: n_ = round(10 * i / (q['n'] - 1)); m.add(vt(t), struck(base * 2 ** ((PENT[n_ % 5] + 12 * (n_ // 5)) / 12), WOODM, 22, .5, .4, 300, 6000), v, p_)
    for l in (1, 0, 2):                                        # each arrival: the slab lands, and a bell for the winner
        t = vt(FN[l]); w_ = l == 1; m.add(t, struck(62 - 6 * l, [(1, 1), (1.7, .6), (2.9, .3)], 5, 1.6, .2, 60, 900), 1.0 if w_ else .75); m.add(t, struck(150, WOODM, 11, .9, .7, 200, 5200), .7 if w_ else .5); m.add(t, struck((392, 523, 330)[l], BRASS, 3.2, 2.2, .1, 800, 6000), .22 if w_ else .10)
    for q, f_ in enumerate((261.6, 329.6, 392)): m.add(CUTS[3] + .15 + .06 * q, struck(f_, [(1, 1), (2, .22), (3, .06)], 1.3, 3, 0), .06, -.2 + .2 * q)
    room(m, .32); m.a[:m.n] += np.stack([noise(T, 60, 500), noise(T, 60, 500)], 1) * .009
    def titles(im, t, fr):
        g = 1 if t < .3 else fade(t, -1, CUTS[0], .25, .2); lay(im, 'Same dominoes, 3 gaps.', 540, 196, 62, g); lay(im, 'Which lane wins?', 540, 280, 62, g)
        s = float(np.interp(t, [k[0] for k in KEYS], [k[1] for k in KEYS])); k = s / d['dt']; g = fade(t, CUTS[0], CUTS[3], .2, .2)
        if g > .01:                                            # race bars, straight from the simulation
            panel(im, 110, 150, 970, 446, 36, g * .85)
            for y, n, P, c, F_ in zip((206, 298, 390), NAMES, PR, COLS, FN):
                u = float(np.interp(k, np.arange(len(P)), P)) / d['L']; lay(im, n, 250, y, 40, g, c); x0, x1 = 370, 740
                for a, b, col, al in ((x0, x1, (70, 72, 84), .8), (x0, int(x0 + (x1 - x0) * u), c, 1.)):
                    if b > a: r = im[y - 11:y + 11, a:b]; r[:] = r * (1 - al * g) + np.array(col, np.float32) * al * g
                lay(im, ('2nd', '1st', '3rd')[NAMES.index(n)] if s >= F_ else '%.1f m' % (u * d['L'] / 100), 850, y, 44, g)
        g = fade(t, vt(FN[1]), CUTS[3], .10, .2); lay(im, 'MIDDLE WINS!', 540, 487, 62, g, COLS[1], dy=10 * (1 - ease((t - vt(FN[1])) / .25)))
        g = fade(t, CUTS[3] + .1, 99, .3); lay(im, 'Middle wins by 0.22 s (real time)', 540, 220, 54, g, dy=14 * (1 - g)); g = fade(t, CUTS[3] + .45, 99, .3); lay(im, 'Did you pick it?', 540, 308, 54, g, (255, 214, 150), dy=14 * (1 - g))
elif A.kind == 'tracks':
    d = json.load(open(os.path.join(H_, 'tracks.json'))); src = open(os.path.join(H_, 'tracks_render.py')).read(); ns = {}
    exec('\n'.join(l for l in src.splitlines() if l.startswith(('KEYS', 'CUTS'))), ns); KEYS, CUTS, T = ns['KEYS'], ns['CUTS'], ns['END']; LN = d['lanes']; FN = [q['finish'] for q in LN]; m = Mix(T); MT = json.load(open(os.path.join(H_, 'tracks_meta.json')))
    K1 = [k for k in KEYS if k[0] <= CUTS[1] - .01]; K2 = [k for k in KEYS if k[0] > CUTS[1]]; v1 = lambda q: float(np.interp(q, [k[1] for k in K1], [k[0] for k in K1])); v2 = lambda q: float(np.interp(q, [k[1] for k in K2], [k[0] for k in K2])); sim = lambda t: np.interp(t, [k[0] for k in KEYS], [k[1] for k in KEYS])
    COLS = [(112, 186, 255), (255, 172, 84), (255, 112, 178)]; NAMES = ('STRAIGHT', 'CURVE', 'DROP'); ORD = (1, 2, 0); assert all(np.diff([k[1] for k in K]).min() > 0 for K in (K1, K2)), 'race time must rise within each run'; assert FN[1] < FN[2] < FN[0]      # the cards below state this order
    for t0 in (v1(0) - .12, v2(0)): m.add(t0 - .03, struck(300, WOODM, 30, .4, .6, 200, 4000), .50); m.add(t0 - .03, struck(1250, BRASS, 30, .3, .2), .16)     # the pins drop into the track
    for q, t in enumerate((.55, 1.2, 1.85)): m.add(t, struck((640, 640, 760)[q], WOODM, 30, .3, .4), .26)      # three knocks count down to the start
    m.add(.05, noise(v1(0) - .05, 90, 500) * curve([0, v1(0) - .25, v1(0) - .05], [.2, 1, 0], int((v1(0) - .05) * SR)), .05)
    tt = np.arange(m.n) / SR; ss = sim(tt)
    for q, L in enumerate(LN):   # rolling: the noise follows the speed of each ball, higher and louder when it is faster; silent once it stands
        a_ = np.array(L['s']); sp = np.gradient(a_, d['dt']); v = np.interp(ss / d['dt'], np.arange(len(sp)), sp, left=0, right=0) / L['v']; v[ss >= FN[q]] = 0; v = np.convolve(v, np.ones(480) / 480, 'same').astype(np.float32); lo = noise(T, 110 + 25 * q, 420)[:m.n]; hi = noise(T, 500 + 90 * q, 1900)[:m.n]; x = lo * v ** .8 * .10 + hi * v ** 2 * .075; p_ = (.3, 0, -.3)[q]; m.a[:m.n, 0] += x * (1 - p_); m.a[:m.n, 1] += x * (1 + p_)
    for vt, g_ in ((v1, 1.), (v2, .75)):
        for q, f_, w_ in ((1, 523.3, 1.), (2, 392, .62), (0, 329.6, .62)): t = vt(FN[q]); m.add(t, struck(96, WOODM, 13, .8, .6, 90, 2600), .85 * w_ * g_); m.add(t, struck(f_, BRASS, 3, 2.4, .1, 800, 6000), .30 * w_ * g_); m.add(t, struck(f_, [(1, 1), (2, .25), (3, .08)], 2.2, 2.4, 0), .20 * w_ * g_)
    for q, f_ in enumerate((261.6, 329.6, 392, 523.3)): m.add(12.05 + .06 * q, struck(f_, [(1, 1), (2, .22), (3, .06)], 1.2, 3, 0), .09, -.3 + .2 * q)
    room(m, .30); m.a[:m.n] += np.stack([noise(T, 60, 500), noise(T, 60, 500)], 1)[:m.n] * .009
    def titles(im, t, fr):
        g = 1 if t < .3 else fade(t, -1, 2.7, .25, .25); lay(im, 'Same start, same finish.', 540, 236, 62, g); lay(im, 'Which ball gets there first?', 540, 320, 62, g)
        for q in range(3): x, y = MT[fr][q]; lay(im, NAMES[q], x * W + (78, -190, -60)[q], (1 - y) * H + (-74, -462, 150)[q], (44, 44, 44)[q], fade(t, .25 + .12 * q, 2.9, .25, .3), COLS[q], track=3)
        s = float(sim(t)); g = fade(t, 2.95, CUTS[1], .25, .15)
        if g > .01:
            lay(im, 'SLOW MOTION', 540, 168, 30, g * .9, track=6); lay(im, '%.2f s' % min(max(0, s), FN[0]), 540, 246, 92, g)
            for n, q in enumerate(ORD):
                k = fade(t, v1(FN[q]), 99, .12); y = 372 + 78 * n
                if k > .01: panel(im, 250, y - 35, 830, y + 35, 30, .8 * g * k); lay(im, '%d' % (n + 1), 300, y, 44, g * k); lay(im, NAMES[q], 500, y, 44, g * k, COLS[q]); lay(im, '%.2f s' % FN[q], 735, y, 44, g * k)
        lay(im, 'Now in real time', 540, 230, 66, fade(t, CUTS[1] + .05, 11.8, .2, .2)); g = fade(t, 12.0, 99, .3); lay(im, 'The shortest way\nwas the slowest.', 540, 250, 76, g, dy=14 * (1 - g)); g = fade(t, 12.5, 99, .3); lay(im, 'Did you pick the curve?', 540, 400, 50, g, COLS[1], dy=12 * (1 - g))
elif A.kind == 'pend':
    d = json.load(open(os.path.join(H_, 'pend.json'))); src = open(os.path.join(H_, 'pend_render.py')).read(); ns = {}
    exec('\n'.join(l for l in src.splitlines() if l.startswith('REL')), dict(X=0), ns); CUT_ = 1.0; REL, T = ns['REL'] - CUT_, ns['END'] - CUT_; CY = d['cycle']; E_ = REL + CY; m = Mix(T); PENT = [0, 2, 4, 7, 9]; GLOW_ = [(1, 1), (2, .30), (3.01, .12), (5.4, .05)]
    f0 = [196 * 2 ** ((PENT[k % 5] + 12 * (k // 5)) / 12) for k in range(d['N'])]
    for k, q in enumerate(d['balls']):   # one note each time a ball crosses the light line from left to right: long strings low, short strings high
        for c in q['cross']:
            if c < CY - .02: m.add(REL + c, struck(f0[k], GLOW_, 5.5 + .25 * k, 1.1, .03, 800, 5000), .125 * (1 - .035 * k), -.5 + k / 11)
    for t_, v in ((REL - .06, .34), (E_ - .05, .42)): m.add(t_, struck(360, WOODM, 32, .4, .6, 200, 4200), v); m.add(t_, noise(.12, 600, 3000) * np.linspace(1, 0, int(.12 * SR)) ** 2, .05)
    for f_ in (98, 146.8, 196): w_ = np.sin(2 * np.pi * f_ * np.arange(m.n) / SR).astype(np.float32); m.a[:m.n] += (w_ * curve([0, REL, REL + 7, E_ - .1, E_ + .02, T], [.004, .006, .014, .030, .008, .004], m.n))[:, None]
    for k in range(0, d['N'], 1): m.add(E_ + .004 * k, struck(f0[k], GLOW_, 2.2, 1.3, .02), .10, -.5 + k / 11)     # all of them at once: back in one line
    m.add(E_, struck(98, [(1, 1), (2, .3)], 2.5, 1.3, .05, 60, 900), .34); room(m, .40); m.a[:m.n] += np.stack([noise(T, 60, 500), noise(T, 60, 500)], 1)[:m.n] * .007
    def titles(im, t, fr):
        g = 1 if t < .3 else fade(t, -1, REL + 2.1, .25, .25); lay(im, '12 balls start together.\nWhen do they\nline up again?', 405, 262, 58, g)
        s = max(0, min(CY, t - REL)); g = fade(t, REL + 2.5, 99, .25); k = math.exp(-max(0, t - E_) / .25) if t >= E_ else 0; lay(im, '%.1f s' % s, 390, 216, int(108 + 2 * round(9 * k)), g, (255, 252, 246) if t < E_ else (255, 214, 150))
        g = fade(t, REL + 5.9, REL + 8.2, .25, .25); lay(im, 'Each string is a little shorter,\nso each ball swings a little faster.', 540, 1512, 46, g)
        g = fade(t, E_ + .10, 99, .2); lay(im, 'All 12, back in line.', 390, 336, 60, g, dy=12 * (1 - g))
elif A.kind == 'drop':
    d = json.load(open(os.path.join(H_, os.environ.get('DROP', 'drop.json')))); CUT_ = 1.1; d['land'] -= CUT_; d['GATE'] -= CUT_; d['GOLD'] -= CUT_; d['frames'] = d['frames'][66:]; d['hits'] = [[h[0] - CUT_, *h[1:]] for h in d['hits'] if h[0] >= CUT_]; LD = d['land']; T = LD + 2.2;   # the frames folder starts at render frame 33
    m = Mix(T); BT_ = d['BT']; F = d['frames']; HW = d['H']; SWEEP = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24]; GLOW_ = [(1, 1), (2, .26), (3.01, .10), (5.4, .04)]
    note = lambda x: 293.7 * 2 ** (SWEEP[int(np.clip((x + HW) / (2 * HW) * 11, 0, 10))] / 12)      # pins ring higher towards the right side of the board
    for t, a, b, j, x in d['hits']:
        gold = 0 in (a, b) and not (isinstance(a, int) and isinstance(b, int)); ks = str(a) + str(b); pan = float(np.clip(x / HW, -1, 1)) * .7; v = min(1, j / 220) ** 1.1
        if v < .03: continue
        if 'peg' in ks: m.add(t, struck(note(x) * (1 if gold else 2), GLOW_, 7 if gold else 16, .9 if gold else .4, .10, 1500, 8000), (.42 if gold else .085) * (.25 + .75 * v), pan); m.add(t, struck(1700 + 200 * R.rand(), BRASS, 30, .3, .4, 1500, 9000), .10 * v, pan)
        elif 'ramp' in ks or 'div' in ks or 'wall' in ks: m.add(t, struck(620 + 160 * R.rand(), WOODM, 40, .25, .4), .22 * v, pan)
        elif 'floor' in ks: m.add(t, struck(330 + 60 * R.rand(), WOODM, 30, .35, .5, 200, 4000), .34 * (.3 + .7 * v), pan)
        else: m.add(t, struck(3000 + 600 * R.rand(), GLASS, 70, .2, .3, 2000, 12000), .16 * v, pan)
    for t, v in ((d['GATE'] - .05, .40), (d['GOLD'] - .05, .46)): m.add(t, struck(410, WOODM, 28, .4, .6, 200, 4500), v)
    gx = np.array([f[0] for f in F]); sp = np.append(np.linalg.norm(np.diff(gx, axis=0), axis=1) * 60, 0); tt = np.arange(len(sp)) / 60; i0 = d['GOLD']; on = (tt > i0) & (gx[:, 1] < d['HY'] + 2); e = np.interp(np.arange(m.n) / SR, tt, np.clip(sp / 120, 0, 1) * on); m.a[:m.n] += (noise(T, 180, 1300)[:m.n] * e.astype(np.float32) * .10)[:, None]      # the gold marble rolls down the ramp
    for q, f_ in enumerate((293.7, 370, 440, 587.3)): m.add(LD + .02 + .045 * q, struck(f_, GLOW_, 2.0, 2.8, .02), .20, -.3 + .2 * q)
    m.add(LD, struck(73.4, [(1, 1), (2, .4)], 3, 2.8, .05, 60, 600), .5); room(m, .26); m.a[:m.n] += np.stack([noise(T, 60, 500), noise(T, 60, 500)], 1)[:m.n] * .007
    meta = json.load(open(os.path.join(H_, os.environ.get('META', 'drop_meta.json'))))
    def titles(im, t, fr):
        g = fade(t, -1, d['GOLD'] - .25, .25, .3)           # a soft gold ring marks the gold marble until it is let go
        if g > .01:
            (x, y), _ = meta[fr + 33]; p_ = .5 - .5 * math.cos(math.tau * t / 1.1); yy_, xx_ = np.mgrid[0:220, 0:220]; r_ = np.hypot(xx_ - 110, yy_ - 110); rr = 36 + 8 * p_; o = np.clip(3.2 - np.abs(r_ - rr), 0, 1) + .55 * np.exp(-((r_ - rr) / 11) ** 2); cx_, cy_ = int(x * W), int((1 - y) * H); X0, Y0 = max(0, cx_ - 110), max(0, cy_ - 110); a_ = np.clip(o[Y0 - cy_ + 110:, X0 - cx_ + 110:] * g, 0, 1)[..., None]; q_ = im[Y0:cy_ + 110, X0:cx_ + 110]; q_[:] = q_ * (1 - a_) + np.array((255, 206, 110), np.float32) * a_
        g = 1 if t < .3 else fade(t, -1, d['GOLD'] - .5, .25, .3); lay(im, 'Pick a slot for\nthe gold marble', 540, 243, 50, g)
        g = fade(t, LD + .25, 99, .2); panel(im, 250, 196, 830, 492, 40, g * .85); lay(im, 'Slot %d' % d['slot'], 540, 300, 128, g, (255, 206, 110), dy=18 * (1 - g)); g = fade(t, LD + .40, 99, .25); lay(im, 'Did you call it?', 540, 424, 62, g, dy=12 * (1 - g))
elif A.kind == 'spiral':
    d = json.load(open(os.path.join(H_, 'spiral.json'))); MT = json.load(open(os.path.join(H_, 'spiral_meta.json'))); T = len(MT) / FPS; S_ = np.array([q['t'] for q in MT]); TT_ = np.arange(len(MT)) / FPS; vt = lambda s: float(np.interp(s, S_, TT_)); N = d['n']; PU, BT_, RUN = d['push'], d['button'], d['run']; VB = vt(BT_); m = Mix(T); PENT = [0, 2, 4, 7, 9]
    m.add(0, noise(vt(PU), 300, 2400) * curve([0, vt(PU) * .9, vt(PU)], [.3, 1, 0], int(vt(PU) * SR)), .05, -.5); m.add(vt(PU), struck(740, WOODM, 24, .5, .5, 300, 6000), .55, -.4)
    for t, kind, i, sp in d['hits']:      # every domino clicks; the wave climbs a five-note scale towards the centre
        if kind == 'domino': u = i / N; n_ = int(u * 15); x, y = MT[min(len(MT) - 1, int(vt(t) * FPS))]['front']; m.add(vt(t), struck(330 * 2 ** ((PENT[n_ % 5] + 12 * (n_ // 5)) / 12), WOODM, 34, .28, .45, 500, 8000), .30 + .08 * R.rand(), float(np.clip(2 * x - 1, -.8, .8)))
    for f_, v in ((65.4, .55), (130.8, .32)): m.add(VB, struck(f_, [(1, 1), (2, .3)], 2.2, 2.6, .05, 60, 800), v)
    for q, f_ in enumerate((261.6, 329.6, 392, 523.3, 659.3)): m.add(VB + .01 + .03 * q, struck(f_, [(1, 1), (2, .25), (3, .08)], 1.5, 2.6, .02), .16, -.3 + .15 * q)
    for q in range(22): m.add(VB + .75 * (q / 21) ** .8, struck(1046 * 2 ** (-(PENT[q % 5] + 0 * q) / 12) / (1 + q / 21), [(1, 1), (2, .2)], 9, .5, .02), .045, .5 * math.sin(q))      # the light runs back out
    m.add(VB + .75, struck(196, BRASS, 3, 1.7, .05, 400, 4000), .14); ba = curve([0, vt(PU), VB - .3, VB, T], [.006, .008, .020, .010, .006], m.n)
    for f_ in (65.4, 98, 130.8): m.a[:m.n] += (np.sin(2 * np.pi * f_ * np.arange(m.n) / SR + f_).astype(np.float32) * ba)[:, None]
    room(m, .24); m.a[:m.n] += np.stack([noise(T, 60, 500), noise(T, 60, 500)], 1)[:m.n] * .006
    def titles(im, t, fr):
        g = 1 if t < .3 else fade(t, -1, 2.3, .25, .25); lay(im, '266 dominoes, one push.', 540, 196, 62, g); lay(im, 'How many seconds?', 540, 280, 62, g, (255, 214, 150))
        s = max(0, min(RUN, MT[fr]['t'] - PU)); g = fade(t, 2.4, 99, .25); k = math.exp(-max(0, t - VB) / .25) if t >= VB else 0; panel(im, 250, 140, 830, 398 if t < VB + .2 else 470, 40, .78 * g)
        lay(im, '%.2f s' % s, 540, 224, int(108 + 2 * round(8 * k)), g, (255, 252, 246) if t < VB else (255, 206, 110)); lay(im, '%d of 266 down' % (min(N - 1, MT[fr]['fallen']) if t < VB else N), 540, 338, 50, g)
        g = fade(t, VB + .25, 99, .2); lay(im, 'How close were you?', 540, 420, 50, g, (255, 214, 150))
elif A.kind == 'smash':
    d = json.load(open(os.path.join(H_, 'smash.json'))); MT = json.load(open(os.path.join(H_, 'smash_meta.json'))); src = open(os.path.join(H_, 'smash_render.py')).read(); ns = {}
    exec('\n'.join(l for l in src.splitlines() if l.startswith(('KEYS', 'CUTS', 'TICKS'))), ns); KEYS, CUTS, T, TICKS = ns['KEYS'], ns['CUTS'], ns['END'], ns['TICKS']; m = Mix(T); K1 = [k for k in KEYS if k[0] <= CUTS[0] - .004]; K2 = [k for k in KEYS if k[0] >= CUTS[0]]; sim = lambda t: np.interp(t, [k[0] for k in KEYS], [k[1] for k in KEYS])
    COLS = [(120, 190, 255), (255, 176, 84), (255, 116, 184)]; NAMES = ('FOAM', 'WOOD', 'STEEL'); WT = ('43 g', '0.9 kg', '11 kg'); assert d['off'] == [0, 12, 27] and d['nb'] == 27; FI = d['first']
    for q, t in enumerate(TICKS): m.add(t, struck((640, 640, 760)[q], WOODM, 30, .3, .4), .26)
    tt = np.arange(m.n) / SR; ss = sim(tt); m.add(.05, noise(2.2, 90, 500) * curve([0, 1.9, 2.2], [.2, 1, 0], int(2.2 * SR)), .04)
    for q in range(3):      # rolling: louder and higher as the ball speeds up, quiet after the hit
        v = np.clip(ss / FI[q], 0, 1) * (ss < FI[q]); v = np.convolve(v, np.ones(480) / 480, 'same').astype(np.float32); m.a[:m.n] += ((noise(T, 300, 1800) * .25, noise(T, 130, 800) * .8, noise(T, 70, 420) * 1.6)[q][:m.n] * v ** 1.4 * .12)[:, None] * np.array((1 - (.35, 0, -.35)[q] * -1, 1 - (.35, 0, -.35)[q]), np.float32)
    for K, g_ in ((K1, 1.), (K2, .85)):
        vt = lambda s: float(np.interp(s, [k[1] for k in K], [k[0] for k in K])); m.add(vt(0) - .04, struck(300, WOODM, 30, .4, .6, 200, 4000), .45); m.add(vt(0) - .04, struck(1250, BRASS, 30, .3, .2), .14)
        for t, l, kind, j, x in d['events']:
            if t > K[-1][1]: continue
            p_ = (-.4, 0, .4)[l]; V = vt(t)
            if kind == 'ball':
                if l == 0: m.add(V, struck(170, [(1, 1), (1.6, .3)], 26, .35, .5, 120, 1400), .30 * g_, p_)
                elif l == 1: m.add(V, struck(230, WOODM, 14, .9, .7, 150, 4000), .70 * g_, p_); m.add(V, struck(82, [(1, 1), (1.6, .4)], 10, .8, .05, 50, 400), .45 * g_, p_)
                else: m.add(V, struck(48, [(1, 1), (1.7, .6), (2.9, .3)], 4, 2, .2, 50, 900), 1.15 * g_, p_ * .5); m.add(V, struck(190, WOODM, 9, 1.1, .9, 200, 5200), .80 * g_, p_); m.add(V, struck(930, BRASS, 4.5, 1.6, .2, 800, 7000), .16 * g_, p_)
            elif kind == 'ballfloor': m.add(V, struck(44, [(1, 1), (1.7, .5)], 6, 1.4, .3, 50, 700), min(1, j / 14) * .9 * g_, p_); m.add(V + .03, noise(.9, 60, 380) * curve([0, .05, .5, .9], [0, 1, .6, 0], int(.9 * SR)), .22 * g_, p_)
            else: v = min(1, j / .28) ** .7; m.add(V, struck((520 if kind == 'knock' else 400) * (1 + .5 * R.rand()), WOODM, 30, .4, .5, 250, 6000), .26 * v * g_, float(np.clip(x / 7, -.8, .8)))
    for q, f_ in enumerate((196, 261.6, 329.6)): m.add(7.0 + .08 * q, struck(f_, [(1, 1), (2, .22), (3, .06)], 1.1, 2.4, 0), .10, -.2 + .2 * q)      # the count stands still
    m.add(4.3, noise(1.3, 120, 900) * curve([0, .7, 1.3], [0, 1, 0], int(1.3 * SR)), .07)
    for q, f_ in enumerate((261.6, 329.6, 392, 523.3)): m.add(9.85 + .06 * q, struck(f_, [(1, 1), (2, .22), (3, .06)], 1.2, 3, 0), .10, -.3 + .2 * q)
    for f_ in (55, 82.4, 110): m.a[:m.n] += (np.sin(2 * np.pi * f_ * np.arange(m.n) / SR + f_).astype(np.float32) * curve([0, 3.4, 3.85, 6.5, 8.2, 8.6, T], [.010, .022, .006, .012, .014, .010, .010], m.n))[:, None]
    room(m, .28); m.a[:m.n] += np.stack([noise(T, 60, 500), noise(T, 60, 500)], 1)[:m.n] * .008
    OFF = smash_off(d)
    def titles(im, t, fr):
        g = 1 if t < .3 else fade(t, -1, 2.55, .25, .25); lay(im, 'Foam, wood or steel:', 540, 180, 62, g); lay(im, 'which clears the tower?', 540, 262, 62, g)
        for q in range(3): x, y = MT[fr][q][2]; a = fade(t, .15 + .12 * q, 3.3, .25, .3); lay(im, NAMES[q], x * W + 10, (1 - y) * H + 60, 42, a, COLS[q], track=2); lay(im, WT[q], x * W + 10, (1 - y) * H + 112, 38, a)
        lay(im, 'SLOW MOTION', 540, 236, 40, fade(t, 3.1, 3.85, .2, .15), track=6)
        s = float(sim(t)); k = int(np.clip(round((s - d['t0']) / d['dt']), 0, OFF.shape[1] - 1)); g = fade(t, 3.9, CUTS[0], .25, .15)
        if g > .01:
            panel(im, 110, 126, 970, 358, 36, .82 * g); lay(im, 'BLOCKS KNOCKED OFF', 540, 164, 32, g, track=3)
            for q in range(3): x = (250, 540, 830)[q]; lay(im, NAMES[q], x, 222, 40, g, COLS[q], track=2); lay(im, '%d / 27' % OFF[q, k], x, 298, 66, g)
        lay(im, 'Now in real time', 540, 236, 66, fade(t, CUTS[0] + .05, 9.85, .2, .2))
        g = fade(t, 10.0, 99, .3); lay(im, 'Same size, same speed.\nOnly the weight changed.', 540, 236, 62, g, (255, 214, 150), dy=12 * (1 - g))
elif A.kind == 'vortex':
    d = json.load(open(os.path.join(H_, 'vortex.json'))); MT = json.load(open(os.path.join(H_, 'vortex_meta.json'))); REL = 2.0; T = len(MT) / FPS; DR_ = d['drop']; ORD = list(np.argsort(DR_)); LAST = REL + DR_[ORD[3]]; NM = d['names']; CL = [(96, 176, 255), (255, 150, 84), (112, 224, 128), (204, 140, 255)]; F = np.array(d['frames']); m = Mix(T); GLOW_ = [(1, 1), (2, .26), (3.01, .10), (5.4, .04)]
    assert d['hs'].index(min(d['hs'])) == ORD[3]      # the end title: lowest start, and with collisions off Duke drops first, so the bumps saved it
    for q, t in enumerate((.6, 1.1, 1.6)): m.add(t, struck((640, 640, 760)[q], WOODM, 30, .3, .4), .26)
    m.add(REL - .04, struck(300, WOODM, 30, .4, .6, 200, 4000), .50); m.add(REL - .04, struck(1250, BRASS, 30, .3, .2), .16); tt = np.arange(len(F) - 1) * d['dt']; clk = np.arange(m.n) / SR - REL
    for i in range(4):      # rolling: a whirr that rises with the turning speed and moves from ear to ear with the marble
        sp = np.linalg.norm(np.diff(F[:, i], axis=0), axis=1) / d['dt']; rh = np.hypot(F[1:, i, 0], F[1:, i, 1]); on = (clk > 0) & (clk < DR_[i]); e = np.interp(clk, tt, np.clip(sp / 15, 0, 1.3)) * on; tu = np.interp(clk, tt, np.clip(1.2 / np.maximum(rh, .5), 0, 1.6)) * on; px = np.interp(clk, tt, F[1:, i, 0] / 5.4) * .7; x = noise(T, 200 + 40 * i, 900)[:m.n] * e * .05 + noise(T, 900, 3600)[:m.n] * e * tu * .035; x = np.convolve(x, np.ones(3) / 3, 'same'); m.a[:m.n, 0] += (x * (1 - px)).astype(np.float32); m.a[:m.n, 1] += (x * (1 + px)).astype(np.float32)
    SC = [0, 2, 4, 7, 9, 12, 14, 16, 19]; RG = (5.0, 4.25, 3.55, 2.95, 2.4, 1.95, 1.55, 1.22, .95)
    for i in range(4):      # every light ring rings as a marble rolls over it
        rh = np.hypot(F[:, i, 0], F[:, i, 1]); last = {}
        for k in range(int(.6 / d['dt']), int(DR_[i] / d['dt'])):
            for q, p in enumerate(RG):
                if (rh[k] - p) * (rh[k + 1] - p) < 0 and k - last.get(q, -99) > 20: last[q] = k; m.add(REL + k * d['dt'], struck(261.6 * 2 ** (SC[q] / 12), GLOW_, 6, .8, .02), .075, float(F[k, i, 0]) / 8)
    for t, kind, i, j, v in d['ev']:
        if kind == 'hit': m.add(REL + t, struck(2500 + 500 * R.rand(), GLASS, 38, .4, .35, 1500, 12000), .22 + .32 * min(1, v / 5), float(pan_(F, t, i, d)))
    for n_, i in enumerate(ORD): t = REL + DR_[i]; f_ = (392, 440, 523.3, 659.3)[n_]; m.add(t, struck(f_, GLOW_, 2.6, 2.4, .05), .34 if n_ < 3 else .40); m.add(t, struck(98, [(1, 1), (2, .4)], 6, 1.2, .05, 60, 600), .42); [m.add(t + .05 + .045 * q * (1 + .12 * q), struck(900 - 60 * q, GLASS, 40, .25, .2), .14 * .8 ** q) for q in range(6)]      # down the pipe
    for q in range(9): m.add(LAST + .06 + .06 * q, struck(261.6 * 2 ** (SC[8 - q if q < 0 else q] / 12), GLOW_, 2.4, 2.2, .02), .09, -.4 + .1 * q)
    for q, f_ in enumerate((130.8, 261.6, 329.6, 392)): m.add(LAST + .58, struck(f_, GLOW_, 1.4, 2.6, .02), .17, -.3 + .2 * q)
    for f_ in (65.4, 98, 130.8): m.a[:m.n] += (np.sin(2 * np.pi * f_ * np.arange(m.n) / SR + f_).astype(np.float32) * curve([0, REL, REL + 4, LAST - .2, LAST, T], [.010, .008, .010, .022, .010, .007], m.n))[:, None]
    room(m, .26); m.a[:m.n] += np.stack([noise(T, 60, 500), noise(T, 60, 500)], 1)[:m.n] * .007
    def titles(im, t, fr):
        g = 1 if t < .3 else fade(t, -1, REL + .7, .25, .25); lay(im, '4 marbles, 1 funnel.', 540, 190, 64, g); lay(im, 'Which one drops last?', 540, 276, 64, g)
        for i in range(4): x, y = MT[fr][i]; a = fade(t, .15 + .1 * i, REL + .25, .25, .25); lay(im, NM[i], min(970, max(112, x * W + (0, 0, 0, 125)[i])), (1 - y) * H + (-78, -78, -96, 128)[i], 42, a, CL[i])      # Duke's name on the floor, clear of the hole and the leg
        g = fade(t, REL + .95, LAST + .1, .25, .2)
        if g > .01:      # who is still in
            panel(im, 110, 168, 970, 262, 36, .75 * g)
            for i in range(4):
                k = ease((t - REL - DR_[i]) / .25); x = (222, 434, 646, 858)[i]; lay(im, NM[i], x, 215, 44, g * (1 - .68 * k), CL[i])
                if k > .01: w_ = int(62 * k); r_ = im[212:218, x - 62:x - 62 + 2 * w_]; r_[:] = r_ * (1 - .8 * g) + np.array((235, 235, 240), np.float32) * .8 * g
            for n_, i in enumerate(ORD[:3]): u = fade(t, REL + DR_[i], min(REL + DR_[i] + 1.0, REL + DR_[ORD[n_ + 1]] - .05), .1, .15); lay(im, NM[i] + ' is out', 540, 330, 66, g * u, CL[i], dy=14 * (1 - u))
        g = fade(t, LAST + .2, 99, .2); lay(im, NM[ORD[3]] + ' lasts longest!', 540, 210, 84, g, CL[ORD[3]], dy=16 * (1 - g)); g = fade(t, LAST + .65, 99, .25); lay(im, 'Lowest start, saved by the bumps.\nDid you call it?', 540, 342, 52, g, dy=12 * (1 - g))
else:
    d = json.load(open(os.path.join(H_, os.environ.get('RACE', 'race.json')))); meta = json.load(open(os.path.join(H_, os.environ.get('META', 'race_meta.json')))); TF = d['tf']; NM = [n.title() for n in d['name']]; K = dict(tail=2.35, name=32, win_y=300, win_size=104, win_at=.05, win_end=.55, pick_y=300, table_at=.75); K.update(d.get('cam', {})); T = min(len(meta) / FPS, d['tf'][3] + K['tail']); m = Mix(T); F = d['frames']; CL = [(96, 190, 255), (255, 140, 74), (112, 214, 120), (196, 132, 255)]; tab = [0] * 4
    for q, k in enumerate(d['done']): tab[k] += [3, 2, 1, 0][q]
    base = [int(v) for v in os.environ.get('TABLE', '0,0,0,0').split(',')]
    for q, t in enumerate((1.15, 1.48, 1.81)): m.add(t, struck((640, 640, 760)[q], WOODM, 30, .3, .4), .30)      # three knocks count down to the gate
    m.add(2.16, struck(420, WOODM, 26, .4, .5), .42)
    for t, a, b, j, x in d['hits']:
        ks = {str(a), str(b)}; v = min(1, j / 75) ** 1.15; pan = max(-1, min(1, x / 17)) * .7
        if v < .05: continue
        if 'peg' in ks: y = struck(1500 + 260 * R.rand(), BRASS, 24, .35, .35, 1500, 9000); g = .30
        elif 'bump' in ks: y = struck(262 * 2 ** ([0, 4, 7, 12][R.randint(4)] / 12), [(1, 1), (2, .35), (3.9, .12)], 13, .5, .25, 300, 3000); g = .33
        elif 'wheel' in ks: y = struck(520 + 90 * R.rand(), WOODM, 30, .3, .5); g = .5
        elif 'rail' in ks: y = struck(780 + 160 * R.rand(), WOODM, 42, .25, .45); g = .48
        else: y = struck(3300 + 500 * R.rand(), GLASS, 70, .2, .3, 2000, 12000); g = .42
        m.add(t, y, g * (.12 + .88 * v), pan)
    for q, f_ in enumerate((261.6, 329.6, 392, 523.3, 659.3)): m.add(TF[0] + .02 + .06 * q, struck(f_, [(1, 1), (2, .22), (3, .06)], .85, 4, 0), .15, -.3 + .15 * q)      # the win rings on until the table
    for f_ in (65.4, 98, 130.8): m.a[:m.n] += (np.sin(2 * np.pi * f_ * np.arange(m.n) / SR + f_).astype(np.float32) * curve([0, 1.2, 2.2, 2.6, TF[0], TF[0] + .4, T], [.011, .012, .014, .006, .006, .018, .011], m.n))[:, None]      # a low warm bed, so that no moment is empty
    s0_ = TF[3] + K['table_at']                               # the table: one soft tick per row, then a warm chord that rings to the last frame
    for q in range(4): m.add(s0_ + .15 + .1 * q, struck(1240 - 120 * q, WOODM, 40, .3, .2), .16)
    for q, f_ in enumerate((261.6, 329.6, 392, 523.3)): m.add(s0_ + .62 + .05 * q, struck(f_, [(1, 1), (2, .22), (3, .06)], 1.3, 3, 0), .11, -.3 + .2 * q)
    fr_ = np.array([f[0] for f in F]); sp = np.linalg.norm(np.diff(fr_, axis=0), axis=2) * 60; tt = np.arange(len(sp)) / 60
    for k in range(4): e = np.interp(np.arange(m.n) / SR, tt, np.clip(sp[:, k] / 70, 0, 1.2)); m.a[:m.n] += (noise(T, 220 + 40 * k, 1500)[:m.n] * e.astype(np.float32) * .055)[:, None]
    room(m, .16); m.a[:m.n] += np.stack([noise(T, 60, 500), noise(T, 60, 500)], 1)[:m.n] * .010
    if A.voice:
        from kokoro_onnx import Kokoro
        ko = Kokoro(A.voice + '/kokoro-v1.0.onnx', A.voice + '/voices-v1.0.bin')
        for t, s in ((.12, 'Pick your marble.'), (TF[0] + .12, '%s takes it!' % NM[d['done'][0]]), (TF[3] + .7, 'Who wins the next one?')):
            x, sr = ko.create(s, voice='am_michael', speed=1.05); x = resample_poly(x, SR, sr).astype(np.float32); i = int(t * SR); e = np.ones(len(m.a), np.float32); e[i:i + len(x)] = .45; e = np.convolve(e, np.ones(2400) / 2400, 'same'); m.a *= e[:, None]; m.add(t, x / np.abs(x).max(), .75)
    def titles(im, t, fr):
        g = fade(t, -1, 2.25); lay(im, 'Pick your marble', 540, K['pick_y'], 84, g if t > .3 else 1)
        for k in range(4):
            x, y = meta[fr][k]; a = fade(t, .15 + .1 * k, 2.52, .25, .25); lay(im, NM[k], x * W, (1 - y) * H - 42 - K['name'], K['name'], a)
        win = d['done'][0]; g = fade(t, TF[0] + K['win_at'], TF[3] + K['win_end'], .2, .3); lay(im, NM[win] + ' wins', 540, K['win_y'], K['win_size'], g, tuple(int(v + (255 - v) * .25) for v in CL[win]), dy=18 * (1 - ease((t - TF[0] - K['win_at'] + .05) / .25)))
        s0 = TF[3] + K['table_at']; g = fade(t, s0, 99, .3); panel(im, 150, 190, 930, 700, 40, g * .92); lay(im, 'SEASON TABLE, RACE 1' if not any(base) else 'SEASON TABLE', 540, 256, 38, g, track=6)
        for q, k in enumerate(sorted(range(4), key=lambda k: (-(tab[k] + base[k]), d['done'].index(k)))):
            a = fade(t, s0 + .12 + .1 * q, 99, .25); y = 356 + 90 * q; lay(im, NM[k], 390, y, 58, a, CL[k], dy=10 * (1 - a)); lay(im, str(tab[k] + base[k]), 760, y, 62, a, dy=10 * (1 - a))
        g = fade(t, s0 + 1.0, 99, .3); lay(im, 'Who wins the next one?', 540, 1500, 60, g, (255, 214, 150), dy=14 * (1 - g))
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); VG = (1 - .30 * np.clip(((xx / W - .5) ** 2 * 1.5 + (yy / H - .5) ** 2) * 1.9, 0, 1))[..., None]
def grade(im):   # lens glow around the brightest parts and a soft vignette, under the titles
    s = cv2.resize(im, (W // 4, H // 4), interpolation=cv2.INTER_AREA); l = s.max(2, keepdims=True); hot = s * np.clip((l - 120) / 135, 0, 1) ** 1.5
    g = cv2.GaussianBlur(hot, (0, 0), 6) * .30 + cv2.GaussianBlur(hot, (0, 0), 26) * .34; g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR); return (255 - (255 - im) * (1 - np.clip(g, 0, 255) / 255)) * VG
fs = sorted(glob.glob(os.path.join(A.dir, 'f*.png'))); a = m.a[:m.n].copy(); a[-1200:] *= np.linspace(1, 0, 1200)[:, None]; wv = A.out + '.wav'; a /= np.abs(a).max(); gain = 1.5
def save(x):
    with wave.open(wv, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
def lufs():
    e = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', wv, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1])
for _ in range(8):                                       # louder through a soft ceiling at -4.4 dB (the AAC encoder adds peaks) until the whole video sits at -14 LUFS
    save(np.tanh(a * gain) * .60); off = -14 - lufs()
    if abs(off) < .3 or gain > 12: break
    gain = min(13, gain * 10 ** (off / 20 * 1.2))
pr = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', wv, '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-aac_pns', '0', '-aac_is', '0', '-ar', '48000', '-shortest', '-movflags', '+faststart', A.out], stdin=subprocess.PIPE)
for fr in range(int(T * FPS)):
    im = cv2.imread(os.path.join(A.dir, 'f%04d.png' % (fr // A.step * A.step)))
    if im.shape[1] != W: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
    im = im.astype(np.float32)
    LIFT = dict(tracks=2.0, pend=1.7, spiral=1.35, vortex=1.3, smash=1.25).get(A.kind)      # rooms lit for a big screen: lift them to the level of the other videos
    if LIFT: im = 255 * (1 - (1 - im / 255) ** LIFT)
    im = grade(im[..., ::-1]); titles(im, fr / FPS, fr); pr.stdin.write(np.clip(im, 0, 255).astype(np.uint8)[..., ::-1].tobytes())
pr.stdin.close(); assert pr.wait() == 0; (None if os.environ.get('KEEPWAV') else os.remove(wv)); print(A.out, round(T, 1), 's', len(fs), 'frames')
