"""Four marbles rolling down a tilted wooden board (cm, s). Planar physics with rolling inertia; order is settled by physics only.
usage: race_sim.py --race 1 --find 200   |   race_sim.py --race 1 --seed 7 --out race.json"""
import argparse, json, math, numpy as np, pymunk
p = argparse.ArgumentParser(); p.add_argument('--race', type=int, default=1); p.add_argument('--seed', type=int, default=1); p.add_argument('--find', type=int); p.add_argument('--out', default='race.json'); A = p.parse_args()
R = 1.55; W = 34; TILT = math.radians(17); G = 981 * math.sin(TILT) * 5 / 7   # a solid ball rolling down a slope
NAME = ['BLIP', 'EMBER', 'MOSS', 'DUKE']
BUMP = []; BR = 1.9; SEC = []   # race 2: (kind, first y, last y) of every section, to count hits in
def course2():
    """every section spans the board: ramps drain through a mouth in the middle, peg rows alternate with wall wedges, so no lane along a wall is open"""
    g = np.random.RandomState(1002); rail = []; peg = []; wheel = []; y = 17.; H = W / 2; SEC.clear()
    def mouth(y, x, h): rail.extend([(-H, y, -x, y + h), (H, y, x, y + h)])
    def chev(x, y, w=2.7, h=4): rail.extend([(x, y, x - w, y + h), (x, y, x + w, y + h)])
    def pegs(y, rows):
        for n in range(rows):
            if n % 2 == 0: xs = [-11, -5.5, 0, 5.5, 11]
            else: xs = [-8.25, -2.75, 2.75, 8.25]; rail.extend([(-H, y - 3, -14, y), (H, y - 3, 14, y)])   # wedge: throws a marble at the wall back onto the pegs
            for x in xs: peg.append((x + g.uniform(-.2, .2), y))
            y += 5
        return y
    for x in (-5.1, 5.1): chev(x, y)
    for x in (-10.4, 0, 10.4): chev(x, y + 9)
    SEC.append(('gates', y - 1, y + 14)); y += 18
    mouth(y, 5.2, 6); wheel.append((0, y + 13.5, 6.4, 1.7)); SEC.append(('wheel', y + 6, y + 21)); y += 23
    a = y
    for q, e in ((1, 11.8), (-1, 11.8)): rail.append((-q * H, y, q * e, y + 6.2)); y += 11.5
    SEC.append(('ramps', a, y)); mouth(y, 3.4, 6.5); y += 12
    a = y; y = pegs(y, 6); SEC.append(('pegs1', a - 2.5, y - 2.5)); y += 1
    chev(0, y, 3.2, 5); mouth(y - 1, 13.2, 3); wheel.extend([(-7.6, y + 9.5, 4.6, 2.2), (7.6, y + 9.5, 4.6, -2.2)]); SEC.append(('twin', y + 3, y + 15)); y += 17
    mouth(y, 3.4, 6.5); y += 12
    a = y; y = pegs(y, 5); SEC.append(('pegs2', a - 2.5, y - 2.5))
    rail.extend([(-H, y, -2.1, y + 13), (H, y, 2.1, y + 13), (-2.1, y + 13, -2.1, y + 29), (2.1, y + 13, 2.1, y + 29), (-2.1, y + 29, 2.1, y + 29)])
    return rail, peg, wheel, y + 13.5
def course3():
    """season race 2: round rubber bumpers first, three ramps, a pair of wheels and one below them, pegs, bumpers again"""
    g = np.random.RandomState(1003); rail = []; peg = []; wheel = []; y = 19.; H = W / 2; SEC.clear(); BUMP.clear()
    def mouth(y, x, h): rail.extend([(-H, y, -x, y + h), (H, y, x, y + h)])
    a = y
    for xs in ((-10.6, 0, 10.6), (-5.4, 5.4), (-10.6, 0, 10.6)): BUMP.extend((x, y) for x in xs); y += 7.6
    SEC.append(('bump1', a - 4, y - 3))
    for q in (-1, 1): rail.append((q * H, y - 19, q * 13.4, y - 15.2))
    y += 1; a = y
    for q in (-1, 1, -1): rail.append((-q * H, y, q * 11.8, y + 5.6)); y += 11.2
    SEC.append(('ramps', a, y)); y += 1
    a = y; rail.extend([(0, y + 1, -2.6, y + 4.6), (0, y + 1, 2.6, y + 4.6)]); wheel.extend([(-9.0, y + 9, 5.0, -2.0), (9.0, y + 9, 5.0, 2.0)]); mouth(y + 13.5, 6.4, 5.5); wheel.append((0, y + 25, 5.6, 2.3)); SEC.append(('wheels', a + 3, y + 32)); y += 32
    mouth(y, 4.2, 6); y += 11.5; a = y
    for n in range(5):
        if n % 2 == 0: xs = [-11, -5.5, 0, 5.5, 11]
        else: xs = [-8.25, -2.75, 2.75, 8.25]; rail.extend([(-H, y - 3, -14, y), (H, y - 3, 14, y)])
        for x in xs: peg.append((x + g.uniform(-.2, .2), y))
        y += 5
    SEC.append(('pegs1', a - 2.5, y - 2.5)); y += 2.5; a = y
    for xs in ((-8, 0, 8), (-11.4, -3.8, 3.8, 11.4)): BUMP.extend((x, y) for x in xs); y += 7.4
    SEC.append(('bump2', a - 4, y - 3)); y -= 1
    rail.extend([(-H, y, -2.1, y + 13), (H, y, 2.1, y + 13), (-2.1, y + 13, -2.1, y + 29), (2.1, y + 13, 2.1, y + 29), (-2.1, y + 29, 2.1, y + 29)])
    return rail, peg, wheel, y + 13.5
