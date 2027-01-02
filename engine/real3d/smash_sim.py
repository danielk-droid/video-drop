"""Foam, wood and steel: three balls of one size roll down three equal ramps into three equal block towers. Bullet rigid bodies (bpy), 1 unit = 10 cm, kg, seconds, g = 98.1.
The balls come towards -y. Time 0 = the pins let go. Everything stands by itself for 1 s first, so that a tower that moves on its own would show. usage: smash_sim.py [--set KEY=VALUE ..] -> smash.json"""
import bpy, json, math, sys, os, time
import numpy as np
from mathutils import Quaternion, Vector
here = os.path.dirname(os.path.abspath(__file__))
P = dict(r=.70, drop=5.5, slope=38., bend=3.0, flat=1.0, lane=3.6, trackw=2.1, curb=.16, curbw=.14, z0=2.4, gap=.03, plw=2.0, pld=2.0, b=.60, nx=3, ny=3, nz=3, tower_y=0., rho_block=.55, T=3.4, pre=1.0, FPS=240, SUB=3, IT=60, e_block=.35)
# SUB=3 (720 Hz): with much finer steps Bullet stops a light ball one contact margin before the block and swallows its rebound; here foam comes back with e = 1.0 * 0.35 as set
RHO = dict(foam=.030, wood=.65, steel=7.85)        # g/cm3: expanded polystyrene, beech-like hardwood, steel
CD = .47; AIR = 1.2                                # air drag of a sphere; it is what makes the foam ball a touch later
DT = lambda: 1 / P['FPS']
def profile():
    """surface of the track in (distance back from the plinth, height): flat, round bend, straight slope; also the arc length"""
    a = math.radians(P['slope']); R = P['bend']; z0 = P['z0']; y0 = P['pld'] / 2 + P['gap']; y1 = y0 + P['flat']
    pts = [(y0, z0), *[(y1 + R * math.sin(q), z0 + R * (1 - math.cos(q))) for q in np.linspace(0, a, 48)]]; yb, zb = pts[-1]
    # the ball centre must start `drop` above its height on the flat
    zs = z0 + P['drop'] + P['r'] * (1 - math.cos(a)); L = (zs - zb) / math.sin(a); return pts, (yb + L * math.cos(a), zs), (yb + (L + 1.25) * math.cos(a), zs + 1.25 * math.sin(a)), a
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = P['FPS']; sc.gravity = (0, 0, -98.1); sc.frame_start = 0; sc.frame_end = int((P['T'] + P['pre']) * P['FPS'])
    bpy.ops.rigidbody.world_add(); w = sc.rigidbody_world; w.substeps_per_frame = P['SUB']; w.solver_iterations = P['IT']; w.point_cache.frame_start = 0; w.point_cache.frame_end = sc.frame_end + 1; w.collection = bpy.data.collections.new('rb'); sc.collection.children.link(w.collection)
    def add(o, kind, shape, fr, el, mass=1, ld=0, ad=0):
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.rigidbody.object_add(type=kind); q = o.rigid_body; q.collision_shape = shape; q.friction = fr; q.restitution = el; q.use_margin = True; q.collision_margin = .001 if shape == 'MESH' else 0
        if kind == 'ACTIVE': q.mass = mass; q.linear_damping = ld; q.angular_damping = ad; q.use_deactivation = True; q.deactivate_linear_velocity = .05; q.deactivate_angular_velocity = .05
        return q
    def cube(size, loc): bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.scale = size; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); return o
    add(cube((400, 400, 4), (0, 0, -2)), 'PASSIVE', 'BOX', .8, .40); pts, st, top, a = profile(); balls = []; blocks = []
    for q, name in enumerate(RHO):
        X = (q - 1) * P['lane']; add(cube((P['plw'], P['pld'], P['z0']), (X, 0, P['z0'] / 2)), 'PASSIVE', 'BOX', .75, .40)
        h = P['trackw'] / 2; c = h - P['curbw']; prof = [*pts, top]; rows = []; V = []; F = []       # the track is one solid body that stands on the floor: a gutter with two low curbs, the same mesh that the camera sees
        cs = [(-h, -.3), (-h, P['curb']), (-c, P['curb']), (-c, 0), (c, 0), (c, P['curb']), (h, P['curb']), (h, -.3)]
        for i, (y, z) in enumerate(prof):
            u, v = prof[max(0, i - 1)], prof[min(len(prof) - 1, i + 1)]; l = math.hypot(v[0] - u[0], v[1] - u[1]); ny, nz = -(v[1] - u[1]) / l, (v[0] - u[0]) / l; rows.append(len(V)); V += [(X + x, y + ny * o, z + nz * o) if o >= 0 else (X + x, y, 0) for x, o in cs]
        for m, n in zip(rows, rows[1:]): F += [(m + k, m + (k + 1) % 8, n + (k + 1) % 8, n + k) for k in range(8)]
        F += [tuple(range(8)), tuple(rows[-1] + k for k in range(7, -1, -1))]; me = bpy.data.meshes.new('t'); me.from_pydata(V, [], F); o = bpy.data.objects.new('track', me); sc.collection.objects.link(o); add(o, 'PASSIVE', 'MESH', .8, .30)
        m = RHO[name] * 4 / 3 * math.pi * (P['r'] * 10) ** 3 / 1000; k = .5 * AIR * CD * math.pi * (P['r'] / 10) ** 2 * 2.0 / m       # drag / (m v) near 2 m/s, the mean speed
        bpy.ops.mesh.primitive_uv_sphere_add(radius=P['r'], location=(X, st[0] - math.sin(a) * P['r'], st[1] + math.cos(a) * P['r'])); b = bpy.context.object; rb = add(b, 'ACTIVE', 'SPHERE', .8, dict(foam=1., wood=.9, steel=.9)[name], m, 1 - math.exp(-k), .02); rb.use_deactivation = False
        rb.kinematic = True; n0 = int(P['pre'] * P['FPS']); rb.keyframe_insert('kinematic', frame=n0); rb.kinematic = False; rb.keyframe_insert('kinematic', frame=n0 + 1); balls.append((b, m))
        s = P['b']
        for iz in range(P['nz']):
            for iy in range(P['ny']):
                for ix in range(P['nx']): o = cube((s, s, s), (X + (ix - (P['nx'] - 1) / 2) * s, P['tower_y'] + (iy - (P['ny'] - 1) / 2) * s, P['z0'] + (iz + .5) * s)); add(o, 'ACTIVE', 'BOX', .65, P['e_block'], P['rho_block'] * (s * 10) ** 3 / 1000, .02, .02); blocks.append((o, q))
    return sc, balls, blocks, pts, st, top, a
