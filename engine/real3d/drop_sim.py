"""Marble drop board (cm, s): a board leaning back 30 degrees, a hopper, 10 rows of pins, 9 slots. The gold marble lies last in the hopper. y points down the board.
usage: drop_sim.py --find 200   |   drop_sim.py --seed 7 --out drop.json"""
import argparse, json, math, numpy as np, pymunk
p = argparse.ArgumentParser(); p.add_argument('--seed', type=int, default=1); p.add_argument('--find', type=int); p.add_argument('--out', default='drop.json'); A = p.parse_args()
R = 3.1; PR = .9; W = 108; N = 27; SL = 9; SW = W / SL; H = W / 2; G = 981 * math.cos(math.radians(30)) * 5 / 7; MOUTH = 8.2; HY = 44.; P0 = 58.; ROWS = 10; DY = 10.4; BT = P0 + ROWS * DY - 1; BB = BT + 38; GATE = 1.5; GOLD = 5.0; 
rail = [(-H, 18, -MOUTH, HY), (H, 18, MOUTH, HY)]; peg = []
for n in range(ROWS):
    peg += [(x, P0 + n * DY) for x in ([-H + SW * k for k in range(1, SL)] if n % 2 else [-H + SW * (k + .5) for k in range(1, SL - 1)])]
    if n % 2 == 0: rail += [(q * H, P0 + n * DY - 5.5, q * (H - 5.2), P0 + n * DY) for q in (-1, 1)]   # a wedge on each side wall, so that no marble can sit between a pin and the wall
div = [(-H + SW * k, BT, -H + SW * k, BB) for k in range(1, SL)]
def sim(seed, full=False):
    r = np.random.RandomState(seed); lx = -38 + r.uniform(-4, 4); LATCH = (lx, 18 + (lx + H) * (HY - 18) / (H - MOUTH) - 7.6, lx, 18 + (lx + H) * (HY - 18) / (H - MOUTH)); sp = pymunk.Space(); sp.iterations = 30; sp.gravity = (0, G); sp.collision_slop = .01; st = sp.static_body
    def seg(a, b, c, e, k, rad=.5, el=.3): s = pymunk.Segment(st, (a, b), (c, e), rad); s.elasticity = el; s.friction = .15; s.kind = k; sp.add(s); return s
    seg(-H - .5, -60, -H - .5, BB + 5, 'wall'); seg(H + .5, -60, H + .5, BB + 5, 'wall'); seg(-H, BB + .5, H, BB + .5, 'floor', el=.25)
    for q in rail: seg(*q, 'ramp', el=.15)
    for q in div: seg(*q, 'div')
    for q, (x, y) in enumerate(peg): s = pymunk.Circle(st, PR, (x, y)); s.elasticity = .55; s.friction = .2; s.kind = 'peg%d' % q; sp.add(s)
    gate = seg(-MOUTH, HY + .6, MOUTH, HY + .6, 'gate', el=.1); latch = seg(*LATCH, 'latch', el=.1); B = []
    def add(x, y, k): b = pymunk.Body(1, pymunk.moment_for_circle(1, 0, R)); b.position = x, y; s = pymunk.Circle(b, R); s.elasticity = .45; s.friction = .04; s.kind = k; sp.add(b, s); B.append(b)
    for k in range(1, N + 1): add(r.uniform(-20, 36), 20 - 7 * ((k - 1) // 7) + r.uniform(-1, 1), k)
    dt = 1 / 1200
    for n in range(4800):
        for b in B: b.velocity *= 1 - 2 * dt
        sp.step(dt)
    add(lx - 5, 10, 0); B.insert(0, B.pop())       # gold goes in last, at the far end of the ramp
    for n in range(4800):
        for b in B: b.velocity *= 1 - 2 * dt
        sp.step(dt)
    T = [0]; hits = []
    def post(arb, space, data):
        if arb.is_first_contact and arb.total_impulse.length > 4: hits.append([round(T[0], 4), arb.shapes[0].kind, arb.shapes[1].kind, round(arb.total_impulse.length, 1), round(arb.contact_point_set.points[0].point_a.x, 1) if arb.contact_point_set.points else 0])
    sp.on_collision(None, None, post_solve=post); fr = []; n = 0; out = [None] * (N + 1); still = 0
    while T[0] < 16:
        if gate and T[0] >= GATE: sp.remove(gate); gate = None
        if latch and T[0] >= GOLD: sp.remove(latch); latch = None
        if n % 20 == 0: fr.append([[round(b.position.x, 3), round(b.position.y, 3)] for b in B])
        for b in B: b.velocity *= 1 - .25 * dt
        sp.step(dt); T[0] += dt; n += 1
        for k, b in enumerate(B):
            if out[k] is None and b.position.y > HY + 2: out[k] = T[0]
        g = B[0]; still = still + dt if g.position.y > BT and g.velocity.length < 1.5 else 0
        if still > .5: break
    x = B[0].position.x; slot = int((x + H) // SW) + 1; inside = next((i / 60 for i, f in enumerate(fr) if f[0][1] > BT + 2), None); land = next((h[0] for h in hits if inside and h[0] >= inside and 0 in h[1:3] and (isinstance(h[1], int) and isinstance(h[2], int) or 'floor' in h[1:3])), inside); gx = [f[0][0] for i, f in enumerate(fr) if out[0] and i / 60 > out[0]]
    last = max([v for v in out[1:] if v] or [0]); swing = sum(abs(np.diff(gx))) if len(gx) > 2 else 0
    return dict(R=R, PR=PR, W=W, H=H, SW=SW, rail=rail, peg=peg, div=div, HY=HY, MOUTH=MOUTH, BT=BT, BB=BB, GATE=GATE, GOLD=GOLD, frames=fr, hits=hits, out=out, slot=slot, land=land, LATCH=LATCH, T=T[0], swing=float(swing), last=last, counts=[sum(1 for b in B[1:] if b.position.y > BT and int((b.position.x + H) // SW) == k) for k in range(SL)], ok=all(out) and still > .5 and all(b.position.y > BT for b in B))
if A.find:
    o = []; bad = 0
    for s in range(A.seed, A.seed + A.find):
        d = sim(s)
        if not d['ok']: bad += 1; continue
        if d['swing'] < 95: continue
        o.append((round(d['out'][0] - d['last'], 2), s, d['slot'], round(d['out'][0], 2), round(d['land'], 2), round(d['T'], 2), round(d['swing']), d['counts']))
    print('bad', bad); [print(*v) for v in sorted(o, reverse=True)[:25]]
else: d = sim(A.seed, True); json.dump(d, open(A.out, 'w'), default=float); print(d['slot'], d['land'], d['T'], d['counts'], len(d['hits']))
