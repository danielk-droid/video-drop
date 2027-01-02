"""Domino spiral on a round black lacquer table in a dark room. 1 unit = 10 cm. Same arguments as the other scenes (kit.args); env META=file writes screen positions per frame, env NORENDER=1 skips the render."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, json, math, random, bisect
import numpy as np
from mathutils import Vector, Quaternion
from kit import *
A = args('/tmp/spiral'); here = os.path.dirname(os.path.abspath(__file__)); d = json.load(open(os.path.join(here, 'spiral.json'))); FPS = 30
N = d['n']; LAY = d['layout']; ST = d['struck']; PUSH = d['push']; BTN = d['button']; PO = d['poses']; PT = [[q[0] for q in p] for p in PO]; SW = d['swing']; SWT = [q[0] for q in SW]
# ---- video time -> simulation time: real time, short slow motion only for the last few dominoes
SL = BTN - .16
KEYS = [(0, 0), (SL, SL), (SL + .22, SL + .14), (SL + .30, SL + .165), (SL + .62, SL + .30), (SL + 2.3, SL + 1.98), (SL + 9, SL + 8.68)]
def simt(t):
    for (a, x), (b, y) in zip(KEYS, KEYS[1:]):
        if t <= b: return x + (y - x) * (t - a) / (b - a)
    return KEYS[-1][1]
def vidt(s):
    for (a, x), (b, y) in zip(KEYS, KEYS[1:]):
        if s <= y: return a + (b - a) * (s - x) / (y - x)
VB = vidt(BTN); CUTS = []; END = VB + 2.5; TOTAL = int(END * FPS)
ss = lambda u: (lambda v: v * v * v * (v * (6 * v - 15) + 10))(max(0, min(1, u)))
def sample(T, P, s):
    k = bisect.bisect_right(T, s) - 1
    if k < 0: return P[0][1:]
    if k >= len(T) - 1: return P[-1][1:]
    f = (s - T[k]) / (T[k + 1] - T[k]); return [a + (b - a) * f for a, b in zip(P[k][1:], P[k + 1][1:])]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
# ---- table, room
blk = mat('lacquer', (.006, .007, .014), .16, .6); nt = blk.node_tree; ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 1.3; ns.inputs['Detail'].default_value = 5; rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = .12; rr.inputs['To Max'].default_value = .26; nt.links.new(ns.outputs[0], rr.inputs['Value']); nt.links.new(rr.outputs[0], nt.nodes['Principled BSDF'].inputs['Roughness'])
brass = mat('brass', (.83, .52, .20), .20, Metallic=1); TR = 7.35
cyl(TR, .5, (0, 0, -.25), blk, .04, 256); cyl(TR + .07, .34, (0, 0, -.27), brass, .05, 256); cyl(1.1, 7, (0, 0, -4), blk, 0, 64)
UL = area((0, 0, -1.2), (0, 0, -8), 9, 9, 2600, (.20, .16, 1)); UL.data.shape = 'DISK'; UW = area((0, 0, -1.3), (0, 0, -8), 9, 9, 0, (1, .42, .12)); UW.data.shape = 'DISK'   # light under the table top: a soft halo on the floor around it
def ring(r, w, m, z=.004):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=w, major_segments=256, minor_segments=8, location=(0, 0, 0)); o = bpy.context.object; o.scale.z = .25; o.location.z = z; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
def em(name, col, s): m = mat(name, tuple(.2 * v for v in col), .3, .3, Emission_Color=(*col, 1), Emission_Strength=s); return m, m.node_tree.nodes['Principled BSDF'].inputs
RM, RI_ = em('rimlight', (1, .55, .12), 0); ring(TR - .28, .035, RM)
fl = wood('floor', (.016, .008, .007), (.055, .026, .018), .32, (.12, 1.6, 1.6), .05)
for q in range(-14, 15): box('plank', (90, 2.9, 1), (0, q * 3, -8), fl, .04)
wal = mat('wall', (.018, .020, .060), .7); box('wall', (90, .4, 50), (0, 32, 10), wal); bm, _ = em('bulb', (1, .46, .14), 16); R_ = random.Random(4)
for q in range(-10, 11): bpy.ops.mesh.primitive_uv_sphere_add(radius=.32, location=(q * 2.9 + R_.uniform(-.4, .4), 30, 10.5 - 2 * math.cos(q * .8) + R_.uniform(-.4, .4)), segments=24, ring_count=12); bpy.context.object.data.materials.append(bm); bpy.ops.object.shade_smooth()
# ---- dominoes: six shared meshes of height 1, colour and glow come from the object colour (rgb = hue, alpha = glow)
def resin(name, pale):
    m = mat(name, rough=.10 if not pale else .25, coat=1); nt = m.node_tree; n = nt.nodes.new; L = nt.links.new; b = nt.nodes['Principled BSDF']; oi = n('ShaderNodeObjectInfo'); mx = n('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['Factor'].default_value = .62 if pale else 0; mx.inputs[7].default_value = (1, .96, .90, 1); L(oi.outputs['Color'], mx.inputs[6])
    dk = n('ShaderNodeMix'); dk.data_type = 'RGBA'; dk.inputs['Factor'].default_value = .0 if pale else .35; dk.inputs[7].default_value = (0, 0, 0, 1); L(mx.outputs[2], dk.inputs[6]); L(dk.outputs[2], b.inputs['Base Color']); L(mx.outputs[2], b.inputs['Emission Color'])
    lw = n('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .4; ad = n('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = .9; ad.inputs[2].default_value = .5; L(lw.outputs['Facing'], ad.inputs[0]); mu = n('ShaderNodeMath'); mu.operation = 'MULTIPLY'; tc = n('ShaderNodeTexCoord'); sx = n('ShaderNodeSeparateXYZ'); gr = n('ShaderNodeMapRange'); gr.interpolation_type = 'SMOOTHSTEP'; gr.inputs['To Min'].default_value = 1.45; gr.inputs['To Max'].default_value = .45; L(tc.outputs['Generated'], sx.inputs[0]); L(sx.outputs['Z'], gr.inputs['Value']); m2 = n('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L(ad.outputs[0], m2.inputs[0]); L(gr.outputs[0], m2.inputs[1]); L(m2.outputs[0], mu.inputs[0]); L(oi.outputs['Alpha'], mu.inputs[1]); L(mu.outputs[0], b.inputs['Emission Strength']); return m
M0, M1 = resin('resin', 0), resin('inlay', 1); TH, WI = d['thick'], d['wide']
PIPS = {1: [(0, 0)], 2: [(-1, 1), (1, -1)], 3: [(-1, 1), (0, 0), (1, -1)], 4: [(-1, 1), (1, 1), (-1, -1), (1, -1)], 5: [(-1, 1), (1, 1), (0, 0), (-1, -1), (1, -1)], 6: [(-1, 1), (1, 1), (-1, 0), (1, 0), (-1, -1), (1, -1)]}
def domino(k):
    o = box('dom', (TH, WI, 1), (0, 0, 0), M0, .022, 3); bpy.ops.object.convert(target='MESH'); o = bpy.context.object; ps = [o]
    for sd in (-1, 1):
        for half, c in ((1, k), (-1, 1 + (k * 2 + 1) % 6)):
            for a, b in PIPS[c]: ps.append(cyl(.038, .004, (sd * TH / 2, a * .135, half * .25 + b * .135), M1, 0, 24, (0, math.pi / 2, 0)))
        ps.append(box('gr', (.004, WI * .74, .012), (sd * TH / 2, 0, 0), M1))
    bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in ps]; bpy.context.view_layer.objects.active = o; bpy.ops.object.join(); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); me = o.data; bpy.data.objects.remove(o); return me
MESH = [domino(k) for k in range(1, 7)]
STOPS = [(0, (.00, .12, 1)), (.22, (.07, .03, 1)), (.42, (.42, .01, .95)), (.62, (1, .01, .36)), (.80, (1, .07, .02)), (1, (1, .40, .01))]   # blue outside, violet, magenta, red, gold in the centre
def hue(u):
    for (a, x), (b, y) in zip(STOPS, STOPS[1:]):
        if u <= b: f = (u - a) / (b - a); return tuple(p + (q - p) * f for p, q in zip(x, y))
    return STOPS[-1][1]
DO = []; HU = []
for i, (x, y, a, h) in enumerate(LAY):
    o = bpy.data.objects.new('d%d' % i, MESH[(i * 5 + i // 7) % 6]); sc.collection.objects.link(o); o.scale = (h * .998,) * 3; o.rotation_mode = 'QUATERNION'; DO.append(o); HU.append(hue(i / (N - 1)))
brass = mat('stand', (.83, .52, .20), .24, Metallic=.9, Emission_Color=(1, .42, .10, 1), Emission_Strength=.16)
# ---- pendulum: a brass stand with a heavy foot outside the spiral, its arm carries the rod over the first domino
hx, hy, hz = d['hang']; a0 = LAY[0][2]; fw = Vector((math.cos(a0), math.sin(a0), 0)); out = Vector((math.sin(a0), -math.cos(a0), 0)); PV = Vector((hx, hy, hz + d['L'])); AX = Vector((-math.sin(a0), math.cos(a0), 0))
def rod(a, b, r, m): v = b - a; o = cyl(r, v.length, (a + b) / 2, m, 0, 24); o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler(); return o
foot = PV + out * .95 - fw * .65; foot.z = 0; top = Vector((foot.x, foot.y, PV.z)); cyl(.42, .16, foot + Vector((0, 0, .08)), blk, .03, 64); cyl(.16, .1, foot + Vector((0, 0, .2)), brass, .02); rod(foot, top + Vector((0, 0, .12)), .055, brass); arm = (PV - top).normalized(); rod(top - arm * .15, PV + arm * .12, .05, brass)
bpy.ops.mesh.primitive_uv_sphere_add(radius=.09, location=top + Vector((0, 0, .14)), segments=32, ring_count=16); bpy.context.object.data.materials.append(brass); bpy.ops.object.shade_smooth()
pen = bpy.data.objects.new('pen', None); sc.collection.objects.link(pen); pen.location = PV; pen.rotation_mode = 'QUATERNION'
gold = mat('ball', (1, .42, .06), .22, 1, Metallic=.25, Emission_Color=(1, .40, .05, 1), Emission_Strength=.05)
bpy.ops.mesh.primitive_uv_sphere_add(radius=d['rb'], location=(0, 0, -d['L']), segments=64, ring_count=32); q = bpy.context.object; q.data.materials.append(gold); bpy.ops.object.shade_smooth(); q.parent = pen; q = cyl(.026, d['L'], (0, 0, -d['L'] / 2), brass, 0, 16); q.parent = pen; q = cyl(.085, .16, (0, 0, 0), brass, .01, 32); q.rotation_euler = AX.to_track_quat('Z', 'Y').to_euler(); q.parent = pen
# ---- button: same sizes as in the simulation
cyl(.36, .10, (0, 0, .05), brass, .02, 96); BM, BI = em('button', (1, .30, .03), 1); BU = cyl(.27, .20, (0, 0, .16), BM, .035, 96); BZ = .16; ring(.55, .02, BM)
def point(loc, e, col, r):
    l = bpy.data.lights.new('p', 'POINT'); l.energy = e; l.color = col; l.shadow_soft_size = r; o = bpy.data.objects.new('p', l); sc.collection.objects.link(o); o.location = loc; o.visible_camera = o.visible_glossy = False; return l
PL = point((0, 0, 1.5), 0, (1, .55, .16), .3); PW = point((0, 0, 7), 0, (1, .60, .28), 2.5)
# ---- light: warm key low from the left, cool blade from behind, both shaped; the room stays dark
area((-13, -7, 11), (0, 0, 0), 4, 4, 900, (1, .72, .46)).visible_glossy = False; area((9, 15, 10), (0, 0, 0), 14, 2, 1100, (.36, .48, 1)).visible_glossy = False; area((14, -9, 9), (0, -2, 0), 2, 8, 350, (.9, .3, .7)).visible_glossy = False
k = area((-6, 13, 9), (0, 0, 0), 9, 1.2, 130, (.75, .82, 1)); k.visible_diffuse = False; KC = bpy.data.collections.new('only_dominoes'); [KC.objects.link(o) for o in DO]; k.light_linking.receiver_collection = KC      # on the lacquer this light drew hard grey patches
world(.035); sc.world.cycles_visibility.glossy = False
cam = bpy.data.cameras.new('c'); C = bpy.data.objects.new('c', cam); sc.collection.objects.link(C); sc.camera = C; cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 24; cam.lens = 35; cam.dof.use_dof = True; cam.clip_end = 300; cam.shift_x = .018; C.rotation_mode = 'QUATERNION'
# ---- camera: one move. key = (video time, azimuth, elevation, distance, share of the wave front in the aim, aim height)
CK = [(-1, -80, 31, 17.0, .80, .7), (.5, -80, 32, 17.5, .78, .6), (1.8, -66, 41, 25, .42, .3), (3.3, -42, 54, 35, .12, .1), (4.8, -22, 61, 41.5, 0, 0), (VB - 2.3, 6, 63, 38.5, 0, 0), (VB - .35, 12, 52, 19.5, 0, .2), (VB + .25, 13, 51, 18.5, 0, .2), (VB + 1.6, 16, 61, 43, 0, 0), (END + 1, 19, 62, 44, 0, 0)]
def front(s):
    if s <= ST[0]: return np.array(LAY[0][:2])
    k = min(N - 2, bisect.bisect_right(ST, s) - 1); f = min(1, (s - ST[k]) / (ST[k + 1] - ST[k])); return np.array(LAY[k][:2]) * (1 - f) + np.array(LAY[k + 1][:2]) * f
def camkey(t):
    for p, q in zip(CK, CK[1:]):
        if t <= q[0]: u = (t - p[0]) / (q[0] - p[0]); return [a + (b - a) * u for a, b in zip(p[1:], q[1:])]
    return list(CK[-1][1:])
PAD = 40; RAW = []
for i in range(-PAD, TOTAL + PAD):
    t = i / FPS; az, el, D, w, z = camkey(t); f = front(simt(max(0, t))) * w; RAW.append([az, el, math.log(D), f[0] - 1.25 * (1 - ss((t - .5) / 1.5)), f[1], z])
kw = np.exp(-.5 * (np.arange(-24, 25) / 7.5) ** 2); kw /= kw.sum(); PATH = np.stack([np.convolve(np.pad(v, 24, mode='edge'), kw, 'valid') for v in np.array(RAW).T])   # smoothed: the move never stops or turns suddenly
WAVE = .75   # seconds the answering light needs from the button back to the first domino
def setframe(fr):
    t = fr / FPS; s = simt(max(0, t)); back = t - VB
    for i, o in enumerate(DO):
        p = sample(PT[i], PO[i], s); o.location = p[:3]; o.rotation_quaternion = Quaternion(p[3:]).normalized(); h = s - ST[i]
        g = .045 if h < 0 else .045 + min(1, h / .02) * (.34 + .24 * math.exp(-h / 1.0) + 1.7 * math.exp(-h / .11))
        q = back - WAVE * ((N - 1 - i) / (N - 1)) ** .8
        if q > 0: g += .24 * min(1, q / .1) + 1.5 * math.exp(-q / .22) * min(1, q / .04)
        o.color = (*HU[i], g)
    a = sample(SWT, SW, s); pen.rotation_quaternion = Quaternion(AX, a[0]); BU.location.z = BZ + a[1]
    f = 0 if back < 0 else min(1, back / .05); wait = .9 + .45 * math.cos(math.tau * t / 1.0); BI['Emission Strength'].default_value = wait * (1 - f) + f * (3.5 + 9 * math.exp(-max(0, back) / .25)); BI['Emission Color'].default_value = (1, .30 + .18 * f, .03 + .07 * f, 1)
    PL.energy = f * (60 + 260 * math.exp(-max(0, back) / .25)); PW.energy = f * (160 + 700 * math.exp(-max(0, back) / .4))
    q = back - WAVE; RI_['Emission Strength'].default_value = 0 if q < 0 else min(1, q / .06) * (2.2 + 5 * math.exp(-q / .3))
    UW.data.energy = 0 if q < 0 else min(1, q / .08) * (2600 + 5000 * math.exp(-q / .35))
    az, el, D, x, y, z = PATH[:, max(0, min(PATH.shape[1] - 1, fr + PAD))]; D = math.exp(D); az, el = math.radians(az), math.radians(el); aim = Vector((x, y, z)); n = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
    if back > 0: aim.z += .035 * math.exp(-back * 9) * math.sin(back * 60)
    C.location = aim + n * D; C.rotation_quaternion = (-n).to_track_quat('-Z', 'Y'); cam.dof.focus_distance = D; cam.shift_y = .075 * ss((t - (VB - 2.6)) / 1.6) * (1 - .55 * ss((t - VB - .3) / 1.5)); cam.dof.aperture_fstop = 1.1 if D < 1 else 1.4 + .05 * D
setup(A); print('TOTAL', TOTAL, 'KEYS', [(round(a, 3), round(b, 3)) for a, b in KEYS], 'push at', round(vidt(PUSH), 3), 'button at', round(VB, 3))
try:   # soft bloom around the brightest light
    ng = bpy.data.node_groups.new('comp', 'CompositorNodeTree'); ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); rl = ng.nodes.new('CompositorNodeRLayers'); gl = ng.nodes.new('CompositorNodeGlare'); go = ng.nodes.new('NodeGroupOutput')
    gl.inputs['Type'].default_value = 'Bloom'; gl.inputs['Threshold'].default_value = .9; gl.inputs['Strength'].default_value = .6; gl.inputs['Size'].default_value = .45; ng.links.new(rl.outputs['Image'], gl.inputs['Image']); ng.links.new(gl.outputs['Image'], go.inputs[0]); sc.compositing_node_group = ng; sc.render.use_compositing = True; sc.render.compositor_device = 'CPU'
except Exception as e: print('no bloom:', e)
if os.environ.get('META'):
    from bpy_extras.object_utils import world_to_camera_view as wv
    o = []
    for fr in range(TOTAL):
        setframe(fr); bpy.context.view_layer.update(); s = simt(fr / FPS); f = front(s); P = lambda *v: [round(c, 4) for c in wv(sc, C, Vector(v))[:2]]; o.append(dict(t=round(s, 4), center=P(0, 0, .26), front=P(*f, .5), fallen=bisect.bisect_right(ST, s)))
    json.dump(o, open(os.environ['META'], 'w'), separators=(',', ':'))
if not os.environ.get('NORENDER'): run(A, setframe, [*DO, pen, BU, C], TOTAL, CUTS)
