"""Make the sound kit (48 kHz stereo WAV) once: python make_sfx.py [name ...]
Everything is modelled here (struck materials, filtered air, room echo), so there is no licence to track.
A recorded CC0 clip can replace any file in assets/sfx/ under the same name."""
import math, os, sys, wave
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt, sosfiltfilt
SR = 48000
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "sfx")
rs = np.random.RandomState(1)
T = lambda d: np.arange(int(d * SR)) / SR
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, min(hi, SR * .49)], "band", fs=SR, output="sos"), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, "low", fs=SR, output="sos"), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, "high", fs=SR, output="sos"), x)
def white(d): return rs.randn(int(d * SR))
def pink(d):
    n = int(d * SR); f = np.fft.rfftfreq(n, 1 / SR); return norm(np.fft.irfft(np.fft.rfft(rs.randn(n)) / np.sqrt(np.maximum(f, 20)), n))
def norm(x, p=1.0): return x / (np.abs(x).max() + 1e-9) * p
def env(t, a, d): return np.minimum(1, t / a) * np.exp(-np.maximum(0, t - a) / d)
def add(z, at, x, g=1.0):
    i = int(at * SR); m = min(len(x), len(z) - i)
    if m > 0: z[i:i + m] += x[:m] * g
def modes(d, parts, jitter=.004):
    """a struck object: (frequency, ring time, level) for each way it vibrates"""
    t = T(d); return sum(g * np.sin(math.tau * f * (1 + rs.uniform(-jitter, jitter)) * t + rs.uniform(0, 1)) * np.exp(-t / r) for f, r, g in parts) * np.minimum(1, t / .0006)
def hit(d, lo, hi, r): t = T(d); return norm(bp(white(d), lo, hi)) * np.exp(-t / r)
def sweep(f): return np.sin(math.tau * np.cumsum(f) / SR)
def ir(rt, bright=6000, pre=.008, seed=5):
    r = np.random.RandomState(seed); n = int(rt * 1.3 * SR); t = np.arange(n) / SR; out = []
    for c in range(2):
        x = r.randn(n) * np.exp(-t * 6.9 / rt); x = lp(hp(x, 180), bright); x[: int(pre * SR)] = 0
        for k in range(7):
            i = int((pre + r.uniform(0, .035)) * SR); x[i] += r.uniform(.8, 2.4) * (1 if r.rand() > .3 else -1)
        out.append(x)
    x = np.stack(out, 1); return x / np.sqrt((x ** 2).sum(0)).max()
def room(x, rt=.35, wet=.22, bright=6000, pan=0.0):
    """put a dry sound in a room, slightly left or right"""
    x = np.array(x); k = min(len(x), int(.04 * SR)); x[-k:] *= np.linspace(1, 0, k)
    x = np.concatenate([x, np.zeros(int(rt * SR))]); I = ir(rt, bright)
    return np.stack([x * (1 - max(0, pan) * .5) + wet * fftconvolve(x, I[:, 0])[: len(x)], x * (1 + min(0, pan) * .5) + wet * fftconvolve(x, I[:, 1])[: len(x)]], 1)

def wood_knock(f=170, g=1.0):
    return modes(.35, [(f, .045, 1), (f * 1.62, .034, .7), (f * 2.41, .022, .45), (f * 3.9, .012, .3), (f * 5.7, .007, .2)]) * g + np.pad(hit(.03, 700, 4200, .004), (0, int(.35 * SR) - int(.03 * SR))) * .5 * g
def latch():
    z = np.zeros(int(.30 * SR))
    for at, f, g in ((0, 1900, .5), (.028, 2600, .35), (.075, 1500, .7)):
        add(z, at, modes(.12, [(f, .012, 1), (f * 1.47, .010, .6), (f * 2.3, .006, .5)]) + np.pad(hit(.02, 1500, 9000, .003), (0, int(.12 * SR) - int(.02 * SR))) * .8, g)
    return z
