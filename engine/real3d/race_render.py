"""Marble race on a real wooden board. 1 unit = 1 cm in board space, whole scene scaled by .1. Extra: --meta FILE writes screen positions of the marbles."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, json, math
from mathutils import Vector, Quaternion
from kit import *
A = args('/tmp/race'); here = os.path.dirname(os.path.abspath(__file__)); d = json.load(open(os.path.join(here, os.environ.get('RACE', 'race.json')))); FPS = 30; S = .1; F = d['frames']; R = d['R']; W = d['W']; fin = d['fin']
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
TF = d['tf']; END = TF[3] + 3.4; LEN = fin + 21
P = lambda x, y, z=0: Vector((x * S, -y * S, z * S))
root = bpy.data.objects.new('board', None); sc.collection.objects.link(root); parts = []
birch = mat('board', d.get('board', (.014, .018, .070)), .42, 0); ink = mat('ink', (.95, .66, .32), .4, 0, Emission_Color=(1, .62, .28, 1), Emission_Strength=.55); walnut = mat('gold', (.83, .52, .20), .20, Metallic=1); brass = mat('brass', (.80, .56, .24), .18, Metallic=1); RC = d.get('wheelc', (.95, .05, .16)); red = mat('red', RC, .2, .8, Emission_Color=(*RC, 1), Emission_Strength=.5); white = mat('white', (.86, .85, .82), .4); black = mat('black', (.02, .02, .025), .4)
parts.append(box('base', ((W + 3) * S, (LEN + 8) * S, 2 * S), P(0, LEN / 2 - 4, -1), birch, .03))
for q in (-1, 1): parts.append(box('side', (1.6 * S, (LEN + 8) * S, 5.2 * S), P(q * (W / 2 + .8), LEN / 2 - 4, .6), walnut, .04))
parts.append(box('top', ((W + 3.2) * S, 1.6 * S, 5.2 * S), P(0, -8, .6), walnut, .04)); parts.append(box('bot', ((W + 3.2) * S, 1.6 * S, 5.2 * S), P(0, LEN, .6), walnut, .04))
for a, b, c, e in d['rail']:
    l = math.hypot(c - a, e - b); parts.append(box('rail', ((l + .7) * S, .7 * S, 2.6 * S), P((a + c) / 2, (b + e) / 2, 1.3), walnut, .02, rot=(0, 0, -math.atan2(e - b, c - a))))
PG = []
for q, (x, y) in enumerate(d['peg']):
    pm = mat('peg%d' % q, (.80, .56, .24), .18, Metallic=1, Emission_Color=(1, .62, .22, 1), Emission_Strength=0); PG.append((pm.node_tree.nodes['Principled BSDF'].inputs, [])); parts.append(cyl(.42 * S, 3.0 * S, P(x, y, 1.5), pm, .008)); parts.append(cyl(.62 * S, .16 * S, P(x, y, .08), pm, .004))
BP = []
for q, (x, y) in enumerate(d.get('bump', [])):   # rubber bumpers: a dark post with a glowing ring and cap that flash when a marble strikes them
    bm_ = mat('bump%d' % q, (.02, .30, .32), .3, .6, Emission_Color=(.02, .75, .85, 1), Emission_Strength=.5); BP.append((bm_.node_tree.nodes['Principled BSDF'].inputs, [])); br = d['br']
    parts.append(cyl(br * S, 2.6 * S, P(x, y, 1.3), mat('rub', (.012, .014, .03), .35, .5), .03, 64)); parts.append(cyl(br * 1.0 * S, .5 * S, P(x, y, 2.1), bm_, .02, 64)); parts.append(cyl(br * .62 * S, .3 * S, P(x, y, 2.68), bm_, .02, 64)); parts.append(cyl(br * .3 * S, .3 * S, P(x, y, 2.78), walnut, .01, 48))
WH = []
for x, y, l, w in d['wheel']:
    h = cyl(1.1 * S, 3.2 * S, P(x, y, 1.6), brass, .01); parts.append(h); e = bpy.data.objects.new('wh', None); sc.collection.objects.link(e); e.location = P(x, y, 0); e.parent = root; WH.append(e)
    for q in range(2): b = box('blade', (2 * l * S, .7 * S, 2.2 * S), (0, 0, 1.4 * S), red, .02, rot=(0, 0, q * math.pi / 2)); b.parent = e
gate = box('gate', (W * S, .7 * S, 2.4 * S), P(0, 6.1, 1.3), red, .02); gate.parent = root
fy = fin - .4   # chequered line painted at the mouth of the final funnel
for q in range(7):
    for z in range(2): parts.append(box('chk', (.5 * S, .5 * S, .02), P(-1.5 + q * .5, fy + z * .5, .02), black if (q + z) % 2 else white))
def label(s, x, y, size, m):
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.size = size * S; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = .004; o = bpy.data.objects.new('t', c); sc.collection.objects.link(o); o.data.materials.append(m); o.location = P(x, y, .06); parts.append(o)
for q in range(4): label(str(q + 1), 4.6, fin + 13.6 - 3.1 * q, 2.4, ink)
label('FINISH', -7.6, fin + 2.2, 2.4, ink)
for o in parts: o.parent = root
root.rotation_euler = (d['tilt'], 0, 0)
# marbles: solid colour with a pale band, so that rolling can be seen
COL = [(.01, .42, 1), (1, .22, .01), (.02, .80, .16), (.52, .06, 1)]; MB = []; Q = []
for k in range(4):
    m = mat('m%d' % k, COL[k], .06, 1); nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; tc = N('ShaderNodeTexCoord'); sx = N('ShaderNodeSeparateXYZ'); ab = N('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; lt = N('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = .22 * R * S; mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (*COL[k], 1); mx.inputs[7].default_value = (.92, .91, .87, 1)
    L(tc.outputs['Object'], sx.inputs[0]); L(sx.outputs['Z'], ab.inputs[0]); L(ab.outputs[0], lt.inputs[0]); L(lt.outputs[0], mx.inputs['Factor']); L(mx.outputs[2], nt.nodes['Principled BSDF'].inputs['Base Color']); L(mx.outputs[2], nt.nodes['Principled BSDF'].inputs['Emission Color']); nt.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = .55
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R * S, segments=64, ring_count=32); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(m); o.parent = root; o.rotation_mode = 'QUATERNION'; MB.append(o)
    q = Quaternion((1, .4 * k, .3)); q.normalize(); qs = [q.copy()]   # rolling without slipping: turn about the axis across the direction of travel
    for a, b in zip(F, F[1:]):
        v = Vector((b[0][k][0] - a[0][k][0], -(b[0][k][1] - a[0][k][1]), 0)); l = v.length
        if l > 1e-5: q = Quaternion(Vector((-v.y, v.x, 0)).normalized(), l / R) @ q
        qs.append(q.copy())
    Q.append(qs)
# room below, far out of focus
if d.get('cam', {}).get('table'):   # the board lies on a dark walnut table with a string of warm bulbs around it, so nothing around it is empty
    wd = wood('table', (.030, .010, .006), (.16, .060, .024), .34, (.35, 3.2, 3.2), .10); bulb = mat('bulb', (1, .7, .35), .3, 0, Emission_Color=(1, .55, .20, 1), Emission_Strength=9); cap = mat('cap', (.03, .02, .02), .4)
    for q in range(-9, 10): o = box('plank', (13.6 * S, 60 * S, 1.2 * S), (0, 0, 0), wd, .02); o.parent = root; o.rotation_euler = (0, 0, math.pi / 2); o.scale = (1, (LEN + 160) / 60, 1); o.location = P(q * 14, LEN / 2, -3.2); o.rotation_euler = (0, 0, 0)
    pts = [(-30 + 6.6 * n, -17 - 3.2 * math.sin(n * 1.3)) for n in range(10)] + [(-30 + 6.6 * n, LEN + 9 + 2.6 * math.sin(n * 1.7)) for n in range(10)] + [(q * (W / 2 + 6.5 + 1.6 * math.sin(n * 2.1)), 2 + 11 * n) for q in (-1, 1) for n in range(int(LEN / 11))]
    for x, y in pts:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.85 * S, segments=32, ring_count=16); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(bulb); o.parent = root; o.location = P(x, y, -1.7); c = cyl(.45 * S, .9 * S, P(x + 1.1, y, -1.9), cap, .004, rot=(0, math.pi / 2, 0)); c.parent = root
fl = mat('floor', (.020, .010, .040), .35); box('fl', (260, 400, 1), (0, 60, -12), fl)
world(0); bg = sc.world.node_tree; bg.links.clear(); N_ = bg.nodes.new; tc_ = N_('ShaderNodeTexCoord'); sx_ = N_('ShaderNodeSeparateXYZ'); rp_ = N_('ShaderNodeValToRGB'); k_ = rp_.color_ramp   # soft gradient sky for the gold to reflect, no lamps in it
k_.elements[0].position = .35; k_.elements[0].color = (.10, .06, .30, 1); k_.elements[1].position = .95; k_.elements[1].color = (.10, .16, .42, 1); q_ = k_.elements.new(.62); q_.color = (1, .62, .38, 1)
bg.links.new(tc_.outputs['Generated'], sx_.inputs[0]); bg.links.new(sx_.outputs['Y'], rp_.inputs[0]); b_ = bg.nodes['Background']; bg.links.new(rp_.outputs[0], b_.inputs[0]); b_.inputs[1].default_value = .42; bg.links.new(b_.outputs[0], bg.nodes['World Output'].inputs[0]); LG = []
for q in range(3): LG += [area((-9, 4 - 11 * q, 7), (0, -2 - 11 * q, 0), 2, 9, 1250, (1, .72, .46)), area((9, 1 - 11 * q, 7), (0, -5 - 11 * q, 0), 2, 9, 1250, (.48, .56, 1))]

cam = bpy.data.cameras.new('c'); C = bpy.data.objects.new('c', cam); sc.collection.objects.link(C); C.parent = root; sc.camera = C; cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 24; cam.lens = 33; cam.dof.use_dof = True; cam.dof.aperture_fstop = 2.8; cam.clip_start = .01; cam.clip_end = 300
import numpy as np   # camera path: smoothed forwards and backwards, so it leads the marbles instead of lagging behind them
raw = []; K = dict(pan=1, wide=0, settle=0, push=1.6); K.update(d.get('cam', {}))   # optional per-race camera: pan = share of the sideways follow, wide = cm further back at the finish, settle = s before the win when the camera is already on the finish, push = length of the last push-in
for i_, f in enumerate(F):
    ys = sorted((b[1] for b in f[0]), reverse=True); raw.append(max(9, min(.6 * ys[0] + .4 * ys[1] + 2.5, fin - 1)))
    if K['settle']: u_ = max(0, min(1, (i_ / 60 - TF[0] + K['settle'] + 1.2) / 1.2)); raw[-1] += (fin - 1 - raw[-1]) * u_ * u_ * (3 - 2 * u_)
kw = np.exp(-.5 * (np.arange(-60, 61) / 20) ** 2); kw /= kw.sum(); CY = np.convolve(np.pad(raw, 60, mode='edge'), kw, 'valid'); lx = []
for f in F: b = sorted(f[0], key=lambda v: -v[1]); lx.append(.45 * b[0][0] + .3 * b[1][0] + .15 * b[2][0] + .1 * b[3][0])
CX = np.clip(np.convolve(np.pad(lx, 60, mode='edge'), kw, 'valid') * .75, -6.5, 6.5) * K['pan']
for t_, a_, b_h, j_, x_ in d['hits']:   # which peg was struck, by whom, how hard: it flashes in that marble's colour
    who = [q for q in (a_, b_h) if str(q) != 'peg']
    if len(who) == 1 and str(who[0]).isdigit():
        k = int(who[0]); mx_, my_ = F[min(int(t_ * 60), len(F) - 1)][0][k][:2]; q = min(range(len(PG)), key=lambda q: (d['peg'][q][0] - mx_) ** 2 + (d['peg'][q][1] - my_) ** 2)
        if (d['peg'][q][0] - mx_) ** 2 + (d['peg'][q][1] - my_) ** 2 < (R + 1.7) ** 2: PG[q][1].append((t_, k, min(1, j_ / 60)))
for t_, a_, b_h, j_, x_ in d['hits']:
    who = [q for q in (a_, b_h) if str(q) != 'bump']
    if len(who) == 1 and str(who[0]).isdigit():
        k = int(who[0]); mx_, my_ = F[min(int(t_ * 60), len(F) - 1)][0][k][:2]; q = min(range(len(BP)), key=lambda q: (d['bump'][q][0] - mx_) ** 2 + (d['bump'][q][1] - my_) ** 2); BP[q][1].append((t_, k, min(1, j_ / 60)))
def setframe(fr):
    for inp, hs in BP:
        now = [(math.exp(-(fr / FPS - t_) / .30) * (.5 + .5 * v), k) for t_, k, v in hs if t_ <= fr / FPS + .01]; g, k = max(now, default=(0, 0)); inp['Emission Strength'].default_value = .5 + 3.5 * g; inp['Emission Color'].default_value = (*[(.02, .75, .85)[v] * (1 - g) + COL[k][v] * g for v in range(3)], 1)
    for inp, hs in PG:
        now = [(math.exp(-(fr / FPS - t_) / .28) * (.35 + .65 * v), k) for t_, k, v in hs if t_ <= fr / FPS + .01]; g, k = max(now, default=(0, 0)); inp['Emission Strength'].default_value = 3.2 * g; inp['Emission Color'].default_value = (*COL[k], 1)
    j = max(0, min(fr * 2, len(F) - 1)); f = F[j]; t = fr / FPS
    for k, o in enumerate(MB): o.location = P(f[0][k][0], f[0][k][1], R); o.rotation_quaternion = Q[k][j]
    for e, a in zip(WH, f[1]): e.rotation_euler = (0, 0, -a)
    u = max(0, min(1, (t - 2.05) / .15)); gate.location = P(0, 6.1, 1.3 - 2.75 * u * u)   # the gate sinks into the board and is flush at 2.2 s, when the simulation lets go
    cy = CY[j]; intro = max(0, 1 - t / 2.6) ** 2; e = max(0, min(1, (t - TF[3] - .1) / K['push'])); e = e * e * (3 - 2 * e); cy += 3.5 * e; cx = CX[j] * (1 - e); w_ = max(0, min(1, (t - TF[0] + 1.6) / 1.2)); z = 47 - 15 * intro - 8 * e + K['wide'] * w_ * w_ * (3 - 2 * w_) * (1 - e); loc = P(cx * .6 + 4 * intro, cy + 21 + 1 * intro - 3 * e, z); C.location = loc; tgt = P(cx, cy - .5, 0); C.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cam.dof.focus_distance = (tgt - loc).length
setup(A); TOTAL = int(END * FPS); print('TOTAL', TOTAL)
meta = os.environ.get('META')
if meta:
    from bpy_extras.object_utils import world_to_camera_view as wv
    o = []
    for fr in range(TOTAL): setframe(fr); bpy.context.view_layer.update(); o.append([[round(v, 4) for v in wv(sc, C, m.matrix_world.translation)[:2]] for m in MB])
    json.dump(o, open(meta, 'w'))
run(A, setframe, [*MB, *WH, gate, C], TOTAL)
