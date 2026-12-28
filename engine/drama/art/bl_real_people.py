"""The same characters as bl_people.py with real materials: hair made of single strands, skin that lets light in, woven cloth.
blender -b --python-exit-code 1 -P bl_real_people.py -- OUTDIR part ...
part = body:teen:idle | face:curls:0 (head without hair) | hairf:curls:0 (hair in front, swings on its own) | back:curls:0 | acc:headphones:curls:0 | neck:pins:woman"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Matrix, Vector
import bl_common as K
import bl_people as P

THICK, DENSE = .0014, 90000                         # strand radius; strands per unit of lock cross-section
guides, inside = [], [False]

# ---------- materials ----------
def bumps(m, layers):
    """stack of bumps from the point's place in space: (kind, scale, strength, distance)"""
    nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; b = nt.nodes["Principled BSDF"]; geo = N("ShaderNodeNewGeometry"); last = None
    for kind, scale, strength, dist in layers:
        if kind == "noise": t = N("ShaderNodeTexNoise"); t.inputs["Detail"].default_value = 4; out = t.outputs[0]
        elif kind == "fold": t = N("ShaderNodeTexNoise"); t.inputs["Detail"].default_value = 1.5; t.inputs["Distortion"].default_value = 1.6; out = t.outputs[0]        # soft creases, wider than tall
        else: t = N("ShaderNodeTexWave"); t.wave_type = "BANDS"; t.bands_direction = kind; t.inputs["Distortion"].default_value = .6; t.inputs["Detail"].default_value = 1; out = t.outputs["Fac"]
        t.inputs["Scale"].default_value = scale; v = geo.outputs["Position"]
        if kind == "fold": mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (.7, .7, 1.7); mp.inputs["Rotation"].default_value = (0, .5, 0); L(v, mp.inputs[0]); v = mp.outputs[0]
        L(v, t.inputs["Vector"])
        q = N("ShaderNodeBump"); q.inputs["Strength"].default_value = strength; q.inputs["Distance"].default_value = dist; L(out, q.inputs["Height"])
        if last: L(last.outputs[0], q.inputs["Normal"])
        last = q
    L(last.outputs[0], b.inputs["Normal"]); return b

_mat = P.materials
def materials():
    _mat(); M = P.M
    b = bumps(M["skin"], (("noise", 60, .10, .010), ("noise", 9, .05, .03)))
    b.inputs["Subsurface Weight"].default_value = .55; b.inputs["Subsurface Radius"].default_value = (1, .42, .26); b.inputs["Subsurface Scale"].default_value = .055; b.inputs["Roughness"].default_value = .46; b.inputs["Coat Weight"].default_value = .06; b.inputs["Coat Roughness"].default_value = .35
    b = bumps(M["shirt"], (("fold", 2.3, 1.0, .16), ("fold", 5.5, .7, .05), ("X", 46, .25, .005), ("Z", 46, .20, .005)))
    b.inputs["Sheen Weight"].default_value = .35; b.inputs["Sheen Roughness"].default_value = .4; b.inputs["Roughness"].default_value = .92
    b = bumps(M["pants"], (("fold", 3.2, 1.0, .11), ("DIAGONAL", 58, .30, .004), ("noise", 120, .30, .005))); b.inputs["Roughness"].default_value = .9; b.inputs["Sheen Weight"].default_value = .15
    bumps(M["white"], (("X", 40, .15, .004), ("noise", 5, .25, .04)))
    M["hair2"] = K.mat("hair2", (.20, .20, .20), .7)
    h = M["hair"].node_tree.nodes["Principled BSDF"]; h.inputs["Roughness"].default_value = .34; h.inputs["Anisotropic"].default_value = .6; h.inputs["Specular IOR Level"].default_value = .75
    nt = M["hair"].node_tree; info, rmp = nt.nodes.new("ShaderNodeHairInfo"), nt.nodes.new("ShaderNodeMapRange")        # every strand its own shade
    rmp.inputs[3].default_value = .44; rmp.inputs[4].default_value = .86; nt.links.new(info.outputs["Random"], rmp.inputs[0]); nt.links.new(rmp.outputs[0], h.inputs["Base Color"])
P.materials = materials; P.ID["hair2"] = (0, 0, 1)

# ---------- strands: every lock of the sculpted hair becomes a bundle that follows it ----------
_tube, _fuse, _hair, _head = P.tube, P.fuse, P.hair, P.head
def tube(points, radii, m=None, *a, **k):
    if inside[0] and m is None:
        coil = k.get("res") == 5; guides.append(([Vector(p) for p in points], list(radii), coil)); radii = [r * ((.80 if LAYER[0] == "acc" else .12) if coil else .80) for r in radii]
    return _tube(points, radii, m, *a, **k)
P.tube = tube

def curve(ps, n):
    ps = np.array(ps, float); q = np.vstack([2 * ps[0] - ps[1], ps, 2 * ps[-1] - ps[-2]]); u = np.linspace(0, len(ps) - 1 - 1e-6, n); i = u.astype(int); f = (u - i)[:, None]
    a, b, c, d = (q[i + k] for k in range(4)); return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3), u

