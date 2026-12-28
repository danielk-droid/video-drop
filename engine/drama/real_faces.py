"""Painted eyes, brows and lips for characters rendered by art/bl_real_people.py (used by look3d.py only when that art is present)."""
import math, random

def eyes(s, p, mood, lid, look, lookz, FACE, shade, blendc):
    """like Person.eye_patch, with a wet shaded eyeball, iris fibres, single lashes and brow hairs"""
    up, low, tilt, bh, bt, second, isz, _ = FACE[mood]; r = random.Random(5); skin = s.skin; dark = blendc(shade(s.hair, .32), (34, 20, 18), .6)
    for q in (-1, 1):
        cx, cz, rx = q * .204, .0, .122; hu, hl = .158 * up * (1 - lid), .104 * low * (1 - .55 * lid); tl = lambda u: (tilt + .014) * u
        xs = [math.cos(math.pi * i / 40) for i in range(41)]
        upper = [(cx + q * u * rx, cz + tl(u) + hu * (1 - abs(u) ** 2.3) ** .66) for u in xs]; lower = [(cx + q * u * rx, cz + tl(u) - hl * (1 - abs(u) ** 2.3) ** .70) for u in xs]
        p.soft(cx, cz + .05, .150, .150, (*blendc(shade(skin, .62), (120, 50, 44), .35), 52), .030)                    # soft socket shadow
        if hu > .020:
            m = p.layer(); m.poly(upper + lower[::-1], (255, 255, 255, 255)); e = p.layer(); e.oval(cx, cz, rx * 1.3, .24, (240, 234, 230, 255))
            for sx in (-1, 1): e.soft(cx + sx * rx * 1.02, cz + tl(q * sx), .045, .10, (168, 118, 112, 150), .022)     # rounder toward the corners
            ix, iz, ir = cx + look * .034, cz + .020 + lookz * .03, .114 * isz; lim = shade(s.iris, .26)
            rim = e.layer(); rim.oval(ix, iz, ir * 1.05, ir * 1.12, (*lim, 255)); e.haze(rim, lim, .004); e.oval(ix, iz, ir * .93, ir * 1.0, (*shade(s.iris, .80), 255))
            for k in range(90):
                a = math.tau * k / 90 + r.uniform(-.04, .04); a1, a2 = r.uniform(.40, .56), r.uniform(.74, .92); c = blendc(s.iris, (255, 232, 170), r.uniform(.12, .5)) if k % 2 else shade(s.iris, r.uniform(.40, .7))
                e.stroke([(ix + ir * f * math.cos(a), iz + ir * 1.07 * f * math.sin(a)) for f in (a1, (a1 + a2) / 2, a2)], .0015, .0036, (*c, 96))
            e.soft(ix, iz - ir * .50, ir * .62, ir * .34, (*blendc(s.iris, (255, 226, 170), .55), 150), .014); e.oval(ix, iz, ir * .43, ir * .47, (12, 9, 11, 255))
            sh = p.layer(); sh.poly([(x, z + .02) for x, z in upper] + [(x, z - .034) for x, z in upper][::-1], (70, 36, 38, 96)); e.haze(sh, (46, 26, 30), .014)
            w = e.layer(); w.oval(ix - ir * .34, iz + ir * .42, ir * .22, ir * .27, (255, 255, 255, 250)); e.haze(w, (255, 255, 255), .003); e.soft(ix + ir * .36, iz - ir * .42, ir * .16, ir * .10, (255, 255, 255, 130), .006)
            p.clip(e, m)
            p.stroke(lower[3:-4], .003, .006, (*blendc(skin, (255, 214, 206), .5), 190)); p.oval(cx - q * rx * .95, cz + tl(-.95), .011, .009, (*blendc(skin, (222, 120, 116), .6), 220))
            c = p.layer(); c.stroke([(x, z + .030) for x, z in upper[3:-6]], .003, .010, (*shade(skin, .60), 170)); p.haze(c, shade(skin, .60), .004)
        else: upper = [(cx + q * u * rx, cz - .035 - .030 * (1 - u * u)) for u in xs]
        p.stroke(upper, .006 if s.fem else .005, .021 if s.fem else .012, (*dark, 255), .004)
        for k in range(22 if s.fem else 9):                                        # single lashes, longest at the outer corner
            f = k / (21 if s.fem else 8); bx, bz = upper[int(f ** 1.35 * 33)]; L = (.050 if s.fem else .022) * (1 - .80 * f ** .8) * (1 - .22 * abs(math.sin(k * 2.1))); a = .42 + .95 * f; up_ = 1 if lid < .6 else -.6
            p.stroke([(bx + q * math.cos(a) * L * g, bz + up_ * (math.sin(a) * L * g + .010 * g * g)) for g in (0, .35, .7, 1)], .0060, .0050, (*dark, 240), .0012)
        lift = bh + (second if q > 0 else 0) - lid * .012; hw = .118; line = lambda u: (q * (.212 + hw * u), .268 + lift + bt * u + .026 * (1 - u * u) - .010 * max(0, u)); th = .030 if s.fem else .046
        o = p.layer(); o.stroke([line(i / 8 - 1) for i in range(17)], .010, th * .8, (*s.brow, 135), .004); p.haze(o, s.brow, .007)
        for k in range(64):
            u = -1 + 2 * k / 63; x, z = line(u); full = (1 - max(0, u) ** 2 * .75) * (.75 if u < -.85 else 1); z += r.uniform(-.42, .42) * th * full; a = (1.15 - 1.05 * min(1, (u + 1) / 1.1)) - .12 + r.uniform(-.15, .15); L = r.uniform(.026, .044) * (.7 + .3 * full)
            p.stroke([(x + q * math.cos(a) * L * g, z + math.sin(a) * L * g * .8) for g in (0, .5, 1)], .0034, .0044, (*shade(s.brow, r.uniform(.72, 1.18)), 225), .001)