def course():
    if A.race == 2: return course2()
    if A.race == 3: return course3()
    g = np.random.RandomState(1000 + A.race); rail = []; peg = []; wheel = []; y = 17.; kinds = ['zig', 'pegs', 'wheel', 'gates', 'zig', 'pegs']; g.shuffle(kinds)
    while any(a == b for a, b in zip(kinds, kinds[1:])): g.shuffle(kinds)
    for k in kinds:
        if k == 'zig':
            q = g.choice([-1, 1])
            for n in range(3): rail.append((-q * W / 2, y, q * (W / 2 - 5.2), y + 6.2)); y += 11.5; q = -q
            y += 2
        elif k == 'pegs':
            for n in range(6):
                for x in ([-11.6, -5.8, 0, 5.8, 11.6] if n % 2 else [-8.7, -2.9, 2.9, 8.7]): peg.append((x + g.uniform(-.25, .25), y))
                y += 5
            y += 3
        elif k == 'wheel':
            rail += [(-W / 2, y, -9.5, y + 5.5), (W / 2, y, 9.5, y + 5.5)]; wheel.append((0, y + 13.5, 6.4, 1.7 * g.choice([-1, 1]))); y += 26
        else:
            for n in range(3):
                for x in ([-9.8, 0, 9.8] if n % 2 else [-5.1, 5.1]): rail += [(x, y, x - 2.7, y + 4), (x, y, x + 2.7, y + 4)]
                y += 9
            y += 2
    rail += [(-W / 2, y, -2.1, y + 13), (W / 2, y, 2.1, y + 13), (-2.1, y + 13, -2.1, y + 29), (2.1, y + 13, 2.1, y + 29), (-2.1, y + 29, 2.1, y + 29)]
    return rail, peg, wheel, y + 13.5
