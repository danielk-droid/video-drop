"""Characters built on Blender Studio's free rigs (CC-BY), rendered once into parts the "3d" look animates.
blender -b --disable-autoexec ellie.blend -P bl_rig.py -- OUT job...      (env SCALE=.4 for a quick look)
jobs: body:POSE | head:MOOD:YAW (base picture, eyes and mouths) | face:ACTION+ACTION... (one preview) | hood
Writes OUT/rig_zoe_*.png; pack_rig.py turns them into webp. World is metres; 1 engine unit = 1/U metres."""
import bpy, bmesh, math, os, random, sys, time
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
OUT, *JOBS = sys.argv[sys.argv.index("--") + 1:]
SCALE, SPP = float(os.environ.get("SCALE", 1)), int(os.environ.get("SPP", 64))
RES = 2000                                                       # picture pixels per metre at SCALE=1
sc, D = bpy.context.scene, bpy.data; rig = D.objects["RIG-Ellie"]; PB = rig.pose.bones
HEAD = (-.36, .36, .86, 1.40); BODY = (-.62, .62, -.03, 1.17)    # x0, x1, z0, z1 of the two pictures
EYES = (-.16, .16, 1.075, 1.245); MOUTH = (-.15, .15, .915, 1.095)
def lin(r, g, b): return tuple((c / 255) ** 2.2 for c in (r, g, b)) + (1,)
def view(): bpy.context.view_layer.update()

def quality(q):
    """0 while posing (every step would recompute the hair), 3 for the picture"""
    PB["Properties_Character_Ellie"]["Quality"] = q; rig.update_tag(); bpy.context.view_layer.update()

# ---------- materials ----------
def plain(name, col, rough=.6, sheen=0, bump=None):
    m = D.materials.get(name) or D.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
    O, B = N("ShaderNodeOutputMaterial"), N("ShaderNodeBsdfPrincipled"); L(B.outputs[0], O.inputs[0])
    B.inputs["Base Color"].default_value = col; B.inputs["Roughness"].default_value = rough; B.inputs["Sheen Weight"].default_value = sheen
    if bump:
        T, Q, U, W = N("ShaderNodeTexCoord"), N("ShaderNodeTexNoise"), N("ShaderNodeBump"), N("ShaderNodeMix"); Q.inputs["Scale"].default_value = bump; Q.inputs["Detail"].default_value = 6
        U.inputs["Strength"].default_value = .35; U.inputs["Distance"].default_value = .003; W.data_type = "RGBA"
        W.inputs[6].default_value = tuple(c * .72 for c in col[:3]) + (1,); W.inputs[7].default_value = tuple(min(1, c * 1.2) for c in col[:3]) + (1,)
        L(T.outputs["Object"], Q.inputs[0]); L(Q.outputs[0], U.inputs["Height"]); L(U.outputs[0], B.inputs["Normal"]); L(Q.outputs[0], W.inputs[0]); L(W.outputs[2], B.inputs["Base Color"])
    return m
