"""Planar rigid-body simulation of three lanes of identical dominoes with different gaps, in centimetres and seconds.
All lanes: same start line (x=0), same instant of impact, same finish bar (x=L). Only the gap differs. Writes gaps.json."""
import json, math, sys, pymunk
L = 440.; TEND = 4.0; DT = 1 / 9600; SUB = 32
LANES = [dict(name='tight', h=50., gap=.15, v=26.), dict(name='middle', h=50., gap=.40, v=26.), dict(name='wide', h=50., gap=.80, v=26.)]
BAR = (4., 1.6)          # finish bar: width, height
def lane(h, gap, v, L=L, rr=.20, **_):
    """n dominoes, evenly spaced from x=0 so that the falling tip of the last one lands on the bar"""
    sp = pymunk.Space(); sp.iterations = 50; sp.gravity = (0, -981); sp.collision_slop = .002
    def st(s, k, fr): s.friction = fr; s.elasticity = 0; s.kind = k; sp.add(s)
    st(pymunk.Segment(sp.static_body, (-400, -5), (L + 400, -5), 5), -1, 1.2)
    st(pymunk.Poly(sp.static_body, [(L - BAR[0] / 2, 0), (L + BAR[0] / 2, 0), (L + BAR[0] / 2, BAR[1]), (L - BAR[0] / 2, BAR[1])]), -2, .8)
    w = .13 * h; xl = L - .90 * h; n = round(xl / (gap * h + w)) + 1; pitch = xl / (n - 1); D = []
    for i in range(n):
        b = pymunk.Body(w * h * h * .5 * .0006, 1); b.moment = pymunk.moment_for_box(b.mass, (w, h)); b.position = i * pitch + w / 2, h / 2
        s = pymunk.Poly.create_box(b, (w, h), h * .004); s.friction = .3; s.elasticity = 0; s.kind = i; sp.add(b, s); D.append(b)
    r = rr * h; mass = 4 / 3 * math.pi * r ** 3 * .0078; m = pymunk.Body(mass, .4 * mass * r * r); t0 = .30; m.position = -r - v * t0, r; m.velocity = v, 0; m.angular_velocity = -v / r
    c = pymunk.Circle(m, r); c.friction = .4; c.elasticity = .1; c.kind = 999; sp.add(m, c); hits = []; T = [0]
    def post(a, s, d):
        j = a.total_impulse.length
        if a.is_first_contact and j > 0: hits.append([round(T[0], 4), a.shapes[0].kind, a.shapes[1].kind, round(j, 3)])
    sp.on_collision(None, None, post_solve=post); fr = []; k = 0
    while T[0] < TEND:
        if k % SUB == 0: fr.append([[round(b.position.x, 3), round(b.position.y, 3), round(b.angle, 5)] for b in [*D, m]])
        sp.step(DT); T[0] += DT; k += 1
    first = {}
    for t, a, b, j in hits:
        for u, z in ((a, b), (b, a)):
            if (z == u - 1 or (u == 0 and z == 999)) and u not in first and u >= 0 and u < 999: first[u] = t
    fin = next((t for t, a, b, j in hits if -2 in (a, b)), None)
    return dict(h=h, w=w, n=n, pitch=pitch, r=r, frames=fr, hits=hits, struck=[first.get(i) for i in range(n)], finish=fin, x=[i * pitch for i in range(n)])
if __name__ == '__main__':
    out = [dict(name=q['name'], **lane(**q)) for q in LANES]; json.dump(dict(dt=DT * SUB, L=L, bar=BAR, lanes=out), open('gaps.json', 'w'))
    for q in out: print(q['name'], 'n', q['n'], 'pitch %.1f' % q['pitch'], 'finish', q['finish'], 'struck', [round(v, 2) if v else v for v in q['struck']][::max(1, q['n'] // 10)], 'end angles', [round(math.degrees(f[2])) for f in q['frames'][-1]][:-1][-3:])
