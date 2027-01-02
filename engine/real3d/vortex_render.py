"""Four marbles in a trumpet-shaped funnel, seen from above (vortex.json). 1 unit = 10 cm. env META=file writes screen positions per frame, NORENDER=1 skips the render."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, json, math
import numpy as np
from mathutils import Vector, Quaternion
from kit import *
from stage import *
A = args('/tmp/vortex'); here = os.path.dirname(os.path.abspath(__file__)); d = json.load(open(os.path.join(here, 'vortex.json'))); FPS = 30
r, KA, R0, HOLE, L, HS, PH = (d[k] for k in ('r', 'A', 'R0', 'HOLE', 'L', 'hs', 'phase')); DROP = d['drop']; DT = d['dt']; F = np.array(d['frames']); N = 4; ORD = list(np.argsort(DROP)); LAST = DROP[ORD[3]]
REL = 2.0; CUTS = []; END = REL + LAST + 2.3; TOTAL = int(END * FPS)      # the pins open at REL, then everything runs in real time
COL = [(.02, .30, 1), (1, .20, .01), (.03, .85, .12), (.60, .05, 1)]; FZ = -9.0
ease = lambda u: (lambda v: v * v * v * (v * (6 * v - 15) + 10))(max(0, min(1, u)))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
ST = stage(wall_y=20, win=(-3, 8), span=150)
for o in sc.objects:
    if o.type in ('MESH', 'LIGHT', 'EMPTY'): o.location.z += FZ if o.parent is None else 0
brass = mat('brass', (.83, .52, .20), .20, Metallic=1)
# ---- the funnel: the surface lies one marble radius under the path of the centres
def surf(p): f1 = KA / p; k = 1 / math.sqrt(1 + f1 * f1); return p + f1 * r * k, KA * math.log(p / R0) - r * k
prof = [(surf(HOLE)[0], -9)] + [surf(p) for p in np.geomspace(HOLE, 5.72, 90)]; E0 = prof[-1]; prof += [(E0[0] + .22, E0[1] + .13), (E0[0] + .42, E0[1] + .17), (6.72, E0[1] + .17), (6.80, E0[1] + .10), (6.80, E0[1] - .20), (6.4, E0[1] - .45)] + [(a + .28, b - .30) for a, b in prof[-1:0:-3]] + [(prof[0][0] + .22, -9)]
me = bpy.data.meshes.new('fun'); bm = bmesh.new(); SEG = 256; rows = [[bm.verts.new((a * math.cos(math.tau * k / SEG), a * math.sin(math.tau * k / SEG), b)) for k in range(SEG)] for a, b in prof]
for u, v in zip(rows, rows[1:]):
    for k in range(SEG): bm.faces.new((u[k], u[(k + 1) % SEG], v[(k + 1) % SEG], v[k]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); fun = bpy.data.objects.new('fun', me); sc.collection.objects.link(fun)
lac = mat('lac', (.010, .012, .050), .17, .8); nt = lac.node_tree; ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 1.1; ns.inputs['Detail'].default_value = 4; rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = .13; rr.inputs['To Max'].default_value = .24; nt.links.new(ns.outputs[0], rr.inputs['Value']); nt.links.new(rr.outputs[0], nt.nodes['Principled BSDF'].inputs['Roughness']); me.materials.append(lac); smooth(fun)
def em(name, col, s): m = mat(name, tuple(.15 * v for v in col), .3, .3, Emission_Color=(*col, 1), Emission_Strength=s); return m, m.node_tree.nodes['Principled BSDF'].inputs
def ring(rad, w, m, z):
    bpy.ops.mesh.primitive_torus_add(major_radius=rad, minor_radius=w, major_segments=256, minor_segments=8, location=(0, 0, z)); o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
RINGS = []      # inlaid light rings: a ring answers in the colour of the marble that crosses it
for p in (5.0, 4.25, 3.55, 2.95, 2.4, 1.95, 1.55, 1.22, .95): m, i = em('ring', (.30, .42, 1), .5); a, b = surf(p); ring(a, .016, m, b + .002); RINGS.append((p, i))
ring(6.77, .07, brass, E0[1] + .13); TM, TI = em('throat', (1, .55, .15), 1); ring(surf(.66)[0] - .02, .07, TM, surf(.66)[1]); RM, RI_ = em('rim', (1, .55, .15), .3); ring(6.16, .03, RM, E0[1] + .175)
for k in range(3): a = math.tau * k / 3 + .4; cyl(.16, 9.0, (6.0 * math.cos(a), 6.0 * math.sin(a), FZ + 4.35), brass, .02)
cyl(1.9, .35, (0, 0, FZ + .17), mat('foot', (.01, .01, .02), .2, .6), .05, 96)
# ---- chutes: two brass rails that level out at the rim, on a post; a red pin holds the marble
def chz(i, q): return HS[i] * (1 - q / L) ** 2
T_ = [Vector((-math.sin(a), math.cos(a), 0)) for a in PH]; O_ = [Vector((math.cos(a), math.sin(a), 0)) for a in PH]; PINM = glow('pin', (1, .08, .05), 3.0); PIN = []
for i in range(N):
    def at(q, lat, dz): dz_ = -2 * HS[i] * (1 - q / L) / L; n = Vector((-dz_, 0, 1)).normalized(); return O_[i] * (R0 + lat) + T_[i] * (q - L + n.x * dz) + Vector((0, 0, chz(i, q) + n.z * dz))
    gm, _ = em('rail%d' % i, COL[i], .9)
    for lat in (-.30, .30): tube([at(q, lat, -.36) for q in np.linspace(-.55, L - .75, 30)], .055, brass, 4)
    tube([at(q, 0, -.47) for q in np.linspace(-.55, L - .95, 30)], .035, gm, 4)
    for q in (-.3, .9, 1.9): a, b = at(q, -.30, -.40), at(q, .30, -.40); tube([a, b], .035, brass, 3)
    base = at(-.35, 0, -.45); cyl(.13, base.z - E0[1], (base.x, base.y, (base.z + E0[1]) / 2 + .05), brass, .01, 32); cyl(.30, .10, (base.x, base.y, E0[1] + .2), brass, .02, 48); cyl(.07, 1.0, at(-r - .16, 0, .05), brass, .01, 24)
    PIN.append((cyl(.085, 1.0, (0, 0, 0), PINM, .02, 24), at(r + .09, 0, 0)))
# ---- marbles with a pale band, so that the rolling can be seen; the spin follows from the path
BALL = []; BI = []; PW = {}
for i in range(N):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=96, ring_count=48); b = bpy.context.object; bpy.ops.object.shade_smooth(); b.rotation_mode = 'QUATERNION'; BALL.append(b); c = COL[i]
    m = mat('marble%d' % i, c, .05, 1, Emission_Color=(*c, 1), Emission_Strength=.22); nt = m.node_tree; n_ = nt.nodes.new; K = nt.links.new; tc = n_('ShaderNodeTexCoord'); sx = n_('ShaderNodeSeparateXYZ'); ab = n_('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; lt = n_('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = .17 * r; mx = n_('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (*c, 1); mx.inputs[7].default_value = (1, .97, .92, 1)
    K(tc.outputs['Object'], sx.inputs[0]); K(sx.outputs['X'], ab.inputs[0]); K(ab.outputs[0], lt.inputs[0]); K(lt.outputs[0], mx.inputs['Factor']); K(mx.outputs[2], nt.nodes['Principled BSDF'].inputs['Base Color']); K(mx.outputs[2], nt.nodes['Principled BSDF'].inputs['Emission Color']); b.data.materials.append(m); BI.append(nt.nodes['Principled BSDF'].inputs['Emission Strength'])
QT = [[Quaternion((1, 0, 0), .5 + i) @ Quaternion((0, 0, 1), i * 1.3)] for i in range(N)]
for i in range(N):
    for k in range(1, len(F)):
        v = Vector(F[k][i] - F[k - 1][i]); p = math.hypot(*F[k][i][:2]); nrm = Vector((-KA * F[k][i][0] / p / p, -KA * F[k][i][1] / p / p, 1)).normalized() if k * DT > .3 else Vector((0, 0, 1)); w = nrm.cross(v) / r; QT[i].append((Quaternion(w.normalized(), w.length) if w.length > 1e-7 else Quaternion()) @ QT[i][-1])
def pos(i, s): k = max(0, min(len(F) - 1.001, s / DT)); j = int(k); return F[j][i] * (1 - k + j) + F[j + 1][i] * (k - j)
def quat(i, s): k = max(0, min(len(F) - 1.001, s / DT)); j = int(k); return QT[i][j].slerp(QT[i][j + 1], k - j)
# ---- comet tails on the surface
TN_ = 40; TL = .42; TR = []
for i in range(N):
    me = bpy.data.meshes.new('trail'); me.from_pydata([(0, 0, -50 - .01 * k) for k in range(2 * (TN_ + 1))], [], [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(TN_)]); at_ = me.attributes.new('u', 'FLOAT', 'POINT'); at_.data.foreach_set('value', np.repeat(np.linspace(1, 0, TN_ + 1), 2)); o = bpy.data.objects.new('trail', me); sc.collection.objects.link(o)
    m = bpy.data.materials.new('tr%d' % i); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); n_ = nt.nodes.new; K = nt.links.new; out = n_('ShaderNodeOutputMaterial'); e = n_('ShaderNodeEmission'); t_ = n_('ShaderNodeBsdfTransparent'); ad = n_('ShaderNodeAddShader'); a_ = n_('ShaderNodeAttribute'); a_.attribute_name = 'u'; pw = n_('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.8; mu = n_('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 3.2; e.inputs[0].default_value = (*COL[i], 1); K(a_.outputs['Fac'], pw.inputs[0]); K(pw.outputs[0], mu.inputs[0]); K(mu.outputs[0], e.inputs[1]); K(e.outputs[0], ad.inputs[0]); K(t_.outputs[0], ad.inputs[1]); K(ad.outputs[0], out.inputs[0]); me.materials.append(m); o.visible_shadow = False; TR.append(me)
T0 = [next(e[0] for e in d['ev'] if e[1] == 'enter' and e[2] == i) for i in range(N)]
def trail(i, s):
    V = np.full((2 * (TN_ + 1), 3), -50.); s1 = min(s, DROP[i] - .01)
    if s > T0[i] and s < DROP[i] + TL:
        for k in range(TN_ + 1):
            q = s - TL * k / TN_; q = min(max(q, T0[i] + .03), DROP[i] - .01); x, y, _ = pos(i, q); p = math.hypot(x, y); a, b = pos(i, max(q - .004, 0)), pos(i, q + .004); t = b - a; n = np.array((-KA * x / p / p, -KA * y / p / p, 1)); n /= np.linalg.norm(n); sd = np.cross(n, t); sd /= np.linalg.norm(sd) + 1e-9; w = .30 * r * 2 * (1 - .75 * k / TN_) * .9; c = np.array((x, y, KA * math.log(p / R0))) - n * (r - .02); V[2 * k] = c + sd * w / 2; V[2 * k + 1] = c - sd * w / 2
    TR[i].vertices.foreach_set('co', V.ravel()); TR[i].update()
# ---- light
for q_ in range(4): a = math.tau * q_ / 4 + .3; area((3.9 * math.cos(a), 3.9 * math.sin(a), -3.2), (3.9 * math.cos(a), 3.9 * math.sin(a), FZ), 2.6, 2.6, 1500, (.10, .26, 1)).visible_glossy = False      # a halo on the floor around the foot
LG = [area((-15, -16, 15), (0, 0, -1), 6, 6, 3000, (1, .74, .50)), area((15, 13, 12), (0, 0, -1), 4, 16, 2200, (.40, .52, 1)), area((12, -14, 10), (0, 0, -2), 3, 10, 900, (1, .35, .65))]
[setattr(o, 'visible_glossy', False) for o in LG]; SB = area((-2, 13, 11), (0, 0, 0), 12, 1.6, 260, (.8, .86, 1)); SB.visible_diffuse = False; KC = bpy.data.collections.new('only_marbles'); [KC.objects.link(o) for o in BALL]; SB.light_linking.receiver_collection = KC      # on the lacquer it drew hard grey patches
def point(loc, rad): l = bpy.data.lights.new('p', 'POINT'); l.energy = 0; l.shadow_soft_size = rad; o = bpy.data.objects.new('p', l); sc.collection.objects.link(o); o.location = loc; o.visible_camera = o.visible_glossy = False; return o
BL = [point((0, 0, 0), .35) for _ in range(N)]; HL = [point((0, 0, 0), .15) for _ in range(2)]; TLT = point((0, 0, -3.2), .5); WL = point((0, 0, 5), 2)
for i in range(N): BL[i].data.color = COL[i]
HIT = [e for e in d['ev'] if e[1] == 'hit']
CR = []      # ring crossings: (time, ring, marble)
for i in range(N):
    R_ = np.hypot(F[:, i, 0], F[:, i, 1]); k0 = int(T0[i] / DT) + 1; k1 = int(DROP[i] / DT)
    for q, (p, _) in enumerate(RINGS): CR += [(k * DT, q, i) for k in range(k0, k1) if (R_[k] - p) * (R_[k + 1] - p) < 0]
cam = bpy.data.cameras.new('c'); C = bpy.data.objects.new('c', cam); sc.collection.objects.link(C); sc.camera = C; cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 24 * 9 / 16; cam.lens = 35; cam.dof.use_dof = True; cam.clip_end = 400; C.rotation_mode = 'QUATERNION'; cam.shift_x = .035
CK = [(-1, -100, 44, 45, -.5), (1.2, -95, 45, 43.5, -.5), (4.5, -78, 53, 38.5, -.5), (REL + DROP[ORD[0]] - .6, -60, 58, 32, -.5), (REL + LAST - .5, -46, 61, 26, -.5), (REL + LAST + .45, -43, 61, 25.5, -.5), (END + .5, -34, 55, 37, -.5)]
PAD = 40; kw = np.exp(-.5 * (np.arange(-24, 25) / 8) ** 2); kw /= kw.sum(); PATH = np.stack([np.convolve(np.pad(np.interp(np.arange(-PAD, TOTAL + PAD) / FPS, [k[0] for k in CK], [k[j] for k in CK]), 24, mode='edge'), kw, 'valid') for j in range(1, 5)])
def setframe(fr):
    t = fr / FPS; s = t - REL
    for i in range(N):
        x = pos(i, s); BALL[i].location = x if s < DROP[i] + .33 else (0, 0, -30 - i); BALL[i].rotation_quaternion = quat(i, s); trail(i, s); hb = sum(math.exp(-(s - e[0]) / .10) for e in HIT if e[0] <= s < e[0] + .6 and i in e[2:4]); BI[i].default_value = .22 + 1.2 * min(1, hb); gone = s > DROP[i] + .1; BL[i].location = (x[0], x[1], x[2] + .9); BL[i].data.energy = 0 if gone else 26 + 60 * min(1, hb)
        p, q0 = PIN[i]; k = ease((s + .05) / .07); p.location = q0 + Vector((0, 0, .12 - 1.10 * k))      # the pin drops between the rails into the rim
    hs = sorted([e for e in HIT if e[0] <= s < e[0] + .35], key=lambda e: -e[0])[:2]
    for q, h in enumerate(HL):
        if q < len(hs): e = hs[q]; m = (pos(e[2], e[0]) + pos(e[3], e[0])) / 2; h.location = (*m[:2], m[2] + .5); h.data.color = (1, .86, .62); h.data.energy = min(1, e[4] / 5) * 420 * math.exp(-(s - e[0]) / .06)
        else: h.data.energy = 0
    for q, (p, i) in enumerate(RINGS):
        g = [(math.exp(-(s - c[0]) / .22), c[2]) for c in CR if c[1] == q and c[0] <= s < c[0] + 1.2]; w = sum(a for a, _ in g); fin = s - LAST; wv = math.exp(-((fin - .06 - .06 * (8 - q)) / .10) ** 2) if fin > 0 else 0; col = np.array((.06, .22, 1)) * .16 + sum((a * np.array(COL[k]) for a, k in g), np.zeros(3)) + wv * 3 * np.array(COL[ORD[3]]) + (ease(fin / .6) * .9 * np.array(COL[ORD[3]]) if fin > 0 else 0)
        mx = max(col); i['Emission Color'].default_value = (*(col / mx), 1); i['Emission Strength'].default_value = min(6, 2.6 * mx)
    g = [(s - DROP[i], i) for i in range(N) if s >= DROP[i]]
    if g: a, i = min(g); e = math.exp(-a / .25); TI['Emission Color'].default_value = (*COL[i], 1); TI['Emission Strength'].default_value = 2 + 16 * e; TLT.data.color = COL[i]; TLT.data.energy = 60 + 900 * e
    else: TI['Emission Strength'].default_value = 1.2 + .5 * math.cos(math.tau * t / 1.1); TI['Emission Color'].default_value = (1, .55, .15, 1); TLT.data.energy = 40; TLT.data.color = (1, .55, .15)
    fin = s - LAST; f = 0 if fin < .55 else min(1, (fin - .55) / .06); RI_['Emission Strength'].default_value = .3 + f * (2.5 + 6 * math.exp(-max(0, fin - .55) / .3)); RI_['Emission Color'].default_value = (*(COL[ORD[3]] if f else (1, .55, .15)), 1); WL.data.color = COL[ORD[3]]; WL.data.energy = f * (500 + 1500 * math.exp(-max(0, fin - .55) / .35))
    az, el, D, z = PATH[:, max(0, min(PATH.shape[1] - 1, fr + PAD))]; az, el = math.radians(az), math.radians(el); aim = Vector((0, 0, z)); n = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))); C.location = aim + n * D; C.rotation_quaternion = (-n).to_track_quat('-Z', 'Y'); cam.dof.focus_distance = D + .5; cam.dof.aperture_fstop = 7; cam.shift_y = .10 * ease((t - 4.5) / 3.5)      # keeps the rim under the titles while the camera moves in
setup(A); print('TOTAL', TOTAL, 'drops', [round(REL + v, 2) for v in DROP])
try:
    ng = bpy.data.node_groups.new('comp', 'CompositorNodeTree'); ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); rl = ng.nodes.new('CompositorNodeRLayers'); gl = ng.nodes.new('CompositorNodeGlare'); go = ng.nodes.new('NodeGroupOutput')
    gl.inputs['Type'].default_value = 'Bloom'; gl.inputs['Threshold'].default_value = .9; gl.inputs['Strength'].default_value = .36; gl.inputs['Size'].default_value = .4; ng.links.new(rl.outputs['Image'], gl.inputs['Image']); ng.links.new(gl.outputs['Image'], go.inputs[0]); sc.compositing_node_group = ng; sc.render.use_compositing = True; sc.render.compositor_device = 'CPU'
except Exception as e: print('no bloom:', e)
if os.environ.get('META'):
    from bpy_extras.object_utils import world_to_camera_view as wv
    o = []
    for fr in range(TOTAL): setframe(fr); bpy.context.view_layer.update(); o.append([[round(c, 4) for c in wv(sc, C, Vector(pos(i, fr / FPS - REL)))[:2]] for i in range(N)] + [[round(c, 4) for c in wv(sc, C, Vector((0, 0, -3)))[:2]]])
    json.dump(o, open(os.environ['META'], 'w'))
if not os.environ.get('NORENDER'): run(A, setframe, [*BALL, *[p[0] for p in PIN], C], TOTAL, CUTS)
