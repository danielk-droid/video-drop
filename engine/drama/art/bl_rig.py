"""Characters built on Blender Studio's free rigs (CC-BY), rendered once into parts the "3d" look animates.
blender -b --disable-autoexec ellie.blend -P bl_rig.py -- OUT job...      (env SCALE=.4 for a quick look)
jobs: body:POSE | head:MOOD:YAW (base picture, eyes and mouths) | face:ACTION+ACTION... (one preview) | hood
Writes OUT/rig_zoe_*.png; pack_rig.py turns them into webp. World is metres; 1 engine unit = 1/U metres."""
import bpy, bmesh, json, math, os, random, sys, time
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
OUT, *JOBS = sys.argv[sys.argv.index("--") + 1:]
WHO = os.environ.get("WHO", "zoe")
# the look of each character. hair: 0 ponytail, 1 cut | strands: real strands or smooth sculpted hair | keep: pieces of the film's costume that stay | own: things made below
CAST = {
    "zoe": dict(hair=1, strands=True, col=((132, 30, 13), (182, 52, 22)), brows=(142, 48, 20), cloth=(30, 122, 78), pants=(58, 78, 122), iris=((38, 104, 58), (126, 190, 96)), own=("headphones", "freckles", "hood"), pockets=False),
    "brianna": dict(hair=0, strands=True, col=((186, 128, 52), (232, 186, 104)), brows=(150, 104, 50), cloth=(226, 74, 138), inside=(250, 226, 236), pants=(236, 230, 224), iris=((32, 84, 150), (120, 186, 236)),
                    keep=("jacket_pin", "jacket_buttons", "scrunchy", "earrings", "handkerchief"), scarf=(250, 244, 240), tie=(120, 214, 255), rings=(250, 214, 120)),
    "lily": dict(hair=1, strands=False, col=((30, 20, 18), (58, 38, 30)), brows=(36, 24, 20), cloth=(250, 192, 24), rain=True, pants=(64, 92, 142), iris=((62, 34, 18), (140, 86, 46)), skin=(.62, .47, .38), own=("hood", "clips"), pockets=False),
}
CAST["lee"] = dict(cloth=(52, 104, 168), pants=(58, 62, 80), hair=(176, 176, 182), brows=(140, 140, 146), skin=(1.08, .98, .92), lift=.80, shape={"nose": (1.06, 1.05, 1), "jaw": (.95, 1, 1.04)}, shoes=(70, 52, 42), own=("glasses", "mustache", "bandana", "workshirt"), bun=False, sleeves=True, scarf=(206, 40, 48), frame=(40, 36, 40))
CAST["hale"] = dict(cloth=(112, 62, 160), pants=(48, 46, 66), hair=(40, 28, 26), brows=(34, 24, 22), skin=(.72, .66, .66), shoes=(40, 34, 44), own=("glasses", "hoops"), sleeves=True, scarf=(244, 190, 70), frame=(170, 40, 70), iris=(1.6, .75, .35))

CAST.update({
    "maya": dict(hair=0, strands=False, col=((70, 38, 22), (104, 60, 34)), brows=(62, 36, 24), cloth=(62, 104, 176), inside=(150, 180, 222), pants=(238, 222, 196), iris=((66, 38, 18), (150, 98, 50)), skin=(.86, .76, .70), keep=("jacket_buttons", "scrunchy", "handkerchief"), scarf=(255, 204, 60), tie=(255, 204, 60)),
    "chloe": dict(hair=1, strands=True, kink=0, col=((196, 140, 66), (240, 202, 124)), brows=(160, 116, 60), cloth=(142, 92, 214), pants=(250, 214, 226), iris=((34, 96, 140), (120, 200, 226)), own=("freckles", "hood", "bow"), petal=(255, 96, 160), pockets=False),
    "mom": dict(cloth=(30, 142, 128), pants=(66, 62, 84), hair=(74, 36, 24), brows=(62, 34, 24), skin=(1.08, .95, .86), lift=.62, sat=.9, shoes=(150, 84, 60), own=("hoops",), sleeves=True, scarf=(250, 128, 106), tail=True),
    "dad": dict(cloth=(96, 128, 92), pants=(108, 92, 74), hair=(72, 48, 34), brows=(62, 42, 30), skin=(1.12, .95, .83), lift=.46, sat=1.0, shape={"nose": (.86, .95, .92), "jaw": (.94, 1, 1), "ear": .82}, shoes=(96, 62, 40), own=("glasses", "workshirt"), bun=False, sleeves=True, frame=(92, 58, 34)),
    "grandma": dict(cloth=(168, 108, 190), pants=(92, 84, 116), hair=(214, 214, 222), brows=(176, 172, 176), skin=(1.10, .98, .92), lift=.48, sat=.8, shoes=(120, 80, 110), own=("glasses", "hoops"), sleeves=True, scarf=(250, 236, 226), frame=(60, 120, 170), tail=True),
    "banker": dict(cloth=(38, 52, 92), pants=(34, 44, 78), hair=(44, 38, 40), brows=(38, 32, 32), skin=(1.05, .92, .82), lift=.66, sat=.95, shape={"nose": (.90, 1, 1), "jaw": (1.03, 1, .97), "ear": .80}, shoes=(30, 26, 28), own=("bandana", "necktie", "workshirt"), bun=False, sleeves=True, scarf=(244, 244, 246)),
    "rick": dict(cloth=(236, 112, 30), pants=(60, 62, 74), hair=(222, 170, 84), brows=(170, 122, 60), skin=(1.10, .94, .84), lift=.50, sat=.9, shape={"nose": (.80, .92, .92), "jaw": (1.05, 1, 1.03), "ear": .88}, shoes=(236, 232, 224), sleeves=False)})