def sim(seed, full=False):
    r = np.random.RandomState(seed); rail, peg, wheel, fin = course(); sp = pymunk.Space(); sp.iterations = 25; sp.gravity = (0, G); sp.collision_slop = .005; st = sp.static_body
    def seg(a, b, c, e, body=st, rad=.35, el=.35, k='rail'): s = pymunk.Segment(body, (a, b), (c, e), rad); s.elasticity = el; s.friction = .25; s.kind = k; s.oid = (k, a, b, c, e); sp.add(s); return s
    seg(-W / 2 - .3, -10, -W / 2 - .3, fin + 30); seg(W / 2 + .3, -10, W / 2 + .3, fin + 30)
    for q in rail: seg(*q)
    for x, y in peg: s = pymunk.Circle(st, .42, (x, y)); s.elasticity = .55; s.friction = .2; s.kind = 'peg'; s.oid = ('peg', x, y); sp.add(s)
    for x, y in BUMP: s = pymunk.Circle(st, BR, (x, y)); s.elasticity = .85; s.friction = .3; s.kind = 'bump'; s.oid = ('bump', x, y); sp.add(s)
    WB = []
    for x, y, l, w in wheel:
        b = pymunk.Body(body_type=pymunk.Body.KINEMATIC); b.position = x, y; b.angular_velocity = w; sp.add(b); WB.append(b)
        for q in range(4): seg(0, 0, l * math.cos(q * math.pi / 2), l * math.sin(q * math.pi / 2), b, .35, .3, 'wheel')
    B = [None] * 4
    for q, k in enumerate(r.permutation(4)):
        b = pymunk.Body(1, pymunk.moment_for_circle(1, 0, R)); b.position = (q - 1.5) * 5 + r.uniform(-.25, .25), 4.4; s = pymunk.Circle(b, R); s.elasticity = .5; s.friction = .12; s.kind = int(k); sp.add(b, s); B[k] = b
    gate = seg(-W / 2, 6.1, W / 2, 6.1, rad=.35, el=.1); hits = []; T = [0]; touch = [[set() for _ in SEC] for _ in range(4)]   # different obstacles struck, per marble and section
    if full or SEC:
        def post(arb, space, data):
            for a_, b_ in (arb.shapes, arb.shapes[::-1]):
                if isinstance(a_.kind, int) and not isinstance(b_.kind, int) and arb.is_first_contact and arb.total_impulse.length > 3:
                    yy = a_.body.position.y
                    for n_, (_, y0, y1) in enumerate(SEC):
                        if y0 <= yy <= y1 and b_.kind == {'pegs1': 'peg', 'pegs2': 'peg', 'wheel': 'wheel', 'twin': 'wheel', 'wheels': 'wheel', 'bump1': 'bump', 'bump2': 'bump'}.get(SEC[n_][0], 'rail') and abs(getattr(b_, 'oid', (0, 0))[1]) < 17.2: touch[a_.kind][n_].add(b_.oid)
            if not full: return
            if arb.is_first_contact and arb.total_impulse.length > 3: hits.append([round(T[0], 3), arb.shapes[0].kind, arb.shapes[1].kind, round(arb.total_impulse.length, 1), round(arb.contact_point_set.points[0].point_a.x, 1) if arb.contact_point_set.points else 0])
        sp.on_collision(None, None, post_solve=post)
    dt = 1 / 1200; n = 0; every = round(1 / 60 / dt); fr = []; done = []; tf = []; lead = None; chg = 0; ev = []; hold = 0
    while T[0] < 32:
        if gate and T[0] >= 2.2: sp.remove(gate); gate = None
        if n % every == 0:
            fr.append([[[round(b.position.x, 3), round(b.position.y, 3)] for b in B], [round(b.angle, 4) for b in WB]]); rk = done + sorted([k for k in range(4) if k not in done], key=lambda k: -B[k].position.y)
            if not done and T[0] > 3.6 and rk[0] != lead and (lead is None or B[rk[0]].position.y - B[lead].position.y > 1.6):
                if lead is not None: chg += 1; ev.append([round(T[0], 2), int(rk[0])])
                lead = rk[0]
            fr[-1].append([int(k) for k in rk])
        # light air and wood drag
        for b in B: b.velocity *= 1 - .35 * dt
        sp.step(dt); T[0] += dt; n += 1
        for k, b in enumerate(B):
            if k not in done and b.position.y > fin: done.append(k); tf.append(T[0])
        if len(done) == 4: hold += dt
        if hold > 1.2: break
    return dict(R=R, W=W, tilt=TILT, rail=rail, peg=peg, bump=list(BUMP), br=BR, wheel=wheel, fin=fin, frames=fr, hits=hits, done=[int(k) for k in done], tf=tf, chg=chg, lead=ev, name=NAME, sections=[q[0] for q in SEC], touch=[[len(q) for q in v] for v in touch])
def reject(d):   # race 2 rules; None = good
    if len(d['done']) < 4: return 'stuck'
    tf = d['tf']
    for v in d['touch']:
        for n, q in zip(d['sections'], v):
            if q < (3 if 'pegs' in n else 1): return 'bypass ' + n
    if not d['lead'] or d['lead'][-1][0] < 2.2 + .75 * (tf[0] - 2.2): return 'winner known early'
    if tf[3] - tf[2] > 1: return 'late last'
if A.find:
    o = []; WHY = {}
    for s in range(A.seed, A.seed + A.find):
        d = sim(s); why = reject(d) if SEC else None; WHY[why] = WHY.get(why, 0) + 1
        if len(d['done']) == 4 and not why: o.append((d['chg'] - max(0, d['tf'][3] - d['tf'][0] - 3) * 2 - max(0, d['tf'][0] - 19) , s, d['chg'], [round(v, 1) for v in d['tf']], NAME[d['done'][0]]))
    print(WHY); print(len(o), 'of', A.find, 'runs: all four finish'); [print(*v) for v in sorted(o, reverse=True)[:10]]
else:
    d = sim(A.seed, True); json.dump(d, open(A.out, 'w'), default=float); print([NAME[k] for k in d['done']], d['tf'], d['chg'], d['lead'], 'fin y', d['fin'], len(d['hits']))