def mouth(s, p, mood, op, wide, FACE, shade, blendc):
    corner = FACE[mood][7]; cz = -.330; corner *= 1 + .6 * min(0, wide); w = .118 * (1 + .30 * wide) * (1.10 if mood == "happy" else .92 if mood in ("sad", "nervous", "angry") else 1)
    us = [i / 14 - 1 for i in range(29)]; side = lambda u: corner * u * u * ((.25 if u < 0 else 1.5) if mood == "smug" else 1); tone = blendc(s.skin, (186, 62, 72), .50 if s.fem else .26); dk = blendc(shade(tone, .42), (70, 16, 22), .5)
    if op < .06 and mood == "shock": op, w, wide = .55, .058, -1
    h = .185 * op if op >= .06 else .004; wig = lambda u: (.007 * math.sin(u * 7.5) if mood == "nervous" and op < .06 else 0); bow = lambda u: 1 - .30 * math.exp(-(u / .15) ** 2)
    base = [(u * w, cz + (.010 if op >= .06 else -corner * .45) + side(u) + wig(u)) for u in us]; edge = lambda u: max(0, 1 - abs(u) ** 2.4)
    iu = [(x, z + h * .20 * (1 - u * u)) for (x, z), u in zip(base, us)]; il = [(x, z - h * .92 * edge(u) ** .75) for (x, z), u in zip(base, us)]
    full = 1 if s.fem else .62; ou = [(x * 1.05, z + .026 * full * edge(u) ** .8 * bow(u)) for (x, z), u in zip(iu, us)]; ol = [(x * 1.03, z - .034 * full * edge(u) ** .7) for (x, z), u in zip(il, us)]
    p.soft(0, min(z for _, z in ol) - .020, .062, .012, (*shade(s.skin, .55), 120), .012)
    a = p.layer(); a.poly(ou + ol[::-1], (*tone, 255)); p.haze(a, tone, .003); u_ = p.layer(); u_.poly(ou + iu[::-1], (*shade(tone, .80), 255)); p.haze(u_, shade(tone, .80), .003)
    m = p.layer(); m.poly(iu + il[::-1], (255, 255, 255, 255))
    if op >= .06:
        e = p.layer(); e.oval(0, cz, .4, .4, (58, 14, 20, 255)); e.soft(0, cz - h * .95, w * .66, h * .42, (190, 84, 90, 255), .012)
        if wide > -.45:
            t = e.layer(); t.poly([(x, z + .02) for x, z in iu] + [(x * .94, z - .008 - .19 * h) for x, z in iu][::-1], (240, 234, 226, 255)); e.haze(t, (240, 234, 226), .002)
        d = e.layer(); d.poly([(x, z + .02) for x, z in iu] + [(x, z - .016) for x, z in iu][::-1], (70, 22, 26, 84)); e.haze(d, (70, 22, 26), .006); p.clip(e, m)
    else: p.stroke(iu, .004, .008, (*dk, 255))
    if s.fem or op >= .06: p.soft(-.012, sum(z for _, z in il[12:17]) / 5 - .014 * full, .036, .0045, (*blendc(tone, (255, 255, 255), .75), 170), .0045)       # light on the lower lip
    for q in (-1, 1): p.soft(q * w * 1.05, base[0 if q < 0 else -1][1], .010, .009, (*shade(s.skin, .52), 130), .007)