BOX = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "rigs.json"))); BASEOF = BOX["who"][WHO]; BOX = BOX[BASEOF]; BASEOF = BASEOF.split("_")[0]
ME = dict(dict(keep=(), own=(), skin=None, rain=False, pockets=True, sleeves=False), **CAST[WHO])
SCALE, SPP = float(os.environ.get("SCALE", 1)), int(os.environ.get("SPP", 64))
RES = 2000                                                       # picture pixels per metre at SCALE=1
sc, D = bpy.context.scene, bpy.data; rig = D.objects[{"ellie": "RIG-Ellie", "snow": "RIG-Snow", "rain": "RIG-rain"}[BASEOF]]; PB = rig.pose.bones
HEAD, BODY, EYES, MOUTH = (BOX[k] for k in ("HEAD", "BODY", "EYES", "MOUTH")); MID = BOX["mid"]
PROPS = PB[{"ellie": "Properties_Character_Ellie", "snow": "Properties_Character_Snow", "rain": "Properties_Character_Rain"}[BASEOF]]
for b in PB: b.select = False                                    # a ready-made pose only moves selected bones, or all of them when none is
def lin(r, g, b): return tuple((c / 255) ** 2.2 for c in (r, g, b)) + (1,)
def view(): bpy.context.view_layer.update()

def quality(q):
    """0 while posing (every step would recompute the hair), 3 for the picture"""
    PROPS["Quality"] = q; rig.update_tag(); bpy.context.view_layer.update()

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
    for f in j.polygons if not ME["pockets"] else ():             # the two chest pockets are loose pieces of 132 points
        if size[root(f.vertices[0])] == 132: f.material_index = len(j.materials) - 1
    P = PROPS; P["Hairstyle"] = ME["hair"]; P["Particle Hair"] = 0; quality(0)
    nt = D.materials["ellie.hair_particles"].node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
    O, B, I, R = N("ShaderNodeOutputMaterial"), N("ShaderNodeBsdfHairPrincipled"), N("ShaderNodeHairInfo"), N("ShaderNodeValToRGB"); B.parametrization = "COLOR"
    R.color_ramp.elements[0].color, R.color_ramp.elements[1].color = (lin(*c) for c in ME["col"]); B.inputs["Roughness"].default_value = .38; B.inputs["Radial Roughness"].default_value = .45
    L(I.outputs["Random"], R.inputs[0]); L(R.outputs[0], B.inputs["Color"]); L(B.outputs[0], O.inputs[0])
    for n in ("ellie.hair", "ellie.hair_mesh", "ellie.head_hair"): plain(n, lin(*ME["col"][0]), .55 if ME["strands"] else .34)
    plain("ellie.eyebrows", lin(*ME["brows"]), .6); cloth = lin(*ME["cloth"])
    for n in ("ellie.denim", "ellie.denim_inside"): plain(n, lin(*ME["inside"]) if "inside" in n and "inside" in ME else cloth, *((.28, 0) if ME["rain"] else (.85, .5, 260)))
    plain("ellie.shorts", lin(*ME["pants"]), .8, .2, 420)
    for k, n in (("scarf", "ellie.handkerchief"), ("tie", "ellie.scrunchie"), ("rings", "ellie.earrings")):
        if k in ME: plain(n, lin(*ME[k]), .7 if k == "scarf" else .35)
    if ME["skin"]:                                                # darker or warmer skin: multiplies the painted one
        for nt in (D.materials["ellie.skin"].node_tree, D.node_groups["SH-ellie.head"]):
            for i in [n.inputs["Base Color"] for n in nt.nodes if "Base Color" in n.inputs]:
                m = nt.nodes.new("ShaderNodeMix"); m.data_type, m.blend_type = "RGBA", "MULTIPLY"; m.inputs[0].default_value = 1; m.inputs[7].default_value = (*ME["skin"], 1)
                if i.links: nt.links.new(i.links[0].from_socket, m.inputs[6])
                else: m.inputs[6].default_value = i.default_value
                nt.links.new(m.outputs[2], i)
    e = D.materials["ellie.eyes_pupils"].node_tree.nodes["ColorRamp.004"].color_ramp.elements; e[1].color, e[2].color = (lin(*c) for c in ME["iris"])
    off = [k for k in ("jacket_pin", "jacket_buttons", "fannypack", "watch", "scrunchy", "earrings", "face_line", "handkerchief") if k not in ME["keep"]]
    style = "ellie_hair_cut" if ME["hair"] else "ellie_hair"
    def open_up(c):                                               # the smooth hair sits in a switched-off collection
        for k in c.children:
            if "hair" in k.name: k.exclude = k.hide_viewport = k.collection.hide_render = k.collection.hide_viewport = False
            open_up(k)
    open_up(bpy.context.view_layer.layer_collection)
    for o in D.objects:
        if o.name.startswith("GEO-ellie_hair"):                   # one of the four hair sets (cut or tail, strands or smooth)
            mine = o.name[4:].split(".")[0] == style; on = mine and (o.name == "GEO-" + style if not ME["strands"] else ".scalp" in o.name or "groom" in o.name)
            for p in ("hide_render", "hide_viewport"):
                o.driver_remove(p); setattr(o, p, not on)
        if o.type in ("LIGHT", "ARMATURE") or o.name.startswith("WGT") or any(k in o.name for k in off):
            if o.animation_data: o.driver_remove("hide_render")
            o.hide_render = True
        for q in o.particle_systems:                              # finer and denser than the film's hair
            t = q.settings; t.radius_scale *= .35; t.tip_radius = 0; t.roughness_endpoint *= .5
            if "kink" in ME: t.kink = "NO"
            if t.child_type != "NONE": t.rendered_child_count *= 4

