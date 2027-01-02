"""Full 3D rigid-body simulation (MuJoCo: pip install mujoco) of a one-arm domino spiral. 1 unit = 10 cm, seconds.
A swinging brass ball pushes the outermost domino, the wave runs inwards, the last domino comes down on a spring button in the centre. Writes spiral.json.
Dominoes shrink smoothly towards the centre (12 cm to 6.5 cm), so the wave takes less and less time per domino and per turn."""
import json, math, sys, os
import numpy as np
P = dict(R0=5.9, H0=1.20, H1=.60, RI=1.5, arm=.84, gap=.335, thick=.17, wide=.52, hook=2.2, dens=.6, mu=.20, L=3.0, rb=.34, swing=46., tend=12.5)
DT = 1 / 4000
def path(p):
    """centre line of the spiral from outside to the button at (0, 0): heading = tangent, turned more and more to the centre on the last stretch"""
    H = lambda r: p['H1'] + (p['H0'] - p['H1']) * max(0, min(1, (r - p['RI']) / (p['R0'] - p['RI'])))
    r, th, ds, out, s = p['R0'], math.radians(-100), .002, [], 0
    psi = lambda r: max(p['arm'] * H(r) / (math.tau * r), 1.5 * max(0, min(1, (p['hook'] - r) / (p['hook'] - .25))) ** 1.15)
    while r > .05: a = psi(r); out.append((s, r * math.cos(th), r * math.sin(th), th + math.pi / 2 + a, r)); r -= math.sin(a) * ds; th += math.cos(a) * ds / r; s += ds
    return np.array(out), H
def layout(p):
    """stand the dominoes along the line; the last one stands where its falling tip lands on the button"""
    W, H = path(p); S = W[:, 0]; end = S[-1]; D = []; s = 0
    at = lambda s: [float(np.interp(s, S, W[:, k])) for k in range(1, 5)]
    while True:
        x, y, a, r = at(s); h = H(r)
        if end - s < .72 * h: break
        D.append([x, y, a, h]); s += h * (p['thick'] + p['gap'])
    return D
def xml(p, D):
    o = ['<mujoco><option timestep="%g" gravity="0 0 -98.1" cone="elliptic" impratio="5" solver="Newton" iterations="30" tolerance="1e-9"/><size memory="400M"/><default><geom solref="%g 1" solimp=".95 .995 .002" condim="4"/></default><worldbody><geom name="floor" type="plane" size="20 20 1" friction=".9 .002 .0001" priority="1"/>' % (DT, 4 * DT)]
    x, y, a, h = D[0]; c, s = math.cos(a), math.sin(a); zb = .80 * h; back = p['thick'] * h / 2 + p['rb']   # the ball hangs at rest exactly where it touches the first domino
    px, py = x - c * (back + .002), y - s * (back + .002)
    o.append('<body name="ball" pos="%g %g %g" euler="0 0 0"><joint name="sw" type="hinge" axis="%g %g 0" damping=".25"/><geom name="gball" type="sphere" size="%g" pos="0 0 %g" mass=".14" friction=".2 .002 .0001"/></body>' % (px, py, zb + p['L'], -s, c, p['rb'], -p['L']))
    o.append('<body name="btn" pos="0 0 %g"><joint name="bj" type="slide" axis="0 0 1" range="-.07 .0" limited="true" stiffness="160" springref="0" damping="1.6"/><geom name="gbtn" type="cylinder" size=".27 .10" mass=".05" friction=".3 .002 .0001"/></body>' % .16)
    o.append('<geom name="collar" type="cylinder" size=".36 .05" pos="0 0 .05"/>')
    for i, (x, y, a, h) in enumerate(D):
        o.append('<body name="d%d" pos="%.6f %.6f %.6f" quat="%.8f 0 0 %.8f"><freejoint/><geom name="g%d" type="box" size="%.5f %.5f %.5f" density="%g" friction="%g .002 .0001"/></body>' % (i, x, y, h / 2, math.cos(a / 2), math.sin(a / 2), i, p['thick'] * h / 2, p['wide'] * h / 2, h / 2, p['dens'], p['mu']))
    return ''.join(o) + '</worldbody><contact><exclude body1="btn" body2="world"/></contact></mujoco>', (px, py, zb)
