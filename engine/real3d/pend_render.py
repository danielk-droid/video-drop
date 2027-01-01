"""Pendulum wave (pend.json): twelve glowing balls in one row, in real time. First and last picture match, so the video loops. 1 unit = 2.5 cm."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, json, math, colorsys, bisect
import numpy as np
from mathutils import Vector
from kit import *
from stage import *
A = args('/tmp/pend'); here = os.path.dirname(os.path.abspath(__file__)); d = json.load(open(os.path.join(here, 'pend.json'))); FPS = 30; B = d['balls']; N = d['N']; X = d['X']; CYC = d['cycle']
REL = 1.3; END = 16.6; CUTS = []; r = .74; SP = 1.9; ZB = 2.3
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; stage(wall_y=40, win=(6, 21), span=170)
def hue(u): return colorsys.hsv_to_rgb((.055 - .46 * u) % 1, .97, 1)   # amber, red, magenta, violet, blue
COL = [tuple(v ** 1.6 for v in hue(k / (N - 1))) for k in range(N)]
BALL = []; MATS = []; PIV = []; brass = mat('brass', (.80, .55, .24), .2, Metallic=1); thread = mat('thread', (.50, .47, .45), .5, Emission_Color=(1, .9, .8, 1), Emission_Strength=.05)
for k, q in enumerate(B):   # ball 0 (longest string) is nearest to us
    y = k * SP; e = bpy.data.objects.new('piv', None); sc.collection.objects.link(e); e.location = (0, y, ZB + q['L']); PIV.append(e)
    m = mat('b%d' % k, COL[k], .08, 1, Emission_Color=(*COL[k], 1), Emission_Strength=.3); MATS.append(m); bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=96, ring_count=48); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(m); o.parent = e; o.location = (0, 0, -q['L']); BALL.append(o)
    cap = cyl(.13, .22, (0, 0, -q['L'] + r + .05), brass, .03, 24); cap.parent = e
    for s in (-1, 1):   # two threads in a V: the ball can only swing sideways
        t = tube([(0, s * .55, -.04), (0, 0, -q['L'] + r + .14)], .018, thread, 3); t.parent = e
BUP = .98   # the bar slopes, so each ball hangs from its own level crosspiece, and a short stem joins that to the bar
hang = [(0, k * SP, ZB + q['L'] + BUP) for k, q in enumerate(B)]; a, b = hang[0], hang[-1]; top = [(0, -.9, a[2] + .9 * (a[2] - hang[1][2]) / SP)] + hang + [(0, b[1] + .9, b[2] - .26)]
for k, q in enumerate(B): cyl(.085, 1.36, (0, k * SP, ZB + q['L']), brass, .03, 24, (math.pi / 2, 0, 0)); cyl(.065, BUP, (0, k * SP, ZB + q['L'] + BUP / 2), brass, 0, 24)
def smoothline(P, n=10):
    P = [Vector(p) for p in P]; P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; o = []
    for a, b, c, e in zip(P, P[1:], P[2:], P[3:]): o += [tuple(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - e) * u * u + (3 * b - a - 3 * c + e) * u ** 3)) for u in (i / n for i in range(n))]
    return o + [tuple(P[-2])]
bar = tube(smoothline(top), .17, brass, 8); [tube([(0, p_[1], p_[2]), (0, p_[1], 70)], .045, brass, 4) for p_ in (top[0], hang[5], top[-1])]
strip = glow('strip', (1, .80, .55), 1.1); box('strip', (.16, (N - 1) * SP + 2.4, .03), (0, (N - 1) * SP / 2, .012), strip, .01)   # the light line on the table: every ball flares as it crosses it
gm = glow('plate', (1, .80, .55), .5, (.25, .2, .16)); PL = box('plate', (.16, (N - 1) * SP + 2.2, 3.5), (0, 0, 0), gm, .06); PX = -X + r + .08; slot = box('slot', (.34, (N - 1) * SP + 2.5, .012), (PX, (N - 1) * SP / 2, .008), mat('slot', (.005, .005, .006), .6))
mid = (N - 1) * SP / 2
LG = [area((-14, -10, 22), (0, mid, 2), 10, 10, 2600, (1, .76, .56)), area((18, 20, 18), (0, mid, 3), 4, 22, 4200, (.40, .52, 1)), area((-16, 30, 14), (0, 14, 3), 4, 14, 1500, (1, .35, .62))]
for o in LG: o.visible_glossy = False
SB = area((-8, -26, 30), (0, mid, 2), 7, 7, 900, (1, .95, .9)); SB.visible_diffuse = False
UL = [area((0, k * SP, .05), (0, k * SP, 3), .5, .5, 0, COL[k]) for k in range(N)]
cam = bpy.data.cameras.new('c'); C = bpy.data.objects.new('c', cam); sc.collection.objects.link(C); sc.camera = C; cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 24; cam.dof.use_dof = True; cam.clip_start = .05; cam.clip_end = 500
ease = lambda u: (lambda v: v * v * v * (v * (6 * v - 15) + 10))(max(0, min(1, u)))
# camera stations: time, azimuth, elevation, distance, target y, target z, lens
ST = [(0, -15, 31, 27, 8.4, 3.6, 44), (2.2, -15, 31, 27, 8.4, 3.6, 44), (5.2, 3, 40, 27, 8.8, 3.0, 44), (8.3, -40, 22, 28, 9.3, 3.4, 27.5), (11.2, -4, 24, 27, 8.2, 4.0, 44), (14.2, -15, 31, 27, 8.4, 3.6, 44), (END, -15, 31, 27, 8.4, 3.6, 44)]
def station(t):
    for a, b in zip(ST, ST[1:]):
        if t <= b[0]: u = ease((t - a[0]) / (b[0] - a[0])); return [p + (q - p) * u for p, q in zip(a[1:], b[1:])]
    return ST[-1][1:]
def theta(k, s): T = B[k]['th']; q = max(0, min(CYC, s)) / d['dt']; i = min(int(q), len(T) - 2); return T[i] + (T[i + 1] - T[i]) * (q - i)
def setframe(fr):
    t = fr / FPS; s = t - REL; lit = 0
    for k in range(N):
        PIV[k].rotation_euler = (0, -theta(k, s), 0); c = B[k]['cross']; i = bisect.bisect(c, min(s, CYC)) - 1; h = min(s, 99) - c[i] if i >= 0 else 9
        g = math.exp(-max(0, h) / .11) * min(1, h / .02 + .3) if i >= 0 else 0; held = math.exp(-max(0, s - CYC) / .5) if s >= CYC else 0; b = MATS[k].node_tree.nodes['Principled BSDF']; b.inputs['Emission Strength'].default_value = .30 + 2.3 * g + 1.2 * held; UL[k].data.energy = 60 * g + 50 * held
    down = ease((s + .10) / .10) if s < CYC / 2 else 1 - ease((s - CYC + .05) / .08); PL.location = (PX, mid, ZB - .65 - 3.7 * down); gm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = .5 + (1.9 * math.exp(-(s - CYC) / .25) if s >= CYC else 0)
    az, el, dist, ty, tz, lens = station(t); a, e = math.radians(az), math.radians(el); tgt = Vector((0, ty, tz)); loc = tgt + Vector((dist * math.sin(a) * math.cos(e), -dist * math.cos(a) * math.cos(e), dist * math.sin(e))); C.location = loc; C.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens; cam.dof.focus_distance = (Vector((0, 6.5, ZB)) - loc).dot((tgt - loc).normalized()); cam.dof.aperture_fstop = 5
setup(A); print('TOTAL', int(END * FPS)); run(A, setframe, [*PIV, PL, C], int(END * FPS), cuts=CUTS)