def tint(nt, mul, sat=1.0, name="Base Color", lift=1.0):
    """multiply what is painted on a surface (sat 0: grey first; lift < 1 brightens dark paint more than light paint)"""
    for i in [n.inputs[name] for n in nt.nodes if name in n.inputs]:
        m = nt.nodes.new("ShaderNodeMix"); m.data_type, m.blend_type = "RGBA", "MULTIPLY"; m.inputs[0].default_value = 1; m.inputs[7].default_value = (*mul, 1); h = nt.nodes.new("ShaderNodeHueSaturation"); h.inputs["Saturation"].default_value = sat; m.name = "tint"
        if i.links: nt.links.new(i.links[0].from_socket, h.inputs["Color"])
        else: h.inputs["Color"].default_value = i.default_value
        g = nt.nodes.new("ShaderNodeGamma"); g.inputs[1].default_value = lift; nt.links.new(h.outputs[0], g.inputs[0]); nt.links.new(g.outputs[0], m.inputs[6]); nt.links.new(m.outputs[2], i)
def islands(me):
    par = list(range(len(me.vertices)))
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for e in me.edges: par[root(e.vertices[0])] = root(e.vertices[1])
    return [root(i) for i in par]
def dress_adult():
    n = BASEOF; cloth = lin(*ME["cloth"]); M = lambda k: D.materials.get(f"{'MAT-' if n == 'rain' else ''}{n}.{k}")
    for k in ("skin", "skin_darker", "skin_lower_lip", "skin_upper_lip", "body", "hands"):
        if M(k) and ME["skin"]: tint(M(k).node_tree, ME["skin"], ME.get("sat", 1), lift=ME.get("lift", 1))
    for k, c in (("hair", ME["hair"]), ("pants", ME["pants"]), ("jeans", ME["pants"]), ("shoe", ME["shoes"]), ("shoes", ME["shoes"])):
        if M(k): plain(M(k).name, lin(*c), .4 if k == "hair" else .7, 0 if "sho" in k or k == "hair" else .3, None if "sho" in k or k == "hair" else 420)
    if M("eyebrows"): plain(M("eyebrows").name, lin(*ME["brows"]), .6)
    for k in ("shirt", "top"):
        if M(k): plain(M(k).name, cloth, .85, .4, 260)
    if M("scarf"): plain(M("scarf").name, lin(*ME["scarf"]), .45, .2)
    if "iris" in ME and M("eyes"):
        tint(nt := M("eyes").node_tree, ME["iris"], .15)          # only the coloured part, not the white
        for m in [m for m in nt.nodes if m.name.startswith("tint")]:
            q = nt.nodes.new("ShaderNodeSeparateColor"); q.mode = "HSV"; h = m.inputs[6].links[0].from_node.inputs[0].links[0].from_node; src = h.inputs["Color"]
            if not src.links: continue
            k = nt.nodes.new("ShaderNodeMix"); k.data_type = "RGBA"; to = m.outputs[2].links[0].to_socket; g = nt.nodes.new("ShaderNodeMath"); g.operation = "MULTIPLY"; g.inputs[1].default_value = 4; g.use_clamp = True
            nt.links.new(src.links[0].from_socket, q.inputs[0]); nt.links.new(q.outputs[1], g.inputs[0]); nt.links.new(g.outputs[0], k.inputs[0]); nt.links.new(src.links[0].from_socket, k.inputs[6]); nt.links.new(m.outputs[2], k.inputs[7]); nt.links.new(k.outputs[2], to)

    if ME["sleeves"]:                                             # long sleeves: the arms get cloth and puff up a little
        o = D.objects[f"GEO-{n}-body"]; me = o.data; me.materials.append(plain("sleeve", cloth, .85, .4, 260)); mw = o.matrix_world; w = {"snow": .635, "rain": .50}[n]; g = o.vertex_groups.new(name="sleeve")
        cloth_at = lambda p: abs(p.x) < w and p.z > .6 and (abs(p.x) > .20 if n == "snow" else p.z < 1.272 or abs(p.x) > .066); inn = {v.index for v in me.vertices if cloth_at(mw @ v.co)}
        for f in me.polygons:
            if all(v in inn for v in f.vertices): f.material_index = len(me.materials) - 1; g.add([v for v in f.vertices if n == "snow" or abs((mw @ me.vertices[v].co).x) > .105], 1, "REPLACE")
        q = o.modifiers.new("puff", "DISPLACE"); q.vertex_group = "sleeve"; q.strength = .009; q.mid_level = 0
    for o in D.objects:
        if o.type in ("LIGHT", "ARMATURE") or o.name.startswith("WGT") or o.name in ("GEO-rain-hair_ponytail", "GEO-rain-hairband") and not ME.get("tail"):
            if o.animation_data: o.driver_remove("hide_render")
            o.hide_render = True
    if not ME.get("bun", True):                                   # without the knot on top of the head
        o = D.objects["GEO-snow-hair_base"]; me = o.data; isl = islands(me); lo = {}
        for v in me.vertices: z = (o.matrix_world @ v.co).z; a, b, c = lo.get(isl[v.index], (9, 0, 0)); lo[isl[v.index]] = (min(a, z), max(b, z), c + 1)
        print("DONE hair pieces", sorted((round(a, 2), round(b, 2), c) for a, b, c in lo.values())); bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i, k in enumerate(isl) if lo[k][1] > 1.815], context="VERTS"); bm.to_mesh(me); bm.free()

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
        "shock": ((.50, -.05, -1), (.22, -.55, 1), (.12, -.15, 1), 0, "hand_spread"),
        "hips": ((.80, .22, -.62), (-.62, -.30, -.52), (-.62, -.42, -.42), 0, "hand_fist"),
        "crossed": ((.30, -.22, -1), (-.90, -.52, .16), (-1, -.02, .16), 0, "hand_relax"),
        "point": ((.34, .02, -1), (.12, -.22, -1), (.05, -.25, -1), 0, "hand_point"), "phone": ((.34, .02, -1), (.12, -.22, -1), (.05, -.25, -1), 0, "hand_relax"), "card": ((.34, .02, -1), (.12, -.22, -1), (.05, -.25, -1), 0, "hand_relax")}