def simulate(p, tend=None, log=True):
    import mujoco as mj
    D = layout(p); X, hang = xml(p, D); m = mj.MjModel.from_xml_string(X); d = mj.MjData(m); n = len(D); nm = lambda q: mj.mj_id2name(m, mj.mjtObj.mjOBJ_GEOM, q)
    idx = np.full(m.ngeom, -9); 
    for q in range(m.ngeom): s = nm(q); idx[q] = {'floor': -1, 'gball': 1000, 'gbtn': 1001, 'collar': 1002}.get(s, int(s[1:]) if s[1:].isdigit() else -9)
    A = math.radians(p['swing'])
    d.qpos[0] = A * .62; d.qvel[0] = math.sqrt(2 * 98.1 / p['L'] * (math.cos(A * .62) - math.cos(A)))   # already swinging back when the film starts
    mj.mj_forward(m, d); Q = []; hits = {}; T = tend or p['tend']; b0 = [mj.mj_name2id(m, mj.mjtObj.mjOBJ_BODY, 'd%d' % i) for i in range(n)]; k = 0; pen = 0; worst = None
    while d.time < T:
        if k % 16 == 0: Q.append(np.concatenate([np.c_[d.xpos[b0], d.xquat[b0]].ravel(), d.qpos[:2]]))   # 250 samples per second
        mj.mj_step(m, d); k += 1
        if k % 2 == 0 and d.ncon:
            g = idx[d.contact.geom[:d.ncon]]; f = (g[:, 0] != -1) & (g[:, 1] != -1) & (d.contact.dist[:d.ncon] <= 0)
            for a, b in g[f]:
                e = (min(a, b), max(a, b))
                if e not in hits:
                    v = lambda q: np.linalg.norm(d.cvel[b0[q]][3:]) if q < n else 0
                    hits[e] = (d.time, float(max(v(e[0]), v(e[1]))))
            if f.any():
                z = d.contact.dist[:d.ncon][f]; j = z.argmin()
                if z[j] < pen: pen = float(z[j]); worst = (round(d.time, 3), *map(int, g[f][j]))
    return D, hang, np.array(Q), hits, pen, worst
def reduce_(t, V, tol):
    """fewest samples whose straight connection stays within tol of every channel"""
    keep = [0]; n = len(t); i = 0
    while i < n - 1:
        step = 1; best = i + 1
        while True:
            j = min(n - 1, i + step * 2); u = ((t[i:j + 1] - t[i]) / (t[j] - t[i]))[:, None]
            if (np.abs(V[i] + (V[j] - V[i]) * u - V[i:j + 1]) < tol).all():
                best = j
                if j == n - 1: break
                step *= 2
            else: break
        lo, hi = best, min(n - 1, i + step * 2)
        while hi - lo > 1:
            j = (lo + hi) // 2; u = ((t[i:j + 1] - t[i]) / (t[j] - t[i]))[:, None]
            if (np.abs(V[i] + (V[j] - V[i]) * u - V[i:j + 1]) < tol).all(): lo = j
            else: hi = j
        keep.append(lo); i = lo
    return keep
def main():
    for a in sys.argv[1:]:
        if '=' in a: k, v = a.split('='); P[k] = float(v)
    D, hang, Q, hits, pen, worst = simulate(P); n = len(D); t = np.arange(len(Q)) / 250
    st = [hits.get((i - 1, i) if i else (0, 1000), (None,))[0] for i in range(n)]; push = st[0]; btn = [hits.get((n - 1, 1001), (None,))[0], hits.get((n - 2, 1001), (None,))[0]]
    print('n', n, 'push', push, 'button', btn, 'run', btn[0] and push and btn[0] - push, 'max contact depth', pen, worst); 
    if None in st: print('STOPPED at', st.index(None)); return
    dt = np.diff(st); print('monotone', bool((dt > 0).all()), 'ms per domino', [round(1000 * float(v)) for v in dt[::20]], 'turn at last', round(math.degrees(D[-1][2] - D[-2][2]), 1), 'max turn', round(max(math.degrees(b[2] - a[2]) for a, b in zip(D, D[1:])), 1))
    V = Q[:, :7 * n].reshape(-1, n, 7); dom = []
    for i, (x, y, a, h) in enumerate(D):
        first = int(st[i] * 250); pre = V[:first, i]; 
        if first and np.abs(pre - V[0, i]).max() > .003: print('moves early', i, np.abs(pre - V[0, i]).max(0).round(4))
        W = V[first:, i].copy(); W[0] = [x, y, h / 2, math.cos(a / 2), 0, 0, math.sin(a / 2)]; kp = reduce_(t[first:], W, .0012)
        dom.append([[round(float(t[first + j]), 3), *[round(float(v), 4) for v in W[j]]] for j in kp])
    ev = sorted([[round(float(s), 4), 'push' if i == 0 else 'domino', i, round(hits[(i - 1, i) if i else (0, 1000)][1], 2)] for i, s in enumerate(st)] + [[round(float(btn[0]), 4), 'button', n - 1, round(hits[(n - 1, 1001)][1], 2)]])
    bm = reduce_(t, Q[:, 7 * n:], .0008)
    out = dict(unit='1 = 10 cm', n=n, layout=[[round(v, 5) for v in q] for q in D], thick=P['thick'], wide=P['wide'], hang=[round(v, 4) for v in hang], L=P['L'], rb=P['rb'], struck=[round(float(v), 4) for v in st], push=round(float(push), 4), button=round(float(btn[0]), 4), run=round(float(btn[0] - push), 3), hits=ev, poses=dom, swing=[[round(float(t[j]), 3), *[round(float(v), 4) for v in Q[j, 7 * n:]]] for j in bm])
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'spiral.json'); json.dump(out, open(f, 'w'), separators=(',', ':')); print('wrote', os.path.getsize(f) // 1024, 'kB', 'ball angle', Q[::125, 7 * n].round(2)[:12], 'button', Q[:, -1].min())
if __name__ == '__main__': main()
