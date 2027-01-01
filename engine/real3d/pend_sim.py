"""Twelve pendulums, each a little shorter than the last. Ball k swings N0 + k times in exactly CYCLE seconds, so they drift apart and line up again.
Full pendulum equation (not the small-angle shortcut); string lengths are solved so the period is exact at this swing. 1 unit = 2.5 cm. -> pend.json"""
import json, math, numpy as np
from scipy.special import ellipk
G = 9.81 / .025; X = 2.1; N, N0, CYCLE = 12, 13, 14.0
def period(L): th = math.asin(X / L); return 4 * math.sqrt(L / G) * ellipk(math.sin(th / 2) ** 2)
def solve(T):
    a, b = X * 1.05, 60.
    for _ in range(80): m = (a + b) / 2; a, b = (m, b) if period(m) < T else (a, m)
    return a
out = []
for k in range(N):
    T = CYCLE / (N0 + k); L = solve(T); th = -math.asin(X / L); w = 0.; dt = 1 / 4800; tr = [th]; cross = []
    f = lambda q: -G / L * math.sin(q)
    for n in range(int((CYCLE + 3) / dt)):
        w += f(th) * dt / 2; o = th; th += w * dt; w += f(th) * dt / 2
        if o < 0 <= th: cross.append(round((n + 1 - th / (th - o)) * dt, 4))
        if (n + 1) % 40 == 0: tr.append(round(th, 5))
    e = tr[int(CYCLE * 120)]; out.append(dict(L=L, T=T, th=tr, cross=cross)); print(k, 'L %.2f (%.1f cm) T %.3f swing %.1f deg, back at start: %.4f of %.4f' % (L, L * 2.5, T, math.degrees(math.asin(X / L)), e, tr[0]))
json.dump(dict(X=X, N=N, cycle=CYCLE, dt=1 / 120, balls=out), open('pend.json', 'w'))
