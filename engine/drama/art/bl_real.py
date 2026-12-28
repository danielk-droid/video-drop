"""Hyper-real story sets from scanned CC0 furniture and materials (polyhaven.com), rendered once.
PH=folder with the downloaded files  blender -b --python-exit-code 1 -P bl_real.py -- OUTDIR [set ...]
Same camera, size and desk height as bl_sets.py, so SPOTS, cuts and characters fit unchanged."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Matrix, Vector
from bl_common import *

PH = os.environ.get("PH", "polyhaven")
M2U = 1.36                                        # metres to story units (a grown-up is about 2.3 units)
C = {}
_box = box
def box(loc, size, m=None, bevel=.02, rot=(0, 0, 0), seg=3):
    ob = _box(loc, size, m, bevel, rot, seg)
    if not bevel:                                                         # sharp boxes need flat faces, or box projection smears
        for p in ob.data.polygons: p.use_smooth = False
    return ob

def scan(name, size, tint=(1, 1, 1), rough=1.0, bump=1.0, coat=0.0, sat=1.0, turn=0.0, val=1.0, even=0.0):
    """scanned material laid on by box projection; size = units covered by one picture, tint multiplies the colour"""
    key = (name, size, tint, rough, bump, coat, sat, turn, val, even)
    if key in C: return C[key]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new
    b = nt.nodes["Principled BSDF"]; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .12
    geo, mp = N("ShaderNodeNewGeometry"), N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / size,) * 3; mp.inputs["Rotation"].default_value = (0, 0, turn) if not isinstance(turn, tuple) else turn
    L(geo.outputs["Position"], mp.inputs[0])
    def img(ch, data):
        t = N("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(PH, name, ch + ".jpg"), check_existing=True); t.projection = "BOX"; t.projection_blend = .1
        if data: t.image.colorspace_settings.name = "Non-Color"
        L(mp.outputs[0], t.inputs[0]); return t.outputs[0]
    hs = N("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = sat; hs.inputs["Value"].default_value = val; ev = N("ShaderNodeMix"); ev.data_type = "RGBA"; ev.inputs[0].default_value = even; ev.inputs[7].default_value = (.62, .60, .56, 1); L(img("diffuse", False), ev.inputs[6]); L(ev.outputs[2], hs.inputs["Color"])   # even: 0 as scanned, 1 freshly painted
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; L(hs.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1); L(mx.outputs[2], b.inputs["Base Color"])
    r = N("ShaderNodeMath"); r.operation = "MULTIPLY"; r.inputs[1].default_value = rough; r.use_clamp = True; L(img("rough", True), r.inputs[0]); L(r.outputs[0], b.inputs["Roughness"])
    bw, bp = N("ShaderNodeRGBToBW"), N("ShaderNodeBump"); L(img("diffuse", False), bw.inputs[0]); L(bw.outputs[0], bp.inputs["Height"]); bp.inputs["Strength"].default_value = .35 * bump; bp.inputs["Distance"].default_value = .01; L(bp.outputs[0], b.inputs["Normal"])
    C[key] = m; return m

def item(name, loc, turn=0.0, scale=1.0, only=None, skip=(), tint=None, tip=0.0):
    """put a scanned model in the room: loc = centre of its foot; only/skip pick parts by name"""
    with bpy.data.libraries.load(f"{PH}/{name}/{name}.blend", link=False) as (a, b): b.objects = a.objects
    obs = [o for o in b.objects if o]; sc = bpy.context.scene.collection
    for o in obs: sc.objects.link(o)
    bpy.context.view_layer.update()
    keep = [o for o in obs if o.type in ("MESH", "CURVE") and not o.name.startswith(("wdg", "hlp", "Sphere")) and "_path_" not in o.name and (not only or any(q in o.name for q in only)) and not any(q in o.name for q in skip)]
    for o in obs: o.hide_render = o not in keep
    pts = [o.matrix_world @ Vector(c) for o in keep if o.type == "MESH" for c in o.bound_box]
    lo, hi = Vector(map(min, zip(*pts))), Vector(map(max, zip(*pts))); mid = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    M = Matrix.Translation(loc) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(tip, 4, "X") @ Matrix.Scale(scale * M2U, 4) @ Matrix.Translation(-mid)
    for o in obs:
        if o.parent is None: o.matrix_world = M @ o.matrix_world
    if tint:
        for mt in {s.material for o in keep for s in o.material_slots if s.material}:
            nt = mt.node_tree; b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not b: continue
            s = b.inputs["Base Color"]; hs, mx = nt.nodes.new("ShaderNodeHueSaturation"), nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
            hs.inputs["Saturation"].default_value = tint[3] if len(tint) > 3 else 1; mx.inputs[7].default_value = (*tint[:3], 1)
            if s.is_linked: nt.links.new(s.links[0].from_socket, hs.inputs["Color"])
            else: hs.inputs["Color"].default_value = s.default_value
            nt.links.new(hs.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], s)
    bpy.context.view_layer.update(); return keep

def boards(keep, x, y, top):
    """heights of the shelf boards, found by looking straight down through the shelf"""
    out, z, dg = [], top + .3, bpy.context.evaluated_depsgraph_get()
    for _ in range(40):
        ok, p, n, *_ = bpy.context.scene.ray_cast(dg, (x, y, z), (0, 0, -1))
        if not ok or p.z < .05: break
        if n.z > .7 and (not out or out[-1] - p.z > .1): out.append(p.z)
        z = p.z - .004
    return out

def outside(hdr, strength, turn):
    """a real photo sky and yard: seen through the window, lighting the room a little"""
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; N = nt.nodes.new; L = nt.links.new
    tc, mp, im = N("ShaderNodeTexCoord"), N("ShaderNodeMapping"), N("ShaderNodeTexEnvironment"); im.image = bpy.data.images.load(f"{PH}/{hdr}/{hdr}_4k.hdr"); mp.inputs["Rotation"].default_value = (0, 0, turn)
    L(tc.outputs["Generated"], mp.inputs[0]); L(mp.outputs[0], im.inputs[0]); L(im.outputs[0], nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value = strength

def sun(direction, power, color, soft=.6):
    li = bpy.data.lights.new("sun", "SUN"); li.energy = power; li.color = color; li.angle = math.radians(soft)
    o = bpy.data.objects.new("sun", li); bpy.context.scene.collection.objects.link(o); o.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()

def office():
    r = random.Random(4)
    wall = scan("white_plaster_02", 2.6, (.50, .64, .55), rough=1.0, bump=.16, even=.72); oak = lambda **k: scan("oak_wood_planks", 2.6, (.42, .25, .15), rough=.62, bump=.6, coat=.25, **k)
    up = oak(turn=(0, math.pi / 2, 0)); flat = oak(); white = mat("paint", rgb(236, 230, 216), .38, coat=.15)
    Y = 3.0; x0, x1, z0, z1 = -2.12, -.86, 1.62, 3.55                      # window opening
    for a, b, c, d in ((-3, x0, 0, 5), (x1, 3, 0, 5), (x0, x1, 0, z0), (x0, x1, z1, 5)): box(((a + b) / 2, Y + .14, (c + d) / 2), (b - a, .28, d - c), wall, 0)
    box((-3.05, -2, 2.5), (.1, 10.4, 5), wall, 0); box((3.05, -2, 2.5), (.1, 10.4, 5), wall, 0); box((0, -2, 5.05), (6.2, 10.4, .1), white, 0)
    box((0, -2.2, -.05), (6.2, 10.8, .1), scan("herringbone_parquet", 2.3, (.80, .60, .46), rough=.62, coat=.22), 0)
    # wainscot, base, rail, crown
    box((0, Y - .02, .70), (6, .04, 1.40), up, .002); box((0, Y - .05, .10), (6, .07, .20), flat, .012); box((0, Y - .055, 1.40), (6, .11, .07), flat, .015); box((0, Y - .035, 1.33), (6, .05, .05), flat, .015)
    for k in range(-4, 5):
        cx = k * .68
        for dx in (-.25, .25): box((cx + dx, Y - .05, .76), (.045, .035, .92), up, .012)
        for dz in (.31, 1.21): box((cx, Y - .05, dz), (.545, .035, .045), flat, .012)
    box((0, Y - .06, 4.92), (6, .12, .16), white, .04); box((0, Y - .03, 4.78), (6, .06, .08), white, .02)
    # window: deep frame, sash, glass bars, blinds half open
    cx, cz, w, h = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0
    for q in (-1, 1): box((cx + q * (w / 2 + .05), Y - .03, cz), (.13, .08, h + .24), white, .015); box((cx + q * (w / 2 - .02), Y + .14, cz), (.05, .24, h), white, .006)
    box((cx, Y - .03, z1 + .07), (w + .30, .10, .16), white, .02); box((cx, Y - .07, z0 - .04), (w + .36, .24, .07), white, .02); box((cx, Y + .20, cz), (w, .06, .07), white, .01); box((cx, Y + .20, cz), (.045, .05, h), white, .008)
    slat = mat("slat", rgb(240, 234, 220), .45, trans=0)
    for k in range(15): box((cx, Y + .05, z1 - .06 - k * .066), (w - .08, .062, .004), slat, 0, (math.radians(24), 0, 0))
    box((cx, Y + .05, z1 - .03), (w - .06, .07, .05), slat, .008)
    for q in (-.36, .36): cyl((cx + q, Y + .05, z1 - .52), .0025, 1.0, slat, bevel=0)
    # rug
    wool = lambda c, v=1.5: scan("poly_wool_herringbone", .9, c, bump=3, sat=.25, val=v); red, cream, navy = (.52, .085, .085), (.80, .62, .40), (.07, .09, .17)
    for k, (rw, rd, c) in enumerate(((3.50, 2.10, red), (3.30, 1.92, cream), (3.24, 1.86, navy), (2.94, 1.58, cream), (2.88, 1.52, red))): box((0, .22, .008 + k * .0012), (rw, rd, .016), wool(c), .006)
    for k in range(-9, 10):                                               # small diamonds in the dark border
        for y_ in (-.625, 1.065): box((k * .165, y_, .0125), (.062, .062, .016), wool(cream), 0, (0, 0, math.pi / 4))
    # desk of real oak: overhanging top, raised front panels
    dk, dv = oak(), oak(turn=(0, math.pi / 2, 0)); top = 1.04
    box((-.25, 1.95, top - .035), (2.74, 1.0, .07), dk, .016, seg=4); box((-.25, 1.95, top - .10), (2.62, .90, .06), dk, .01)
    box((-.25, 1.60, .49), (2.50, .06, .86), dv, .006); box((-.25, 1.57, .07), (2.56, .10, .14), dk, .012)
    for q in (-1, 1): box((-.25 + q * 1.24, 1.95, .49), (.07, .84, .90), dv, .008)
    for dx in (-.80, 0, .80):
        box((-.25 + dx, 1.565, .53), (.56, .02, .56), dv, .010)
        for q in (-1, 1): box((-.25 + dx + q * .33, 1.56, .53), (.055, .035, .72), dv, .010); box((-.25 + dx, 1.56, .53 + q * .335), (.61, .035, .055), dk, .010)
    item("mid_century_lounge_chair", (-.25, 2.36, .19), .10, .80)
    # on the desk (the spots for hidden clues stay free)
    item("potted_plant_04", (.62, 2.22, top), .4, .85); item("stationery_supplies", (.93, 1.98, top), .3, .9, only=["pencilcup"])
    for k, (dx, a, l) in enumerate(((-.03, .16, "yellow"), (.0, -.10, "blue"), (.03, .20, "red"))):
        tube([(.93 + dx * .5, 1.98, top + .02), (.93 + dx * 1.9, 1.98 + a * .1, top + .23)], [.007, .007], mat("pen" + l, {"yellow": rgb(226, 170, 50), "blue": rgb(40, 74, 140), "red": rgb(176, 40, 44)}[l], .35))
    for k in range(7): box((.62 + r.uniform(-.008, .008), 1.80, top + .004 + k * .006), (.30, .40, .005), mat("sheet", rgb(246, 242, 232), .8), 0, (0, 0, .10 + r.uniform(-.03, .03)))
    item("desk_lamp_arm_01", (-1.30, 2.12, top), -.5, .80, skip=["wire"], tint=(.10, .30, .20, 0))
    # shelf full of books
    sh = item("wooden_bookshelf_worn", (1.86, 2.68, 0), 0, 1.10, tint=(.50, .30, .19, .6)); bpy.context.view_layer.update()
    zs = boards(sh, 1.60, 2.62, 3.2); print("boards", [round(z, 2) for z in zs])
    bk = item("book_encyclopedia_set_01", (0, 0, 0), 0, 1); D = []
    for o in bk:
        q = [o.matrix_world @ Vector(c) for c in o.bound_box]; lo, hi = Vector(map(min, zip(*q))), Vector(map(max, zip(*q))); D.append((o, lo, hi)); o.hide_render = True
    print("book", [round(v, 3) for v in D[0][2] - D[0][1]], len(D))
    tones = [mat(f"bk{k}", rgb(*c), .55) for k, c in enumerate(((112, 34, 36), (30, 54, 84), (34, 74, 56), (160, 120, 62), (86, 58, 40), (196, 184, 160), (52, 50, 56)))]; gold = mat("gold", rgb(200, 160, 80), .3, .9)
    levels = [z for z in zs if z < 3.0]
    for n, z in enumerate(levels):
        room = (levels[n - 1] - z if n else .5) - .08; x = 1.08; end = 2.64; style = r.random()
        while x < end:
            if r.random() < .07: x += r.uniform(.06, .16); continue
            if n % 2 == 0:                                                # rows of the scanned encyclopedia
                o, lo, hi = r.choice(D); s = hi - lo; k = min(1.0, room / s.z) * 1.0; c = o.copy(); bpy.context.scene.collection.objects.link(c); c.hide_render = False; c.parent = None
                c.matrix_world = Matrix.Translation((x + s.x * k / 2, 2.62, z)) @ Matrix.Scale(k, 4) @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)) @ o.matrix_world; x += s.x * k + .003
            else:
                w, h = r.uniform(.045, .10), room * r.uniform(.68, .97); m = r.choice(tones); box((x + w / 2, 2.60, z + h / 2), (w, .30, h), m, .008, (0, r.uniform(-.02, .02), 0))
                for f in (.16, .80): box((x + w / 2, 2.448, z + h * f), (w * .9, .004, .012), gold, 0)
                x += w + .003
    # walls and corner
    item("fancy_picture_frame_01", (.34, Y - .02, 2.06), 0, 1.15)
    item("potted_plant_01", (-1.86, 2.30, 0), .6, 1.12)
    # light: low sun through the blinds, soft room light from the same side as on the characters
    outside("school_quad", .42, math.radians(71)); sun((.62, -1.0, -.62), 9, (1, .80, .56))
    area((cx, Y - .12, cz), (cx + .8, 0, .6), w, 60, (.92, .96, 1), h)
    area((-2.7, -4.6, 4.3), (0, 1.6, .8), 2.4, 260, (1, .90, .76)); area((2.7, -5.0, 2.6), (0, 1.6, 1.2), 3.0, 60, (.88, .93, 1))
    point((-1.02, 1.90, 1.52), 5, rgb(255, 205, 140), .05)
    return dict(ev=.62, beam=9.0)

SETS = dict(office=office)

def shoot(name, out):
    C.clear(); sc = reset(192, 1620, 2880, False); L = SETS[name]()
    cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
    cam.sensor_fit = "VERTICAL"; cam.angle = math.radians(41); co.location = (0, -6.6, 1.95); co.rotation_euler = (math.radians(90), 0, 0); cam.shift_y = -.035
    for o in sc.objects:
        if o.type == "LIGHT": o.visible_camera = False
        if o.type == "LIGHT" and o.data.type == "AREA": o.visible_glossy = o.data.size > 2
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = L["ev"]; sc.cycles.max_bounces = 10; sc.cycles.sample_clamp_indirect = 8
    path = os.path.join(out, "set_" + name + ".png"); render(path)
    if L.get("beam"): beam(sc, path, L["beam"])

def beam(sc, path, power):
    """sunlight in dusty air, rendered alone in a black room and added on top: a real shaft without fogging the picture"""
    black = mat("black", (0, 0, 0), 1); black.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0
    for o in sc.objects:
        if o.type in ("MESH", "CURVE"):
            for s in o.material_slots: s.link = "OBJECT"; s.material = black
        if o.type == "LIGHT": o.hide_render = o.data.type != "SUN"
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0
    m = bpy.data.materials.new("air"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); v, o = nt.nodes.new("ShaderNodeVolumeScatter"), nt.nodes.new("ShaderNodeOutputMaterial")
    v.inputs["Density"].default_value = .05; v.inputs["Anisotropy"].default_value = .3; nt.links.new(v.outputs[0], o.inputs["Volume"]); _box((0, -2, 2.5), (5.98, 9.9, 4.98), m, 0)
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "Standard", "None", 0; sc.cycles.samples *= 2; sc.cycles.volume_bounces = 0; tmp = path[:-4] + ".beam.png"; render(tmp)
    def px(p): im = bpy.data.images.load(p); im.colorspace_settings.name = "Non-Color"; a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); return im, a
    im, a = px(path); _, b = px(tmp); b = (np.minimum(b, 1) ** 2.2) * power; a[:] = 1 - (1 - a) * (1 - np.minimum(b, .6)); a[3::4] = 1; print("beam", round(float(b.reshape(-1, 4)[:, :3].max()), 3), round(float(b.reshape(-1, 4)[:, :3].mean()), 4))
    im.pixels.foreach_set(a); im.filepath_raw = path; im.file_format = "PNG"; im.save()

if __name__ == "__main__":
    a = args()
    for n in a[1:] or list(SETS): shoot(n, a[0]); print("DONE", n, flush=True)
