"""Marble drop board standing on a walnut table in the dark room. 1 unit = 10 cm of the simulation; the board leans back 30 degrees. --meta through env META."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, json, math, colorsys
from mathutils import Vector, Quaternion, Euler
from kit import *
from stage import *
import numpy as np
A = args('/tmp/drop'); here = os.path.dirname(os.path.abspath(__file__)); d = json.load(open(os.path.join(here, os.environ.get('DROP', 'drop.json')))); FPS = 30; S = .1; F = d['frames']; R = d['R']; H = d['H']; BT = d['BT']; BB = d['BB']; SW = d['SW']
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; stage(wall_y=26, lamps=False, seed=5, win=(-7, 19), span=70)
LAND = d['land']; END = LAND + 3.1; TOP = -5; BOT = BB + 9; LEAN = math.radians(60)
root = bpy.data.objects.new('board', None); sc.collection.objects.link(root); root.rotation_euler = (LEAN, 0, 0); root.location = (0, 0, BOT * S * math.sin(LEAN) + .22); parts = []
P = lambda x, y, z=0: Vector((x * S, -y * S, z * S))
lac = mat('lacquer', (.010, .014, .050), .34, .5); gold = mat('gold', (.83, .52, .20), .22, Metallic=1); red = mat('red', (.95, .05, .16), .25, .8, Emission_Color=(1, .05, .16, 1), Emission_Strength=.9); wal = wood('frame', (.030, .011, .007), (.16, .060, .026), .25, (.35, 3, 3), .05)
MY = (TOP + BOT) / 2; HT = BOT - TOP
parts.append(box('base', ((2 * H + 4) * S, HT * S, 2 * S), P(0, MY, -1), lac, .03))
for q in (-1, 1): parts.append(box('side', (5 * S, HT * S, 9 * S), P(q * (H + 3.5), MY, 2.5), wal, .06))
parts.append(box('top', ((2 * H + 12) * S, 5 * S, 9 * S), P(0, TOP - 2, 2.5), wal, .06)); parts.append(box('bot', ((2 * H + 12) * S, 8.4 * S, 10 * S), P(0, BB + 1 + 4.2, 3), wal, .06))
neon = lambda c, s: mat('neon', tuple(v * .3 for v in c), .3, .3, Emission_Color=(*c, 1), Emission_Strength=s)
for q, c in ((-1, (.02, .55, 1)), (1, (1, .06, .55))): parts.append(cyl(.55 * S, (HT - 4) * S, P(q * (H + 3.5), MY, 7.6), neon(c, 5), .01, 24, (math.pi / 2, 0, 0)))
def seg(a, b, c, e, w, z, m, n='rail'):
    l = math.hypot(c - a, e - b); o = box(n, ((l + w) * S, w * S, z * S), P((a + c) / 2, (b + e) / 2, z / 2), m, .02, rot=(0, 0, -math.atan2(e - b, c - a))); parts.append(o); return o
for q in d['rail']: seg(*q, 1.0, 6.4, gold)
for q in d['div']: seg(*q, 1.0, 6.4, gold)
HUE = [colorsys.hsv_to_rgb((.50 + .47 * k / 8) % 1, .93, 1) for k in range(9)]; HUE = [tuple(v ** 2.2 for v in c) for c in HUE]; STRIP = []
for k in range(9):   # a light strip lies at the bottom of every slot; its number stands on the frame below
    x = -H + SW * (k + .5); m = glow('strip%d' % k, HUE[k], 1.2); STRIP.append(m.node_tree.nodes['Principled BSDF'].inputs); parts.append(box('strip', ((SW - 1.4) * S, 1.2 * S, 1.0 * S), P(x, BB - .2, .5), m, .01))
    nm = glow('num%d' % k, HUE[k], 2.0); STRIP[-1] = (STRIP[-1], nm.node_tree.nodes['Principled BSDF'].inputs); c = bpy.data.curves.new('n', 'FONT'); c.body = str(k + 1); c.font = bpy.data.fonts.load(os.path.join(here, '..', 'drama', 'fonts', os.environ.get('NUMFONT', 'Poppins-Bold.ttf'))) if os.path.exists(os.path.join(here, '..', 'drama', 'fonts', 'Poppins-Bold.ttf')) else c.font; c.size = 8 * S; c.align_x = c.align_y = 'CENTER'; c.extrude = .02; o = bpy.data.objects.new('n', c); sc.collection.objects.link(o); c.materials.append(nm); o.location = P(x, BB + 5.3, 8.3); parts.append(o)
PG = []
for q, (x, y) in enumerate(d['peg']):
    m = mat('peg%d' % q, (.80, .56, .24), .18, Metallic=1, Emission_Color=(1, .62, .22, 1), Emission_Strength=0); PG.append((m.node_tree.nodes['Principled BSDF'].inputs, [])); parts.append(cyl(d['PR'] * S, 6.4 * S, P(x, y, 3.2), m, .015)); parts.append(cyl(1.5 * S, .3 * S, P(x, y, .15), m, .005))
gate = box('gate', (2 * d['MOUTH'] * S, 1.2 * S, 5.6 * S), P(0, d['HY'] + .6, 2.8), red, .02); L_ = d['LATCH']; latch = box('latch', (.8 * S, 7.6 * S, 5.6 * S), P(L_[0], (L_[1] + L_[3]) / 2, 2.8), mat('latch', (.55, .02, .06), .3, .5, Emission_Color=(1, .05, .16, 1), Emission_Strength=.12), .02)
for o in (*parts, gate, latch): o.parent = root
# two wooden legs behind hold the board up: they meet its back near the top and stand on the table
up = lambda y: root.location + root.rotation_euler.to_matrix() @ P(0, y, -2)
for q in (-1, 1):
    a = up(30) + Vector((q * (H + 2) * S, 0, 0)); b = Vector((a.x + q * .8, a.y + 6.5, .2)); o = box('leg', (.55, .55, (a - b).length), (a + b) / 2, wal, .05); o.rotation_euler = (a - b).to_track_quat('Z', 'Y').to_euler()
COL = [(.01, .42, 1), (1, .03, .38), (.02, .78, .72), (.42, .05, 1), (.95, .10, .05)]
def marble(k):
    col = (1, .46, .03) if k == 0 else COL[k % 5]; m = mat('m%d' % k, col, .10 if k else .14, 1, Metallic=0 if k else .85); nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; b = nt.nodes['Principled BSDF']; tc = N('ShaderNodeTexCoord'); sx = N('ShaderNodeSeparateXYZ'); ab = N('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; lt = N('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = .20 * R * S; mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (*col, 1); mx.inputs[7].default_value = (1, .80, .42, 1) if k == 0 else (*(min(1, .55 + .45 * v) for v in col), 1)
    L(tc.outputs['Object'], sx.inputs[0]); L(sx.outputs['Z'], ab.inputs[0]); L(ab.outputs[0], lt.inputs[0]); L(lt.outputs[0], mx.inputs['Factor']); L(mx.outputs[2], b.inputs['Base Color']); L(mx.outputs[2], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .30 if k else .42
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R * S, segments=64, ring_count=32); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(m); o.parent = root; o.rotation_mode = 'QUATERNION'; q = Quaternion((1, .4 * k + .3, .3 - .2 * (k % 4))); q.normalize(); qs = [q.copy()]
    for a, c in zip(F, F[1:]):
        v = Vector((c[k][0] - a[k][0], -(c[k][1] - a[k][1]), 0)); l = v.length
        if l > 1e-5: q = Quaternion(Vector((-v.y, v.x, 0)).normalized(), l / R) @ q
        qs.append(q.copy())
    return o, qs
MB = [marble(k) for k in range(len(F[0]))]
gl = bpy.data.lights.new('gl', 'POINT'); gl.energy = 11; gl.color = (1, .62, .18); gl.shadow_soft_size = .15; GL = bpy.data.objects.new('gl', gl); sc.collection.objects.link(GL); GL.parent = root; GL.visible_camera = False; GL.visible_glossy = False; GM = MB[0][0].data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
SLOT = [[] for _ in range(9)]
for k in range(len(F[0])):   # the moment a marble touches down in its slot
    for i in range(1, len(F)):
        if F[i][k][1] > BT + 4 and F[i][k][1] - F[i - 1][k][1] < .25 * max(1, F[i - 1][k][1] - F[i - 2][k][1]): SLOT[min(8, int((F[i][k][0] + H) // SW))].append((i / 60, k)); break
for t_, a_, b_, j_, x_ in d['hits']:
    ks = (a_, b_) if str(b_).startswith('peg') else (b_, a_)
    if str(ks[1]).startswith('peg') and isinstance(ks[0], int): PG[int(ks[1][3:])][1].append((t_, ks[0], min(1, j_ / 120)))
C_ = root.location.copy(); M3 = root.rotation_euler.to_matrix()
area((-15, -22, 26), up(95), 8, 8, 7200, (1, .80, .60)); area((17, -16, 18), up(110), 5, 12, 4000, (.45, .55, 1)); area((0, 14, 24), up(40), 14, 2, 1500, (.5, .6, 1))
cam = bpy.data.cameras.new('c'); C = bpy.data.objects.new('c', cam); sc.collection.objects.link(C); sc.camera = C; cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 24; cam.lens = 50; cam.dof.use_dof = True; cam.dof.aperture_fstop = 2.8; cam.clip_end = 400
ss = lambda u: (lambda v: v * v * (3 - 2 * v))(max(0, min(1, u)))
TO = d['out'][0]; gx = np.array([f[0][0] for f in F]); gy = np.array([f[0][1] for f in F]); kw = np.exp(-.5 * (np.arange(-45, 46) / 15) ** 2); kw /= kw.sum(); gx = np.convolve(np.pad(gx, 45, mode='edge'), kw, 'valid'); gy = np.convolve(np.pad(gy, 45, mode='edge'), kw, 'valid')
def setframe(fr):
    t = fr / FPS; j = max(0, min(fr * 2, len(F) - 1)); f = F[j]
    for k, (o, q) in enumerate(MB): o.location = P(f[k][0], f[k][1], R); o.rotation_quaternion = q[j]
    hl = 1 - ss((t - d['GOLD']) / .5); GL.location = P(f[0][0] + 3 * hl, f[0][1] - 9 * hl, R * 2 + 4 - 5 * hl)
    for inp, hs in PG: now = [(math.exp(-(t - a) / .26) * (.4 + .6 * v), k) for a, k, v in hs if a <= t + .01]; g, k = max(now, default=(0, 0)); inp['Emission Strength'].default_value = 3.4 * g; inp['Emission Color'].default_value = (*((1, .55, .06) if k == 0 else COL[k % 5]), 1)
    for k, (a, b) in enumerate(STRIP):
        g = max([math.exp(-(t - q) / .35) for q, _ in SLOT[k] if q <= t + .01], default=0); a['Emission Strength'].default_value = 1.2 + 5 * g; b['Emission Strength'].default_value = 2.0 + 1.5 * g
        if k == d['slot'] - 1 and t >= LAND: e = ss((t - LAND) / .15); [(q['Emission Color'].__setattr__('default_value', (*[HUE[k][v] * (1 - e) + (1, .55, .06)[v] * e for v in range(3)], 1)), q['Emission Strength'].__setattr__('default_value', 3.5 + 5 * math.exp(-(t - LAND) / .5))) for q in (a, b)]
        elif k == d['slot'] - 1: a['Emission Color'].default_value = b['Emission Color'].default_value = (*HUE[k], 1)
    u = max(0, min(1, (t - d['GATE'] + .15) / .15)); gate.location = P(0, d['HY'] + .6, 2.8 - 6.2 * u * u); u = max(0, min(1, (t - d['GOLD'] + .15) / .15)); latch.location = P(L_[0], (L_[1] + L_[3]) / 2, 2.8 - 6.2 * u * u)   # both sink into the board and are flush when the simulation lets go
    w, cx, cy = PATH[:, max(0, min(PATH.shape[1] - 1, fr + 1))]; pl = (1 - ss((t - d['GOLD']) / .5)) * (.72 + .28 * math.cos(math.tau * t / 1.1)); gl.energy = 11 + 20 * pl; GM.default_value = .42 + .12 * pl   # while it waits, the gold marble glows softly, so that it is found at once
    aim = C_ + M3 @ P(cx, cy, 2); D = w * S * 50 / 24; n = Vector((0, -math.cos(math.radians(17)), math.sin(math.radians(17)))); C.location = aim + n * D + Vector((.25 * math.sin(t * .5), 0, 0)); C.rotation_euler = (aim - C.location).to_track_quat('-Z', 'Y').to_euler(); cam.dof.focus_distance = D
def path(t):   # wide on the board, then with the gold marble, then settled on its slot
    j = max(0, min(int(t * 60), len(F) - 1)); z = ss((t - d['GOLD'] + .1) / 1.15); e = ss((t - LAND + .25) / 1.4); w = (170 * (1 - z) + 90 * z) * (1 - e) + 78 * e; lim = max(0, (124 - w) / 2)
    return w, max(-lim, min(lim, gx[j])) * z, (128.5 * (1 - z) + z * max(34, min(150, gy[j] + 14))) * (1 - e) + (BB - 27) * e
PATH = np.array([path((i - 1) / FPS) for i in range(int(END * FPS) + 4)]).T; k_ = np.exp(-.5 * (np.arange(-24, 25) / 7) ** 2); k_ /= k_.sum(); PATH = np.stack([np.convolve(np.pad(v, 24, mode='edge'), k_, 'valid') for v in PATH])   # smoothed after the limits: no stop or turn is ever sudden
setup(A); TOTAL = int(END * FPS); print('TOTAL', TOTAL); meta = os.environ.get('META')
if meta:
    from bpy_extras.object_utils import world_to_camera_view as wv
    o = []
    for fr in range(TOTAL): setframe(fr); bpy.context.view_layer.update(); o.append([[round(v, 4) for v in wv(sc, C, MB[0][0].matrix_world.translation)[:2]], round(wv(sc, C, root.matrix_world @ P(-H + SW * (d['slot'] - .5), BB + 5, 8))[1], 4)])
    json.dump(o, open(meta, 'w'))
if not os.environ.get('NORENDER'): run(A, setframe, [*[m[0] for m in MB], GL, gate, latch, C], TOTAL)
