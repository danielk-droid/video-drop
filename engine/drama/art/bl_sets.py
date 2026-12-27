"""Build and render the story sets, once. blender -b --python-exit-code 1 -P bl_sets.py -- OUTDIR [set ...]
Every set: 1620x2880 (1.5x the video), same camera, same key-light side. People stand at FLOOR_Y in the picture.
Keep the top 45% of the picture calm: the speech bubble covers it."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Matrix, Vector
from bl_common import *

W3, D3, H3 = 5.6, 6.0, 5.0                      # room: x -2.8..2.8, back wall y = 3, ceiling
C = {}
def m(name, color, **k):
    key = (name, color, tuple(sorted(k.items())))
    if key not in C: C[key] = mat(name, rgb(*color), **k)
    return C[key]

def nodes_mix(mt, c1, c2, build):
    """colour the material by a node-made factor"""
    nt = mt.node_tree; b = nt.nodes["Principled BSDF"]
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs[6].default_value = (*rgb(*c1), 1); mx.inputs[7].default_value = (*rgb(*c2), 1)
    nt.links.new(build(nt), mx.inputs[0]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    return mt

def wood(c1, c2, scale=(1, 9, 9), rough=.45, coat=.15):
    key = ("wood", c1, c2, scale)
    if key in C: return C[key]
    mt = mat("wood", rgb(*c1), rough, coat=coat)
    def f(nt):
        tc, mp, nz = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise")
        mp.inputs["Scale"].default_value = scale; nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 6; nz.inputs["Distortion"].default_value = .6
        nt.links.new(tc.outputs["Object"], mp.inputs[0]); nt.links.new(mp.outputs[0], nz.inputs["Vector"])
        r = nt.nodes.new("ShaderNodeMapRange"); r.inputs[1].default_value = .35; r.inputs[2].default_value = .65
        nt.links.new(nz.outputs[0], r.inputs[0]); return r.outputs[0]
    C[key] = nodes_mix(mt, c1, c2, f); return C[key]

def room(wall, floor, base=(246, 242, 234), left=True, right=True, ceiling=True):
    box((0, 3.05, H3 / 2), (W3 + .2, .1, H3), wall, 0)
    if left: box((-W3 / 2 - .05, 0, H3 / 2), (.1, D3 + .2, H3), wall, 0)
    if right: box((W3 / 2 + .05, 0, H3 / 2), (.1, D3 + .2, H3), wall, 0)
    if ceiling: box((0, 0, H3 + .05), (W3 + .4, D3 + .4, .1), m("ceil", (246, 243, 238), rough=.9), 0)
    floor()
    b = m("base", base, rough=.5)
    box((0, 2.98, .09), (W3, .05, .18), b, .012)
    if left: box((-W3 / 2 + .02, 0, .09), (.05, D3, .18), b, .012)
    if right: box((W3 / 2 - .02, 0, .09), (.05, D3, .18), b, .012)

def planks(c1, c2, w=.32, rough=.35):
    def f():
        r = random.Random(4); x = -W3 / 2 - .2
        while x < W3 / 2 + .2:
            y = -4 + r.uniform(-1, 0)
            while y < 3.1:
                L = r.uniform(1.4, 2.4); k = r.uniform(.86, 1.08)
                t = lambda c: tuple(min(255, int(round(v * k / 6) * 6)) for v in c)
                o = box((x + w / 2, y + L / 2, -.05), (w - .008, L - .008, .1), wood(t(c1), t(c2), (7, .8, 7), rough, .25), .006, seg=2)
                y += L
            x += w
    return f

def tiles(c1, c2, s=.7, rough=.18, checker=True):
    def f():
        for i in range(-5, 6):
            for j in range(-7, 6):
                c = c1 if (i + j) % 2 or not checker else c2
                box((i * s, j * s, -.05), (s - .012, s - .012, .1), m("tile", c, rough=rough, coat=.3), .008, seg=2)
        box((0, 0, -.08), (9, 12, .1), m("grout", (150, 146, 140), rough=.9), 0)
    return f

def carpet(c):
    def f():
        o = box((0, 0, -.05), (W3 + .2, D3 + 4, .1), m("carpet", c, rough=.98), 0)
    return f

def window(x, z, w, h, sky, wall_y=3.0, bars=True, strength=3.0, frame=(250, 248, 244), side=None):
    """bright window on the back wall, or on the left wall with side='left'"""
    fr = m("frame", frame, rough=.4)
    P = (lambda a, d, zz: (a, wall_y - d, zz)) if side is None else (lambda a, d, zz: (-W3 / 2 + d, a, zz))
    S = (lambda a, d, zz: (a, d, zz)) if side is None else (lambda a, d, zz: (d, a, zz))
    box(P(x, .0, z), S(w, .03, h), m("sky", sky, emit=strength), 0)
    for dx in (-w / 2, w / 2): box(P(x + dx, .05, z), S(.12, .14, h + .12), fr, .015)
    for dz in (-h / 2, h / 2): box(P(x, .05, z + dz), S(w + .12, .14, .12), fr, .015)
    if bars:
        box(P(x, .035, z), S(.06, .07, h), fr, .01); box(P(x, .035, z), S(w, .07, .06), fr, .01)
    box(P(x, .10, z - h / 2 - .09), S(w + .3, .26, .06), fr, .015)

def curtain(x, z0, z1, w, col, y=2.86, n=7):
    vs, fs = [], []; k = n * 10
    for i in range(k + 1):
        a = i / k; xx = x + (a - .5) * w; yy = y + .055 * math.sin(a * n * math.tau)
        vs += [(xx, yy, z0), (xx, yy, z1)]
    for i in range(k): fs.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    o = mesh("curtain", vs, fs, m("curtain", col, rough=.9)); s = o.modifiers.new("s", "SOLIDIFY"); s.thickness = .02

def frame(x, z, w, h, inner, col=(120, 78, 50), y=2.98, art=None):
    box((x, y, z), (w, .05, h), wood(col, tuple(int(c * .75) for c in col)), .012)
    box((x, y - .022, z), (w - .09, .02, h - .09), m("matte", (248, 244, 236), rough=.7), 0)
    box((x, y - .030, z), (w - .26, .015, h - .26), m("art", inner, rough=.7), 0)
    if art == "hills":
        ball((x - w * .12, y - .036, z - h * .14), (w * .22, .004, h * .14), m("art2", (96, 150, 120), rough=.7))
        ball((x + w * .14, y - .037, z - h * .16), (w * .18, .004, h * .11), m("art3", (62, 112, 104), rough=.7))
        ball((x + w * .14, y - .036, z + h * .14), (w * .07, .004, w * .07), m("art4", (255, 214, 120), rough=.7))
    if art == "text":
        for k in range(4): box((x, y - .04, z + h * .16 - k * h * .10), ((w - .4) * (1 - .18 * (k % 2)), .006, .022), m("ink", (90, 84, 96), rough=.8), 0)
        ball((x + w * .26, y - .042, z - h * .25), (.06, .01, .06), m("seal", (212, 160, 50), rough=.3, metal=.7))

def plant(x, y, s=1.0, pot=(232, 226, 214), z=0.0):
    cyl((x, y, z + .22 * s), .17 * s, .44 * s, m("pot", pot, rough=.5), r2=.23 * s, bevel=.02)
    cyl((x, y, z + .435 * s), .20 * s, .03, m("soil", (70, 50, 42), rough=1), bevel=0)
    r = random.Random(int(x * 100)); g = [m("leaf", c, rough=.5) for c in ((58, 128, 84), (82, 152, 92), (44, 108, 78))]
    for k in range(17):
        a = k * 2.4; L = r.uniform(.55, .95) * s; e = r.uniform(.5, 1.25)
        tip = Vector((math.cos(a) * L * math.cos(e), math.sin(a) * L * math.cos(e), L * math.sin(e)))
        b = Vector((x, y, z + .42 * s)); q = tip.to_track_quat("X", "Z").to_matrix().to_4x4()
        tube([b, b + tip * .5 + Vector((0, 0, .06)), b + tip], [.012 * s, .009 * s, .006 * s], g[2])
        ball(b + tip, (.19 * s, .085 * s, .014 * s), g[k % 3], 20, q)

def lamp(x, y, h=2.4, on=True, col=(255, 214, 150), power=60):
    mt = m("brass", (206, 164, 90), rough=.25, metal=.9)
    cyl((x, y, .025), .20, .05, mt); cyl((x, y, h / 2), .018, h, mt, bevel=0)
    cyl((x, y, h + .06), .27, .40, m("shade", col, emit=1.6 if on else 0, rough=.8), r2=.17, bevel=0)
    if on: point((x, y - .02, h - .25), power, rgb(*col), .12)

def books(x0, x1, y, z, seed, h=.34):
    r = random.Random(seed); x = x0
    cols = ((186, 74, 66), (58, 108, 150), (232, 190, 96), (72, 132, 110), (240, 234, 220), (110, 82, 140), (214, 120, 66), (52, 62, 92))
    while x < x1 - .05:
        w = r.uniform(.045, .095); hh = h * r.uniform(.72, 1); c = r.choice(cols)
        if r.random() < .12: x += .12; continue
        box((x + w / 2, y, z + hh / 2), (w - .004, .22, hh), m("book", c, rough=.6), .006, seg=2)
        box((x + w / 2, y - .111, z + hh * .75), (w - .012, .004, .02), m("bookband", (245, 230, 190), rough=.5), 0); x += w

def shelf(x, y, w, h, n, seed, col=(150, 100, 64)):
    wd = wood(col, tuple(int(c * .78) for c in col), (9, 9, 1.2))
    for dx in (-w / 2, w / 2): box((x + dx, y, h / 2), (.06, .36, h), wd, .01)
    box((x, y + .16, h / 2), (w, .03, h), wd, 0)
    for k in range(n + 1):
        z = .06 + k * (h - .06) / n; box((x, y, z), (w, .36, .05), wd, .008)
        if k < n: books(x - w / 2 + .06, x + w / 2 - .06, y - .02, z + .025, seed + k, min(.42, (h / n) * .72))

def table_lamp(x, y, z, on=True, power=26, shade=(255, 220, 160)):
    ball((x, y, z + .13), (.11, .11, .13), m("ceramic", (70, 128, 138), rough=.2, coat=.5)); cyl((x, y, z + .28), .012, .12, m("brass", (206, 164, 90), rough=.25, metal=.9), bevel=0)
    cyl((x, y, z + .43), .20, .26, m("tshade", shade, emit=2.0 if on else 0, rough=.8), r2=.13, bevel=0)
    if on: point((x, y, z + .30), power, rgb(*shade), .1)

def cushion(loc, s, col, rot=(0, 0, 0)):
    o = box(loc, (s, .20, s), m("cush", col, rough=.95), .09, rot, 6); return o

def door(x, y, col=(238, 232, 222), w=1.15, h=2.75, knob=(214, 176, 96), glass=False, casing=(250, 247, 240), leaf=True):
    cs = m("casing", casing, rough=.45); d = m("door", col, rough=.45)
    for dx in (-w / 2 - .06, w / 2 + .06): box((x + dx, y - .03, h / 2), (.13, .12, h + .06), cs, .015)
    box((x, y - .03, h + .06), (w + .25, .12, .13), cs, .015)
    if not leaf: return
    box((x, y - .01, h / 2), (w, .07, h), d, .01)
    if glass:
        box((x, y - .05, h * .70), (w * .56, .02, h * .36), m("glass", (196, 224, 236), rough=.15, emit=.5), .004)
    else:
        for z, hh in ((h * .74, h * .38), (h * .28, h * .34)): 
            box((x, y - .048, z), (w * .68, .02, hh), d, .008); box((x, y - .060, z), (w * .56, .02, hh - .12), d, .012)
    ball((x + w * .39, y - .11, h * .47), .045, m("knob", knob, rough=.2, metal=.9), 24)

# ---------- the sets ----------
def living():
    room(m("wall", (222, 178, 138), rough=.9), planks((168, 112, 72), (134, 84, 52)))
    window(-1.55, 2.55, 1.15, 1.75, (255, 236, 200), strength=4)
    for x in (-2.32, -.80): curtain(x, .25, 3.72, .46, (250, 238, 220))
    cyl((-1.56, 2.84, 3.74), .022, 2.2, m("brass", (206, 164, 90), rough=.25, metal=.9), rot=(0, math.pi / 2, 0))
    sf, sc = m("sofa", (74, 122, 128), rough=.95), m("sofac", (84, 136, 142), rough=.95)
    box((.35, 2.35, .42), (2.7, .95, .46), sf, .10); box((.35, 2.68, .86), (2.7, .34, .85), sf, .13)
    for dx in (-1.38, 1.38): box((.35 + dx, 2.33, .58), (.32, 1.0, .74), sf, .13)
    for dx in (-.60, .60): box((.35 + dx, 2.22, .70), (1.18, .82, .24), sc, .09, seg=6); box((.35 + dx, 2.52, 1.02), (1.14, .26, .56), sc, .11, (-.14, 0, 0), 6)
    cushion((-.62, 2.20, 1.02), .46, (236, 170, 78), (-.25, .16, .2)); cushion((1.30, 2.20, 1.02), .46, (214, 92, 78), (-.25, -.2, -.2)); cushion((.92, 2.26, .98), .38, (246, 236, 216), (-.28, .1, 0))
    for dx in (-1.2, 1.2): cyl((.35 + dx, 2.0, .10), .035, .2, m("leg", (96, 62, 42), rough=.5), r2=.05)
    frame(.0, 2.62, .72, .92, (238, 206, 158), art="hills"); frame(.92, 2.78, .62, .62, (170, 200, 206), art="hills"); frame(.90, 2.10, .50, .42, (236, 170, 130))
    lamp(2.35, 2.45, 2.3); plant(-2.42, 1.7, 1.15)
    ball((.1, .5, .012), (2.1, 1.35, .02), m("rug", (238, 224, 202), rough=1), 64); ball((.1, .5, .018), (1.8, 1.1, .02), m("rug2", (206, 122, 92), rough=1), 64); ball((.1, .5, .024), (1.62, .95, .02), m("rug", (238, 224, 202), rough=1), 64)
    return dict(key=(1, .90, .74), power=430, fill=.55, ev=.75)

def kitchen():
    room(m("wall", (214, 226, 214), rough=.9), planks((190, 142, 98), (160, 112, 74)))
    cab, top = m("cab", (72, 118, 116), rough=.45), m("top", (244, 238, 226), rough=.18, coat=.4)
    brass = m("brass", (206, 164, 90), rough=.25, metal=.9)
    for i in range(6):
        x = -2.40 + i * .92
        if i == 3: continue
        box((x, 2.62, .50), (.90, .72, .88), cab, .012); box((x, 2.25, .74), (.82, .03, .22), cab, .02); box((x, 2.25, .34), (.82, .03, .50), cab, .02); box((x, 2.25, .34), (.62, .045, .32), cab, .015)
        cyl((x, 2.21, .74), .012, .24, brass, rot=(0, math.pi / 2, 0)); cyl((x + .32, 2.21, .46), .012, .16, brass)
    box((0, 2.30, .05), (5.6, .06, .12), m("kick", (44, 60, 62), rough=.6), 0)
    ov = .36                                                             # the oven
    box((ov, 2.60, .50), (.90, .76, .90), m("oven", (226, 228, 230), rough=.25, metal=.5), .02); box((ov, 2.215, .42), (.66, .02, .42), m("ovenglass", (32, 32, 40), rough=.08, coat=1), .02)
    cyl((ov, 2.17, .70), .018, .68, m("steel", (214, 216, 220), rough=.2, metal=.9), rot=(0, math.pi / 2, 0))
    for k in range(4): cyl((ov - .27 + k * .18, 2.20, .84), .035, .04, m("knobs", (60, 62, 70), rough=.4), rot=(math.pi / 2, 0, 0))
    box((0, 2.60, .985), (5.6, .82, .07), top, .015); box((ov, 2.58, 1.03), (.78, .60, .02), m("hob", (36, 36, 42), rough=.1, coat=1), .01)
    r = random.Random(2)
    for i in range(26):
        for j in range(5):
            k = r.uniform(.94, 1.03); box((-2.75 + i * .222 + (.11 if j % 2 else 0), 2.985, 1.09 + j * .115), (.214, .03, .107), m("sub", tuple(int(v * round(k, 2)) for v in (246, 240, 228)), rough=.12, coat=.6), .008, seg=2)
    window(-1.15, 2.62, 1.35, 1.45, (226, 242, 255), strength=3.6)
    for x, w in ((1.10, .82), (1.95, .82), (2.72, .6)):
        box((x, 2.80, 2.75), (w - .02, .42, 1.25), cab, .012); box((x, 2.575, 2.75), (w - .12, .03, 1.12), cab, .02); box((x, 2.565, 2.75), (w - .32, .03, .90), cab, .015); cyl((x - w * .34, 2.53, 2.36), .012, .16, brass)
    box((1.8, 2.80, 1.86), (2.4, .32, .045), wood((176, 122, 78), (140, 92, 56)), .008)
    for k, c in enumerate(((236, 170, 78), (246, 240, 228), (214, 92, 78), (120, 160, 150))): cyl((1.0 + k * .24, 2.78, 1.98), .075, .18, m("jar", c, rough=.3, coat=.4), bevel=.02)
    ball((ov, 2.55, 1.16), (.17, .17, .13), m("kettle", (214, 80, 62), rough=.2, coat=.8)); tube([(ov - .12, 2.55, 1.24), (ov, 2.55, 1.42), (ov + .12, 2.55, 1.24)], [.016] * 3, m("dark", (40, 40, 46), rough=.4)); tube([(ov + .14, 2.55, 1.16), (ov + .25, 2.55, 1.25)], [.03, .018], m("kettle", (214, 80, 62), rough=.2, coat=.8))
    ball((-2.1, 2.45, 1.10), (.26, .26, .09), m("bowl", (246, 240, 228), rough=.2, coat=.6))
    for a, c in ((0, (226, 70, 58)), (2.1, (240, 170, 50)), (4.2, (136, 176, 66)), (1, (226, 70, 58))): ball((-2.1 + .11 * math.cos(a), 2.45 + .11 * math.sin(a), 1.20), .085, m("fruit", c, rough=.3, coat=.3), 24)
    plant(-.55, 2.66, .38, z=1.02); tube([(-1.15, 2.80, 1.02), (-1.15, 2.80, 1.42), (-1.15, 2.60, 1.50), (-1.15, 2.50, 1.36)], [.022] * 4, m("steel", (214, 216, 220), rough=.2, metal=.9))
    for x in (-.9, .9):
        cyl((x, 1.2, 4.35), .008, 1.3, m("cord", (40, 40, 44), rough=.6), bevel=0); cyl((x, 1.2, 3.62), .26, .24, m("pend", (236, 170, 78), rough=.35), r2=.08, bevel=0); ball((x, 1.2, 3.52), .085, m("bulb", (255, 226, 170), emit=9)); point((x, 1.2, 3.40), 30, rgb(255, 220, 160), .1)
    return dict(key=(1, .95, .86), power=430, fill=.6)

def hallway():                                    # home hallway at night, light spilling from a half-open door
    room(m("wall", (92, 96, 142), rough=.9), planks((104, 72, 66), (78, 52, 52)))
    box((0, 2.965, .75), (W3, .04, 1.15), m("wains", (204, 200, 212), rough=.5), .01); box((0, 2.94, 1.35), (W3, .08, .07), m("rail", (222, 218, 226), rough=.5), .01)
    for x in range(-3, 4): box((x * .80 + .1, 2.94, .74), (.60, .02, .80), m("wains", (204, 200, 212), rough=.5), .012)
    door(1.55, 2.95, leaf=False)
    box((1.55, 2.90, 1.38), (.92, .03, 2.62), m("spill", (255, 206, 128), emit=2.4), 0)          # the lit gap
    d = box((1.99 + .20, 2.45, 1.37), (.07, 1.05, 2.70), m("doorleaf", (226, 220, 222), rough=.45), .012, (0, 0, .42)); ball((1.86, 2.04, 1.3), .045, m("brass", (206, 164, 90), rough=.25, metal=.9), 24)
    area((1.55, 2.6, 1.7), (.4, -.8, .1), .8, 160, rgb(255, 200, 120), 2.2)
    frame(-1.75, 2.45, .62, .80, (226, 180, 130), art="hills"); frame(-.95, 2.58, .52, .52, (150, 182, 196)); frame(-.95, 1.92, .52, .44, (214, 128, 110), art="hills"); frame(.1, 2.40, .70, .88, (238, 214, 170), art="hills")
    box((-1.35, 2.68, .86), (1.5, .42, .07), wood((150, 98, 64), (116, 72, 46)), .015)
    for dx in (-.66, .66): box((-1.35 + dx, 2.68, .42), (.07, .34, .84), wood((150, 98, 64), (116, 72, 46)), .01)
    table_lamp(-1.80, 2.66, .90, True, 34); ball((-1.05, 2.62, .96), (.15, .15, .07), m("dish", (232, 190, 96), rough=.25, coat=.5)); plant(-.80, 2.70, .32, z=.90)
    box((.0, .6, .008), (1.7, 5.4, .02), m("runner", (150, 66, 74), rough=1), .008); 
    for dx in (-.74, .74): box((dx, .6, .014), (.05, 5.4, .02), m("runner2", (232, 196, 130), rough=1), 0)
    return dict(key=(.66, .74, 1), power=135, fill=.30, ev=1.15)

def bedroom():                                    # night, moonlit window and a warm bedside lamp
    room(m("wall", (98, 104, 158), rough=.9), planks((122, 86, 78), (92, 62, 58)))
    window(1.35, 2.55, 1.35, 1.75, (62, 88, 158), strength=1.5); ball((1.66, 2.95, 3.02), (.17, .02, .17), m("moon", (255, 244, 206), emit=5))
    r = random.Random(3)
    for _ in range(12): ball((1.35 + r.uniform(-.55, .55), 2.96, 2.55 + r.uniform(-.7, .75)), .012, m("star", (255, 255, 255), emit=5), 12)
    for x in (.52, 2.2): curtain(x, .3, 3.72, .42, (176, 150, 206))
    cyl((1.36, 2.84, 3.74), .022, 2.2, m("brass", (206, 164, 90), rough=.25, metal=.9), rot=(0, math.pi / 2, 0))
    w = wood((168, 116, 80), (134, 88, 58)); box((-1.35, 2.90, .95), (2.0, .12, 1.5), w, .05); box((-1.35, 1.95, .32), (1.95, 1.9, .30), w, .03)
    box((-1.35, 1.95, .58), (1.86, 1.85, .30), m("matt", (244, 238, 232), rough=.95), .10, seg=6); box((-1.35, 1.60, .70), (1.98, 1.28, .22), m("duvet", (120, 150, 206), rough=.98), .10, seg=6); box((-1.35, 2.18, .80), (1.98, .30, .10), m("fold", (238, 236, 246), rough=.98), .05, seg=6)
    for dx in (-.46, .46): box((-1.35 + dx, 2.62, .92), (.80, .24, .46), m("pillow", (250, 246, 240), rough=.98), .12, (-.35, 0, 0), 6)
    box((.12, 2.70, .36), (.62, .48, .70), w, .025); box((.12, 2.45, .50), (.52, .02, .22), w, .012); ball((.12, 2.42, .50), .03, m("brass", (206, 164, 90), rough=.25, metal=.9), 20)
    table_lamp(.12, 2.70, .71, True, 42); frame(-1.75, 2.45, .60, .76, (236, 150, 150), art="hills"); frame(-.95, 2.52, .52, .52, (246, 206, 130))
    pts = [(-2.7 + i * .27, 2.93, 3.55 - .16 * abs(math.sin(i * .55))) for i in range(12)]; tube(pts, [.006] * 12, m("cord", (60, 60, 70), rough=.6))
    for p in pts: ball((p[0], p[1] - .02, p[2] - .05), .035, m("fairy", (255, 210, 130), emit=14), 16)
    ball((.3, .5, .012), (1.9, 1.2, .025), m("rug", (222, 206, 226), rough=1), 64)
    return dict(key=(.66, .74, 1), power=150, fill=.32, ev=1.25)

def lockers(cols):
    for i in range(9):
        x = -2.52 + i * .63
        if 3 <= i <= 4: continue
        for z0 in (.12, 1.42):
            box((x, 2.80, z0 + .63), (.61, .42, 1.26), m("lock", cols[(i + (z0 > 1)) % 2], rough=.32, metal=.25, coat=.3), .015)
            box((x, 2.585, z0 + .63), (.53, .02, 1.17), m("lock", cols[(i + (z0 > 1)) % 2], rough=.32, metal=.25, coat=.3), .012)
            for k in range(4): box((x, 2.572, z0 + 1.10 - k * .055), (.30, .012, .020), m("slot", (24, 40, 70), rough=.6), 0)
            box((x + .19, 2.56, z0 + .62), (.045, .035, .16), m("steel", (214, 216, 220), rough=.2, metal=.9), .012)
        box((x, 2.80, 2.76), (.63, .46, .06), m("locktop", (40, 74, 130), rough=.4), .01)

def school():
    room(m("wall", (244, 232, 206), rough=.85), tiles((226, 222, 212), (190, 204, 212)), base=(58, 92, 140))
    lockers(((52, 108, 178), (66, 124, 194)))
    door(-.315, 2.96, (188, 124, 76), 1.08, 2.6, (214, 216, 220), True, (226, 220, 206))
    box((0, 2.98, 3.12), (W3, .04, .12), m("stripe", (232, 168, 62), rough=.6), 0); box((0, 2.98, 3.28), (W3, .04, .08), m("stripe2", (52, 108, 178), rough=.6), 0)
    cyl((1.55, 2.94, 3.72), .27, .06, m("clockr", (50, 54, 66), rough=.4), rot=(math.pi / 2, 0, 0)); cyl((1.55, 2.90, 3.72), .23, .03, m("clockf", (252, 250, 244), rough=.4), rot=(math.pi / 2, 0, 0))
    box((1.55, 2.875, 3.79), (.022, .01, .15), m("ink", (40, 40, 48), rough=.6), 0); box((1.60, 2.875, 3.72), (.11, .01, .022), m("ink", (40, 40, 48), rough=.6), 0)
    box((-1.75, 2.96, 3.72), (1.35, .05, .62), wood((170, 116, 74), (140, 92, 58)), .01); box((-1.75, 2.93, 3.72), (1.23, .02, .50), m("cork", (206, 160, 108), rough=1), 0)
    for x, z, c, a in ((-2.15, 3.76, (250, 246, 236), .06), (-1.85, 3.70, (246, 196, 92), -.08), (-1.55, 3.76, (140, 194, 214), .04), (-1.28, 3.68, (236, 130, 120), -.05)): box((x, 2.915, z), (.22, .008, .29), m("note", c, rough=.8), 0, (0, a, 0))
    for y in (1.6, -.6): box((0, y, 4.96), (1.9, .42, .06), m("tube", (255, 250, 238), emit=4.5), .01); area((0, y, 4.85), (0, y, 0), 1.8, 95, (1, .97, .92), .5)
    for y in (2.0, .5, -1.0): box((2.70, y, 1.5), (.14, 1.1, 2.7), m("lock", (52, 108, 178), rough=.32, metal=.25, coat=.3), .02); box((-2.70, y, 1.5), (.14, 1.1, 2.7), m("lock", (66, 124, 194), rough=.32, metal=.25, coat=.3), .02)
    return dict(key=(1, .96, .90), power=330, fill=.6, ev=.15)

def desk_chair_row(y, xs):
    st = m("steel2", (120, 128, 140), rough=.3, metal=.8)
    for x in xs:
        box((x, y, .78), (.86, .56, .05), wood((214, 164, 108), (186, 134, 82)), .02); box((x, y, .70), (.74, .46, .10), m("tray", (120, 128, 140), rough=.4, metal=.5), .02)
        for dx in (-.36, .36):
            for dy in (-.2, .2): cyl((x + dx, y + dy, .38), .018, .76, st, bevel=0)
        box((x, y + .55, .48), (.46, .42, .04), m("seat", (64, 128, 186), rough=.4), .02, seg=4); box((x, y + .76, .86), (.46, .04, .36), m("seat", (64, 128, 186), rough=.4), .02, (-.12, 0, 0), 4)

def classroom():
    room(m("wall", (236, 226, 200), rough=.88), planks((186, 140, 96), (158, 112, 72)))
    box((.25, 2.95, 2.55), (3.5, .06, 1.75), wood((160, 108, 68), (128, 82, 50)), .015); box((.25, 2.92, 2.55), (3.34, .03, 1.59), m("board", (46, 92, 78), rough=.75), 0); box((.25, 2.86, 1.65), (3.4, .16, .05), wood((160, 108, 68), (128, 82, 50)), .01)
    ch = m("chalk", (232, 240, 232), rough=1); 
    tube([(-1.1 + i * .1, 2.90, 2.95 + .16 * math.sin(i * .9)) for i in range(12)], [.010] * 12, ch); 
    for k in range(3): tube([(-1.1, 2.90, 2.55 - k * .22), (-.1 - .2 * k, 2.90, 2.555 - k * .22)], [.010, .010], ch)
    tube([(1.0 + .30 * math.cos(a / 24 * math.tau), 2.90, 2.6 + .30 * math.sin(a / 24 * math.tau)) for a in range(25)], [.010] * 25, ch); tube([(1.0, 2.90, 2.6), (1.21, 2.90, 2.81)], [.01, .01], ch)
    for k, c in enumerate(((250, 250, 246), (246, 196, 92), (236, 130, 120))): cyl((-.3 + k * .15, 2.84, 1.70), .014, .10, m("stick", c, rough=1), rot=(0, math.pi / 2, 0), bevel=0)
    window(.9, 2.45, 1.5, 1.9, (222, 240, 255), strength=6, side="left"); window(-1.3, 2.45, 1.5, 1.9, (222, 240, 255), strength=6, side="left")
    box((1.55, 2.25, .55), (1.5, .62, 1.02), wood((150, 98, 62), (120, 76, 46)), .02); box((1.55, 2.25, 1.09), (1.66, .76, .06), wood((176, 122, 78), (140, 92, 56)), .015)
    ball((1.95, 2.2, 1.21), .085, m("apple", (214, 54, 48), rough=.25, coat=.6), 28); tube([(1.95, 2.2, 1.28), (1.965, 2.2, 1.34)], [.010, .008], m("leg", (96, 62, 42), rough=.5))
    for k, c in enumerate(((58, 108, 150), (232, 190, 96), (186, 74, 66))): box((1.25, 2.22, 1.145 + k * .055), (.36 - k * .02, .26, .05), m("book", c, rough=.6), .008, (0, 0, .1 * k))
    ball((2.35, 2.62, 1.42), .20, m("globe", (74, 140, 190), rough=.3, coat=.5)); cyl((2.35, 2.62, 1.16), .10, .04, m("brass", (206, 164, 90), rough=.25, metal=.9))
    desk_chair_row(1.25, (-1.95, -.75)); desk_chair_row(.45, (2.15,))
    for k, c in enumerate(((236, 130, 120), (246, 196, 92), (120, 180, 140), (110, 160, 214), (180, 140, 200))): box((-1.5 + k * .86, 2.97, 3.92), (.5, .02, .34), m("poster", c, rough=.8), .004)
    plant(-2.42, 2.55, 1.0)
    return dict(key=(1, .97, .90), power=420, fill=.55)

def office():                                     # the principal's office
    room(m("wall", (150, 172, 160), rough=.9), planks((150, 98, 64), (118, 74, 46)))
    box((0, 2.965, .70), (W3, .04, 1.25), wood((132, 84, 54), (104, 64, 40), (9, 9, 1.2)), .01); box((0, 2.94, 1.35), (W3, .09, .08), wood((132, 84, 54), (104, 64, 40)), .012)
    window(-1.45, 2.60, 1.30, 1.75, (255, 240, 210), strength=3.6)
    for k in range(9): box((-1.45, 2.90, 3.40 - k * .085), (1.22, .05, .012), m("blind", (250, 246, 236), rough=.6), 0, (.5, 0, 0))
    shelf(1.95, 2.76, 1.35, 3.05, 5, 11, (140, 90, 58))
    frame(.42, 2.72, .92, .70, (252, 246, 228), (190, 146, 74), art="text"); frame(.42, 2.00, .58, .46, (252, 246, 228), (70, 52, 44), art="text")
    dk = wood((128, 78, 50), (100, 58, 36)); box((-.25, 1.95, 1.00), (2.7, .95, .08), dk, .02); box((-.25, 1.62, .50), (2.5, .08, .92), dk, .012)
    for dx in (-.80, 0, .80): box((-.25 + dx, 1.57, .52), (.66, .03, .68), dk, .015)
    for dx in (-1.2, 1.2): box((-.25 + dx, 1.95, .48), (.12, .80, .96), dk, .012)
    box((-.25, 2.62, 1.35), (.78, .16, 1.15), m("leather", (92, 40, 38), rough=.35, coat=.3), .08, (-.08, 0, 0), 6)
    tube([(-1.25, 1.95, 1.05), (-1.25, 2.0, 1.36), (-1.12, 1.86, 1.52)], [.014] * 3, m("brass", (206, 164, 90), rough=.25, metal=.9)); cyl((-1.25, 1.95, 1.055), .11, .03, m("brass", (206, 164, 90), rough=.25, metal=.9)); tube([(-1.32, 1.82, 1.50), (-.86, 1.82, 1.50)], [.07, .07], m("green", (40, 124, 88), rough=.15, coat=.8, emit=.25)); point((-1.09, 1.78, 1.40), 9, rgb(255, 220, 160), .08)
    box((-.10, 1.72, 1.085), (.40, .04, .085), m("plate", (214, 176, 96), rough=.25, metal=.8), .012, (.25, 0, 0)); 
    for k in range(4): box((.55, 1.95, 1.055 + k * .012), (.34, .44, .010), m("paper", (252, 248, 238), rough=.9), 0, (0, 0, .05 * k))
    cyl((.88, 2.02, 1.14), .055, .18, m("mug", (70, 128, 138), rough=.3, coat=.4)); 
    for k in range(4): tube([(.88 + .02 * k - .03, 2.02, 1.2), (.86 + .035 * k - .03, 2.02, 1.40)], [.009, .009], m("pencil", ((236, 170, 78), (214, 92, 78), (58, 108, 150), (240, 234, 220))[k], rough=.5))
    ball((.0, .3, .012), (2.2, 1.4, .02), m("rug", (120, 52, 56), rough=1), 64); ball((.0, .3, .018), (2.0, 1.24, .02), m("rug3", (222, 180, 116), rough=1), 64); ball((.0, .3, .024), (1.92, 1.17, .02), m("rug", (120, 52, 56), rough=1), 64)
    return dict(key=(1, .92, .78), power=430, fill=.5, ev=.85)

def bank():
    room(m("wall", (232, 230, 226), rough=.7), tiles((236, 232, 224), (214, 208, 200), .9, .08, False))
    nv, gold = m("navy", (38, 62, 104), rough=.4), m("gold", (216, 172, 84), rough=.22, metal=.9)
    box((0, 2.96, 3.3), (W3, .08, 1.0), nv, 0); box((0, 2.90, 2.80), (W3, .06, .04), gold, 0); box((0, 2.90, 3.80), (W3, .06, .04), gold, 0)
    cyl((0, 2.88, 3.3), .30, .05, gold, rot=(math.pi / 2, 0, 0)); cyl((0, 2.85, 3.3), .25, .04, nv, rot=(math.pi / 2, 0, 0)); 
    mesh("roof", [(-.17, 2.82, 3.34), (.17, 2.82, 3.34), (0, 2.82, 3.46)], [(0, 1, 2)], gold); box((0, 2.82, 3.17), (.34, .02, .035), gold, 0)
    for dx in (-.11, 0, .11): box((dx, 2.82, 3.26), (.045, .02, .13), gold, 0)
    cyl((-2.35, 2.55, 2.5), .20, 5, m("marble", (244, 240, 234), rough=.15, coat=.5), bevel=0); cyl((2.35, 2.55, 2.5), .20, 5, m("marble", (244, 240, 234), rough=.15, coat=.5), bevel=0)
    for x in (-2.35, 2.35): cyl((x, 2.55, .12), .29, .24, gold); cyl((x, 2.55, 2.72), .24, .06, gold)
    wd = wood((146, 96, 62), (116, 72, 44)); box((0, 2.05, .56), (3.9, .60, 1.10), wd, .02); box((0, 2.02, 1.14), (4.1, .78, .07), m("marble2", (240, 236, 230), rough=.1, coat=.6), .015)
    for k in range(4): box((-1.42 + k * .95, 1.735, .58), (.80, .03, .82), wd, .02); box((-1.42 + k * .95, 1.72, .58), (.62, .03, .64), nv, .015)
    for x in (-1.0, 0, 1.0): box((x, 2.05, 1.72), (.90, .025, 1.05), m("glassp", (226, 240, 246), rough=.02, trans=.92), .006); 
    for x in (-1.48, -.5, .5, 1.48): box((x, 2.05, 1.70), (.04, .05, 1.12), gold, .006)
    box((0, 2.05, 2.27), (3.0, .06, .05), gold, .006)
    for x in (-1.0, 1.0): box((x, 2.32, 1.42), (.46, .04, .32), m("mon", (36, 38, 46), rough=.3), .015, (0, 0, .1)); box((x + .3, 1.85, 1.20), (.20, .12, .03), gold, .006)
    for x in (-1.5, 1.5): cyl((x, .75, .5), .028, 1.0, gold); cyl((x, .75, .02), .15, .04, gold); ball((x, .75, 1.03), .05, gold, 24)
    tube([(-1.5, .75, .92), (-1.95, 1.0, .68), (-2.5, 1.3, .92)], [.026] * 3, m("rope", (150, 36, 46), rough=.8)); tube([(1.5, .75, .92), (1.95, 1.0, .68), (2.5, 1.3, .92)], [.026] * 3, m("rope", (150, 36, 46), rough=.8))
    plant(-1.95, 1.62, .95, (58, 82, 124)); plant(2.0, 1.62, .95, (58, 82, 124))
    for x in (-1.3, 0, 1.3): cyl((x, .8, 4.97), .16, .05, m("spot", (255, 246, 226), emit=8)); point((x, .8, 4.75), 60, rgb(255, 240, 214), .15)
    return dict(key=(1, .97, .92), power=360, fill=.6)

def entry():                                      # front door at night (story sets call it "door")
    room(m("wall", (120, 98, 118), rough=.9), planks((112, 76, 62), (84, 54, 46)))
    door(0, 2.96, (148, 50, 52), 1.45, 3.0, glass=False); 
    for x in (-1.12, 1.12): window(x, 1.85, .42, 1.9, (52, 74, 138), bars=False, strength=1.3)
    cyl((0, 1.4, 4.7), .01, .6, m("cord", (40, 40, 44), rough=.6), bevel=0); ball((0, 1.4, 4.25), .20, m("globe2", (255, 214, 150), emit=5)); point((0, 1.4, 3.95), 105, rgb(255, 206, 140), .2)
    box((0, 2.2, .012), (1.5, .85, .03), m("mat", (150, 116, 78), rough=1), .01); box((0, 2.2, .018), (1.3, .65, .03), m("mat2", (110, 80, 56), rough=1), .01)
    box((-2.05, 2.90, 2.35), (1.0, .05, .16), wood((160, 108, 68), (128, 82, 50)), .01)
    for k, c in enumerate(((74, 110, 150), (206, 122, 72))): x = -2.32 + k * .5; ball((x, 2.82, 2.30), .03, m("brass", (206, 164, 90), rough=.25, metal=.9), 16); box((x, 2.78, 1.72), (.36, .16, 1.1), m("coat", c, rough=.95), .08, seg=6)
    box((2.05, 2.65, .84), (1.1, .42, .07), wood((150, 98, 64), (116, 72, 46)), .015); 
    for dx in (-.46, .46): box((2.05 + dx, 2.65, .41), (.07, .34, .82), wood((150, 98, 64), (116, 72, 46)), .01)
    table_lamp(2.30, 2.65, .88, True, 26); frame(2.05, 2.45, .60, .72, (226, 180, 130), art="hills"); 
    return dict(key=(.80, .80, 1), power=150, fill=.32, ev=1.0)

SETS = dict(living=living, kitchen=kitchen, hallway=hallway, bedroom=bedroom, school=school, classroom=classroom, office=office, bank=bank, door=entry)

def shoot(name, out):
    C.clear(); sc = reset(224, 1620, 2880, False)
    L = SETS[name]()
    cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
    cam.sensor_fit = "VERTICAL"; cam.angle = math.radians(41)
    co.location = (0, -6.6, 1.95); co.rotation_euler = (math.radians(90), 0, 0); cam.shift_y = -.035
    area((-4.6, -5.2, 4.6), (0, 1.6, 1.0), 2.6, L["power"], L["key"])
    area((4.5, -5.5, 2.6), (0, 1.6, 1.2), 4.0, L["power"] * L["fill"] * .5, (.88, .93, 1))
    world((.80, .86, 1), .22 * L["fill"])
    for o in bpy.context.scene.objects:                                  # lights stay invisible to the camera
        if o.type == "LIGHT": o.visible_camera = False
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = L.get("ev", .45)
    sc.cycles.max_bounces = 8
    render(os.path.join(out, "set_" + name + ".png"))

if __name__ == "__main__":
    a = args()
    for n in a[1:] or list(SETS): shoot(n, a[0]); print("DONE", n, flush=True)