# the right arm, where it does something else than the left (same way of writing: x away from the body)
RIGHT = {"crossed": ((.30, -.30, -1), (-.84, -.66, -.06), (-1, -.10, -.02), 0), "point": ((.62, -.42, -.66), (.52, -.84, .22), (.50, -.86, .20), 0),
         "phone": ((.36, -.10, -1), (.06, -.82, .62), (-.02, -.50, .90), 60), "card": ((.36, -.10, -1), (.06, -.82, .62), (-.02, -.50, .90), 60)}
REACH = (50, 60, 70, 78, 85, *range(90, 109, 2))                  # how far the arms are raised, in percent: coarse for the quick swing, fine for the slow beat
CURL = {"hand_relax": (14, 22), "hands_relax2": (8, 16), "hand_spread": (-4, 3), "hand_fist": (62, 80), "hand_point": (62, 80)}
def keyed(name):
    """the bones a ready-made pose moves"""
    return {f.data_path.split('"')[1] for l in D.actions[name].layers for t in l.strips for c in t.channelbags for f in c.fcurves if '"' in f.data_path}
SNOW_HANDS = {"hand_relax": "Hand Relaxed", "hands_relax2": "Hand Relaxed", "hand_spread": "Hand Spread", "hand_fist": "Hand Fist", "hand_point": "Hand Point"}
def fingers(hand):
    if BASEOF == "ellie":
        act("hand_fist" if hand == "hand_point" else hand)
        if hand == "hand_point":
            for b in PB:
                if b.name.startswith("FK-Finger_Index") and b.name.endswith(".L") and b.name in BASE: b.matrix_basis = BASE[b.name]
        return
    if BASEOF == "snow": return act(SNOW_HANDS[hand])
    a, b = CURL[hand]
    for i, f in enumerate(("Index", "Middle", "Ring", "Pinky")):
        if hand == "hand_point" and f == "Index": continue
        for k in (1, 2, 3): PB[f"FK-{f}{k}.L"].rotation_mode = "XYZ"; PB[f"FK-{f}{k}.L"].rotation_euler = (math.radians((a if k == 1 else b) * (1 + .15 * i)), 0, 0)
LIMB = ("UpperArm", "Forearm", "Wrist") if BASEOF != "rain" else ("Upperarm", "Forearm", "Hand")
def pose(name, reach=1.0):
    U_, F_, H_, roll, hand = ARMS[name]
    if reach != 1: U_, F_, H_ = (tuple(Vector(i).normalized().lerp(Vector(v).normalized(), reach)) for i, v in zip(ARMS["idle"][:3], ARMS[name][:3]))
    for q, side in (("L", "left"), ("R", "right")):
        if BASEOF == "ellie": PB[f"PRP-UpperArm.{q}"][f"ik_{side}_arm"] = 0.0
        elif BASEOF == "snow": PB["Properties"][f"ik_{side}_arm"] = 0.0
        else: PB["Properties_IKFK"][f"ik_arm_{side}"] = PB["Properties_IKFK"][f"ik_fingers_{side}"] = 0.0
    rig.update_tag(); view(); fingers(hand)
    if BASEOF == "rain" and CURL[hand][0] > 50:
        for k, v in ((1, 14), (2, 34), (3, 38)): PB[f"FK-Thumb{k}.L"].rotation_mode = "XYZ"; PB[f"FK-Thumb{k}.L"].rotation_euler = (math.radians(v), 0, 0)
    hands = keyed(SNOW_HANDS[hand]) if BASEOF == "snow" else ()
    if name == "point": print("DONE bones", sorted(hands)[:60])
    for b in PB:                                                  # the ready-made hands only pose the left one: mirror it
        if b.name.endswith(".L") and (any(k in b.name for k in ("Finger", "Thumb", "Index", "Middle", "Ring", "Pinky")) and "FK-" in b.name or b.name == "ACT-Hand_Splay.L" or b.name in hands) and b.name[:-2] + ".R" in PB:
            r = PB[b.name[:-2] + ".R"]; m = b.matrix_basis.copy(); l, ro, sc_ = m.decompose(); ro.y, ro.z = -ro.y, -ro.z; l.x = -l.x; r.matrix_basis = Matrix.LocRotScale(l, ro, sc_)
    if hand == "hand_point":                                      # only the right hand points
        for b in PB:
            if b.name.endswith(".L") and b.name in BASE and (any(k in b.name for k in ("Finger", "Thumb", "Index", "Middle", "Ring", "Pinky", "Splay")) or b.name in hands): b.matrix_basis = BASE[b.name]
        fingers("hand_relax")
    view()
    for s, q in ((1, "L"), (-1, "R")):
        f = lambda v: (v[0] * s, v[1], v[2])
        if q == "R" and name in RIGHT and reach == 1: U_, F_, H_, roll = RIGHT[name]
        aim(f"FK-{LIMB[0]}.{q}", f(U_)); aim(f"FK-{LIMB[1]}.{q}", f(F_)); aim(f"FK-{LIMB[2]}.{q}", f(H_), roll * s)
