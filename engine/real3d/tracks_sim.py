"""Three solid balls roll without slipping down three ramps with the same start and the same finish (1 unit = 10 cm, seconds).
Energy gives the speed at every height: v^2 = 10/7 g h. The winner is whatever comes out. usage: tracks_sim.py -> tracks.json"""
import json, math, numpy as np
G = 98.1; r = .72; D, H, FLAT = 15.0, 10.0, 1.7   # drop 1 m, 1.5 m across, then a short flat run into the bumper
def bez(P, n=4000): t = np.linspace(0, 1, n)[:, None]; P = np.array(P, float); return (1 - t) ** 3 * P[0] + 3 * (1 - t) ** 2 * t * P[1] + 3 * (1 - t) * t * t * P[2] + t ** 3 * P[3]
def resample(p, ds=.01): s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; q = np.arange(0, s[-1], ds); return np.stack([np.interp(q, s, p[:, c]) for c in (0, 1)], 1), ds
def straight():   # one straight slope, rounded into the flat at the very end
    a = np.array((0, H)); b = np.array((D, 0)); u = (b - a) / np.hypot(*(b - a)); c = b - u * 1.5; t = np.linspace(0, 1, 400)[:, None]; e = np.array((D + 1.2, 0))
    return np.vstack([a + (c - a) * np.linspace(0, 1, 3000)[:, None], ((1 - t) ** 2 * c + 2 * (1 - t) * t * b + t * t * e)[1:], [(D + FLAT, 0)]])
def curved(x1, y1, x2): return np.vstack([bez([(0, H), (x1, y1), (x2, 0), (D + .9, 0)]), [(D + FLAT, 0)]])
def run(path, dt=1 / 2400):
    p, ds = resample(path); z = p[:, 1]; v = np.sqrt(np.maximum(0, 10 / 7 * G * (z[0] - z))); mid = np.maximum(1e-9, (v[1:] + v[:-1]) / 2); T = np.r_[0, np.cumsum(ds / mid)]; return p, T
def slope(p): return math.degrees(math.atan2(p[0, 1] - p[60, 1], p[60, 0] - p[0, 0]))
if __name__ == '__main__':
    best = min(((run(curved(x1, y1, x2))[1][-1], x1, y1, x2) for x1 in np.linspace(.3, 3, 10) for y1 in np.linspace(.5, 9, 18) for x2 in np.linspace(1, 14, 27) if math.degrees(math.atan2(H - y1, x1)) < 76), key=lambda q: q[0]); print('fastest smooth curve', best)
    L = []
    for name, pth in (('STRAIGHT', straight()), ('CURVE', curved(*best[1:])), ('DEEP', curved(.75, .9, .4))):
        p, T = run(pth); tt = np.arange(0, T[-1], 1 / 600); s = np.interp(tt, T, np.arange(len(T)) * .01); L.append(dict(name=name, path=[[round(float(a), 4), round(float(b), 4)] for a, b in p[::5]], ds=.05, s=[round(float(a), 4) for a in s], finish=float(T[-1]), length=float(len(p) * .01), v=float(np.sqrt(10 / 7 * G * H)))); print(name, 'time %.3f s' % T[-1], 'length %.1f' % (len(p) * .01), 'start slope %.0f' % slope(p))
    json.dump(dict(r=r, D=D, H=H, flat=FLAT, dt=1 / 600, lanes=L), open('tracks.json', 'w'))