def dress():
    j = D.objects["GEO-ellie_jacket"].data; gone = D.materials.new("gone"); gone.use_nodes = True; nt = gone.node_tree; nt.nodes.clear(); nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0]); j.materials.append(gone)
    par = list(range(len(j.vertices)))
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for e in j.edges: par[root(e.vertices[0])] = root(e.vertices[1])
    size = {}
    for i in par: size[root(i)] = size.get(root(i), 0) + 1
    for f in j.polygons:                                          # the two chest pockets are loose pieces of 132 points
        if size[root(f.vertices[0])] == 132: f.material_index = len(j.materials) - 1
    P = PB["Properties_Character_Ellie"]; P["Hairstyle"] = 1; P["Particle Hair"] = 0; quality(0)
    nt = D.materials["ellie.hair_particles"].node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
    O, B, I, R = N("ShaderNodeOutputMaterial"), N("ShaderNodeBsdfHairPrincipled"), N("ShaderNodeHairInfo"), N("ShaderNodeValToRGB"); B.parametrization = "COLOR"
    R.color_ramp.elements[0].color = lin(132, 30, 13); R.color_ramp.elements[1].color = lin(182, 52, 22); B.inputs["Roughness"].default_value = .38; B.inputs["Radial Roughness"].default_value = .45
    L(I.outputs["Random"], R.inputs[0]); L(R.outputs[0], B.inputs["Color"]); L(B.outputs[0], O.inputs[0])
    for n in ("ellie.hair", "ellie.hair_mesh", "ellie.head_hair"): plain(n, lin(132, 30, 13), .55)
    plain("ellie.eyebrows", lin(142, 48, 20), .6); green = lin(30, 122, 78)
    for n in ("ellie.denim", "ellie.denim_inside"): plain(n, green, .85, .5, 260)
    plain("ellie.shorts", lin(58, 78, 122), .8, .2, 420)
    e = D.materials["ellie.eyes_pupils"].node_tree.nodes["ColorRamp.004"].color_ramp.elements; e[1].color = lin(38, 104, 58); e[2].color = lin(126, 190, 96)
    for o in D.objects:
        if o.type in ("LIGHT", "ARMATURE") or o.name.startswith("WGT") or any(k in o.name for k in ("jacket_pin", "jacket_buttons", "fannypack", "watch", "scrunchy", "earrings", "face_line", "handkerchief")):
            if o.animation_data: o.driver_remove("hide_render")
            o.hide_render = True
        for q in o.particle_systems:                              # finer and denser than the film's hair
            t = q.settings; t.radius_scale *= .35; t.tip_radius = 0; t.roughness_endpoint *= .5
            if t.child_type != "NONE": t.rendered_child_count *= 4

# ---------- posing ----------
def act(name, f=1.0):
    a = D.actions[name]; t = a.frame_range[0]
    rig.pose.apply_pose_from_action(a, evaluation_time=t) if f >= 1 else rig.pose.blend_pose_from_action(a, blend_factor=f, evaluation_time=t)
def about(b, R):
    M = b.matrix.copy(); L = M.to_translation(); b.matrix = Matrix.Translation(L) @ R.to_4x4() @ Matrix.Translation(-L) @ M; view()
def aim(bone, d, roll=0):
    """point a limb along d (x: the character's left, y: back, z: up), then turn it round its own length"""
    b = PB[bone]; y = b.matrix.to_3x3().col[1].normalized(); d = Vector(d).normalized(); about(b, y.rotation_difference(d).to_matrix())
    if roll: about(b, Matrix.Rotation(math.radians(roll), 3, d))
# arms: upper arm, forearm, hand direction, hand roll (for the character's left; the right one is mirrored)
ARMS = {"idle": ((.34, .02, -1), (.12, -.22, -1), (.05, -.25, -1), 0, "hand_relax"),
        "gesture": ((.42, .05, -1), (.55, -.75, .35), (.55, -.55, .75), 60, "hands_relax2"),
        "open": ((.55, .05, -1), (.72, -.70, .30), (.80, -.45, .62), float(os.environ.get("ROLL", -100)), "hands_relax2"),
        "clasp": ((.40, .02, -1), (-.62, -.80, .28), (-.8, -.35, .35), 0, "hand_relax"),
        "shock": ((.50, -.05, -1), (.22, -.55, 1), (.12, -.15, 1), 0, "hand_spread")}
REACH = (50, 60, 70, 78, 85, *range(90, 109, 2))                  # how far the arms are raised, in percent: coarse for the quick swing, fine for the slow beat
def pose(name, reach=1.0):
    U_, F_, H_, roll, hand = ARMS[name]
    if reach != 1: U_, F_, H_ = (tuple(Vector(i).normalized().lerp(Vector(v).normalized(), reach)) for i, v in zip(ARMS["idle"][:3], ARMS[name][:3]))
    for s, q, side in ((1, "L", "left"), (-1, "R", "right")):
        PB[f"PRP-UpperArm.{q}"][f"ik_{side}_arm"] = 0.0
    act(hand); a = D.actions[hand]
    bones = {}                                                    # the ready-made hands only pose the left one: mirror it
    for b in PB:
        if b.name.endswith(".L") and ("Finger" in b.name or b.name == "ACT-Hand_Splay.L") and b.name[:-2] + ".R" in PB:
            r = PB[b.name[:-2] + ".R"]; m = b.matrix_basis.copy(); l, ro, sc_ = m.decompose(); ro.y, ro.z = -ro.y, -ro.z; l.x = -l.x; r.matrix_basis = Matrix.LocRotScale(l, ro, sc_)
    view()
    for s, q in ((1, "L"), (-1, "R")):
        f = lambda v: (v[0] * s, v[1], v[2])
        aim(f"FK-UpperArm.{q}", f(U_)); aim(f"FK-Forearm.{q}", f(F_)); aim(f"FK-Wrist.{q}", f(H_), roll * s)
