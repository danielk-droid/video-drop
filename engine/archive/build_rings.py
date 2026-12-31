#!/usr/bin/env python3
"""Escalating-rings video: one ball escapes a stack of concentric rings, one melody note per bounce.

Reuses the look/audio helpers of build_video.py. Ball hops around the inside of each ring, then
passes out through that ring's rotating gap to the next ring, tempo speeding up all the way.
~20 s, 1080x1920 @ 60 fps.

usage: build_rings.py --song silent_night --part 52 --out out.mp4 [--preview 2.0,10.0]
"""
import argparse, json, math, os, subprocess, sys
import numpy as np, cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_video as bv
from build_video import W, H, FPS, SR, CX, CY, hsv, make_bg, text_rgba, blit_rgba, ball_sprite, synth_audio

R0, SP, NR, TH, BR = 90, 34, 14, 8, 8
COUNTS = [3, 3] + [4] * 12            # bounces per ring, total 54
M = sum(COUNTS)


def pol(r, deg):
    a = math.radians(deg)
    return np.array([CX + r * math.cos(a), CY - r * math.sin(a)])


def adist(a, b):
    return abs((a - b + 180) % 360 - 180)


def build(args):
    songs = json.load(open(os.path.join(bv.HERE, 'songs.json')))
    base = songs[args.song]['notes']
    notes = (base * 5)[:M]
    rr = [R0 + SP * k for k in range(NR)]            # ring radii
    rb = [r - TH // 2 - BR - 1 for r in rr]          # ball-centre radius while inside ring k
    # timeline
    t = {1: 0.18}
    for m in range(1, M):
        d = args.ramp0 * (args.ramp1 / args.ramp0) ** ((m - 1) / (M - 2))
        t[m + 1] = t[m] + d
    t[0] = 0.0
    tN = t[M]
    # bounce positions / angles
    ring_of, ang, pos = {}, {}, {}
    m = 1
    alpha = args.start_angle
    exit_ang, bounces_in = {}, {}
    for k in range(NR):
        step = 0.95 * min(60.0, 2 * math.degrees(math.acos(1 - 5.0 / rb[k])))
        sgn = 1 if k % 2 == 0 else -1
        lst = []
        for j in range(COUNTS[k]):
            th = alpha + sgn * step * j
            ring_of[m], ang[m] = k, th
            pos[m] = pol(rb[k], th)
            lst.append(m)
            m += 1
        bounces_in[k] = lst
        exit_ang[k] = ang[lst[-1]]
        alpha = exit_ang[k]
    # gap schedule per ring
    gaps = {}
    for k in range(NR):
        last_m = bounces_in[k][-1]
        if k < NR - 1:
            d = t[last_m + 1] - t[last_m]
            tc = t[last_m] + d * (rr[k] - rb[k]) / (rb[k + 1] - rb[k])
        else:
            tc = tN + 0.08
        GH = math.degrees(math.asin(21.0 / rr[k]))
        best = None
        for pad in (8, 5, 3):
            for dirn in (1, -1):
                for w in range(40, 181, 10):
                    ok, near = True, 0
                    for mm in bounces_in[k]:
                        if mm == last_m:
                            continue
                        g = exit_ang[k] + dirn * w * (t[mm] - tc)
                        dd = adist(g, ang[mm])
                        if dd < GH + pad:
                            ok = False
                            break
                        if dd < 40:
                            near += 1
                    if ok:
                        sc = (near, -abs(w - 100))
                        if best is None or sc > best[0]:
                            best = (sc, dirn, w)
            if best:
                break
        if best is None:
            raise SystemExit(f'no gap speed found for ring {k}')
        gaps[k] = (exit_ang[k], best[1] * best[2], tc, GH)

    def gap_angle(k, tt):
        a0, w, tc, _ = gaps[k]
        return a0 + w * (tt - tc)

    def ball_at(tt):
        if tt <= t[1]:
            u = max(0.0, tt / t[1])
            return pos[1] * u + np.array([CX, CY]) * (1 - u)
        if tt >= tN:
            tau = tt - tN
            d = pos[M] - np.array([CX, CY])
            d = d / np.linalg.norm(d)
            return pos[M] + d * (260 * tau + 2200 * tau * tau)
        i = 1
        while i < M and tt >= t[i + 1]:
            i += 1
        u = (tt - t[i]) / (t[i + 1] - t[i])
        return pos[i] + (pos[i + 1] - pos[i]) * u

    def cur_ring(tt):
        c = 0
        for k in range(NR):
            if tt >= gaps[k][2]:
                c = k + 1
        return min(c, NR)

    return dict(notes=notes, t=t, tN=tN, rr=rr, rb=rb, pos=pos, ang=ang, ring_of=ring_of, gaps=gaps,
                gap_angle=gap_angle, ball_at=ball_at, cur_ring=cur_ring)


def render(args):
    S = build(args)
    t, tN, rr, rb, pos, ring_of, gaps = S['t'], S['tN'], S['rr'], S['rb'], S['pos'], S['ring_of'], S['gaps']
    gap_angle, ball_at, cur_ring = S['gap_angle'], S['ball_at'], S['cur_ring']
    notes = S['notes']
    dur = tN + args.tail
    nfr = int(math.ceil(dur * FPS))
    print(f'M={M} rings={NR} dur={dur:.2f}s frames={nfr}', file=sys.stderr)
    bg, stars, vig = make_bg(args.seed)
    if args.hue:
        hh = cv2.cvtColor(bg, cv2.COLOR_BGR2HSV)
        hh[..., 0] = (hh[..., 0].astype(int) + int(args.hue * 180)) % 180
        bg = cv2.cvtColor(hh, cv2.COLOR_HSV2BGR)
    sprite = ball_sprite()
    sc0 = BR / float(bv.BALL) * 1.15
    sprite_s = cv2.resize(sprite, None, fx=sc0, fy=sc0, interpolation=cv2.INTER_AREA)
    noise_tile = (np.random.RandomState(3).randn(H + 64, W + 64) * 3.0).astype(np.float32)
    rng = np.random.RandomState(args.seed)
    ring_hue = lambda k: (args.hue + 0.12 + 0.85 * k / NR) % 1.0

    hook1 = text_rgba(args.hook1, 66, (255, 255, 255))
    hook2 = text_rgba(args.hook2, 130, (255, 226, 110))
    bottom = text_rgba(args.bottom, 78, (255, 255, 255), stroke=(120, 20, 160))
    esc_txt = text_rgba('ESCAPED!', 150, (255, 255, 255), stroke=(170, 40, 200))
    sparks = []
    for i in range(1, M + 1):
        for _ in range(6 if i < M else 90):
            a = rng.uniform(0, 6.28)
            sp = rng.uniform(120, 360) if i < M else rng.uniform(300, 1500)
            sparks.append((t[i], pos[i][0], pos[i][1], math.cos(a) * sp, math.sin(a) * sp,
                           rng.uniform(0.25, 0.5) if i < M else rng.uniform(0.5, 0.9),
                           (ring_hue(ring_of[i]) + rng.uniform(-0.05, 0.05)) % 1, rng.uniform(2, 4) if i < M else rng.uniform(3, 8)))
    trail = []
    P = 16

    def draw_frame(tt):
        canvas = bg.copy()
        small = np.zeros((H // 4, W // 4, 3), np.uint8)
        for (sx, sy, sr, ph, sp) in stars:
            br = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(tt * sp * 3 + ph))
            c = int(110 * br)
            cv2.circle(canvas, (int(sx), int(sy)), 1 if sr < 1.4 else 2, (c + 40, c + 20, c), -1, cv2.LINE_AA)
        cr = cur_ring(tt)
        # rings
        for k in range(NR):
            g = gap_angle(k, tt)
            GH = gaps[k][3]
            passed = tt >= gaps[k][2]
            col = hsv(ring_hue(k), 0.78, 1.0)
            bright = 0.42 if passed else (1.0 if k == cr else 0.78)
            # flash when the ball crosses this ring
            dtc = tt - gaps[k][2]
            if 0 <= dtc < 0.2:
                bright = min(1.4, bright + 0.9 * (1 - dtc / 0.2))
            colb = tuple(int(min(255, c * bright)) for c in col)
            start, end = -(g + 360 - GH), -(g + GH)
            cv2.ellipse(canvas, (CX * P, CY * P), (rr[k] * P, rr[k] * P), 0, start, end, colb, TH, cv2.LINE_AA, 4)
            cv2.ellipse(small, (CX * 4, CY * 4), (rr[k] * 4 // 1, rr[k] * 4 // 1), 0, start, end,
                        tuple(int(c * 0.9) for c in colb), max(2, TH // 2), cv2.LINE_AA)
            for sgn in (1, -1):
                e = pol(rr[k], g + sgn * GH)
                cv2.circle(canvas, (int(e[0] * P), int(e[1] * P)), int(TH / 2 * P), colb, -1, cv2.LINE_AA, 4)
        pos_b = ball_at(tt)
        # ripples + sparks
        for i in range(1, M + 1):
            dt = tt - t[i]
            if 0 <= dt < 0.35 and i < M:
                u = dt / 0.35
                radr = BR + 46 * u
                col = tuple(int(c * (1 - u)) for c in hsv(ring_hue(ring_of[i]), 0.55, 1.0))
                cv2.circle(canvas, (int(pos[i][0] * P), int(pos[i][1] * P)), int(radr * P), col, max(1, int(4 * (1 - u))), cv2.LINE_AA, 4)
        if tt >= tN:
            u = min(1, (tt - tN) / 0.5)
            col = tuple(int(255 * (1 - u)) for _ in range(3))
            for rad in (60 + 420 * u, 30 + 240 * u):
                cv2.circle(canvas, (int(pos[M][0] * P), int(pos[M][1] * P)), int(rad * P), col, max(1, int(8 * (1 - u))), cv2.LINE_AA, 4)
            cv2.circle(small, (int(pos[M][0] / 4), int(pos[M][1] / 4)), int((60 + 420 * u) / 4), col, 3, cv2.LINE_AA)
        for (ts, sx, sy, vx, vy, life, hue, rad) in sparks:
            dt = tt - ts
            if 0 <= dt < life:
                u = dt / life
                px, py = sx + vx * dt * (1 - 0.4 * u), sy + vy * dt * (1 - 0.4 * u)
                col = tuple(int(c * (1 - u) ** 0.7) for c in hsv(hue, 0.6 + 0.4 * u, 1.0))
                r_ = max(1, int(rad * (1 - 0.6 * u)))
                cv2.circle(canvas, (int(px), int(py)), r_, col, -1, cv2.LINE_AA)
                cv2.circle(small, (int(px / 4), int(py / 4)), max(1, r_ // 2 + 1), col, -1, cv2.LINE_AA)
        # trail
        trail.append((tt, pos_b.copy()))
        while trail and tt - trail[0][0] > 0.09:
            trail.pop(0)
        for j in range(1, len(trail)):
            a = j / len(trail)
            p, q = trail[j - 1][1], trail[j][1]
            cv2.line(canvas, (int(p[0] * P), int(p[1] * P)), (int(q[0] * P), int(q[1] * P)),
                     (int(255 * a), int(235 * a), int(190 * a)), max(1, int(BR * 1.5 * a)), cv2.LINE_AA, 4)
            cv2.line(small, (int(p[0] * 4), int(p[1] * 4)), (int(q[0] * 4), int(q[1] * 4)),
                     (int(255 * a), int(200 * a), int(140 * a)), max(1, int(BR * 2 * a / 4)), cv2.LINE_AA)
        # ball with squash at hit
        pulse = 1.0
        for i in range(1, M + 1):
            dt = tt - t[i]
            if 0 <= dt < 0.10:
                pulse = 1.0 + 0.45 * (1 - dt / 0.10)
        if tt < tN + 0.5:
            spr = cv2.resize(sprite_s, None, fx=pulse, fy=pulse, interpolation=cv2.INTER_LINEAR) if pulse != 1.0 else sprite_s
            h_, w_ = spr.shape[:2]
            bx, by = int(round(pos_b[0] - w_ / 2)), int(round(pos_b[1] - h_ / 2))
            xa, ya, xb, yb = max(0, bx), max(0, by), min(W, bx + w_), min(H, by + h_)
            if xa < xb and ya < yb:
                s2 = spr[ya - by:yb - by, xa - bx:xb - bx]
                a = s2[..., 3:4].astype(np.float32) / 255
                r2 = canvas[ya:yb, xa:xb].astype(np.float32)
                canvas[ya:yb, xa:xb] = np.clip(r2 * (1 - a) + s2[..., :3].astype(np.float32) * a, 0, 255).astype(np.uint8)
            cv2.circle(small, (int(pos_b[0] / 4), int(pos_b[1] / 4)), int(BR * pulse / 4 * 3.6) + 1, (230, 215, 170), -1, cv2.LINE_AA)
        # bloom
        b1 = cv2.GaussianBlur(small, (0, 0), 3)
        b2 = cv2.GaussianBlur(small, (0, 0), 9)
        bloom = cv2.resize(cv2.addWeighted(b1, 0.9, b2, 1.1, 0), (W, H), interpolation=cv2.INTER_LINEAR)
        canvas = cv2.add(canvas, bloom)
        if tt >= tN and tt - tN < 0.22:
            fl = (1 - (tt - tN) / 0.22) * 0.65
            canvas = cv2.addWeighted(canvas, 1 - fl, np.full_like(canvas, 255), fl, 0)
        # camera: punch at start, shake after escape
        z = 1.0 + 0.06 * math.exp(-tt / 0.09)
        ox = oy = 0.0
        if tt >= tN:
            z = 1.06 - 0.04 * min(1, (tt - tN) / 0.3)
            amp = 14 * math.exp(-(tt - tN) / 0.12)
            ox, oy = amp * math.sin(tt * 90), amp * math.cos(tt * 77)
        if abs(z - 1) > 1e-4 or ox or oy:
            Mz = np.array([[z, 0, CX * (1 - z) + ox], [0, z, CY * (1 - z) + oy]], np.float32)
            canvas = cv2.warpAffine(canvas, Mz, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        # text
        if tt < tN and args.counter:
            lastring_t = gaps[cr - 1][2] if cr > 0 else 0.0
            pop = 1.0 + 0.30 * max(0.0, 1 - (tt - lastring_t) / 0.15)
            numimg = text_rgba(f'{min(cr + 1, NR)}', 110, (255, 255, 255), stroke=(40, 20, 90))
            blit_rgba(canvas, numimg, CX, CY - 4, pop, 0.9)
        blit_rgba(canvas, hook1, CX, 195)
        blit_rgba(canvas, hook2, CX, 318)
        blit_rgba(canvas, bottom, CX, 1560, 1.0 + 0.03 * math.sin(tt * 7))
        if tt >= tN:
            u = min(1, (tt - tN) / 0.18)
            blit_rgba(canvas, esc_txt, CX, CY - 30, 0.6 + 0.5 * u if u < 1 else 1.1 - 0.1 * min(1, (tt - tN - 0.18) / 0.15))
        canvas = canvas.astype(np.float32) * vig
        oy2, ox2 = rng.randint(0, 64), rng.randint(0, 64)
        canvas = np.clip(canvas + noise_tile[oy2:oy2 + H, ox2:ox2 + W][..., None], 0, 255).astype(np.uint8)
        return canvas

    if args.preview:
        os.makedirs(args.out, exist_ok=True)
        for s in args.preview.split(','):
            tt = float(s)
            trail.clear()
            for k in range(6, -1, -1):
                trail.append((tt - k / FPS, ball_at(max(0, tt - k / FPS)).copy()))
            cv2.imwrite(os.path.join(args.out, f'frame_{tt:05.2f}.png'), draw_frame(tt))
        return

    audio = synth_audio(notes, t, M, dur)
    wav = args.out + '.wav'
    import wave
    with wave.open(wav, 'wb') as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(audio.tobytes())
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-i', wav, '-c:v', 'libx264', '-preset', args.preset, '-crf', str(args.crf), '-pix_fmt', 'yuv420p', '-profile:v', 'high',
           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', args.out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(nfr):
        trail_ok = True
        pr.stdin.write(draw_frame(f / FPS).tobytes())
    pr.stdin.close()
    pr.wait()
    os.remove(wav)
    print(json.dumps({'out': args.out, 'part': args.part, 'song': args.song, 'bounces': M, 'rings': NR, 'duration': round(dur, 2),
                      'size_mb': round(os.path.getsize(args.out) / 1e6, 1)}))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--song', required=True)
    ap.add_argument('--part', type=int, default=0)
    ap.add_argument('--out', required=True)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--hue', type=float, default=0.0)
    ap.add_argument('--rings', type=int, default=14)
    ap.add_argument('--hook1', default='CAN IT ESCAPE')
    ap.add_argument('--hook2', default='14 RINGS?')
    ap.add_argument('--bottom', default='NAME THE SONG')
    ap.add_argument('--ramp0', type=float, default=0.54)
    ap.add_argument('--ramp1', type=float, default=0.24)
    ap.add_argument('--tail', type=float, default=0.9)
    ap.add_argument('--start-angle', dest='start_angle', type=float, default=200.0)
    ap.add_argument('--crf', type=int, default=18)
    ap.add_argument('--preset', default='medium')
    ap.add_argument('--no-counter', dest='counter', action='store_false')
    ap.add_argument('--preview', default='')
    _a = ap.parse_args()
    NR = _a.rings
    COUNTS = [3, 3] + [4] * (NR - 2) if NR == 14 else [4] * NR
    M = sum(COUNTS)
    render(_a)
