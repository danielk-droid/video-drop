"""Four marbles in a trumpet-shaped funnel: which one drops last? (1 unit = 10 cm, seconds)
The centre of a marble moves on z = A ln(rho / R0). Solid spheres that roll: 7/10 m v^2 + m g z, so gravity along the surface acts with 5/7.
Losses: rolling resistance MU and air. Marbles collide with each other (restitution .88). usage: vortex_sim.py [--find N] -> vortex.json"""
import json, math, sys, numpy as np
G = 98.1; Gp = G * 5 / 7; r = .40; A = 2.3; R0 = 5.35; HOLE = .62; MU = .026; AIR = .0035; DT = 1 / 2400; L = 3.3; N = 4; EB = .88
NAMES = ['Blip', 'Ember', 'Moss', 'Duke']
def zc(p): return A * math.log(p / R0)
def chute(h, t):   # time t after the pin drops, on a chute that levels out: z = h (1 - u)^2, u = s / L. Returns s and speed
    return None
def chute_table(h, dt=DT):
    s = 1e-4; v = 0.; out = [0.]
    while s < L:
        u = s / L; dz = -2 * h * (1 - u) / L; sl = dz / math.hypot(1, dz); v += (-Gp * sl - MU * Gp / math.hypot(1, dz)) * dt; s += v / math.hypot(1, dz) * dt; out.append(s)
        if v <= 0: return None, 0
    return np.array(out), v
def sim(hs, phase, order_t=(0, 0, 0, 0), tmax=18, rec=True):
    tabs = [chute_table(h) for h in hs]
    if any(t[0] is None for t in tabs): return None
    X = np.zeros((N, 2)); V = np.zeros((N, 2)); st = ['chute'] * N; drop = [None] * N; ev = []; F = []; lap = np.zeros(N); Nmin = 9.; last = {}
    c, s = np.cos(phase), np.sin(phase); P0 = np.stack([c, s], 1) * R0; TN = np.stack([-s, c], 1); t = 0.; k = 0; Z = np.zeros(N); VZ = np.zeros(N)
    while t < tmax:
        for i in range(N):
            if st[i] == 'chute':
                j = int((t - order_t[i]) / DT); tb, v1 = tabs[i]; q = 0. if j < 0 else tb[min(j, len(tb) - 1)]; X[i] = P0[i] + TN[i] * (q - L); Z[i] = hs[i] * (1 - q / L) ** 2
                if j >= len(tb) - 1: st[i] = 'run'; X[i] = P0[i]; V[i] = TN[i] * v1; Z[i] = 0; ev.append([t, 'enter', i, -1, v1])
            elif st[i] == 'run':
                p = math.hypot(*X[i]); e = X[i] / p; f1 = A / p; f2 = -A / p ** 2; vr = V[i] @ e; vt = V[i] @ np.array((-e[1], e[0])); sp = math.sqrt(V[i] @ V[i] + (f1 * vr) ** 2)
                # constrained motion on z = f(rho) under effective gravity; radial equation: (1 + f1^2) rdd = vt^2/p - f1 (g + f2 vr^2)
                cs = 1 / math.sqrt(1 + f1 * f1); rdd = (vt * vt / p - f1 * (Gp + f2 * vr * vr)) * cs * cs; Nf = G * cs + (vt * vt / p * f1 * cs) + f2 * vr * vr * cs; Nmin = min(Nmin, Nf / G)   # wall pressure, in g
                acc = e * (rdd - vt * vt / p) + 0; loss = (MU * max(0, Nf) * 5 / 7 + AIR * sp * sp) / max(sp, .1); V[i] = V[i] + (acc - V[i] * loss) * DT; X[i] = X[i] + V[i] * DT; p2 = math.hypot(*X[i]); Z[i] = zc(p2); lap[i] += vt / p * DT / math.tau
                if p2 > R0 + .25: return None      # over the rim
                if p2 < HOLE: st[i] = 'fall'; drop[i] = t; VZ[i] = A / p2 * (V[i] @ X[i]) / p2; ev.append([t, 'drop', i, -1, sp])
            elif st[i] == 'fall':
                VZ[i] -= G * DT; Z[i] += VZ[i] * DT; X[i] = X[i] + V[i] * DT; p = math.hypot(*X[i])
                lim = max(.57, R0 * math.exp(Z[i] / A)) if Z[i] > zc(HOLE) else .57      # the tube wall keeps the marble in
                if p > lim:
                    e = X[i] / p; X[i] = e * lim; vr = V[i] @ e
                    if vr > 0: V[i] = V[i] - e * vr * 1.5
        for i in range(N):
            for j in range(i + 1, N):
                if 'fall' in (st[i], st[j]): continue
                D = np.array([*(X[i] - X[j]), Z[i] - Z[j]]); d = math.sqrt(D @ D)
                if d < 2 * r:
                    if 'chute' in (st[i], st[j]): return None
                    n = D / d; v3 = lambda q: np.array([*V[q], A / math.hypot(*X[q]) * (V[q] @ X[q]) / math.hypot(*X[q])]); rv = (v3(i) - v3(j)) @ n
                    if rv < 0:
                        J = -(1 + EB) * rv / 2; V[i] = V[i] + J * n[:2]; V[j] = V[j] - J * n[:2]
                        if t - last.get((i, j), -1) > .03: ev.append([t, 'hit', i, j, -rv])
                        last[i, j] = t
                    push = (2 * r - d) / 2 * n[:2] / max(.3, np.hypot(*n[:2])); X[i] = X[i] + push; X[j] = X[j] - push
        if k % 20 == 0: F.append([[round(float(a), 4) for a in (*X[i], Z[i])] for i in range(N)])
        k += 1; t += DT
        if all(q is not None for q in drop) and t > max(drop) + .35: break
    if any(q is None for q in drop): return None
    return dict(drop=drop, ev=ev, F=F, lap=lap.tolist(), Nmin=Nmin)
def cand(seed):
    R = np.random.RandomState(seed); hs = R.uniform(.55, 1.30, N); ph = np.arange(N) * math.tau / N + .55; o = np.zeros(N); return [float(round(h, 3)) for h in hs], ph, o
if __name__ == '__main__':
    if '--find' in sys.argv:
        from multiprocessing import Pool
        global job
        def job(s):
            hs, ph, o = cand(s); q = sim(hs, ph, o)
            if not q: return None
            D = sorted(q['drop']); h = [e for e in q['ev'] if e[1] == 'hit']; return s, [round(v, 2) for v in q['drop']], [round(v, 1) for v in q['lap']], len(h), round(min(np.diff(D)), 2), round(D[3] - D[2], 2), round(q['Nmin'], 2), hs
        with Pool(4) as P:
            for o in P.imap_unordered(job, range(int(sys.argv[-1]))):
                if o: print(*o, flush=True)
    else:
        seed = int(sys.argv[1]); hs, ph, o = cand(seed); q = sim(hs, ph, o); json.dump(dict(r=r, A=A, R0=R0, HOLE=HOLE, L=L, hs=hs, phase=ph.tolist(), dt=1 / 120, names=NAMES, drop=q['drop'], lap=q['lap'], ev=[[round(float(e[0]), 4), e[1], e[2], e[3], round(float(e[4]), 2)] for e in q['ev']], frames=q['F']), open('vortex.json', 'w')); print(q['drop'], q['lap'], q['Nmin'], len(q['F'])); print(q['ev'])