BASE = {}
def rest():
    for b in PB:
        if b.name in BASE: b.matrix_basis = BASE[b.name]
    view()
def face(acts, yaw=0, look=0.0, lookz=0.0):
    for a in acts: n, _, f = a.partition("*"); act(n, float(f or 1))
    view()
    if yaw: about(PB["FK-Head"], Matrix.Rotation(math.radians(yaw), 3, "Z"))
    # the eye targets stay put when the head turns, so they are moved along with it
    for b, v in (("MSTR-TGT-Eyes", (look + .72 * math.sin(math.radians(yaw)), 0, lookz)), ("TGT-Eye.L", (.08, 0, 0)), ("TGT-Eye.R", (-.08, 0, 0))):
        PB[b].matrix = Matrix.Translation(Vector(v)) @ PB[b].matrix; view()

# ---------- things of Zoe's own ----------
def mesh_ob(name, mat, parent_bone=None):
    me = D.meshes.new(name); o = D.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(mat); return o
def tube(name, pts, r, mat, res=8):
    cu = D.curves.new(name, "CURVE"); cu.dimensions = "3D"; s = cu.splines.new("NURBS"); s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts): p.co = (*q[:3], 1); p.radius = q[3] if len(q) > 3 else 1
    s.use_endpoint_u = True; s.order_u = 4; cu.bevel_depth = r; cu.bevel_resolution = res; cu.use_fill_caps = True; cu.materials.append(mat)
    o = D.objects.new(name, cu); sc.collection.objects.link(o); return o
def hang(o, bone):
    """tie an object to a bone in its present pose"""
    M = o.matrix_world.copy(); o.parent = rig; o.parent_type = "BONE"; o.parent_bone = bone; view(); o.matrix_world = M; view()
HEADS, BODIES = [], []
def extras():
    c = Vector((0, -.003, 1.105)); yel, dark = plain("hp_yellow", lin(250, 205, 40), .3), plain("hp_dark", lin(34, 36, 44), .45)
    for s in (-1, 1):
        for r, d, bev, mat, x in ((.043, .034, .012, yel, .166), (.040, .030, .010, dark, .144)):
            o = mesh_ob("hp", mat); b = bmesh.new(); bmesh.ops.create_cone(b, cap_ends=True, segments=64, radius1=r, radius2=r, depth=d); b.to_mesh(o.data); b.free()
            o.data.shade_smooth(); q = o.modifiers.new("b", "BEVEL"); q.width = bev; q.segments = 6; q.limit_method = "ANGLE"
            o.matrix_world = Matrix.Translation(c + Vector((s * x, 0, -.02))) @ Matrix.Rotation(math.radians(90), 4, "Y") @ Matrix.Diagonal((1.18, 1, 1, 1)); HEADS.append(o)
    HEADS.append(tube("band", [c + Vector((.174 * math.cos(math.pi * i / 16), 0, -.02 + .235 * math.sin(math.pi * i / 16) ** .8)) for i in range(17)], .0085, yel, 6))
    dg = bpy.context.evaluated_depsgraph_get(); hd = D.objects["GEO-ellie_head"]; h = hd.evaluated_get(dg); bv = BVHTree.FromObject(hd, dg); mw, rr = h.matrix_world, random.Random(4)
    fm = plain("freckle", lin(176, 88, 52), .6); fm.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .62
    for s in (-1, 1):
        for _ in range(11):
            hit, no, *_r = bv.ray_cast(mw.inverted() @ (c + Vector((s * rr.uniform(.030, .088), -.5, rr.uniform(-.050, -.018)))), mw.to_3x3().inverted() @ Vector((0, 1, 0)))
            if hit is None: continue
            o = mesh_ob("freckle", fm); b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=12, v_segments=8, radius=1); b.to_mesh(o.data); b.free(); r = rr.uniform(.0014, .0025)
            o.matrix_world = Matrix.Translation(mw @ hit) @ no.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((r, r * .85, .0003, 1)); HEADS.append(o)
    for o in HEADS: hang(o, "FK-Head")
    # hoodie: a soft hood lying round the neck, two cords and a zip
    cloth, cord, zipm = plain("hood", lin(30, 122, 78), .85, .5, 260), plain("cord", lin(236, 230, 214), .7), plain("zip", lin(196, 200, 204), .3)
    ring = []
    for i in range(25):
        a = math.radians(-78 + 336 * i / 24); front = max(0, -math.sin(a)); back = max(0, math.sin(a))
        ring.append((.066 * math.cos(a) * (1 + .10 * back), -.004 + (.050 if a > 0 and math.sin(a) > 0 else .058) * math.sin(a) + .012 * back, .962 - .030 * front + .010 * back, (.75 + .55 * back) * (.62 if i in (0, 24) else 1)))
    t = tube("t", ring, .021, cloth, 12); view(); hood = D.objects.new("hood", D.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()))); D.objects.remove(t); sc.collection.objects.link(hood); hood.data.shade_smooth(); BODIES.append(hood)
    t = D.textures.new("folds", "CLOUDS"); t.noise_scale = .045; q = hood.modifiers.new("d", "DISPLACE"); q.texture = t; q.strength = .010; q.texture_coords = "GLOBAL"
    for s in (-1, 1):
        BODIES.append(tube("cord", [(s * .017, -.071, .936), (s * .020, -.080, .925), (s * .022, -.079, .900), (s * .021, -.077, .872), (s * .023, -.077, .846)], .0026, cord, 4))
        BODIES.append(tube("tip", [(s * .0231, -.077, .848), (s * .0233, -.077, .840), (s * .0235, -.077, .832)], .0036, zipm, 4))
    for o in BODIES: hang(o, "FK-Chest")