def strands():
    rng = np.random.default_rng(7); pos, size, rad = [], [], []
    def add(x, thin):
        assert np.isfinite(x).all(); m, n = x.shape[:2]; pos.append(x.reshape(-1, 3)); size.extend([n] * m); rad.append(np.tile(THICK * thin, m))
    def ringlet(c, m, base):
        n = len(c); s = np.linspace(0, 1, n); t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9
        a = np.cross(t[0], (0, 0, 1) if abs(t[0][2]) < .9 else (1, 0, 0)); A = [a / np.linalg.norm(a)]
        for k in range(1, n): a = A[-1] - t[k] * (A[-1] @ t[k]); A.append(a / (np.linalg.norm(a) + 1e-9))
        A = np.array(A); B = np.cross(t, A); hand = rng.choice((-1, 1)); wind = max(.8, np.linalg.norm(np.diff(c, axis=0), axis=1).sum() / rng.uniform(.24, .40))
        ribbon = rng.choice(3, m, p=(.5, .3, .2)); off = rng.uniform(0, 6.28) + np.array((0, 2.2, 4.1))[ribbon] + rng.normal(0, .62, m); lift = rng.normal(0, .034, m); rr = base * (1 + rng.normal(0, .30, m)) * np.array((1, .82, .92))[ribbon]
        fly = rng.random(m) < .05; rr[fly] *= rng.uniform(1.1, 1.45, fly.sum()); off[fly] += rng.uniform(-1, 1, fly.sum()); wob, end = rng.uniform(0, 6.28, m), rng.uniform(.88, 1.06, m)
        T = off[:, None] + hand * math.tau * wind * s[None] * (1 + .05 * np.sin(wob)[:, None] * s[None]); R_ = rr[:, None] * (.45 + .55 * np.minimum(1, s[None] / .15)) * (1 + .10 * np.sin(wob[:, None] + s[None] * 9)) * (1 - .45 * s[None] ** 3)
        x = c[None] + (c - c[0])[None] * (end[:, None, None] - 1) + (R_ * np.cos(T))[..., None] * A[None] + (R_ * np.sin(T))[..., None] * B[None] + lift[:, None, None] * t[None]
        add(x, .66 * np.clip(1.2 - s ** 4, .3, 1))
    for pts, radii, coil in guides:
        if coil:                                                          # a ringlet: loose ribbons of strands winding round their own axis, plus two smaller ones beside it
            g = np.array(pts, float); turns = (len(g) - 1) / 5; pad = np.vstack([2 * g[0] - g[2:0:-1], g, 2 * g[-1] - g[-2:-4:-1]]); ax = np.stack([np.convolve(pad[:, k], np.ones(5) / 5, "valid") for k in range(3)], 1)
            c, _ = curve(ax, int(16 * turns) + 6); s = np.linspace(0, 1, len(c))[:, None]; ringlet(c, 520, rng.uniform(.050, .080))
            for _ in range(2):                                            # neighbours drift away toward the tip
                d = rng.normal(0, 1, 3) * (.055, .055, .02); ringlet(c + d * (.5 + .9 * s) + (c - c[0]) * rng.uniform(-.18, .10), 300, rng.uniform(.030, .060))
            continue
        n = max(14, 7 * len(pts)); c, u = curve(pts, n); r = np.interp(u, range(len(radii)), radii); s = np.linspace(0, 1, n)
        t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9
        a = np.cross(t[0], (0, 0, 1) if abs(t[0][2]) < .9 else (1, 0, 0)); a /= np.linalg.norm(a); A = [a]
        for k in range(1, n): a = A[-1] - t[k] * (A[-1] @ t[k]); A.append(a / np.linalg.norm(a))          # no sudden twists along the lock
        A = np.array(A); B = np.cross(t, A); m = int(np.clip(DENSE * max(radii) ** 2, 70, 900))
        rr, th = np.sqrt(rng.uniform(.25, 1, m)) * 1.03, rng.uniform(0, math.tau, m); fly = rng.random(m) < .035; rr[fly] *= rng.uniform(1.08, 1.30, fly.sum())
        ph, am = rng.uniform(0, 6.28, (2, m)), rng.uniform(.02, .10, m); tw = rng.uniform(-.5, .5, m)
        R = r[None] * rr[:, None] * (1 - .35 * s[None] ** 3); T = th[:, None] + tw[:, None] * s[None]
        R = R + r.max() * am[:, None] * np.sin(s[None] * 11 + ph[0][:, None]); T = T + am[:, None] * 1.6 * np.sin(s[None] * 7 + ph[1][:, None])
        x = c[None] + (R * np.cos(T))[..., None] * A[None] + (R * np.sin(T))[..., None] * B[None]
        add(x, np.clip(1.15 - s ** 4, .25, 1))
    cu = bpy.data.hair_curves.new("strands"); cu.add_curves(size); cu.position_data.foreach_set("vector", np.concatenate(pos).astype(np.float32).ravel())
    (cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", np.concatenate(rad).astype(np.float32)); cu.materials.append(P.M["hair"])
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("strands", cu)); print("strands", len(size), flush=True)