HELD = []
def held(name):
    """a phone or a birthday card in the right hand"""
    for o in HELD: D.objects.remove(o)
    HELD.clear()
    if name not in ("phone", "card"): return
    b = PB[f"FK-{LIMB[2]}.R"]; y = b.matrix.to_3x3().col[1].normalized(); p = b.matrix.to_translation() + y * .085 + Vector((0, -.042, .02)); w, h = ((.036, .072) if name == "phone" else (.055, .075))
    o = mesh_ob("held", plain("held", lin(28, 30, 40) if name == "phone" else lin(255, 246, 232), .25 if name == "phone" else .8)); m = bmesh.new(); bmesh.ops.create_cube(m, size=2); m.to_mesh(o.data); m.free(); q = o.modifiers.new("b", "BEVEL"); q.width = .12; q.segments = 4
    o.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(math.radians(-14), 4, "X") @ Matrix.Diagonal((w, .005, h, 1)); HELD.append(o)
BASE = {}
def rest():
    for b in PB:
        if b.name in BASE: b.matrix_basis = BASE[b.name]
    view()
def face(acts, yaw=0, look=0.0, lookz=0.0):
    for a in acts:
        n, _, f = a.partition("*"); f = float(f or 1)
        if n in RAIN: FACE_RAIN(n, f)
        else: act(n, f)
    view()
    if yaw: about(PB["FK-Head"], Matrix.Rotation(math.radians(yaw), 3, "Z"))
    # the eye targets stay put when the head turns, so they are moved along with it
    if BASEOF != "ellie":
        b = PB["TGT-Eyes"]; b.matrix = Matrix.Translation(Vector((look + .75 * math.sin(math.radians(yaw)), 0, lookz))) @ b.matrix; return view()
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
def shape():
    """a face of one's own: scale the nose, the lower face and the ears by moving the points of the head (and what must follow)"""
    q = ME.get("shape", {}); c = {"nose": (Vector((0, -.150, 1.585)), .040), "jaw": (Vector((0, -.06, 1.47)), .11)}
    for o in D.objects:
        if not q or o.type != "MESH" or not o.name.startswith("GEO-snow") or not any(k in o.name for k in ("head", "gums", "teeth", "tongue")): continue
        mw, mi = o.matrix_world, o.matrix_world.inverted(); old = [mw @ v.co for v in o.data.vertices]; new = [p.copy() for p in old]
        for k, (m, r) in c.items():
            if k in q:
                for p in new: d = max(0, 1 - ((p - m).length / (r * 1.6)) ** 2) ** 2; p += Vector((p - m)[i] * (q[k][i] - 1) * d for i in range(3))
        if "ear" in q:
            for p in new:
                if abs(p.x) > .098 and p.z > 1.51: s_ = 1 if p.x > 0 else -1; m = Vector((s_ * .098, .0, 1.60)); d = min(1, (abs(p.x) - .098) / .012); p += (p - m) * (q["ear"] - 1) * d
        mv = [mi.to_3x3() @ (b_ - a_) for a_, b_ in zip(old, new)]
        for block in (o.data.shape_keys.key_blocks if o.data.shape_keys else [o.data.vertices and None]):
            pts = block.data if block else o.data.vertices
            for p, d in zip(pts, mv): p.co += d
HEADS, BODIES = [], []
def extras_adult():
    c = Vector((0, 0, MID + .02)); own = ME["own"]; f = {"snow": (.037, -.150, .034), "rain": (.047, -.150, .040)}[BASEOF]     # half eye distance, depth, size of a lens
    if "glasses" in own:
        fm = plain("frame", lin(*ME["frame"]), .3); z = {"snow": 1.622, "rain": 1.472}[BASEOF]
        for s in (-1, 1):
            HEADS.append(tube("rim", [(s * (f[0] + .004) + f[2] * math.cos(a) * 1.08, f[1] - .012 + .016 * abs(math.cos(a) * .5 + s * .5) ** 2 * (1 if s * math.cos(a) > 0 else 0), z + f[2] * .9 * math.sin(a)) for a in (i / 24 * 2 * math.pi for i in range(27))], .0032, fm, 5))
            HEADS.append(tube("arm", [(s * (f[0] + f[2] * 1.1), f[1] + .006, z + .008), (s * .115, -.10, z + .012), (s * .135, -.02, z + .012), (s * .137, .0, z)], .0028, fm, 5))
        HEADS.append(tube("bridge", [(-.010, f[1] - .012, z + .006), (0, f[1] - .017, z + .012), (.010, f[1] - .012, z + .006)], .0028, fm, 5))
    if "mustache" in own:
        hm = plain("stache", lin(*ME["hair"]), .55)
        for s in (-1, 1):
            for i in range(4): HEADS.append(tube("st", [(s * .001, -.183 - .001 * i, 1.571 - .003 * i, .8), (s * .018, -.183, 1.569 - .004 * i, 1.25), (s * .036, -.168, 1.556 - .003 * i, .9), (s * (.048 + .002 * i), -.150, 1.549 - .001 * i, .25)], .0062, hm, 6))
    if "hoops" in own:
        gm = plain("gold", lin(250, 206, 110), .22); gm.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = .9
        for s in (-1, 1): HEADS.append(tube("hoop", [(s * .121, -.008 + .022 * math.sin(a), 1.398 + .024 * math.cos(a)) for a in (i / 20 * 2 * math.pi for i in range(23))], .0032, gm, 5))
    if "bandana" in own:
        cm = plain("bandana", lin(*ME["scarf"]), .7, .3, 300); ring = []
        for i in range(29): a = math.radians(-90 + 360 * i / 28); ring.append((.092 * math.cos(a), -.012 + .078 * math.sin(a), 1.425 - .038 * max(0, -math.sin(a)) + .012 * max(0, math.sin(a)), 1))
        BODIES.append(tube("ban", ring, .019, cm, 8)); own_tails = "necktie" not in own; BODIES.append(tube("knot", [(-.014, -.112, 1.378), (.014, -.112, 1.378)], .017, cm, 8))
        for s in (-1, 1) if own_tails else (): BODIES.append(tube("tail", [(s * .004, -.114, 1.374, .5), (s * .020, -.122, 1.350, 1.1), (s * .032, -.124, 1.318, 1.0), (s * .038, -.122, 1.300, .15)], .015, cm, 6))
    if "necktie" in own:
        BODIES.append(tube("necktie", [(0, -.122, 1.372, .7), (0, -.137, 1.33, .8), (0, -.152, 1.25, 1.0), (0, -.150, 1.17, 1.25), (0, -.140, 1.10, 1.45), (0, -.134, 1.055, .1)], .014, plain("tie", lin(186, 40, 58), .45, .3), 6))
    if "workshirt" in own:                                        # buttons down the front, a chest pocket with a pen
        dg = bpy.context.evaluated_depsgraph_get(); sh = D.objects["GEO-snow-shirt"]; bv = BVHTree.FromObject(sh, dg); mi = sh.matrix_world.inverted(); bm_, pk = plain("button", lin(232, 228, 216), .4), plain("pocket", tuple(v * .72 for v in lin(*ME["cloth"])[:3]) + (1,), .85, .4, 260)
        on = lambda x, z: sh.matrix_world @ (bv.ray_cast(mi @ Vector((x, -.6, z)), mi.to_3x3() @ Vector((0, 1, 0)))[0] or Vector((0, -.1, 0)))
        for z in (1.255, 1.185, 1.115, 1.045, .975): p = on(0, z); BODIES.append(tube("button", [p + Vector((0, -.004, 0)), p + Vector((0, .002, 0))], .0085, bm_, 6))
        BODIES.append(tube("placket", [on(.016, z) + Vector((0, -.001, 0)) for z in (1.30 - .04 * i for i in range(10))], .0022, pk, 3))
        cs = [(.055, 1.235), (.055, 1.165), (.085, 1.150), (.115, 1.165), (.115, 1.235), (.055, 1.235)]; BODIES.append(tube("seam", [on(x + (x2 - x) * k / 6, z + (z2 - z) * k / 6) + Vector((0, -.001, 0)) for (x, z), (x2, z2) in zip(cs, cs[1:]) for k in range(6)] + [on(*cs[0])], .0028, pk, 3))
        BODIES.append(tube("pen", [on(.098, 1.20) + Vector((0, -.005, 0)), on(.098, 1.25) + Vector((0, -.006, 0))], .0038, plain("pen", lin(250, 205, 60), .3), 4))
    for o in HEADS: hang(o, "FK-Head")
    for o in BODIES: hang(o, "FK-Chest")