def hinge(d, f0=300, f1=520, g=1.0, seed=0):
    """stick-slip: hundreds of tiny clicks ringing the wood of the door"""
    r = np.random.RandomState(seed); z = np.zeros(int((d + .2) * SR)); t = 0.0
    while t < d:
        u = t / d; rate = (f0 + (f1 - f0) * math.sin(math.pi * u) + 60 * math.sin(u * 23)) / 4
        i = int(t * SR); z[i] += math.sin(math.pi * u) ** .7 * r.uniform(.5, 1); t += 1 / rate * r.uniform(.93, 1.07)
    return norm(sum(g_ * bp(z, f * .93, f * 1.07) for f, g_ in ((420, 1), (910, 1.4), (1480, 1.1), (2350, .8), (3700, .4)))) * g
def step(kind, r):
    z = np.zeros(int(.30 * SR)); g = r.uniform(.85, 1.1); f = r.uniform(.94, 1.06)
    add(z, 0, modes(.2, [(88 * f, .030, 1), (165 * f, .022, .7), (320 * f, .012, .35)]) + np.pad(hit(.05, 300, 2600, .009), (0, int(.2 * SR) - int(.05 * SR))) * .55, g)          # heel
    add(z, .072, np.pad(hit(.07, 700, 5200, .016), (0, int(.05 * SR))) * .34 + modes(.12, [(210 * f, .014, .3)]), g)                                                                 # sole
    return z
def breath(d, formants, up=.8, tone=0.0):
    """a sharp breath in: air through the mouth, opening as it goes"""
    t = T(d); x = white(d); y = sum(g * bp(x, f * (1 - w), f * (1 + w)) for f, w, g in formants); e = (t / d) ** 1.1 * np.clip((d - t) / .035, 0, 1); e *= 1 + .12 * np.sin(math.tau * 21 * t)
    y = norm(y * e)
    if tone: y += tone * np.sin(math.tau * np.cumsum(330 + 260 * (t / d)) / SR) * np.clip((t - .02) / .05, 0, 1) * np.exp(-t / .10)
    return y
def string_hit(f, d, bright=1.0):
    """low dramatic string/piano cluster note"""
    t = T(d); return sum((bright ** k) / (k ** 1.35) * np.sin(math.tau * f * k * math.sqrt(1 + .0004 * k * k) * t + k) * np.exp(-t * (1.0 + .45 * k)) for k in range(1, 15)) * np.minimum(1, t / .004)

