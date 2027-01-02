"""Foam, wood, steel: three balls of one size against three equal towers (smash.json). 1 unit = 10 cm. The balls come towards the camera (-y). META=file writes the label positions."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, json, math
import numpy as np
from mathutils import Vector
from kit import *
from stage import *
A = args('/tmp/smash'); here = os.path.dirname(os.path.abspath(__file__)); d = json.load(open(os.path.join(here, 'smash.json'))); FPS = 30; P = d['P']; r = P['r']; NB = d['nb']; HIT = d['first']; Z0 = P['z0']; POS = np.array(d['pos']); ROT = np.array(d['rot']); DT = d['dt']; T0 = d['t0']
for i in range(1, len(ROT)): ROT[i][(ROT[i] * ROT[i - 1]).sum(1) < 0] *= -1      # one sign per turn, so that neighbouring poses can be blended
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
# ---- video time -> race time (0 = the pins let go). Near real time down the ramp, slow motion for the hit, then the same run once more in real time
KEYS = [(0, -1), (2.3, 0), (3.1, .48), (3.55, .65), (5.2, .85), (6.2, 1.06), (7.0, 1.45), (7.7, 2.05), (8.395, 2.7), (8.4, -.30), (8.7, 0), (11.7, 3.0)]
CUTS = [8.4]; END = 11.7
def simt(t): return float(np.interp(t, [k[0] for k in KEYS], [k[1] for k in KEYS]))
COL = [(.02, .42, 1), (1, .30, .01), (1, .02, .30)]; LX = [(q - 1) * P['lane'] for q in range(3)]
ST = stage(wall_y=17, lamps=False, win=(-3, 7), span=60)
def node(nt, kind, op=None, **k):
    n = nt.nodes.new('ShaderNode' + kind)
    if op: n.operation = op
    for a, v in k.items(): n.inputs[int(a[1:])].default_value = v
    return n
def arcglow(name, col):   # the line lights up behind the ball: emission where the arc position is smaller than the node value
    m = mat(name, tuple(v * .05 for v in col), .25, .5); nt = m.node_tree; L = nt.links.new; at = node(nt, 'Attribute'); at.attribute_name = 'arc'; val = node(nt, 'Value'); val.outputs[0].default_value = -1; sub = node(nt, 'Math', 'SUBTRACT'); L(val.outputs[0], sub.inputs[0]); L(at.outputs['Fac'], sub.inputs[1])
    st = node(nt, 'Math', 'GREATER_THAN', i1=0); L(sub.outputs[0], st.inputs[0]); dv = node(nt, 'Math', 'MULTIPLY', i1=-.8); L(sub.outputs[0], dv.inputs[0]); ex = node(nt, 'Math', 'EXPONENT'); L(dv.outputs[0], ex.inputs[0]); mu = node(nt, 'Math', 'MULTIPLY_ADD', i1=4.0, i2=1.1); L(ex.outputs[0], mu.inputs[0]); fn = node(nt, 'Math', 'MULTIPLY_ADD', i2=.5); L(mu.outputs[0], fn.inputs[0]); L(st.outputs[0], fn.inputs[1])
    b = nt.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (*col, 1); L(fn.outputs[0], b.inputs['Emission Strength']); return m, val
PR = np.array(d['track']); seg = np.hypot(*np.diff(PR, axis=0).T); s_ = np.r_[0, np.cumsum(seg)]; q_ = np.linspace(0, s_[-1], 160); PF = np.stack([np.interp(q_, s_, PR[:, c]) for c in (0, 1)], 1); tg = np.gradient(PF, axis=0); tg /= np.hypot(*tg.T)[:, None]; NM = np.stack([-tg[:, 1], tg[:, 0]], 1); a0 = d['slope']; SA = s_[-1] - 1.25; AR = SA - q_      # arc 0 = under the waiting ball, growing towards the tower
def strip(x0, x1, off, m):   # a ribbon that follows the track
    V = [(x, p[0] + n[0] * off, p[1] + n[1] * off) for p, n in zip(PF, NM) for x in (x0, x1)]; me = bpy.data.meshes.new('strip'); me.from_pydata(V, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(PF) - 1)]); at = me.attributes.new('arc', 'FLOAT', 'POINT')
    for i in range(len(V)): at.data[i].value = AR[i // 2]
    o = bpy.data.objects.new('strip', me); sc.collection.objects.link(o); me.materials.append(m); return o
def track(X, m):   # exactly the collision body of smash_sim.py
    h = P['trackw'] / 2; c = h - P['curbw']; cs = [(-h, -1), (-h, P['curb']), (-c, P['curb']), (-c, 0), (c, 0), (c, P['curb']), (h, P['curb']), (h, -1)]; V = []
    for p, n in zip(PF, NM): V += [(X + x, p[0] + n[0] * o, p[1] + n[1] * o) if o >= 0 else (X + x, p[0], 0) for x, o in cs]
    K = len(PF); F = [(8 * i + k, 8 * i + (k + 1) % 8, 8 * i + 8 + (k + 1) % 8, 8 * i + 8 + k) for i in range(K - 1) for k in range(8)] + [tuple(range(7, -1, -1)), tuple(8 * (K - 1) + k for k in range(8))]; me = bpy.data.meshes.new('track'); me.from_pydata(V, [], F); o = bpy.data.objects.new('track', me); sc.collection.objects.link(o); me.materials.append(m); q = o.modifiers.new('b', 'BEVEL'); q.width = .02; q.segments = 2; q.limit_method = 'ANGLE'; smooth(o); return o
def ballmat(q):
    name, c = d['names'][q], COL[q]
    if name == 'foam':     # white pressed beads, matt
        m = mat('foam', (.90, .91, .92), .88); nt = m.node_tree; L = nt.links.new; b = nt.nodes['Principled BSDF']; vo = node(nt, 'TexVoronoi'); vo.inputs['Scale'].default_value = 11; tc = node(nt, 'TexCoord'); L(tc.outputs['Object'], vo.inputs['Vector']); rp = node(nt, 'ValToRGB'); e = rp.color_ramp.elements; e[0].position = .35; e[0].color = (.92, .92, .92, 1); e[1].position = .75; e[1].color = (.50, .52, .56, 1); L(vo.outputs['Distance'], rp.inputs[0]); base = rp.outputs[0]; bp = node(nt, 'Bump'); bp.invert = True; bp.inputs['Strength'].default_value = .55; bp.inputs['Distance'].default_value = .05; L(vo.outputs['Distance'], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    elif name == 'wood': m = wood('woodball', (.20, .075, .022), (.62, .33, .12), .38, (1.2, 9, 9), .05); nt = m.node_tree; L = nt.links.new; b = nt.nodes['Principled BSDF']; base = b.inputs['Base Color'].links[0].from_socket; tc = node(nt, 'TexCoord'); b.inputs['Coat Weight'].default_value = .25
    else: m = mat('steel', (.78, .80, .84), .17, 0, Metallic=1); nt = m.node_tree; L = nt.links.new; b = nt.nodes['Principled BSDF']; tc = node(nt, 'TexCoord'); rgb = node(nt, 'RGB'); rgb.outputs[0].default_value = (.78, .80, .84, 1); base = rgb.outputs[0]
    # an inlaid line in the lane colour; it lies along the roll axis and tumbles with the ball
    dp = node(nt, 'VectorMath', 'DOT_PRODUCT'); dp.inputs[1].default_value = (0, .5, .866); L(tc.outputs['Object'], dp.inputs[0]); ab = node(nt, 'Math', 'ABSOLUTE'); L(dp.outputs['Value'], ab.inputs[0]); lt = node(nt, 'Math', 'LESS_THAN', i1=.085 * r); L(ab.outputs[0], lt.inputs[0]); mx = node(nt, 'Mix'); mx.data_type = 'RGBA'; L(lt.outputs[0], mx.inputs['Factor']); L(base, mx.inputs[6]); mx.inputs[7].default_value = (*c, 1); L(mx.outputs[2], b.inputs['Base Color']); b.inputs['Emission Color'].default_value = (*c, 1); mu = node(nt, 'Math', 'MULTIPLY', i1=1.6); L(lt.outputs[0], mu.inputs[0]); L(mu.outputs[0], b.inputs['Emission Strength'])
    if name == 'steel': iv = node(nt, 'Math', 'SUBTRACT', i0=1); L(lt.outputs[0], iv.inputs[1]); L(iv.outputs[0], b.inputs['Metallic'])
    return m
def blockmat(q):   # lacquered wood in the lane colour; the object colour carries the light: rgb = colour, alpha = strength
    c = COL[q]; m = mat('block%d' % q, c, .28, .5); nt = m.node_tree; oi = node(nt, 'ObjectInfo'); b = nt.nodes['Principled BSDF']; nt.links.new(oi.outputs['Color'], b.inputs['Base Color']); b.inputs['Emission Color'].default_value = (*c, 1); nt.links.new(oi.outputs['Alpha'], b.inputs['Emission Strength']); return m
BALL, BLK, GLOW, PINS, EDGE, PL = [], [], [], [], [], []
PM = glow('pin', (1, .10, .06), 3.0); brass = mat('brass', (.72, .50, .22), .22, 0, Metallic=1)
for q, (c, X) in enumerate(zip(COL, LX)):
    track(X, mat('lacq%d' % q, tuple(.010 + v * .035 for v in c), .22, .7)); gm, val = arcglow('arc%d' % q, c); GLOW.append(val); h = P['trackw'] / 2; cw = P['curbw']; strip(X - .09, X + .09, .006, gm)
    for s in (-1, 1): strip(X + s * (h - cw / 2) - .035, X + s * (h - cw / 2) + .035, P['curb'] + .006, gm)
    box('plinth', (P['plw'], P['pld'], Z0), (X, 0, Z0 / 2), mat('pl%d' % q, tuple(.012 + v * .03 for v in c), .22, .7), .03); em = glow('edge%d' % q, c, 1.0); EDGE.append(em); box('edge', (P['plw'] + .05, P['pld'] + .012, .07), (X, -.012, Z0 - .17), em, .01); box('foot', (P['plw'] + .05, P['pld'] + .012, .10), (X, -.012, .05), brass, .01)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=96, ring_count=48); b = bpy.context.object; bpy.ops.object.shade_smooth(); b.data.materials.append(ballmat(q)); BALL.append(b)
    i0 = int(np.argmin(abs(AR - r - .10))); n0 = NM[i0]; p0 = PF[i0]; pn = cyl(.09, 1.5, (0, 0, 0), PM, .02, 24); pn.rotation_euler = (-math.atan2(n0[0], n0[1]), 0, 0); PINS.append((pn, p0, n0, X))
    l = bpy.data.lights.new('burst', 'POINT'); l.color = c; l.energy = 0; l.shadow_soft_size = .5; o = bpy.data.objects.new('burst', l); sc.collection.objects.link(o); o.location = (X, -1.4, Z0 + 3.6); o.visible_camera = o.visible_glossy = False; PL.append(l)
    bm = blockmat(q); s = P['b']
    for k in range(NB): o = box('blk', (s, s, s), (0, 0, 0), bm, .028, 2); BLK.append(o); v = (1, .72)[(k % P['nx'] + k // P['nx'] % P['ny'] + k // (P['nx'] * P['ny'])) % 2]; o['base'] = v
OB = BALL + BLK
for o in OB: o.rotation_mode = 'QUATERNION'
i_ = lambda s: max(0, min(len(POS) - 1.001, (s - T0) / DT))
# the moment each block is really set in motion, never before its ball arrived: that is when it lights up
SP = np.linalg.norm(np.diff(POS[:, 3:], axis=0), axis=2) / DT; WAKE = [max(HIT[k // NB], T0 + DT * int(np.argmax(SP[:, k] > 1.2))) if SP[:, k].max() > 1.2 else 1e9 for k in range(3 * NB)]
FORCE = {e[1]: e[3] for e in d['events'] if e[2] == 'ball'}; PW = [max(.28, min(1.3, (FORCE[q] / 2.0) ** .6)) for q in range(3)]; EV = [(e[0], e[1], min(1, e[3] / 1.0)) for e in d['events'] if e[2] in ('floor', 'knock')]
LG = [area((-11, -20, 20), (0, 0, 4), 9, 9, 5200, (1, .82, .66)), area((16, 8, 17), (0, 1, 4), 3, 16, 5200, (.40, .52, 1)), area((-15, 9, 15), (0, 2, 4), 3, 14, 3000, (1, .42, .62))]
[setattr(o, 'visible_glossy', False) for o in LG]; SB = area((3, -17, 15), (0, 2, 4), 1.6, 16, 260, (1, .95, .9)); SB.visible_diffuse = False
for a_ in (area((-13, -14, 11), (0, 4, 5), 7, 9, 1700, (.75, .86, 1)), area((12, -16, 9), (0, 4, 5), 4, 9, 1000, (1, .80, .62))): a_.visible_diffuse = False      # soft boxes that only the steel and the lacquer mirror
TOP = area((0, 9, 15), (0, 3, 6), 16, 2.5, 900, (.80, .88, 1)); TOP.visible_diffuse = False; TC = bpy.data.collections.new('only_balls'); [TC.objects.link(o) for o in BALL]; TOP.light_linking.receiver_collection = TC      # a rim on top, so the steel reads as steel
WR = area((0, 11, 1.5), (0, 17, 8), 18, 2, 0, COL[2]); WR.visible_glossy = False; WC = bpy.data.collections.new('wall_only'); [WC.objects.link(o) for o in sc.objects if o.type == 'MESH' and o.name.split('.')[0] in ('wall', 'wains', 'rail')]; WR.light_linking.receiver_collection = WC
cam = bpy.data.cameras.new('c'); C = bpy.data.objects.new('c', cam); sc.collection.objects.link(C); sc.camera = C; cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 24; cam.dof.use_dof = True; cam.clip_start = .05; cam.clip_end = 400
ease = lambda u: (lambda v: v * v * (3 - 2 * v))(max(0, min(1, u)))
# camera moves: video time, azimuth (0 = from the front), elevation, distance, target, all on one smooth curve per shot
CAM = [[(0, 15, 27, 32.5, (.6, 2.8, 4.3)), (2.3, 14, 27, 31.5, (.6, 2.8, 4.3)), (3.5, 19, 39, 32, (.9, 2.0, 4.3)), (5.6, 17, 38, 32, (.8, 1.6, 4.2)), (7.3, 5, 30, 32.5, (.5, .6, 3.9)), (8.4, 2, 30, 32, (.5, .6, 3.9))],
       [(8.4, -15, 50, 36.5, (.6, 2.6, 4.3)), (9.7, -11, 49, 36, (1.0, 1.4, 4.0)), (11.7, -6, 46, 35, (1.0, .9, 3.9))]]
TICKS = (.5, 1.1, 1.7)      # the pins pulse three times before they drop
def smoothkeys(K, t):   # monotone cubic (PCHIP style) through the keys: no stop, no overshoot
    T = [k[0] for k in K]; Y = np.array([[*k[1:4], *k[4]] for k in K], float); h = np.diff(T); D = np.diff(Y, axis=0) / h[:, None]; M = np.zeros_like(Y)
    for i in range(1, len(T) - 1): a, b = D[i - 1], D[i]; M[i] = [2 * u * v / (u + v) if u * v > 0 else 0 for u, v in zip(a, b)]
    t = max(T[0], min(T[-1], t)); i = min(len(h) - 1, int(np.searchsorted(T, t, 'right')) - 1); u = (t - T[i]) / h[i]; return (2 * u ** 3 - 3 * u * u + 1) * Y[i] + (u ** 3 - 2 * u * u + u) * h[i] * M[i] + (3 * u * u - 2 * u ** 3) * Y[i + 1] + (u ** 3 - u * u) * h[i] * M[i + 1]
def setframe(fr):
    t = fr / FPS; s = simt(t); i = i_(s); j = int(i); u = i - j; p = POS[j] * (1 - u) + POS[j + 1] * u; w = ROT[j] * (1 - u) + ROT[j + 1] * u; w /= np.linalg.norm(w, axis=1)[:, None]
    for k, o in enumerate(OB): o.location = p[k]; o.rotation_quaternion = w[k]
    for q in range(3):
        yb = PF[:, 0] + NM[:, 0] * r; GLOW[q].outputs[0].default_value = -2 if s <= 0 else float(np.interp(p[q][1], yb, AR)) if s < HIT[q] else 99
        pn, pc, n, X = PINS[q]; k = ease((s + .05) / .05) if t > CUTS[0] else ease((s + .03) / .03); v = .35 - 1.2 * k; pn.location = (X, pc[0] + n[0] * v, pc[1] + n[1] * v)
        h = s - HIT[q]; on = 0 if h < 0 else min(1, h / .004 + .2); g = on * math.exp(-max(0, h) / .045) * PW[q]; lg = sum(.25 * f * math.exp(-(s - a) / .06) for a, l, f in EV if l == q and a <= s < a + .5); PL[q].energy = 170 * g + 260 * min(1.5, lg) + on * 60 * PW[q]
        b = EDGE[q].node_tree.nodes['Principled BSDF']; b.inputs['Emission Strength'].default_value = 1.0 + 9 * g + on * 1.2 * PW[q] + 2 * min(1.5, lg)
    for k, o in enumerate(BLK): h = s - WAKE[k]; c = COL[k // NB]; f = o['base']; o.color = (*(v * f for v in c), .16 * f + (0 if h < 0 else .15 * math.exp(-h / .05) + .06))
    PM.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 3 + sum(9 * math.exp(-(t - k) / .16) for k in TICKS if t >= k)
    h = s - HIT[2]; WR.data.energy = 0 if h < 0 else 3200 * (.22 + math.exp(-h / .12)) * min(1, h / .004 + .1)
    c = CAM[0 if t < CUTS[0] else 1]; az, el, D, *tgt = map(float, smoothkeys(c, t)); a, e = math.radians(az), math.radians(el); tgt = Vector(tgt); loc = tgt + D * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); C.location = loc; C.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cam.lens = 50; cam.shift_y = .055; cam.dof.aperture_fstop = 4.5; cam.dof.focus_distance = (Vector((0, .3, Z0 + 1.2)) - loc).dot((tgt - loc).normalized())
setup(A); TOTAL = int(round(END * FPS))
if os.environ.get('META'):   # per frame, per lane: [x, y] of the ball, of the tower top at rest, of the plinth front; camera fractions, y up
    from bpy_extras.object_utils import world_to_camera_view as wv
    out = []
    for fr in range(TOTAL): setframe(fr); bpy.context.view_layer.update(); out.append([[[round(v, 4) for v in wv(sc, C, Vector(a))[:2]] for a in (BALL[q].location, (LX[q], 0, Z0 + P['b'] * P['nz']), (LX[q], -P['pld'] / 2, Z0 / 2))] for q in range(3)])
    json.dump(out, open(os.environ['META'], 'w'), separators=(',', ':')); sys.exit()
print('TOTAL', TOTAL, HIT, d['off']); run(A, setframe, [*OB, *[p[0] for p in PINS], C], TOTAL, cuts=CUTS)