def extras():
    c = Vector((0, -.003, 1.105)); own = ME["own"]; yel, dark = plain("hp_yellow", lin(250, 205, 40), .3), plain("hp_dark", lin(34, 36, 44), .45)
    for s in (-1, 1) if "headphones" in own else ():
        for r, d, bev, mat, x in ((.043, .034, .012, yel, .166), (.040, .030, .010, dark, .144)):
            o = mesh_ob("hp", mat); b = bmesh.new(); bmesh.ops.create_cone(b, cap_ends=True, segments=64, radius1=r, radius2=r, depth=d); b.to_mesh(o.data); b.free()
            o.data.shade_smooth(); q = o.modifiers.new("b", "BEVEL"); q.width = bev; q.segments = 6; q.limit_method = "ANGLE"
            o.matrix_world = Matrix.Translation(c + Vector((s * x, 0, -.02))) @ Matrix.Rotation(math.radians(90), 4, "Y") @ Matrix.Diagonal((1.18, 1, 1, 1)); HEADS.append(o)
    if "headphones" in own: HEADS.append(tube("band", [c + Vector((.174 * math.cos(math.pi * i / 16), 0, -.02 + .235 * math.sin(math.pi * i / 16) ** .8)) for i in range(17)], .0085, yel, 6))
    dg = bpy.context.evaluated_depsgraph_get(); hd = D.objects["GEO-ellie_head"]; h = hd.evaluated_get(dg); bv = BVHTree.FromObject(hd, dg); mw, rr = h.matrix_world, random.Random(4)
    fm = plain("freckle", lin(176, 88, 52), .6); fm.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .62
    for s in (-1, 1) if "freckles" in own else ():
        for _ in range(11):
            hit, no, *_r = bv.ray_cast(mw.inverted() @ (c + Vector((s * rr.uniform(.030, .088), -.5, rr.uniform(-.050, -.018)))), mw.to_3x3().inverted() @ Vector((0, 1, 0)))
            if hit is None: continue
            o = mesh_ob("freckle", fm); b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=12, v_segments=8, radius=1); b.to_mesh(o.data); b.free(); r = rr.uniform(.0014, .0025)
            o.matrix_world = Matrix.Translation(mw @ hit) @ no.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((r, r * .85, .0003, 1)); HEADS.append(o)
    for s in (-1, 1) if "clips" in own else ():                   # a daisy in the hair on each side
        white, core = plain("petal", lin(*ME.get("petal", (250, 248, 240))), .4), plain("core", lin(255, 176, 30), .4)
        for i in range(7):
            a = i / 6 * 2 * math.pi; o = mesh_ob("clip", core if i == 6 else white); b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=20, v_segments=12, radius=1); b.to_mesh(o.data); b.free(); o.data.shade_smooth()
            r = 0 if i == 6 else .0125; o.matrix_world = Matrix.Translation(c + Vector((s * .118 + r * math.cos(a), -.118 - (.004 if i == 6 else 0), .098 + r * math.sin(a)))) @ Matrix.Diagonal((.0085, .005, .0085, 1)); HEADS.append(o)
    for x, z, a, w, h in ((-.036, 0, 18, .034, .026), (.036, 0, -18, .034, .026), (0, 0, 0, .013, .015)) if "bow" in own else ():
        o = mesh_ob("bow", plain("petal", lin(*ME["petal"]), .4, .3)); b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=32, v_segments=20, radius=1)
        for v in b.verts: v.co.z *= .45 + .55 * min(1, abs(v.co.x + (1 if x < 0 else -1 if x > 0 else 0)) / 1.1) if x else 1     # pinched at the knot
        b.to_mesh(o.data); b.free(); o.data.shade_smooth(); o.matrix_world = Matrix.Translation(c + Vector((-.085 + x, -.115, .155 + abs(x) * .25))) @ Matrix.Rotation(math.radians(a), 4, "Y") @ Matrix.Diagonal((w, .014, h, 1)); HEADS.append(o)
    for o in HEADS: hang(o, "FK-Head")
    if "hood" not in own: return
    # hoodie: a soft hood lying round the neck, two cords and a zip
    cloth, cord, zipm = plain("hood", lin(*ME["cloth"]), *((.28, 0) if ME["rain"] else (.85, .5, 260))), plain("cord", lin(236, 230, 214), .7), plain("zip", lin(196, 200, 204), .3)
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
    c = Vector((0, 0, MID))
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
    path = os.path.join(OUT, f"rig_{WHO}_{name}.png")
    if os.path.exists(path) and os.environ.get("SKIP"): return
    x0, x1, z0, z1 = box; cam = sc.camera; cam.location = ((x0 + x1) / 2, -4, (z0 + z1) / 2); cam.data.ortho_scale = max(x1 - x0, z1 - z0)
    sc.render.resolution_x, sc.render.resolution_y = (round((b - a) * res * SCALE) for a, b in ((x0, x1), (z0, z1))); quality(hair); t = time.time()
    sc.render.filepath = path; bpy.ops.render.render(write_still=True); quality(0); print("DONE", name, round(time.time() - t, 1), "s", flush=True)