def make(name):
    if name == "hall_ir": return ir(1.5, 5000, .012, 9) * .5
    if name == "knock":
        z = np.zeros(int(1.1 * SR))
        for at, g in ((0, .85), (.21, .75), (.43, 1.0)): add(z, at, wood_knock(158 * rs.uniform(.97, 1.03), g))
        return room(norm(z), .5, .30)
    if name == "door_open":
        z = np.zeros(int(1.5 * SR)); add(z, 0, latch(), .8); add(z, .14, hinge(.8, 210, 340, 1, 2), .22); add(z, .10, lp(white(.9), 500) * np.hanning(int(.9 * SR)), .10); return room(z, .5, .3)
    if name == "door_close":
        z = np.zeros(int(1.1 * SR)); add(z, 0, hinge(.32, 260, 200, 1, 3), .12); add(z, .30, modes(.5, [(62, .09, 1.2), (104, .07, 1), (181, .045, .7), (298, .03, .4), (520, .016, .3)]) + np.pad(hit(.06, 200, 3000, .010), (0, int(.5 * SR) - int(.06 * SR))) * .7); add(z, .325, latch(), .5); return room(norm(z), .6, .36)
    if name == "creak": return room(hinge(1.05, 170, 330, .5, 7), .5, .35)
    if name in ("vibrate", "buzz"):
        z = np.zeros(int(1.7 * SR))
        for at in ((0, .72) if name == "vibrate" else (0, .30)):                   # motor against a table top
            d = .46 if name == "vibrate" else .17; t = T(d); ph = np.cumsum(172 + 5 * np.sin(math.tau * 9 * t)) / SR * math.tau; e = np.minimum(1, t / .025) * np.clip((d - t) / .05, 0, 1)
            m = np.sin(ph) + .55 * np.sin(2 * ph + .4) + .35 * np.sin(3 * ph) + .2 * np.sin(5 * ph); rattle = bp(white(d), 1400, 5200) * np.clip(np.sin(ph), 0, 1) ** 6 * 1.1
            add(z, at, (bp(m, 120, 1600) * .8 + rattle * .5) * e)
        return room(norm(z, .75), .3, .16)
    if name == "footsteps":
        z = np.zeros(int(2.4 * SR)); r = np.random.RandomState(3)
        for k in range(4): add(z, k * .50 + r.uniform(-.015, .015), step("wood", r), .62 + .10 * k)
        return room(norm(z), .7, .34)
    if name == "gasp":                                                             # two people catch their breath
        z = np.zeros(int(.75 * SR)); add(z, .0, breath(.34, ((880, .22, .9), (1750, .16, 1), (2950, .14, .8), (4800, .3, .35)), tone=.10), .9); add(z, .055, breath(.38, ((620, .25, .8), (1280, .18, 1), (2450, .16, .6), (4000, .3, .25)), tone=.06), .55); return room(z * .85, .4, .2)
    if name == "crowd":                                                            # the whole room gasps
        z = np.zeros(int(1.3 * SR)); r = np.random.RandomState(8)
        for k in range(9): f = r.uniform(.8, 1.25); add(z, r.uniform(0, .13), breath(r.uniform(.32, .5), ((800 * f, .22, .9), (1650 * f, .16, 1), (2800 * f, .15, .7)), tone=.12), r.uniform(.4, .9))
        return room(norm(z, .9), .9, .4)
    if name == "paper":
        z = np.zeros(int(.8 * SR)); r = np.random.RandomState(4)
        for _ in range(170): at = r.beta(2, 2.6) * .6; add(z, at, hit(.012, r.uniform(1500, 4000), r.uniform(6000, 13000), .002), r.uniform(.1, 1) * .5)
        add(z, .02, bp(white(.6), 1800, 9000) * np.hanning(int(.6 * SR)) * .20); return room(norm(z, .7), .3, .14)
    if name == "clink":
        z = np.zeros(int(1.0 * SR))
        for at, g, f in ((0, 1, 1), (.115, .45, 1.03), (.19, .22, .98)): add(z, at, modes(.7, [(2210 * f, .16, 1), (3480 * f, .11, .7), (5320 * f, .07, .5), (7900 * f, .04, .3)]) + np.pad(hit(.01, 4000, 14000, .002), (0, int(.7 * SR) - int(.01 * SR))) * .5, g * .4)
        return room(norm(z, .6), .4, .22)
    if name == "tick":
        z = np.zeros(int(1.2 * SR))
        for k in range(1): add(z, 0, modes(.09, [(2350, .008, 1), (4100, .005, .7), (980, .012, .4)]) + np.pad(hit(.006, 3000, 12000, .001), (0, int(.09 * SR) - int(.006 * SR))), .8)
        return room(z[: int(.3 * SR)], .35, .22)
    if name == "thud": return room(norm(modes(.6, [(52, .11, 1.3), (83, .08, 1), (140, .04, .5)]) + np.pad(hit(.08, 90, 900, .014), (0, int(.6 * SR) - int(.08 * SR))) * .7), .4, .25, 2500)
    if name == "clunk":
        z = np.zeros(int(.6 * SR)); add(z, 0, wood_knock(120)); add(z, .09, modes(.3, [(640, .03, .5), (1150, .02, .4), (92, .05, 1)])); return room(norm(z), .3, .2)
    if name == "locker":
        z = np.zeros(int(1.4 * SR)); add(z, 0, modes(1.2, [(142, .10, 1), (268, .16, .8), (431, .2, .6), (702, .16, .5), (1130, .12, .45), (1870, .07, .35), (2960, .04, .25)], .01) + np.pad(hit(.05, 300, 7000, .008), (0, int(1.2 * SR) - int(.05 * SR))) * 1.1); add(z, .075, modes(.5, [(310, .05, .4), (880, .05, .35), (2100, .03, .3)]), .6); return room(norm(z), 1.1, .42)
    if name == "bell":                                                             # hammer bell, 13 strikes a second
        z = np.zeros(int(1.9 * SR))
        for k in range(16): add(z, k * .072, modes(.7, [(1480, .22, 1), (2230, .16, .7), (3710, .10, .6), (5130, .05, .35), (740, .10, .25)], .002), .6 + .1 * (k % 2))
        z *= np.clip((1.9 - T(1.9)) / .5, 0, 1); return room(norm(z, .55), 1.3, .5)
    if name == "whoosh":
        t = T(.55); x = white(.55); y = sum(bp(x, f, f * 1.7) * np.exp(-((t - .10 - k * .055) / .085) ** 2) for k, f in enumerate((260, 480, 900, 1700, 3000))); y = norm(y, .6); pan = t / .55
        return np.stack([y * (1 - .7 * pan), y * (.3 + .7 * pan)], 1)
    if name == "pop": t = T(.10); return room(sweep(420 + 900 * np.exp(-t / .012)) * np.exp(-t / .018) * .5, .2, .1)
    if name == "shutter":
        z = np.zeros(int(.4 * SR))
        for at, g in ((0, 1), (.075, .7)): add(z, at, modes(.08, [(1900, .006, .7), (3300, .005, .6), (610, .010, .5)]) + np.pad(hit(.03, 1500, 11000, .005), (0, int(.08 * SR) - int(.03 * SR))), g)
        return room(norm(z, .8), .25, .15)
    if name == "scratch":
        t = T(.55); x = bp(white(.55), 350, 6500); f = np.interp(t, (0, .10, .22, .30, .42, .55), (1.2, 3.2, .4, 2.6, .5, .1)); saw = np.sin(math.tau * np.cumsum(180 * f) / SR); return room(norm((x * .8 + bp(saw * np.abs(saw), 200, 5000)) * np.interp(t, (0, .03, .2, .24, .4, .55), (0, 1, .35, .9, .5, 0)), .7), .25, .12)
    if name == "heart":
        z = np.zeros(int(1.7 * SR))
        for at, g, f in ((0, 1, 1), (.21, .72, 1.12), (.88, 1, 1), (1.09, .72, 1.12)): t = T(.32); add(z, at, (sweep((44 + 34 * np.exp(-t / .03)) * f) * env(t, .008, .075) + lp(white(.32), 160) * np.exp(-t / .03) * 1.2) * np.clip((.32 - t) / .08, 0, 1), g)
        return room(norm(z), .3, .12, 900)
    if name == "boom":
        t = T(2.6); y = sweep(34 + 62 * np.exp(-t / .07)) * env(t, .003, .62) * 1.2 + lp(white(2.6), 420, 3) * np.exp(-t / .20) * 1.6 + bp(white(2.6), 500, 3200) * np.exp(-t / .03) * .35; return room(norm(np.tanh(y * 1.3)), 1.6, .42, 2200)
    if name == "sting":                                                            # low cluster with a cold high shimmer
        d = 2.6; z = sum(string_hit(f, d) * g for f, g in ((55, 1.1), (110, .8), (155.6, .6), (207.7, .5), (293.7, .32))); t = T(d); z += lp(white(d), 300) * np.exp(-t / .12) * 2
        sh = sum(np.sin(math.tau * f * t + p) * (1 + .3 * np.sin(math.tau * 5.5 * t + p)) for f, p in ((1244.5, 0), (1318.5, 1), (1864.7, 2))) * np.minimum(1, t / .25) * np.exp(-t / .8) * .12
        return room(norm(z + sh, .85), 1.8, .45)
    if name == "riser":
        d = 1.35; t = T(d); u = t / d; x = white(d); y = sum(bp(x, f, f * 1.6) * np.exp(-((u - c) / .28) ** 2) for f, c in ((300, .2), (700, .45), (1600, .7), (3600, .95))); y = norm(y) * .6 + .30 * sum(sweep(f * (1 + .9 * u ** 2)) for f in (196, 207.7, 293.7)) / 2; return room(norm(y * u ** 2.2 * np.clip((d - t) / .02, 0, 1), .8), .8, .25)
    if name == "sparkle":
        z = np.zeros(int(2.0 * SR))
        for k, f in enumerate((1568, 1976, 2349, 3136, 3951)): add(z, k * .062, modes(1.2, [(f, .28, 1), (f * 2.76, .10, .35), (f * 5.4, .04, .15)]), .5)
        return room(norm(z, .45), 1.4, .45, 9000)
    if name == "ding": return room(norm(modes(1.8, [(2093, .5, 1), (2093 * 2.76, .18, .4), (2093 * 5.4, .07, .2)]), .5), .9, .3, 9000)
    if name == "womp":
        z = np.zeros(int(1.9 * SR))
        for at, f, d in ((0, 233.1, .27), (.29, 220, .27), (.58, 207.7, .27), (.87, 196, .85)):
            t = T(d); vib = 1 + .018 * np.sin(math.tau * 5.6 * t) * np.clip(t / .25, 0, 1) - .05 * (d > .5) * (t / d) ** 2; ph = math.tau * np.cumsum(f * vib) / SR; e = np.minimum(1, t / .035) * np.clip((d - t) / .06, 0, 1)
            b = sum(np.sin(k * ph) / k ** (.75 + .5 * (1 - e)) for k in range(1, 12)); add(z, at, bp(b, 180, 2600) * e)      # muted brass
        return room(norm(z, .6), .9, .3)
    if name == "rimshot":
        z = np.zeros(int(1.6 * SR)); add(z, 0, modes(.3, [(196, .06, 1), (330, .03, .5)]) + np.pad(hit(.10, 900, 7000, .022), (0, int(.2 * SR))) * .8, .8); add(z, .15, modes(.35, [(128, .08, 1.1), (210, .04, .5)]) + np.pad(hit(.03, 400, 3000, .006), (0, int(.32 * SR))) * .5, .9)
        t = T(1.2); add(z, .34, hp(white(1.2), 5200) * np.exp(-t / .22) * .30 + modes(1.2, [(f, .2, .05) for f in (3170, 4230, 5410, 6890, 8110)]), 1); return room(norm(z, .8), .5, .22, 9000)
    if name == "slide_down": t = T(.7); return room(norm(sweep(1500 * 2 ** (-1.6 * (t / .7) ** .9) * (1 + .012 * np.sin(math.tau * 6 * t))) * env(t, .03, 2) * np.clip((.7 - t) / .1, 0, 1), .35), .6, .25)
    if name == "slide_up": t = T(.5); return room(norm(sweep(520 * 2 ** (1.6 * (t / .5) ** 1.2)) * env(t, .03, 2) * np.clip((.5 - t) / .06, 0, 1), .35), .6, .25)
    if name == "birds":
        z = np.zeros(int(2.2 * SR)); r = np.random.RandomState(6)
        for k in range(9): d = r.uniform(.06, .13); t = T(d); f = r.uniform(3000, 4800); add(z, .15 * k + r.uniform(0, .12), sweep(f + r.uniform(-900, 1200) * np.sin(math.pi * t / d) + 220 * np.sin(math.tau * 38 * t)) * np.hanning(len(t)), r.uniform(.3, .9))
        return room(norm(z, .4), .9, .35, 9000)
    if name == "tv":
        z = np.zeros(int(2.2 * SR)); r = np.random.RandomState(2); t = 0
        while t < 2: d = r.uniform(.09, .2); tt = T(d); f0 = r.uniform(110, 210); ph = math.tau * np.cumsum(f0 * (1 + .1 * tt / d)) / SR; add(z, t, bp(sum(np.sin(k * ph) / k for k in range(1, 14)), r.uniform(300, 700), r.uniform(1200, 2200)) * np.hanning(len(tt)), 1); t += d * r.uniform(.8, 1.7)
        return room(norm(lp(z, 1500), .28), .5, .4, 2500)
    # room tones: 12 s loops that you notice only when they are missing
    if name.startswith("room_"):
        d = 9.0; n = int(d * SR); out = []
        kind = name[5:]; r = np.random.RandomState(len(kind) * 7)
        for c in range(2):
            x = lp(pink(d), 420) * .8 + bp(pink(d), 400, 3000) * .14                                       # air
            if kind in ("office", "bank", "school"): t = T(d); x += .05 * np.sin(math.tau * 120 * t + c) + .025 * np.sin(math.tau * 240 * t) + bp(pink(d), 150, 900) * .25
            if kind == "home": t = T(d); x += .05 * np.sin(math.tau * 60 * t) + .035 * np.sin(math.tau * 180 * t + c)          # fridge hum
            out.append(x)
        x = np.stack(out, 1)
        if kind == "night":                                                                               # crickets behind the window
            for v in range(3):
                f, rate, p = r.uniform(3900, 4700), r.uniform(1.4, 2.1), r.uniform(0, 1); t = T(d); chirp = np.sin(math.tau * f * t) * (np.sin(math.tau * 31 * t) > -.2) * np.clip(np.sin(math.tau * (rate * t + p)) - .35, 0, 1); pan = r.uniform(.25, .75)
                y = lp(chirp, 5200); x[:, 0] += y * .050 * (1 - pan); x[:, 1] += y * .050 * pan
        if kind == "office":                                                                              # wall clock
            for k in range(int(d)):
                q = modes(.05, [(2100 if k % 2 else 1850, .006, 1), (3900, .003, .5)]); i = int((k + .25) * SR); x[i:i + len(q), 0] += q * .10; x[i:i + len(q), 1] += q * .07
        if kind in ("school", "bank"):                                                                    # voices far away
            I = ir(1.8 if kind == "school" else 1.4, 1700, .03, 4); z = np.zeros(n)
            for _ in range(90 if kind == "school" else 50):
                dd = r.uniform(.12, .4); tt = T(dd); f0 = r.choice((r.uniform(180, 300), r.uniform(100, 150))); ph = math.tau * np.cumsum(f0 * (1 + r.uniform(-.15, .15) * tt / dd)) / SR
                add(z, r.uniform(0, d - .5), bp(sum(np.sin(k * ph) / k for k in range(1, 9)), 350, r.uniform(900, 1700)) * np.hanning(len(tt)), r.uniform(.2, 1))
            for c in range(2): x[:, c] += norm(fftconvolve(z, I[:, c])[:n]) * .16
        f = int(.6 * SR); w = np.linspace(0, 1, f)[:, None]; x[:f] = x[:f] * w + x[-f:] * (1 - w); x = x[:-f]    # seamless loop
        return x / np.sqrt((x ** 2).mean()) * .0062                                                       # about -44 dB: felt, not heard
    if name == "shatter":                                                  # slowed down like the picture: one heavy crack, then pieces ringing and settling
        z = np.zeros(int(2.5 * SR)); add(z, 0, modes(.5, [(96, .10, 1), (171, .07, .7), (420, .03, .6)]), 1.1); add(z, 0, hit(.30, 900, 13000, .045), 1.5); add(z, .012, hit(.5, 2600, 15000, .13), .55)
        for k in range(120):
            at = .015 + rs.exponential(.42); f = rs.uniform(1500, 6800); add(z, at, modes(.4, [(f, rs.uniform(.02, .11), 1), (f * 1.58, .04, .6), (f * 2.63, .02, .4)]), rs.uniform(.05, .34) * math.exp(-at / .9))
        return room(z, .7, .28, 9000)
    if name == "key_slide":
        t = T(.6); x = bp(white(.6), 2200, 9000) * (.4 + .6 * np.abs(np.sin(math.tau * 9 * t + 2 * np.sin(t * 17)))) * np.sin(math.pi * np.minimum(1, t / .6)) ** .6; return room(norm(x) * .5, .25, .15)
    if name == "key_in":
        z = np.zeros(int(.35 * SR)); add(z, 0, modes(.3, [(1450, .020, 1), (2320, .030, .7), (4100, .016, .5), (240, .02, .8)]) + np.pad(hit(.02, 1500, 10000, .003), (0, int(.3 * SR) - int(.02 * SR))) * .8); return room(z, .25, .16)
    if name == "key_turn":
        z = np.zeros(int(.5 * SR))
        for k in range(6): add(z, k * .070, modes(.08, [(2100 + 160 * k, .008, 1), (3600, .006, .6)]), .35 + .08 * k)
        return room(z, .25, .15)
    if name == "lock":                                                     # the bolt drops: deep, short, final
        z = np.zeros(int(.5 * SR)); add(z, 0, modes(.4, [(118, .060, 1.2), (236, .035, .8), (890, .022, .6), (1720, .020, .5)]) + np.pad(hit(.03, 600, 7000, .005), (0, int(.4 * SR) - int(.03 * SR)))); add(z, .045, modes(.1, [(2400, .010, 1)]), .3); return room(z, .35, .22)
    if name == "drawer":
        t = T(.80); x = bp(pink(.80), 160, 1500) * np.sin(math.pi * np.minimum(1, t / .8)) ** .8 * (1 + .35 * np.sin(math.tau * 31 * t)); z = np.zeros(int(1.2 * SR)); add(z, 0, norm(x), .55); add(z, .74, wood_knock(140, .8)); return room(z, .3, .18)
    raise SystemExit("unknown sound " + name)