def main():
    for v in sys.argv[1:]:
        if '=' in v: k, x = v.split('='); P[k] = type(P[k])(float(x))
    sc, balls, blocks, pts, st, top, a = build(); t0 = time.time(); obs = [o for o, _ in balls] + [o for o, _ in blocks]; N = sc.frame_end + 1; pos = np.zeros((N, len(obs), 3)); rot = np.zeros((N, len(obs), 4))
    for f in range(N):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        for k, o in enumerate(obs): m = o.evaluated_get(dg).matrix_world; pos[f, k] = m.translation; rot[f, k] = m.to_quaternion()
    n0 = int(P['pre'] * P['FPS']); tt = (np.arange(N) - n0) / P['FPS']; s = P['b']; nb = len(blocks) // 3; lane = np.r_[0, 1, 2, [q for _, q in blocks]]; mass = np.r_[[m for _, m in balls], [P['rho_block'] * (s * 10) ** 3 / 1000] * len(blocks)]
    def R(f): w, x, y, z = rot[f].T; return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1), np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1), np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], 1)
    # first contact of each ball with its tower: distance from the ball centre to the nearest box
    hit = []; low = []; depth = 0
    for f in range(N):
        M = R(f)[3:]; low.append(pos[f, 3:, 2] - s / 2 * np.abs(M[:, 2]).sum(1))
        for q in range(3): i = slice(q * nb, q * nb + nb); dl = np.einsum('kji,kj->ki', M[i], pos[f, q] - pos[f, 3:][i]); e = np.linalg.norm(np.maximum(0, np.abs(dl) - s / 2), axis=1).min() - P['r']; hit.append(e); depth = min(depth, e)
    # the ball runs steadily on the flat: gap / speed gives the contact time between two steps
    hit = np.array(hit).reshape(N, 3); low = np.array(low); near = [int(np.argmax(hit[:, q] < .4)) for q in range(3)]; first = [float(tt[f] + hit[f, q] / ((hit[f - 2, q] - hit[f, q]) / (2 * DT()))) for q, f in enumerate(near)]; vel = np.gradient(pos, DT(), axis=0)
    print('mass kg', [round(float(m), 3) for m in mass[:4]], 'first contact', [round(v, 4) for v in first], 'speed before', [round(float(-vel[np.argmax(tt >= first[q] - .02), q, 1]) / 10, 2) for q in range(3)], 'm/s, sim took %.0f s' % (time.time() - t0))
    # contact events from the jumps of velocity: [time, lane, what, strength in N s, x]. what: ball (ball meets tower), ballfloor, floor, knock
    v = np.diff(pos, axis=0) / DT(); dv = np.diff(v, axis=0); dv[..., 2] += 98.1 * DT(); J = np.linalg.norm(dv, axis=2) * mass / 10; ev = []
    for q in range(3): ev.append([first[q], q, 'ball', float(mass[q] * np.linalg.norm(v[np.argmax(tt >= first[q] + .03), q] - v[np.argmax(tt >= first[q] - .02), q]) / 10), float(pos[0, q, 0])])
    for k in range(len(obs)):
        last = -9
        for f in range(1, N - 3):
            j = J[f, k]; lim = .10 if k > 2 else max(.03, .10 * mass[k])
            if tt[f + 1] < .02 or j < lim or j < J[f - 1, k] or j < J[f + 1, k] or tt[f + 1] - last < .05: continue
            fl = (pos[f + 1, k, 2] - P['r'] if k < 3 else low[f + 1, k - 3]) < .12
            if k < 3 and not fl: continue
            last = float(tt[f + 1]); ev.append([last, int(lane[k]), ('ballfloor' if k < 3 else 'floor') if fl else 'knock', float(j), float(pos[f + 1, k, 0])])
    ev = sorted([round(e[0], 4), e[1], e[2], round(e[3], 3), round(e[4], 2)] for e in ev)
    off = pos[-1, 3:, 2] < P['z0']; res = [int(off[lane[3:] == q].sum()) for q in range(3)]; moved = np.linalg.norm(pos[-1, 3:] - pos[n0, 3:], axis=1); end = np.abs(vel[-5, :]).max(1)
    print('off the plinth', res, 'of', nb, '| moved > 3 mm', [int((moved[lane[3:] == q] > .03).sum()) for q in range(3)], '| drift before release %.5f' % np.linalg.norm(pos[n0, 3:] - pos[0, 3:], axis=1).max(), '| deepest ball in block %.3f' % depth, '| lowest corner %.3f' % low.min(), '| fastest at the end: balls', end[:3].round(2), 'blocks %.2f' % end[3:].max(), '| balls end', pos[-1, :3].round(1).tolist(), '| events', len(ev))
    i0 = n0 - 12; rnd = lambda a, n: np.round(a, n).tolist()
    json.dump(dict(unit='10 cm', dt=DT(), t0=float(tt[i0]), P=P, names=list(RHO), mass=rnd(mass[:4], 4), lane=lane.tolist(), nb=nb, track=[list(map(float, p)) for p in (*pts, top)], start=list(map(float, st)), slope=a, first=first, off=res, events=ev, pos=rnd(pos[i0:], 4), rot=rnd(rot[i0:], 4)), open(os.environ.get('OUT', os.path.join(here, 'smash.json')), 'w'), default=float, separators=(',', ':'))
if __name__ == '__main__': main()