HELPERS = {o.name for o in D.objects if not o.visible_camera}             # guides of the hair, never seen
def is_head(o):
    if BASEOF != "ellie": return o in HEADS or o.name.startswith("GEO") and any(k in o.name for k in ("head", "hair", "eye", "teeth", "gums", "tongue"))
    return o in HEADS or any(k in o.name for k in ("ellie_head", "ellie_hair", "ellie_eye", "ellie_teeth", "ellie_tongue", "scrunchy", "earrings"))
def show(part):
    """head: everything of the head, also what the clothes hide | body: the clothes and arms, cut out where the neck stands in front of them"""
    for o in sc.objects:
        if o.type not in ("MESH", "CURVE") or o.hide_render or o.name in HELPERS: continue
        h = is_head(o); neck = o.name in ("GEO-ellie_head", "GEO-snow-head", "GEO-rain-head")
        o.visible_camera = part == "all" or h == (part == "head") or neck; o.is_holdout = part == "body" and neck

# mood: (eyes, mouth at rest, smiling while talking)
MOODS = {"happy": (("eyemask_content",), ("mouth_smileclosed2",), True), "nervous": (("eyemask_concerned",), ("mouth_squeeze*.35",), False),
         "shock": (("eyemask_scared",), ("Mouth_Aa*.6",), False), "sad": (("eyemask_concerned",), ("mouth_squeeze*.25",), False),
         "angry": (("eyemask_angry",), ("mouth_squeeze*.6",), False), "smug": (("eyemask_relaxed",), ("mouth_smileclosed2",), True)}
SAY = {"a1": ("mouth_Eh*.45",), "a2": ("Mouth_Aa*.55",), "a3": ("Mouth_Aa",), "e1": ("mouth_Ee*.5",), "e2": ("mouth_Ee",), "o1": ("mouth_Uu",), "o2": ("mouth_Oo",)}
SMILE = {"a1": ("mouth_smileclosed2", "mouth_smileopen*.35"), "a2": ("mouth_smileclosed2", "mouth_smileopen*.7"), "a3": ("Mouth_Aa", "mouth_smileopen*.85"),
         "e1": ("mouth_smileclosed2", "mouth_Ee*.45"), "e2": ("mouth_Ee", "mouth_smileopen*.35"), "o1": ("mouth_Uu",), "o2": ("mouth_Oo", "Mouth_Aa*.3")}
SEE = {"l2": (-.16, 0), "l1": (-.08, 0), "r1": (.08, 0), "r2": (.16, 0), "half": (0, .4 if BASEOF == "rain" else .55), "shut": (0, 1)}      # gaze, how far closed
if BASEOF == "snow":
    MOODS = {"happy": (("Eyemask Relaxed*.25",), ("Mouth Compressed*.5", "smile"), True), "nervous": (("Eyemask Scared*.45",), ("Mouth Compressed*.6",), False), "shock": (("Eyemask Scared",), ("Mouth Oo*.7",), False),
             "sad": (("Eyemask Sad*.6",), ("Mouth Compressed*.4",), False), "angry": (("Eyemask Angry",), ("Mouth Compressed*.7",), False), "smug": (("Eyemask Cocky",), ("Mouth Compressed*.5", "smile*.8"), True)}
    SAY = {"a1": ("Mouth Openfrown*.35",), "a2": ("Mouth Openfrown*.65",), "a3": ("Mouth Openfrown",), "e1": ("Mouth Teethfrown*.4",), "e2": ("Mouth Teethsmile*.7",), "o1": ("Mouth Uu",), "o2": ("Mouth Oo",)}
    SMILE = {"a1": ("Mouth Opensmile*.4",), "a2": ("Mouth Opensmile*.7",), "a3": ("Mouth Opensmile",), "e1": ("Mouth Teethsmile*.7",), "e2": ("Mouth Teethsmile",), "o1": ("Mouth Uu",), "o2": ("Mouth Oo",)}