def fuzz(count=130000, length=.010):
    """short soft fibres standing on the cloth, so its edge is never razor sharp"""
    dg = bpy.context.evaluated_depsgraph_get(); tri, nor = [], []
    for o in list(bpy.context.scene.objects):
        if o.type not in ("MESH", "CURVE") or not any(s.material is P.M["shirt"] for s in o.material_slots): continue
        e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); ok = [s.material and s.material.name == "shirt" for s in o.material_slots]; W = np.array(o.matrix_world)
        v = np.array([x.co for x in me.vertices]) @ W[:3, :3].T + W[:3, 3]; f = np.array([q.vertices for q in me.loop_triangles if ok[min(q.material_index, len(ok) - 1)]])
        if len(f): tri.append(v[f])
        e.to_mesh_clear()
    if not tri: return
    q = np.concatenate(tri); n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); a = np.linalg.norm(n, axis=1); rng = np.random.default_rng(3); i = rng.choice(len(q), count, p=a / a.sum())
    u = rng.dirichlet((1, 1, 1), count); p0 = (q[i] * u[..., None]).sum(1); d = n[i] / a[i][:, None] + rng.normal(0, .75, (count, 3)) + (0, 0, -.25); d /= np.linalg.norm(d, axis=1)[:, None]; L = length * rng.uniform(.4, 1, count)[:, None]
    x = np.stack([p0, p0 + d * L * .5, p0 + d * L + rng.normal(0, .004, (count, 3))], 1).astype(np.float32)
    cu = bpy.data.hair_curves.new("fuzz"); cu.add_curves([3] * count); cu.position_data.foreach_set("vector", x.ravel()); (cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", np.full(count * 3, .0007, np.float32))
    cu.materials.append(P.M["shirt"]); bpy.context.scene.collection.objects.link(bpy.data.objects.new("fuzz", cu))
_body = P.body
def body(build, pose):
    _body(build, pose)
    if P.BUILDS[build]["outfit"] in ("hoodie", "cardigan"): fuzz()
P.body = body

def fuse(obs, voxel, smooth, m):
    return _fuse(obs, voxel, smooth, P.M["hair2"] if m is P.M.get("hair") else m)
P.fuse = fuse

def hair(style, back):
    guides.clear(); inside[0] = True
    try: _hair(style, back)
    finally: inside[0] = False
    if guides: strands()
P.hair = hair

def head(style, yaw, back=False):
    _head(style, yaw, back); turn = Matrix.Rotation(math.radians(-yaw), 4, "Z")
    for o in bpy.context.scene.objects:
        if o.type == "CURVES": o.matrix_world = turn @ o.matrix_world
    part = LAYER[0]
    for o in bpy.context.scene.objects:
        if o.type not in ("MESH", "CURVE", "CURVES"): continue
        skin = any(s.material is P.M["skin"] for s in o.material_slots)
        if part == "face" and not skin: o.visible_camera = False             # the hair still throws its shadow on the face
        if part == "hairf" and skin: o.is_holdout = True
P.head = head
LAYER = [None]

# ---------- light: every part is also lit by the window alone, from the left (.L) and from the right (.R); look3d.py mixes them per room ----------
LIGHT, _area, _world, _render = [""], P.area, P.world, P.render
def lamp(loc, target, size, power, color=(1, 1, 1), size_y=None):
    side = LIGHT[0]
    if not side: return _area(loc, target, size, power, color, size_y)
    if loc[0] < -3.1:                                                          # called once per picture: the first lamp stands for the whole window
        q = -1 if side == "L" else 1; z = target[2]
        _area((q * 3.4, 2.3, z + 1.9), target, .9, 420); _area((q * 4.0, -.7, z + .9), target, 1.8, 130)
P.area = lamp
P.world = lambda c, s: _world(c, 0 if LIGHT[0] else s)
def picture(path):
    if not LIGHT[0]: _render(path)
    elif not path.endswith(".id.png"): _render(path[:-4] + "." + LIGHT[0] + ".png")
P.render = picture
_reset = P.reset
P.reset = lambda samples, w, h, t: _reset(192, w, h, t)

if __name__ == "__main__":
    a = K.args()
    for p in a[1:]:
        q = p.split(":"); LAYER[0] = q[0]; sides = ["", "L"] + (["R"] if q[0] in ("body", "neck") else [])          # only bodies are ever mirrored
        for LIGHT[0] in sides: P.shoot(*(["head"] + q[1:] if q[0] in ("face", "hairf") else q), a[0])
        if q[0] in ("face", "hairf"):
            for e in (".png", ".id.png", ".L.png"): os.replace(os.path.join(a[0], "_".join(["head"] + q[1:]) + e), os.path.join(a[0], "_".join(q) + e))
        print("DONE", p, flush=True)
