"""Satisfying moments, simulated and rendered once in the photo-real office, reused by any story.
PH=downloads  [ONLY=11,12]  blender -b --python-exit-code 1 -P bl_clips.py -- OUTDIR vase|key [every]     30 pictures per second; finished pictures are skipped, so it can be stopped and restarted.
Prints the moments of contact: the sound effects sit on exactly those pictures."""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, numpy as np
from mathutils import Matrix, Vector, noise
import bl_real as R
from bl_common import *

G = 9.81 * R.M2U; SIM = 240

def speckled(name, color, rough, metal=0.0, coat=0.0, scale=40):
    """clean colour with uneven shine, like something that has been handled"""
    m = mat(name, color, rough, metal, coat=coat); nt = m.node_tree; b = nt.nodes["Principled BSDF"]; t, r, g = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeTexCoord")
    t.inputs["Scale"].default_value = scale; t.inputs["Detail"].default_value = 6; r.inputs[3].default_value = rough * .55; r.inputs[4].default_value = rough * 1.6
    nt.links.new(g.outputs["Object"], t.inputs["Vector"]); nt.links.new(t.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Roughness"]); return m

def keys(ob, mats):
    """one position per picture, straight lines in between, so motion blur is exact"""
    ob.rotation_mode = "QUATERNION"; q0 = None
    for f, M in enumerate(mats):
        p, q, s = M.decompose()
        if q0 and q.dot(q0) < 0: q.negate()
        ob.location, ob.rotation_quaternion, ob.scale, q0 = p, q, s, q
        for c in ("location", "rotation_quaternion", "scale"): ob.keyframe_insert(c, frame=f + 1)

# ---------- the vase ----------
def lathe(profile, n=96):
    k = len(profile); vs = [(r * math.cos(math.tau * j / n), r * math.sin(math.tau * j / n), z) for r, z in profile for j in range(n)]
    return mesh("vase", vs, [(i * n + j, i * n + (j + 1) % n, ((i + 1) % k) * n + (j + 1) % n, ((i + 1) % k) * n + j) for i in range(k) for j in range(n)])

def vase():
    r = random.Random(12); N = 78
    glaze = speckled("glaze", rgb(28, 74, 138), .10, coat=1.0, scale=9); clay = mat("clay", rgb(238, 226, 206), .85); gold = mat("rim", rgb(226, 178, 90), .2, .95)
    out = [(.05, 0), (.105, 0), (.112, .012), (.150, .09), (.178, .19), (.170, .29), (.120, .38), (.074, .43), (.066, .47), (.080, .52), (.098, .545)]
    u = np.linspace(0, len(out) - 1, 60); sm = np.stack([np.interp(u, range(len(out)), c) for c in zip(*out)], 1)
    for _ in range(6): sm[3:-1] = (sm[2:-2] + 2 * sm[3:-1] + sm[4:]) / 4
    inner = [(max(.012, a - .014), max(.016, b)) for a, b in sm[::-1]]; whole = lathe([(.004, 0)] + [tuple(p) for p in sm] + inner + [(.004, .016)])
    whole.data.materials.append(glaze); whole.data.materials.append(clay); whole.data.materials.append(gold)
    tilt = Matrix.Rotation(.30, 4, "Y") @ Matrix.Rotation(.13, 4, "X"); low = min((tilt @ v.co).z for v in whole.data.vertices); at = Matrix.Translation((.10, -1.75, -low + .002)) @ tilt
    seeds = [Vector((r.uniform(-.19, .19), r.uniform(-.19, .19), .56 * r.random() ** 1.5 - .01)) for _ in range(N)]; bits = []       # smaller pieces near the hit
    for i, s in enumerate(seeds):                                              # Voronoi cell = space closer to this seed than to any other
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.4)
        for t in sorted(seeds, key=lambda t: (t - s).length)[1:30]:
            g = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(s + t) / 2, plane_no=t - s, clear_outer=True)
            ed = [e for e in g["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            if ed: bmesh.ops.contextual_create(bm, geom=ed)
        me = bpy.data.meshes.new("cell"); bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free(); me.materials.append(glaze); me.materials.append(clay)
        for p in me.polygons: p.material_index = 1                             # the broken edge shows raw clay
        cell = bpy.data.objects.new("cell", me); bpy.context.scene.collection.objects.link(cell)
        b = cell.modifiers.new("b", "BOOLEAN"); b.operation = "INTERSECT"; b.solver = "MANIFOLD"; b.object = whole
        bpy.context.view_layer.update(); res = bpy.data.meshes.new_from_object(cell.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(cell)
        if len(res.polygons) < 4: continue
        bm = bmesh.new(); bm.from_mesh(res); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); seen = set()
        for v0 in bm.verts:                                                    # a cell can cut the wall twice: keep loose parts apart
            if v0 in seen: continue
            grp, todo = {v0}, [v0]
            while todo:
                for e in todo.pop().link_edges:
                    for w in e.verts:
                        if w not in grp: grp.add(w); todo.append(w)
            seen |= grp; idx = {v: k for k, v in enumerate(grp)}; fs = [f for f in bm.faces if f.verts[0] in grp]
            if len(fs) < 4: continue
            co = [v.co.copy() for v in grp]; mid = sum(co, Vector()) / len(co); o = mesh("bit", [c - mid for c in co], [[idx[v] for v in f.verts] for f in fs])
            for q in (glaze, clay): o.data.materials.append(q)
            for p, f in zip(o.data.polygons, fs): p.material_index = f.material_index; p.use_smooth = f.material_index == 0
            o.matrix_world = at @ Matrix.Translation(mid); bits.append(o)
        bm.free()
    print("DONE pieces", len(bits), flush=True)
    sc = bpy.context.scene; sc.render.fps = SIM; sc.gravity = (0, 0, -G); sc.frame_start, sc.frame_end = 1, 620; bpy.ops.rigidbody.world_add(); w = sc.rigidbody_world; w.collection = bpy.data.collections.new("rb"); w.substeps_per_frame = 10; w.solver_iterations = 30; w.point_cache.frame_end = 620
    fl = box((0, -2, -.25), (8, 10, .5), None, 0); fl.hide_render = True; w.collection.objects.link(fl); fl.rigid_body.type = "PASSIVE"; fl.rigid_body.friction = .55; fl.rigid_body.restitution = .25; fl.rigid_body.collision_shape = "BOX"
    v = math.sqrt(2 * G * .95); K = 5; foot = Vector((.12, -1.75, 0))
    for o in bits:                                                             # carried down at falling speed for a moment, then let go just above the floor
        w.collection.objects.link(o); b = o.rigid_body; b.collision_shape = "CONVEX_HULL"; b.use_margin = True; b.collision_margin = .0004; b.mass = max(.002, o.dimensions.x * o.dimensions.y * o.dimensions.z * 60); b.friction = .5; b.restitution = .22; b.linear_damping = .02; b.angular_damping = .06
        end = o.location.copy(); hold = K + int(max(0, (end - foot).length - .10) * 30)          # the crack runs up from the point of contact
        for f in (1, K, hold): o.location = end + Vector((0, 0, v / SIM * (K - f) * (1 if f <= K else .45) + .004)); o.keyframe_insert("location", frame=f)
        for fc in curves(o):
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
        b.kinematic = True; b.keyframe_insert("kinematic", frame=hold); b.kinematic = False; b.keyframe_insert("kinematic", frame=hold + 1)
    rec = [[] for _ in bits]
    for f in range(1, 621):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        for k, o in enumerate(bits): rec[k].append(o.evaluated_get(dg).matrix_world.copy())
    low = [min((rec[k][f] @ v.co).z for k, o in enumerate(bits) for v in o.data.vertices) for f in range(40)]
    K = 1 + next(f for f, z in enumerate(low) if z < min(low[:40]) + .009); print("DONE lowest point", [round(z, 3) for z in low[:16]], "contact", K, flush=True)          # measured, not assumed
    bpy.ops.rigidbody.world_remove()
    for o in bits: o.animation_data_clear()
    # time: a real fall, very slow at the hit, then picking up speed again
    n, hit, tm = 75, 11, []; t = -(hit - 1 + .13) / 30
    for f in range(n): tm.append(t); x = f - hit; t += (1.0 if x < -1 else .13 if x < 16 else .13 + .55 * min(1, (x - 16) / 26)) / 30
    assert abs(tm[hit]) < 1e-9                                                # the picture of contact is the picture the sound sits on
    lift = lambda t: Matrix.Translation((0, 0, v * -t - G * t * t / 2))        # before the hit: one piece, falling freely
    for k, o in enumerate(bits):
        M = []
        for t in tm:
            if t < 0: M.append(lift(t) @ rec[k][K - 1]); continue
            a = min(len(rec[k]) - 1.001, K - 1 + t * SIM); i = int(a); M.append(rec[k][i].lerp(rec[k][i + 1], a - i))
        keys(o, M)
    whole.hide_render = True
    for c in range(170):                                                       # splinters and grit, thrown out from the hit
        s = r.uniform(.003, .010); o = mesh("chip", [Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))) * s for _ in range(4)], [(0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)], glaze if c % 3 else clay, False)
        an, sp = r.uniform(0, math.tau), r.uniform(.4, 3.4); vel = Vector((sp * math.cos(an), sp * math.sin(an), r.uniform(.3, 3.0))); spin = Vector((r.uniform(-30, 30), r.uniform(-30, 30), r.uniform(-30, 30))); p0 = Vector((.12 + .05 * math.cos(an), -1.75 + .05 * math.sin(an), .01)); path, p, vv, ang = [], p0.copy(), vel.copy(), Vector()
        for q in range(620):
            path.append((p.copy(), ang.copy())); vv.z -= G / SIM; p += vv / SIM; ang += spin / SIM
            if p.z < s * .5 and vv.z < 0: p.z = s * .5; vv = Vector((vv.x * .55, vv.y * .55, -vv.z * .3)); spin *= .5
        M = []
        for t in tm:
            a, e = path[max(0, min(619, int(t * SIM)))]; M.append(Matrix.Translation(a) @ Matrix.Rotation(e.length, 4, e.normalized() if e.length else Vector((0, 0, 1))) @ Matrix.Scale(1 if t > 0 else .0001, 4))
        keys(o, M)
    jolt = lambda f, k: .012 * math.exp(-(f - hit) / 5) * math.sin((f - hit) * k + 1) if f >= hit else 0          # the floor shakes the camera a little
    cam = lambda f: ((.62 - .0016 * f, -4.25 + .0032 * f, .50 + jolt(f, 2.3)), (.10 + jolt(f, 1.7), -1.70, .27 + jolt(f, 2.3)))
    return n, cam, 30, 1.0, {"shatter": hit / 30}