# this rig has no ready-made faces: how far its controls move (metres; left side, the right one is mirrored), jaw = degrees
RAIN = {"closed": {"ACT-Eyelid_Upper": (0, 0, -.030), "ACT-Eyelid_Lower": (0, 0, .004)}, "wide": {"ACT-Eyelid_Upper": (0, 0, .010), "ACT-Eyelid_Lower": (0, 0, -.004), "MSTR-Eyebrow": (0, 0, .012)},
        "soft": {"ACT-Eyelid_Upper": (0, 0, -.006), "ACT-Eyelid_Lower": (0, 0, .005), "MSTR-Eyebrow": (0, 0, .004)}, "worry": {"GRP-Eyebrow_4": (-.002, 0, .010), "GRP-Eyebrow_2": (0, 0, -.003)},
        "frown": {"MSTR-Eyebrow": (-.004, 0, -.008), "GRP-Eyebrow_4": (-.003, 0, -.005), "ACT-Eyelid_Upper": (0, 0, -.007), "ACT-Eyelid_Lower": (0, 0, .004)},
        "smile": {"ACT-Lips_Corner": (.010, 0, .010), "ACT-Cheek_Outer": (0, 0, .005)}, "down": {"ACT-Lips_Corner": (.002, 0, -.008)}, "tight": {"ACT-Lips_Corner": (.006, 0, 0)},
        "teeth": {"ACT-Lips_Corner": (.010, 0, .003), "MSTR-UpperLip": (0, 0, .005), "MSTR-LowerLip": (0, 0, -.006)}, "narrow": {"ACT-Lips_Corner": (-.014, -.004, 0)},
        "lips": {"MSTR-UpperLip": (0, 0, .004), "MSTR-LowerLip": (0, 0, -.004)}, "open": {"jaw": 17}}
def FACE_RAIN(n, f):
    for k, v in RAIN[n].items():
        if k == "jaw": about(PB["MSTR-Jaw"], Matrix.Rotation(math.radians(v * f), 3, "X")); continue
        for q, s in ((k, 1),) if k in PB else ((k + ".L", 1), (k + ".R", -1)) if k + ".L" in PB else (): PB[q].matrix = Matrix.Translation(Vector((v[0] * s, v[1], v[2])) * f) @ PB[q].matrix; view()
if BASEOF == "rain":
    MOODS = {"happy": (("soft",), ("smile*.7",), True), "nervous": (("wide*.5", "worry"), ("tight*.6",), False), "shock": (("wide",), ("open*.6", "narrow*.5"), False), "sad": (("soft*.6", "worry"), ("down*.7",), False),
             "angry": (("frown",), ("down*.6",), False), "smug": (("soft*1.2",), ("smile*.6",), True)}
    SAY = {"a1": ("open*.3", "lips*.4"), "a2": ("open*.65", "lips*.4"), "a3": ("open", "lips*.6"), "e1": ("open*.15", "teeth*.6"), "e2": ("open*.3", "teeth"), "o1": ("open*.2", "narrow", "lips*.5"), "o2": ("open*.6", "narrow")}
    SMILE = {**SAY, **{k: ("smile*.8",) + SAY[k] for k in ("a1", "a2", "a3", "e1", "e2")}}
CLOSED, NEUTRAL = {"ellie": ("eyemask_closed", "face_default"), "snow": ("Eyemask Closed", None), "rain": ("closed", None)}[BASEOF]
def look_of(mood, yaw, say=None, see=None):
    e, m, smile = MOODS[mood]; g, lid = SEE.get(see, (0, 0)); rest(); face((*e, *((f"{CLOSED}*{lid}",) if lid else ()), *((SMILE if smile else SAY)[say] if say in SAY else m)), yaw, g)
if BASEOF == "ellie": dress(); act("face_default"); view(); extras()
else: dress_adult(); view(); shape(); extras_adult()
studio()
if ME.get("tail"):                                            # the rig's ponytail stands straight out: let it hang in a soft curve
    for i, d in enumerate(((0, 1, -.25), (0, 1, -.85), (0, .55, -1), (0, .30, -1)), 1): aim(f"FK-Hair_Ponytail{i}", d)
BASE.update({b.name: b.matrix_basis.copy() for b in PB})
os.makedirs(OUT, exist_ok=True)
for job in JOBS:
    kind, *a = job.split(":"); rest()
    if kind == "face": pose("idle"); face(a[0].split("+"), *(float(v) for v in a[1:])); show("all"); shot("face_" + a[0].replace("*", "x"), (-.27, .27, HEAD[2] - .08, HEAD[3]))
    if kind == "body": pose(a[0]); held(a[0]); show("body"); shot("body_" + a[0], BODY)
    if kind == "try": look_of(a[0], float(a[1]), a[2], a[3]); pose("idle"); show("all"); shot("try_" + "_".join(a), (-.27, .27, HEAD[2] - .08, HEAD[3]))
    if kind in ("head", "mouths"):                                            # yaw as the engine counts it: minus = facing the right of the picture
        mood, yaw = a[0], -int(a[1]); n = f"{mood}_{a[1]}"; show("head")
        if kind == "head": look_of(mood, yaw); pose("idle"); shot(f"head_{n}", HEAD)
        for q in SAY: look_of(mood, yaw, say=q); pose("idle"); shot(f"mouth_{n}_{q}", MOUTH)
        for q in SEE if kind == "head" else (): look_of(mood, yaw, see=q); pose("idle"); shot(f"eyes_{n}_{q}", EYES)
    if kind == "swing":                                           # smaller, and without strands: only their shadow would show; swing:POSE[:percent,percent]
        show("body")
        for q in (int(v) for v in a[1].split(",")) if a[1:] else REACH: rest(); pose(a[0], q / 100); shot(f"body_{a[0]}_{q:03d}", BODY, 1600, 0)
    if kind == "full": pose(a[0]); held(a[0]); show("all"); shot("full_" + a[0], (*BODY[:3], HEAD[3]))
