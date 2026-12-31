"""Planar rigid-body simulation of a growing domino chain, in centimetres and seconds. Writes domino.json: poses every 1/600 s + impacts."""
import json, math, sys, pymunk
N, RATIO, H0 = 14, 1.5, 1.0
sp = pymunk.Space(); sp.iterations = 60; sp.gravity = (0, -981); sp.collision_slop = .001
f = pymunk.Segment(sp.static_body, (-60, -5), (900, -5), 5); f.friction = 1.6; f.elasticity = 0; f.kind = -1; sp.add(f)
D = []; x = 0
for i in range(N):
    h = H0 * RATIO ** i; w = h * .11; b = pymunk.Body(h * w * h * .5 * .0006, 1); b.moment = pymunk.moment_for_box(b.mass, (w, h))
    b.position = x + w / 2, h / 2; s = pymunk.Poly.create_box(b, (w, h), h * .006); s.friction = .35; s.elasticity = 0; s.kind = i; sp.add(b, s); D.append((b, w, h)); x += w + h * RATIO * .35
m = pymunk.Body(.0012, pymunk.moment_for_circle(.0012, 0, .75)); m.position = -6.5, .75; m.velocity = 14, 0; m.angular_velocity = -14 / .75
ms = pymunk.Circle(m, .75); ms.friction = .4; ms.elasticity = .4; ms.kind = 99; sp.add(m, ms)
hits = []; T = [0]
def post(arb, space, data):
    j = arb.total_impulse.length
    if arb.is_first_contact and j > 0: hits.append([round(T[0], 4), arb.shapes[0].kind, arb.shapes[1].kind, j])
sp.on_collision(None, None, post_solve=post)
dt = 1 / 19200; fr = []; n = 0
while T[0] < 9:
    if n % 64 == 0: fr.append([[round(b.position.x, 4), round(b.position.y, 4), round(b.angle, 5)] for b, _, _ in D] + [[round(m.position.x, 4), round(m.position.y, 4), round(m.angle, 4)]])
    sp.step(dt); T[0] += dt; n += 1
json.dump(dict(dt=64 * dt, sizes=[[w, h] for _, w, h in D], frames=fr, hits=hits), open('domino.json', 'w'))
for i, (b, w, h) in enumerate(D):
    t = next((k * 64 * dt for k, q in enumerate(fr) if abs(q[i][2]) > .05), None); e = next((k * 64 * dt for k, q in enumerate(fr) if abs(q[i][2]) > 1.2), None)
    print(i, 'h %.1fcm x %.1f start %s down %s final %.0f deg' % (h, b.position.x, t and round(t, 3), e and round(e, 3), math.degrees(b.angle)))
print(len(hits))
