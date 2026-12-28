"""Objects, traps and test bench for build_survive.py in the photo-real style, rendered once.
PH=folder with the scanned files  blender -b --python-exit-code 1 -P bl_survive.py -- OUTDIR [part ...]
1 unit = 150 video pixels; things stand on z = 0 at y = 0, seen by the same camera as the bench, so they sit on it."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Matrix, Vector
from bl_common import *
import bl_real as R

F, D, CZ = 2100, 14.0, 2.2                         # focal length in video pixels, camera distance and height
ACCENT = [(255, 140, 60), (40, 190, 255), (255, 60, 150), (50, 240, 170)]

def camera(sc, w, h, row, cx=0.0):
    """a window of w x h video pixels whose middle lies `row` pixels below the horizon"""
    cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co; big = max(w, h)
    cam.sensor_fit = "VERTICAL" if h >= w else "HORIZONTAL"; cam.angle = 2 * math.atan(big / 2 / F); cam.shift_y = -row / big; cam.shift_x = cx / big; co.location = (0, -D, CZ); co.rotation_euler = (math.radians(90), 0, 0); return cam

def lathe(pts, m, n=128, wave=None):
    """turn an outline (radius, height) around the middle; wave(angle, k) scales the radius"""
    vs, fs = [], []
    for k, (r, z) in enumerate(pts):
        for i in range(n): a = i / n * math.tau; q = r * (wave(a, k / (len(pts) - 1)) if wave else 1); vs.append((q * math.cos(a), q * math.sin(a), z))
    for k in range(len(pts) - 1):
        for i in range(n): j = (i + 1) % n; fs.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    return mesh("lathe", vs, fs, m)

def smooth(pts, n=10):
    """rounded outline through the points (Catmull-Rom)"""
    P = [pts[0], *pts, pts[-1]]; out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for k in range(n):
            t = k / n; out.append(tuple(.5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * t * t + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * t ** 3) for q in (0, 1)))
    return [(max(0, r), z) for r, z in out] + [pts[-1]]

def nodes(m):
    nt = m.node_tree; return nt, nt.nodes["Principled BSDF"], nt.nodes.new, nt.links.new

def rough_up(m, scale, bump, lo=None, hi=None, detail=8, dist=.02, stretch=(1, 1, 1)):
    """small unevenness, and roughness that varies over the surface"""
    nt, b, N, L = nodes(m); tc, mp, nz, bp = N("ShaderNodeTexCoord"), N("ShaderNodeMapping"), N("ShaderNodeTexNoise"), N("ShaderNodeBump"); mp.inputs["Scale"].default_value = stretch
    nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail; L(tc.outputs["Object"], mp.inputs[0]); L(mp.outputs[0], nz.inputs["Vector"])
    bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = dist; L(nz.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    if lo is not None:
        mr = N("ShaderNodeMapRange"); mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = .3, .7, lo, hi; L(nz.outputs[0], mr.inputs[0]); L(mr.outputs[0], b.inputs["Roughness"])
    return m

def two_tone(m, c1, c2, build, lo=.45, hi=.55):
    """colour by a node-made factor"""
    nt, b, N, L = nodes(m); mr, mx = N("ShaderNodeMapRange"), N("ShaderNodeMix"); mr.inputs[1].default_value, mr.inputs[2].default_value = lo, hi; mx.data_type = "RGBA"
    mx.inputs[6].default_value, mx.inputs[7].default_value = (*rgb(*c1), 1), (*rgb(*c2), 1); L(build(nt), mr.inputs[0]); L(mr.outputs[0], mx.inputs[0]); L(mx.outputs[2], b.inputs["Base Color"]); return m

steel = lambda rough=.28, k=.62: mat("steel", (k * .97, k, k * 1.04), rough, 1.0)

# ---------- the objects (at most 1.96 wide and high) ----------
def melon():
    m = mat("rind", (0, 0, 0), .32, coat=.35)
    def f(nt):                                                            # dark, ragged stripes running from pole to pole
        N, L = nt.nodes.new, nt.links.new; tc, sx, at, nz, ad, mu, si = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeMath"), N("ShaderNodeTexNoise"), N("ShaderNodeMath"), N("ShaderNodeMath"), N("ShaderNodeMath")
        L(tc.outputs["Object"], sx.inputs[0]); L(tc.outputs["Object"], nz.inputs["Vector"]); nz.inputs["Scale"].default_value = 5; nz.inputs["Detail"].default_value = 9; nz.inputs["Roughness"].default_value = .7
        at.operation = "ARCTAN2"; L(sx.outputs[0], at.inputs[0]); L(sx.outputs[1], at.inputs[1]); mu.operation = "MULTIPLY_ADD"; L(at.outputs[0], mu.inputs[0]); mu.inputs[1].default_value = 10; ad.operation = "MULTIPLY"; L(nz.outputs[0], ad.inputs[0]); ad.inputs[1].default_value = 5.5; L(ad.outputs[0], mu.inputs[2])
        si.operation = "SINE"; L(mu.outputs[0], si.inputs[0]); return si.outputs[0]
    two_tone(m, (112, 164, 78), (22, 66, 34), f, -.25, .35); rough_up(m, 14, .12, .26, .42)
    ball((0, 0, .90), (.97, .93, .90), m, 128); tube([(0, 0, 1.76), (.03, 0, 1.86), (.10, 0, 1.92)], [.045, .032, .036], mat("stem", rgb(116, 104, 58), .8))

def glass():                                                             # heavy tumbler
    m = mat("glass", (.93, .985, .98), 0, trans=1); nodes(m)[1].inputs["IOR"].default_value = 1.48
    lathe([(0, .02), (.50, .02), (.56, .05), (.60, .16), (.74, 1.74), (.735, 1.775), (.71, 1.78), (.685, 1.75), (.565, .34), (.52, .27), (0, .25)], m, 160)
    w = mat("water", (.72, .92, 1), 0, trans=1); nodes(w)[1].inputs["IOR"].default_value = 1.33; lathe([(0, .245), (.525, .268), (.57, .34), (.648, 1.22), (0, 1.22)], w, 160)

def jelly():
    m = mat("jelly", rgb(196, 60, 236), .06, trans=.85, sss=.3, coat=.6); b = nodes(m)[1]; b.inputs["Subsurface Radius"].default_value = (.5, .2, .6); b.inputs["IOR"].default_value = 1.36
    lathe(smooth([(0, 0), (.80, 0), (.90, .06), (.86, .20), (.78, .72), (.70, 1.18), (.62, 1.38), (.46, 1.50), (.22, 1.50), (.10, 1.44), (0, 1.42)]), m, 256, lambda a, k: 1 + .055 * abs(math.sin(a * 6)) * min(1, max(0, k * 6)) * min(1, (1 - k) * 4))
    cyl((0, 0, .012), .94, .024, mat("dish", rgb(236, 236, 240), .12, coat=.8), bevel=.01)

def egg():
    m = mat("shell", rgb(226, 176, 132), .42, sss=.15); two_tone(m, (232, 186, 144), (176, 116, 78), lambda nt: (lambda n: (setattr(n.inputs["Scale"], "default_value", 38), n.outputs[0])[1])(nt.nodes.new("ShaderNodeTexNoise")), .64, .74); rough_up(m, 60, .10, .36, .52)
    lathe([(.68 * math.sin(a) * (1 - .13 * -math.cos(a)), .92 - .92 * math.cos(a)) for a in (k / 60 * math.pi for k in range(61))], m)

def brick():
    m = mat("clay", rgb(168, 72, 48), .92); two_tone(m, (150, 58, 40), (196, 98, 68), lambda nt: (lambda n: (setattr(n.inputs["Scale"], "default_value", 7), setattr(n.inputs["Detail"], "default_value", 10), n.outputs[0])[2])(nt.nodes.new("ShaderNodeTexNoise")), .35, .68); rough_up(m, 34, .5, dist=.02)
    o = box((0, 0, .62), (1.90, .90, 1.24), m, .035, seg=4)
    s = o.modifiers.new("s", "SUBSURF"); s.subdivision_type = "SIMPLE"; s.levels = s.render_levels = 6; t = bpy.data.textures.new("n", "CLOUDS"); t.noise_scale = .10; t.noise_depth = 4; d = o.modifiers.new("d", "DISPLACE"); d.texture = t; d.strength = .016
    dark = mat("hole", rgb(60, 24, 18), 1)
    for x in (-.52, 0, .52): cyl((x, -.02, 1.215), .17, .07, dark, bevel=0)

def steel_ball(): ball((0, 0, .82), .82, rough_up(steel(.07, .70), 40, .01, .04, .10), 160)

def can():
    m = mat("can", rgb(10, 128, 126), .22, .55, coat=.8); al = rough_up(steel(.24, .80), 60, .02, .18, .30, stretch=(1, 1, 8))
    def f(nt):                                                            # two straight bands, no brand
        N, L = nt.nodes.new, nt.links.new; tc, sx, s, a, b = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeMath"), N("ShaderNodeMath"), N("ShaderNodeMath"); L(tc.outputs["Object"], sx.inputs[0]); s.operation = "SINE"; q = N("ShaderNodeMath"); q.operation = "MULTIPLY"; q.inputs[1].default_value = 5; L(sx.outputs[0], q.inputs[0]); L(q.outputs[0], s.inputs[0])
        a.operation = "MULTIPLY_ADD"; L(s.outputs[0], a.inputs[0]); a.inputs[1].default_value = 0; L(sx.outputs[2], a.inputs[2]); b.operation = "COMPARE"; L(a.outputs[0], b.inputs[0]); b.inputs[1].default_value = .92; b.inputs[2].default_value = .20; return b.outputs[0]
    two_tone(m, (10, 128, 126), (255, 206, 92), f, .4, .6)
    lathe([(.575, .17), (.58, .20), (.58, 1.58), (.565, 1.62)], m); lathe([(0, .06), (.40, .04), (.47, .02), (.49, .05), (.575, .17)], al); lathe([(.565, 1.62), (.49, 1.76), (.485, 1.80), (.505, 1.82), (.495, 1.84), (.47, 1.83), (.455, 1.77), (0, 1.77)], al)
    ob = cyl((0, -.12, 1.80), .11, .02, al, bevel=.005)

def ice():
    m = mat("ice", (.86, .95, 1), .05, trans=1); nodes(m)[1].inputs["IOR"].default_value = 1.31; rough_up(m, 5, .35, .02, .22, dist=.05); box((0, 0, .82), (1.60, 1.10, 1.62), m, .13, (0, 0, .30), 6)
    r = random.Random(3); w = mat("bubble", (.95, .98, 1), .3, trans=.3)
    for _ in range(150): x, y, z = r.gauss(0, .26), r.gauss(0, .16), .82 + r.gauss(0, .28); ball((x, y, z), r.uniform(.005, .018), w, 12)

def wood():                                                              # small crate
    a = R.scan("oak_wood_planks", 1.5, (1, .80, .56), rough=.9, bump=1.4); b = R.scan("oak_wood_planks", 1.5, (.82, .62, .42), rough=.9, bump=1.4, turn=(0, math.pi / 2, 0)); iron = steel(.5, .22)
    for k in range(5): box((0, -.40, .17 + k * .327), (1.74, .06, .315), a, .012)
    box((0, 0, .82), (1.70, .76, 1.56), a, .01); box((0, 0, 1.615), (1.82, .92, .05), a, .012)
    for x in (-.80, .80): box((x, -.455, .82), (.22, .06, 1.62), b, .014)
    for z in (.12, 1.51): box((0, -.46, z), (1.38, .06, .22), a, .014)
    box((0, -.452, .82), (1.72, .05, .20), a, .014, (0, math.atan2(1.17, 1.38), 0))
    for x in (-.80, .80):
        for z in (.12, .30, 1.34, 1.52): ball((x, -.487, z), (.026, .012, .026), iron, 16)

def phone():                                                             # old push-button phone, no brand
    m = rough_up(mat("shell", rgb(30, 48, 104), .34, coat=.35), 120, .05); key = mat("keys", rgb(206, 212, 222), .4)
    box((0, 0, .97), (1.10, .40, 1.94), m, .12, seg=8); box((0, -.19, 1.42), (.84, .05, .66), mat("rim", rgb(150, 158, 172), .3, .6), .03); box((0, -.215, 1.42), (.74, .02, .56), mat("lcd", rgb(150, 196, 96), .12, emit=.35, coat=1), .01)
    for k in range(3): box((-.10, -.227, 1.58 - k * .13), (.40 - .1 * k, .002, .05), mat("ink", rgb(40, 60, 30), .8), 0)
    for k in range(5): cyl((-.10 + k * .05, -.20, 1.84), .014, .02, mat("holes", rgb(8, 8, 10), .8), rot=(math.pi / 2, 0, 0), bevel=0)
    box((0, -.20, .98), (.34, .06, .12), key, .04, seg=6)
    for r_ in range(4):
        for c in (-1, 0, 1): box((c * .29, -.20, .78 - r_ * .185), (.22, .06, .115), key, .045, seg=6)
    cyl((.38, .02, 1.96), .07, .10, m, bevel=.02)

def rubber():
    m = rough_up(mat("rubber", rgb(22, 92, 220), .42, coat=.15), 70, .05); ball((0, 0, .84), .84, m, 160); w = mat("band", rgb(244, 244, 246), .45)
    for z, q in ((1.02, .035), (.66, .035)): r = math.sqrt(.84 ** 2 - (z - .84) ** 2); lathe([(r - .02, z - q), (r + .006, z - q * .7), (r + .006, z + q * .7), (r - .02, z + q)], w)

# ---------- the traps ----------
def head():                                                              # 366 x 110: the press plate
    s = rough_up(steel(.34, .26), 9, .10, .26, .46, stretch=(1, 1, 30)); box((0, 0, .367), (2.44, 1.2, .734), s, .05, seg=5); box((0, -.02, .70), (1.5, 1.0, .10), steel(.35, .30), .03)
    for x in (-1.02, -.34, .34, 1.02): cyl((x, -.61, .52), .060, .05, steel(.35, .28), rot=(math.pi / 2, 0, 0), bevel=.012); cyl((x, -.64, .52), .030, .02, mat("hex", (.01, .01, .012), .6), rot=(math.pi / 2, 0, 0), bevel=0)
def rod(): cyl((0, 0, 1.33), .31, 2.70, rough_up(steel(.10, .72), 30, .01, .06, .14, stretch=(1, 1, 12)), bevel=0)
def drum(turn):                                                          # the roller, seen from its face
    s = rough_up(steel(.32, .50), 14, .12, .24, .44); yel = rough_up(mat("paint", rgb(232, 160, 18), .34, coat=.5), 8, .10, .26, .5); dark = mat("dark", (.012, .012, .015), .7)
    r = 1.1; o = lathe([(r - .10, -.10), (r - .02, -.09), (r, -.05), (r, .6)], s, 200); f = lathe([(0, .02), (.80, .02), (.86, -.02), (.98, -.02), (1.0, -.10)], yel, 200); parts = [o, f]
    for k in range(5):
        a = k * math.tau / 5; parts += [cyl((math.cos(a) * .51, math.sin(a) * .51, .013), .175, .06, dark, bevel=0)]; parts.append(lathe([(.16, .01), (.17, -.03), (.21, -.03), (.22, .02)], yel, 48)); parts[-1].matrix_world = Matrix.Translation((math.cos(a) * .51, math.sin(a) * .51, 0)) @ parts[-1].matrix_world
        parts.append(ball((math.cos(a + .63) * .73, math.sin(a + .63) * .73, .0), (.05, .05, .035), steel(.3, .5), 24))
    parts += [cyl((0, 0, -.06), .22, .16, steel(.28, .35), bevel=.02), cyl((0, 0, -.15), .13, .06, steel(.2, .7), bevel=.02)]
    M = Matrix.Translation((0, 0, 1.1)) @ Matrix.Rotation(-math.radians(turn), 4, "Y") @ Matrix.Rotation(-math.pi / 2, 4, "X")
    bpy.context.view_layer.update()                                      # cylinders only know their place after this
    for p in parts: p.matrix_world = M @ p.matrix_world
def fork():
    yel = rough_up(mat("paint", rgb(232, 160, 18), .34, coat=.5), 8, .10, .26, .5); box((0, 0, 1.0), (.36, .20, 5.4), yel, .05, seg=5); cyl((0, -.12, -1.52), .26, .10, steel(.3, .35), rot=(math.pi / 2, 0, 0), bevel=.02)
def rail():                                                              # 1080 x 46 beam above the bench
    s = rough_up(steel(.42, .16), 10, .15, .3, .55, stretch=(12, 1, 1)); box((0, 0, .15), (7.6, .5, .31), s, .02); box((0, -.27, .05), (7.6, .06, .06), steel(.3, .4), .01); 
    for k in range(-5, 6): cyl((k * .7, -.26, .19), .045, .03, steel(.35, .4), rot=(math.pi / 2, 0, 0), bevel=.008)

THINGS = dict(melon=melon, glass=glass, jelly=jelly, egg=egg, brick=brick, steel=steel_ball, can=can, ice=ice, wood=wood, phone=phone, rubber=rubber)

def studio():
    """big soft window left, strip light right, dim room: the same direction as in the story rooms"""
    R.outside("school_quad", .55, math.radians(150)); area((-4.2, -4.0, 4.6), (0, 0, .9), 2.6, 420, (1, .94, .86)); area((4.4, .6, 2.4), (0, 0, 1.0), .7, 260, (.90, .95, 1), 4.0); area((-3.6, 2.6, 2.6), (0, 0, 1.0), .7, 140, (1, .96, .9), 4.0); area((0, -6, .3), (0, 0, .8), 4.0, 40, (.9, .95, 1))
    for y, c in ((7, .10),): box((0, y, 2), (16, .1, 9), mat("back", (c, c * 1.05, c * 1.2), .9), 0)

def shot(name, w, h, row, build, back=False):
    """w x h video pixels, drawn at double size; row = how far its middle lies below the horizon"""
    R.C.clear(); sc = reset(160, w * 2, h * 2, True); build(); studio(); camera(sc, w, h, row)
    for o in sc.objects:
        if o.type == "LIGHT": o.visible_camera = False; o.visible_glossy = o.location.y > -5.5      # the front fill is not seen in shiny things
        if o.type == "MESH" and o.active_material and o.active_material.name.startswith("back"): o.visible_camera = False
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = .55; sc.cycles.max_bounces = 16; sc.cycles.transmission_bounces = 14; sc.cycles.sample_clamp_indirect = 8
    render(os.path.join(OUT_, name + ".png")); print("DONE", name, flush=True)

def bench(i):
    """steel test bench in a dark workshop; one accent colour per background"""
    R.C.clear(); sc = reset(160, 1080, 1920, False); r = random.Random(20 + i); c = rgb(*ACCENT[i])
    top = rough_up(steel(.30, .22), 60, .015, .24, .36, stretch=(.05, 1, 1)); box((0, -5.2, -.10), (16, 13.0, .2), top, .03)
    box((0, 7.05, 4), (24, .1, 16), R.scan("white_plaster_02", 5, (.16, .17, .19), rough=.9, bump=1.6), 0); box((0, 4, -4.0), (24, 8, .1), mat("ground", (.02, .02, .024), .5), 0)
    dark = rough_up(steel(.45, .10), 6, .1, .35, .6)
    for x in (-4.6, 4.6): box((x, 6.4, 3), (.5, .5, 16), dark, .03)
    for z in (-1.0, 1.3, 3.6): box((0, 6.3, z), (9.2, 1.1, .10), dark, .02)
    tones = [mat(f"t{k}", rgb(*q), .45, coat=.3) for k, q in enumerate(((120, 36, 34), (40, 60, 86), (150, 116, 50), (60, 66, 72), (96, 92, 84), (34, 70, 60)))]
    for z in (-1.0, 1.3, 3.6):                                           # tool boxes, tins and rolls on the shelves, out of focus
        x = -4.2
        while x < 4.0:
            w, h = r.uniform(.35, 1.1), r.uniform(.4, 1.35); m = r.choice(tones)
            if r.random() < .3: cyl((x + w / 2, 6.2, z + .05 + h / 2), min(w / 2, .32), h, m, bevel=.02)
            elif r.random() < .8: box((x + w / 2, 6.2, z + .05 + h / 2), (w, .6, h), m, .04)
            x += w + r.uniform(.06, .5)
    glow = mat("tube", c, emit=5)
    for x in (-4.05, 4.05): cyl((x, 5.9, 2.4), .045, 7.0, glow, bevel=0); area((x, 5.4, 2.2), (x * .2, 6, 1), .4, 260, c, 7)
    world((.10, .12, .16), .35); area((-4.5, -5.0, 6.5), (0, .4, 0), 2.6, 620, (1, .92, .82)); area((0, 2.0, 7.5), (0, 0, 0), 3.0, 260, (.92, .96, 1)); area((0, 4.6, 6.8), (0, 6.6, 1), 5.0, 330, (1, .9, .78))
    cam = camera(sc, 1080, 1920, -80); cam.dof.use_dof = True; cam.dof.focus_distance = D; cam.dof.aperture_fstop = .045
    for o in sc.objects:
        if o.type == "LIGHT": o.visible_camera = False
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = .1; render(os.path.join(OUT_, f"bg_{i}.png")); print("DONE", f"bg_{i}", flush=True)

if __name__ == "__main__":
    OUT_, *want = args(); os.makedirs(OUT_, exist_ok=True)
    jobs = {n: (lambda n=n, f=f: shot("obj_" + n, 360, 360, 195, f)) for n, f in THINGS.items()}
    jobs.update({f"bg{i}": (lambda i=i: bench(i)) for i in range(4)}, head=lambda: shot("head", 400, 150, CZ * 150 - 58, head), rod=lambda: shot("rod", 110, 400, CZ * 150 - 200, rod), fork=lambda: shot("fork", 90, 600, CZ * 150 - 10, fork), rail=lambda: shot("rail", 1080, 60, CZ * 150 - 22, rail),
                drum=lambda: [shot(f"drum_{k:02d}", 350, 350, CZ * 150 - 165, lambda: drum(k * 3)) for k in range(24)], drum0=lambda: shot("drum_00", 350, 350, CZ * 150 - 165, lambda: drum(0)))
    for n in want or [k for k in jobs if k != "drum0"]: jobs[n]()