# ---------- camera, light, pictures ----------
def studio():
    c = Vector((0, 0, 1.105))
    def area(p, s, e, col):
        l = D.lights.new("a", "AREA"); l.size, l.energy, l.color = s, e, col; o = D.objects.new("a", l); sc.collection.objects.link(o); o.location = c + Vector(p); o.rotation_euler = (c - o.location).to_track_quat("-Z", "Y").to_euler()
    area((-1.7, -1.3, .9), 1.1, 58, (1, .95, .88)); area((1.7, -1.6, .1), 1.8, 13, (1, .86, .74)); area((-.9, 1.5, 1.3), .8, 16, (1, .92, .8)); area((1.2, 1.4, .8), .8, 8, (1, .8, .6))
    w = D.worlds.new("w"); sc.world = w; w.use_nodes = True; b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (.36, .37, .31, 1); b.inputs[1].default_value = .55
    cam = D.objects.new("C", D.cameras.new("C")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"; cam.rotation_euler = (math.radians(90), 0, 0)
    r = sc.render; r.engine = "CYCLES"; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; r.film_transparent = True; r.use_persistent_data = True; r.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.cycles.seed = 1
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices(); [setattr(d, "use", d.type == "OPTIX") for d in p.devices]; sc.cycles.device = "GPU"
    r.use_compositing = r.use_sequencer = False; i = r.image_settings; i.media_type = "IMAGE"; i.file_format, i.color_mode = "PNG", "RGBA"
def shot(name, box, res=RES, hair=3):
    x0, x1, z0, z1 = box; cam = sc.camera; cam.location = ((x0 + x1) / 2, -4, (z0 + z1) / 2); cam.data.ortho_scale = max(x1 - x0, z1 - z0)
    sc.render.resolution_x, sc.render.resolution_y = (round((b - a) * res * SCALE) for a, b in ((x0, x1), (z0, z1))); quality(hair); t = time.time()
    sc.render.filepath = os.path.join(OUT, f"rig_zoe_{name}.png"); bpy.ops.render.render(write_still=True); quality(0); print("DONE", name, round(time.time() - t, 1), "s", flush=True)
HELPERS = {o.name for o in D.objects if not o.visible_camera}             # guides of the hair, never seen
def is_head(o): return o in HEADS or any(k in o.name for k in ("ellie_head", "ellie_hair", "ellie_eye", "ellie_teeth", "ellie_tongue"))
def show(part):
    """head: everything of the head, also what the clothes hide | body: the clothes and arms, cut out where the neck stands in front of them"""
    for o in sc.objects:
        if o.type not in ("MESH", "CURVE") or o.hide_render or o.name in HELPERS: continue
        h = is_head(o); neck = o.name == "GEO-ellie_head"
        o.visible_camera = part == "all" or h == (part == "head") or neck; o.is_holdout = part == "body" and neck

# mood: (eyes, mouth at rest, smiling while talking)
MOODS = {"happy": (("eyemask_content",), ("mouth_smileclosed2",), True), "nervous": (("eyemask_concerned",), ("mouth_squeeze*.35",), False),
         "shock": (("eyemask_scared",), ("Mouth_Aa*.6",), False), "sad": (("eyemask_concerned",), ("mouth_squeeze*.25",), False),
         "angry": (("eyemask_angry",), ("mouth_squeeze*.6",), False), "smug": (("eyemask_relaxed",), ("mouth_smileclosed2",), True)}
SAY = {"a1": ("mouth_Eh*.45",), "a2": ("Mouth_Aa*.55",), "a3": ("Mouth_Aa",), "e1": ("mouth_Ee*.5",), "e2": ("mouth_Ee",), "o1": ("mouth_Uu",), "o2": ("mouth_Oo",)}
SMILE = {"a1": ("mouth_smileclosed2", "mouth_smileopen*.35"), "a2": ("mouth_smileclosed2", "mouth_smileopen*.7"), "a3": ("Mouth_Aa", "mouth_smileopen*.85"),
         "e1": ("mouth_smileclosed2", "mouth_Ee*.45"), "e2": ("mouth_Ee", "mouth_smileopen*.35"), "o1": ("mouth_Uu",), "o2": ("mouth_Oo", "Mouth_Aa*.3")}
SEE = {"l2": (-.16, 0), "l1": (-.08, 0), "r1": (.08, 0), "r2": (.16, 0), "half": (0, .55), "shut": (0, 1)}      # gaze, how far closed
def look_of(mood, yaw, say=None, see=None):
    e, m, smile = MOODS[mood]; g, lid = SEE.get(see, (0, 0)); rest(); face((*e, *((f"eyemask_closed*{lid}",) if lid else ()), *((SMILE if smile else SAY)[say] if say in SAY else m)), yaw, g)
dress(); act("face_default"); view(); extras(); studio()
BASE.update({b.name: b.matrix_basis.copy() for b in PB})
os.makedirs(OUT, exist_ok=True)
for job in JOBS:
    kind, *a = job.split(":"); rest()
    if kind == "face": pose("idle"); face(a[0].split("+"), *(float(v) for v in a[1:])); show("all"); shot("face_" + a[0].replace("*", "x"), (-.27, .27, .78, 1.40))
    if kind == "body": pose(a[0]); show("body"); shot("body_" + a[0], BODY)
    if kind == "try": look_of(a[0], float(a[1]), a[2], a[3]); pose("idle"); show("all"); shot("try_" + "_".join(a), (-.27, .27, .78, 1.40))
    if kind in ("head", "mouths"):                                            # yaw as the engine counts it: minus = facing the right of the picture
        mood, yaw = a[0], -int(a[1]); n = f"{mood}_{a[1]}"; show("head")
        if kind == "head": look_of(mood, yaw); pose("idle"); shot(f"head_{n}", HEAD)
        for q in SAY: look_of(mood, yaw, say=q); pose("idle"); shot(f"mouth_{n}_{q}", MOUTH)
        for q in SEE if kind == "head" else (): look_of(mood, yaw, see=q); pose("idle"); shot(f"eyes_{n}_{q}", EYES)
    if kind == "swing":                                           # smaller, and without strands: only their shadow would show; swing:POSE[:percent,percent]
        show("body")
        for q in (int(v) for v in a[1].split(",")) if a[1:] else REACH: rest(); pose(a[0], q / 100); shot(f"body_{a[0]}_{q:03d}", BODY, 1600, 0)
    if kind == "full": pose(a[0]); show("all"); shot("full_" + a[0], (-.62, .62, -.03, 1.40))