NAMES = "hall_ir knock door_open door_close creak vibrate buzz footsteps gasp crowd paper clink tick thud clunk locker bell whoosh pop shutter scratch heart boom sting riser sparkle ding womp rimshot slide_down slide_up birds tv room_home room_night room_school room_office room_bank shatter key_slide key_in key_turn lock drawer".split()
# loudness of the loudest 0.3 s (the voice sits near .20): quiet foley, normal, big hits
LEVEL = {**dict.fromkeys("tick paper clink pop shutter clunk birds tv ding".split(), .045), **dict.fromkeys("boom sting knock door_close locker crowd".split(), .115), "heart": .13, "shatter": .15, "lock": .12, "key_in": .07, "key_slide": .03, "key_turn": .045, "drawer": .07, "thud": .12, "riser": .085}
def finish(n, x):
    if n == "hall_ir" or n.startswith("room_"): return x
    c = np.cumsum(np.pad(hp(x.mean(1), 70) ** 2, (1, int(.3 * SR)))); q = (c[int(.3 * SR):] - c[:-int(.3 * SR)]) / int(.3 * SR); x = x * LEVEL.get(n, .075) / math.sqrt(q.max())
    x = x * min(1, (.35 if LEVEL.get(n, 1) < .05 else .8) / np.abs(x).max()); loud = np.nonzero(np.abs(x).max(1) > .0012)[0]; x = x[: loud[-1] + 1]
    k = int(.03 * SR); x[-k:] *= np.linspace(1, 0, k)[:, None]; return x

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for n in sys.argv[1:] or NAMES:
        rs.seed(sum(map(ord, n))); x = finish(n, make(n))
        with wave.open(os.path.join(OUT, n + ".wav"), "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes())
        print(f"{n:12s} {len(x) / SR:5.2f}s peak {np.abs(x).max():.2f}")