def curves(o):
    a = o.animation_data.action
    if hasattr(a, "fcurves"): return list(a.fcurves)
    return [fc for la in a.layers for st in la.strips for bag in st.channelbags for fc in bag.fcurves]

# ---------- the key ----------
def key():
    brass = speckled("brass", rgb(214, 160, 74), .20, .95, scale=60); dark = mat("hole", (.004, .003, .003), .9); steel = speckled("worn", rgb(190, 150, 84), .30, .95, scale=90)
    oak = R.scan("oak_wood_planks", 1.3, (.42, .25, .15), rough=.60, bump=.2, coat=.3); X, Y, Z = -.25, 1.50, .80; move = []
    front = box((X, Y, Z), (1.05, .05, .30), oak, .012, seg=5); move.append(front); rec = box((X, Y + .060, Z), (1.03, .010, .29), dark, 0)
    for a, b in (((X, Y - .028, Z + .118), (.97, .012, .012)), ((X, Y - .028, Z - .118), (.97, .012, .012)), ((X - .485, Y - .028, Z), (.012, .012, .248)), ((X + .485, Y - .028, Z), (.012, .012, .248))): move.append(box(a, b, oak, .004))
    y0 = Y - .025; rot = (math.pi / 2, 0, 0)
    move += [cyl((X, y0 - .004, Z), .062, .010, brass, rot=rot, bevel=.003, seg=96), cyl((X, y0 - .010, Z), .046, .008, steel, rot=rot, bevel=.002, seg=96), cyl((X, y0 - .0142, Z), .0125, .002, dark, rot=rot, bevel=0), box((X, y0 - .0142, Z - .018), (.011, .002, .034), dark, 0)]
    for q in range(4): a = math.pi / 4 + q * math.pi / 2; move.append(ball((X + .054 * math.cos(a), y0 - .010, Z + .054 * math.sin(a)), (.0042, .0026, .0042), steel, 24))
    felt = R.scan("poly_wool_herringbone", .5, (.40, .05, .06), bump=1, sat=.25, val=1.5); paper = speckled("paper", rgb(240, 228, 200), .85, scale=30); wax = mat("wax", rgb(150, 20, 28), .3, coat=.5)
    move += [box((X, Y + .27, Z + .005), (.99, .50, .02), felt, .002)] + [box((X + q * .50, Y + .27, Z - .02), (.025, .50, .22), oak, .003) for q in (-1, 1)]
    move += [box((X - .01, Y + .16, Z + .022), (.36, .24, .008), paper, .003, (0, 0, .12)), mesh("flap", [(-.18, .12, 0), (.18, .12, 0), (0, -.02, .004)], [(0, 2, 1)], paper, False), cyl((X - .008, Y + .138, Z + .030), .024, .008, wax, bevel=.004)]
    move[-2].matrix_basis = Matrix.Translation((X - .01, Y + .16, Z + .0285)) @ Matrix.Rotation(.12, 4, "Z")
    parts = [cyl((0, -.075, 0), .0088, .19, brass, rot=rot, bevel=.002), box((0, .004, -.018), (.0065, .030, .026), brass, .0015), cyl((0, -.112, 0), .0135, .010, brass, rot=rot, bevel=.003), cyl((0, -.098, 0), .0118, .006, brass, rot=rot, bevel=.002), cyl((0, -.166, 0), .0125, .012, brass, rot=rot, bevel=.004)]
    for cx, cy, rr in ((0, -.226, .026), (-.031, -.192, .020), (.031, -.192, .020)): parts.append(tube([(cx + rr * math.cos(a), cy + rr * math.sin(a), 0) for a in [math.tau * k / 24 for k in range(26)]], [.0062] * 26, brass, 8, False))
    e = bpy.data.objects.new("key", None); bpy.context.scene.collection.objects.link(e)
    for p in parts: p.data.name = "k"; p.matrix_basis = Matrix.Rotation(math.pi / 2, 4, "Y") @ p.matrix_basis; p.parent = e           # teeth hang down, bow stands upright
    for p in parts: p.matrix_basis = Matrix.Rotation(-math.pi / 2, 4, "Y") @ p.matrix_basis
    n, seat, turn, pop = 84, 24, 42, 48; ez = lambda x: min(1, max(0, x)) ** 2 * (3 - 2 * min(1, max(0, x))); M, D = [], []
    for f in range(n):
        out = .185 * (1 - ez(f / 17)) + .034 * (1 - ez((f - 17) / (seat - 17)) ** 1) + (.0022 * math.exp(-(f - seat) / 1.6) if f >= seat else 0); a = 0 if f < 28 else math.radians(90) * ez((f - 28) / (turn - 28)) ** 1.35
        if f >= turn: a = math.radians(90 + 5 * math.exp(-(f - turn) / 2.2) * math.cos((f - turn) * 1.5))                      # a hair too far, then settles
        d = 0 if f < pop else .27 * ez((f - pop) / 24) ** .8; D.append(d); wob = .010 * (1 - ez(f / 20))
        M.append(Matrix.Translation((X + wob * math.sin(f * .3), y0 + .026 - out - d, Z + wob * math.cos(f * .22))) @ Matrix.Rotation(-a, 4, "Y"))
    keys(e, M)
    for o in move: B = o.matrix_basis.copy(); keys(o, [Matrix.Translation((0, -d, 0)) @ B for d in D])
    area((X - .9, Y - 1.1, Z + .8), (X, Y, Z), 1.3, 11, (1, .88, .70)); area((X + .8, Y - .5, Z + .5), (X, Y, Z), .35, 5, (.80, .90, 1))
    up = lambda f: ez((f - pop + 4) / 28)                                      # rises as the drawer opens, to look inside
    cam = lambda f: ((X + .20 - .0010 * f, Y - .92 + .0012 * f - .02 * up(f), Z + .22 + .72 * up(f)), (X - .035 + .035 * up(f), Y - .10 - .06 * up(f), Z - .005 + .03 * up(f)))
    return n, cam, 32, 3.2, {"key_slide": 5 / 30, "key_in": seat / 30, "key_turn": 28 / 30, "lock": turn / 30, "drawer": pop / 30}

