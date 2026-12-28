"""The other story sets in the photo-real style of bl_real.py, rendered once.
PH=folder with the scanned files  blender -b --python-exit-code 1 -P bl_rooms.py -- OUTDIR [set ...]
The layouts come from bl_sets.py, so SPOTS, cuts and characters fit unchanged; here they get scanned materials, real windows and real light."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from bl_common import *
import bl_real as R, bl_sets as S

NIGHT = ("hallway", "bedroom", "door")
HOLES = {"living": [(-1.55, 2.55, 1.15, 1.75)], "kitchen": [(-1.15, 2.62, 1.35, 1.45)], "bedroom": [(1.35, 2.55, 1.35, 1.75)], "door": [(-1.12, 1.85, .42, 1.9), (1.12, 1.85, .42, 1.9)]}      # x, z, width, height
CLOTH = {"sofa", "sofac", "cush", "rug", "rug2", "rug3", "runner", "runner2", "duvet", "fold", "pillow", "matt", "coat", "mat", "mat2", "rope"}
now = [None]
old_m = S.m
lin = lambda c, k=1.0: tuple(round(min(1, v * k), 3) for v in rgb(*c))

def m(name, color, **k):
    if name == "wall": return R.scan("white_plaster_02", 2.6, lin(color, 1.55), rough=1.0, bump=.16, even=.72)
    if name == "curtain":                                                # thin linen: light comes through a little
        q = old_m(name, color, rough=.95); b = q.node_tree.nodes["Principled BSDF"]; b.inputs["Subsurface Weight"].default_value = .4; b.inputs["Subsurface Radius"].default_value = (.12, .10, .08); return q
    if now[0] == "school" and name in ("door", "tile", "lock", "glass"): return school_stuff(name, color, k)
    if name in CLOTH: return R.scan("poly_wool_herringbone", .9 if "rug" in name else .55, lin(color, 1.25), bump=1.6, sat=.15, val=2.6 if min(color) > 225 else 1.5)
    if name == "sky": return old_m(name, color, **{**k, "emit": .001})
    return old_m(name, color, **k)

def school_stuff(name, color, k):
    if name == "door": return R.scan("oak_wood_planks", 2.6, (.62, .40, .24), rough=.55, bump=.4, coat=.4, turn=(0, math.pi / 2, 0))
    if name == "glass": return old_m(name, (150, 176, 186), rough=.06, coat=1)
    q = old_m(name, tuple(int(v * (.80 if name == "tile" else .72)) for v in color), **{**k, "rough": .22 if name == "tile" else .38}); nt = q.node_tree; b = nt.nodes["Principled BSDF"]; N = nt.nodes.new
    geo, fine, big, mr, bp = N("ShaderNodeNewGeometry"), N("ShaderNodeTexNoise"), N("ShaderNodeTexNoise"), N("ShaderNodeMapRange"), N("ShaderNodeBump")
    fine.inputs["Scale"].default_value = 90 if name == "tile" else 260; big.inputs["Scale"].default_value = 3.5; big.inputs["Detail"].default_value = 8
    for t in (fine, big): nt.links.new(geo.outputs["Position"], t.inputs["Vector"])
    mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = .35, .7, .10 if name == "tile" else .28, .42 if name == "tile" else .55      # years of wiping and touching
    nt.links.new(big.outputs[0], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs["Roughness"])
    if name == "lock": bp.inputs["Strength"].default_value = .06; nt.links.new(fine.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])       # powder coat
    else:                                                                # speckled vinyl
        hs, sp = N("ShaderNodeHueSaturation"), N("ShaderNodeMapRange"); hs.inputs["Color"].default_value = b.inputs["Base Color"].default_value; sp.inputs[1].default_value, sp.inputs[2].default_value, sp.inputs[3].default_value, sp.inputs[4].default_value = .4, .65, .82, 1.06
        nt.links.new(fine.outputs[0], sp.inputs[0]); nt.links.new(sp.outputs[0], hs.inputs["Value"]); nt.links.new(hs.outputs[0], b.inputs["Base Color"])
    return q

def wood(c1, c2, scale=(1, 9, 9), rough=.45, coat=.15):
    a, b, c = rgb(*c1); up = scale[2] < scale[0]; deep = scale[1] < scale[0] and not up
    turn = (0, math.pi / 2, 0) if up else math.pi / 2 if deep else 0.0
    return R.scan("oak_wood_planks", 2.6, tuple(round(min(1, v), 2) for v in (a * 1.9, b * 2.6, c * 3.4)), rough=.62, bump=.6, coat=.25, turn=turn)

def planks(c1, c2, w=.32, rough=.35):
    a, b, c = rgb(*c1)
    return lambda: R.box((0, -2.2, -.05), (6.2, 10.8, .1), R.scan("herringbone_parquet", 2.3, tuple(round(min(1, v), 2) for v in (a * 1.9, b * 2.4, c * 3.0)), rough=.62, coat=.22), 0)

def room(wall, floor, base=(246, 242, 234), left=True, right=True, ceiling=True):
    """walls with real openings where the windows are"""
    W, H = S.W3, S.H3; xs = sorted({-W / 2 - .1, W / 2 + .1, *(x + q * w / 2 for x, z, w, h in HOLES.get(now[0], ()) for q in (-1, 1))})
    for a, b in zip(xs, xs[1:]):
        gap = next(((z - h / 2, z + h / 2) for x, z, w, h in HOLES.get(now[0], ()) if abs((a + b) / 2 - x) < w / 2), None)
        for lo, hi in (((0, gap[0]), (gap[1], H)) if gap else ((0, H),)): R.box(((a + b) / 2, 3.14, (lo + hi) / 2), (b - a, .28, hi - lo), wall, 0)
    if left and now[0] == "classroom":                                   # two tall windows on the left wall, sun comes in there
        for y0, y1, z0, z1 in ((-7.5, -2.05, 0, H), (-.55, .15, 0, H), (1.65, 3.2, 0, H), (-2.05, -.55, 0, 1.5), (.15, 1.65, 0, 1.5), (-2.05, -.55, 3.4, H), (.15, 1.65, 3.4, H)): R.box((-W / 2 - .05, (y0 + y1) / 2, (z0 + z1) / 2), (.1, y1 - y0, z1 - z0), wall, 0)
    elif left: R.box((-W / 2 - .05, -2, H / 2), (.1, 10.4, H), wall, 0)
    if right: R.box((W / 2 + .05, -2, H / 2), (.1, 10.4, H), wall, 0)
    if ceiling: R.box((0, -2, H + .05), (W + .4, 10.4, .1), S.m("ceil", (246, 243, 238), rough=.9), 0)
    floor(); b = S.m("base", base, rough=.4, coat=.15)
    box((0, 2.97, .10), (W, .07, .20), b, .012)
    for q, on in ((-1, left), (1, right)):
        if on: box((q * (W / 2 - .03), -2, .10), (.07, 10, .20), b, .012)
    if now[0] not in ("bank",):                                          # crown moulding
        box((0, 2.94, H - .08), (W, .12, .16), b, .04); box((0, 2.97, H - .22), (W, .06, .08), b, .02)

def window(x, z, w, h, sky, wall_y=3.0, bars=True, strength=3.0, frame=(250, 248, 244), side=None):
    """deep sash window with the real yard behind it"""
    fr = S.m("frame", frame, rough=.38, coat=.15)
    P = (lambda a, d, zz: (a, wall_y - d, zz)) if side is None else (lambda a, d, zz: (-S.W3 / 2 + d, a - (.3 if a > 0 else 0) + (0 if a > 0 else 0), zz))
    T = (lambda a, d, zz: (a, d, zz)) if side is None else (lambda a, d, zz: (d, a, zz))
    if side: x = .90 if x > 0 else -1.30; P = lambda a, d, zz: (-S.W3 / 2 + d, a, zz)
    for q in (-1, 1): box(P(x + q * (w / 2 + .05), .03, z), T(.13, .08, h + .24), fr, .015); box(P(x + q * (w / 2 - .02), -.10, z), T(.05, .20, h), fr, .006)
    box(P(x, .03, z + h / 2 + .07), T(w + .30, .10, .16), fr, .02); box(P(x, .07, z - h / 2 - .04), T(w + .36, .24, .07), fr, .02)
    if bars: box(P(x, -.14, z), T(w, .06, .07), fr, .01); box(P(x, -.14, z), T(.045, .05, h), fr, .008)

def plant(x, y, s=1.0, pot=None, z=0.0):
    big = s > .6; R.item("potted_plant_01" if big else "potted_plant_04", (x, y, z), .6 + x, s * (1.05 if big else 2.3))

def frame(x, z, w, h, inner, col=(120, 78, 50), y=2.98, art=None):
    if art == "hills" and w > .6: R.item("fancy_picture_frame_01", (x, y, z - h / 2), 0, h * 1.05); return
    old_frame(x, z, w, h, inner, col, y, art)
old_frame = S.frame

def clear_pictures():
    """the flat moon and stars of the cartoon set are not needed: the sky is a photo now"""
    for o in list(bpy.context.scene.objects):
        if o.type == "MESH" and any(s.material and s.material.name.split(".")[0] in ("moon", "star", "sky") for s in o.material_slots): o.hide_render = True

S.m, S.wood, S.planks, S.room, S.window, S.plant, S.frame = m, wood, planks, room, window, plant, frame

def make(name):
    def f():
        now[0] = name; S.C.clear(); S.SETS[name](); clear_pictures(); night = name in NIGHT
        R.outside("school_quad", .035 if night else .42, math.radians(71))
        if night:                                                        # the same yard by moonlight
            nt = bpy.context.scene.world.node_tree; bg = nt.nodes["Background"]; hs, mx = nt.nodes.new("ShaderNodeHueSaturation"), nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
            hs.inputs["Saturation"].default_value = .15; mx.inputs[7].default_value = (.16, .30, .85, 1); nt.links.new(bg.inputs[0].links[0].from_socket, hs.inputs["Color"]); nt.links.new(hs.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], bg.inputs[0])
        if night: R.sun((.62, -1.0, -.62) if name != "bedroom" else (-.62, -1.0, -.62), 1.1, (.45, .60, 1), 1.0)
        elif name == "classroom": R.sun((1.0, .12, -.72), 8, (1, .82, .60))
        else: R.sun((.62, -1.0, -.62), 8, (1, .80, .56))
        for x, z, w, h in HOLES.get(name, ()): area((x, 2.88, z), (x * .4, 0, .6), w, 14 if night else 60, (.5, .64, 1) if night else (.92, .96, 1), h)
        if name == "classroom":
            for y in (-1.3, .9): area((-2.7, y, 2.45), (0, y, .8), 1.5, 70, (.92, .96, 1), 1.9)
        area((-2.6, -4.6, 4.3), (0, 1.6, .8), 2.4, 95 if night else 260, (1, .78, .56) if night else (1, .90, .76)); area((2.6, -5.0, 2.6), (0, 1.6, 1.2), 3.0, 40 if night else 60, (.62, .72, 1) if night else (.88, .93, 1))
        return dict(ev=.95 if night else -.05 if name == "school" else .55, beam=0 if night or name in ("school", "bank") else 7.0)
    return f

R.SETS.clear(); R.SETS.update({n: make(n) for n in S.SETS if n != "office"})
if __name__ == "__main__":
    a = args()
    for n in a[1:] or list(R.SETS): R.shoot(n, a[0]); print("DONE", n, flush=True)
