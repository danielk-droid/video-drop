"""Checks spiral.json: wave order, nothing moves before it is hit, and true box overlap (separating axis test) between all near dominoes, the floor and the button."""
import json, os, sys, numpy as np
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'spiral.json'))); n = d['n']; H = np.array([q[3] for q in d['layout']]); E = np.c_[H * d['thick'], H * d['wide'], H] / 2
PS = [np.array(p) for p in d['poses']]; st = np.array(d['struck'])
def pose(i, t): p = PS[i]; return np.array([np.interp(t, p[:, 0], p[:, k]) for k in range(1, 8)])
def rot(q): w, x, y, z = q / np.linalg.norm(q); return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def overlap(c, A, e, c2, B, e2):   # depth > 0: the boxes cut into each other
    ax = [*A.T, *B.T] + [v / np.linalg.norm(v) for v in (np.cross(a, b) for a in A.T for b in B.T) if np.linalg.norm(v) > 1e-3]; ax = np.array(ax)
    return float((np.abs(ax @ A) @ e + np.abs(ax @ B) @ e2 - np.abs(ax @ (c2 - c))).min())
print('dominoes', n, 'strictly in order', bool((np.diff(st) > 0).all()), 'smallest step %.1f ms' % (1000 * np.diff(st).min()), 'first pose at hit', max(abs(p[0, 0] - s) for p, s in zip(PS, st)) < .005)
END = max(p[-1, 0] for p in PS); worst = (0,); low = 0; cnt = 0
for t in np.arange(st[0], END, float(sys.argv[1]) if len(sys.argv) > 1 else 1 / 30):
    Z = [pose(i, t) for i in range(n)]; C = np.array([z[:3] for z in Z]); R = [rot(z[3:]) for z in Z]
    low = min(low, min(C[i, 2] - np.abs(R[i][2]) @ E[i] for i in range(n)))
    D = np.linalg.norm(C[:, None] - C[None], axis=2); I, J = np.where(np.triu(D < (np.linalg.norm(E, axis=1)[:, None] + np.linalg.norm(E, axis=1)[None]), 1))
    for i, j in zip(I, J):
        o = overlap(C[i], R[i], E[i], C[j], R[j], E[j]); cnt += 1
        if o > worst[0]: worst = (o, int(i), int(j), round(float(t), 3))
up = [i for i in range(n) if 1 - 2 * (PS[i][-1, 5] ** 2 + PS[i][-1, 6] ** 2) > .8]
print('pairs tested', cnt, 'deepest overlap %.2f mm' % (worst[0] * 100), worst[1:], 'deepest floor overlap %.2f mm' % (-low * 100), 'still standing at the end', up)
mv = [float(np.abs(pose(i, END)[:3] - pose(i, END - .5)[:3]).max()) * 100 for i in range(n)]; print('motion in the last 0.5 s, mm', round(max(mv), 2)); far = max(np.linalg.norm(p[-1, 1:3] - p[0, 1:3]) / h for p, h in zip(PS, H)); print('largest travel of a centre / height', round(far, 2))