def shoot(name, out, every):
    sc = reset(48, 1080, 1920, False); sc.cycles.adaptive_threshold = .02; sc.cycles.denoising_use_gpu = True; L = R.office(); n, cam, fov, stop, marks = dict(vase=vase, key=key)[name]()
    sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, n; c = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", c); sc.collection.objects.link(co); sc.camera = co
    c.sensor_fit = "VERTICAL"; c.angle = math.radians(fov); c.dof.use_dof = True; c.dof.aperture_fstop = stop
    for f in range(n):
        p, t = map(Vector, cam(f)); co.location = p; co.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler(); c.dof.focus_distance = (t - p).length
        co.keyframe_insert("location", frame=f + 1); co.keyframe_insert("rotation_euler", frame=f + 1); c.dof.keyframe_insert("focus_distance", frame=f + 1)
    for o in sc.objects:
        if o.type == "LIGHT": o.visible_camera = False; o.visible_glossy = name == "key" or o.data.type != "AREA"          # no lamp shapes mirrored in the floor
    for m in bpy.data.materials:                                               # so close, the scanned grain must be gentler
        for q in (m.node_tree.nodes if m.node_tree else []):
            if q.type == "BUMP" and m.name.startswith(("oak", "herringbone")): q.inputs["Strength"].default_value *= .3 if name == "key" or m.name.startswith("herr") else 1
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = L["ev"]
    sc.cycles.max_bounces = 8; sc.cycles.sample_clamp_indirect = 8; sc.render.use_persistent_data = True; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .5
    d = os.path.join(out, name); os.makedirs(d, exist_ok=True); json.dump(dict(frames=n, marks=marks), open(os.path.join(d, "clip.json"), "w")); print("DONE marks", marks, flush=True)
    for f in ([int(v) for v in os.environ["ONLY"].split(",")] if os.environ.get("ONLY") else range(0, n, every)):
        p = os.path.join(d, f"{f:03d}.png")
        if not os.path.exists(p): sc.frame_set(f + 1); render(p)

if __name__ == "__main__":
    a = args(); shoot(a[1], a[0], int(a[2]) if len(a) > 2 else 1); print("DONE", a[1], flush=True)
