"""Three ramps, three balls, one finish (tracks.json). 1 unit = 10 cm."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, json, math
import numpy as np
from mathutils import Vector
from kit import *
from stage import *
A = args('/tmp/tracks'); here = os.path.dirname(os.path.abspath(__file__)); d = json.load(open(os.path.join(here, 'tracks.json'))); FPS = 30; r = d['r']; D, H = d['D'], d['H']; LN = d['lanes']; FIN = [q['finish'] for q in LN]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
# ---- video time -> race time (0 = the pins let go). Slow motion, slower still for the finish, then the same race once in real time
KEYS = [(0, -1), (2.5, -.001), (2.6, 0), (5.0, .50), (6.9, .80), (8.6, .93), (9.89, 1.20), (9.895, -.8), (10.7, 0), (11.9, 1.2), (13.8, 3.1)]
CUTS = [5.6, 9.9]; END = 13.8
def simt(t): return float(np.interp(t, [k[0] for k in KEYS], [k[1] for k in KEYS]))
COL = [(.03, .32, 1), (1, .26, .01), (.95, .02, .34)]; LY = (2.6, 0, -2.6); TH = 2.0; Z0 = 1.6   # lane centres, lane thickness, height of the flat
ST = stage(wall_y=17, win=(5, 17), span=150)
def pinmat(): return glow('pin', (1, .10, .06), 3.0)
BALL = []; GLOW = []; PINS = []; LAMP = []; PTS = []
def arcglow(name, col, length):   # the strip lights up behind the ball: emission where the arc position is smaller than the node value
    m = mat(name, tuple(v * .05 for v in col), .25, .5); nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; uv = N('ShaderNodeAttribute'); uv.attribute_name = 'arc'; val = N('ShaderNodeValue'); val.outputs[0].default_value = -1
    sub = N('ShaderNodeMath'); sub.operation = 'SUBTRACT'; L(val.outputs[0], sub.inputs[0]); L(uv.outputs['Fac'], sub.inputs[1])   # >0 = the ball has passed
    st = N('ShaderNodeMath'); st.operation = 'GREATER_THAN'; st.inputs[1].default_value = 0; L(sub.outputs[0], st.inputs[0])
    dv = N('ShaderNodeMath'); dv.operation = 'MULTIPLY'; dv.inputs[1].default_value = -.55; L(sub.outputs[0], dv.inputs[0]); ex = N('ShaderNodeMath'); ex.operation = 'EXPONENT'; L(dv.outputs[0], ex.inputs[0])
    mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY_ADD'; mu.inputs[1].default_value = 4.5; mu.inputs[2].default_value = 1.3; L(ex.outputs[0], mu.inputs[0]); fn = N('ShaderNodeMath'); fn.operation = 'MULTIPLY_ADD'; fn.inputs[2].default_value = .34; L(mu.outputs[0], fn.inputs[0]); L(st.outputs[0], fn.inputs[1])
    b = nt.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (*col, 1); L(fn.outputs[0], b.inputs['Emission Strength']); return m, val
def arcmesh(P, S, y0, y1, zoff, m, rnd=None):   # ribbon or round strip that follows the surface and carries its arc length
    me = bpy.data.meshes.new('ar'); bm = bmesh.new(); la = bm.verts.layers.float.new('arc'); rows = []; K = 10 if rnd else 2
    for i, (p, s) in enumerate(zip(P, S)):
        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]; tx, tz = b[0] - a[0], b[1] - a[1]; l = math.hypot(tx, tz); nx, nz = -tz / l, tx / l; row = []
        for k in range(K):
            if rnd: a_ = math.tau * k / K; y = y0 + rnd * math.cos(a_); o = zoff + rnd * math.sin(a_)
            else: y = (y0, y1)[k]; o = zoff
            v = bm.verts.new((p[0] + nx * o, y, p[1] + nz * o)); v[la] = s; row.append(v)
        rows.append(row)
    for u, v in zip(rows, rows[1:]):
        for k in range(K if rnd else 1): bm.faces.new((u[k], v[k], v[(k + 1) % K], u[(k + 1) % K]))
    bm.normal_update(); bm.to_mesh(me); o = bpy.data.objects.new('ar', me); sc.collection.objects.link(o); me.materials.append(m)
    for f in me.polygons: f.use_smooth = True
    return o
for q, (L, c, y) in enumerate(zip(LN, COL, LY)):
    P = np.array(L['path']); P[:, 1] += Z0 + r; arc = np.arange(len(P)) * L['ds']; PTS.append((P, arc))
    t = np.gradient(P, axis=0); t /= np.hypot(*t.T)[:, None]; n = np.stack([-t[:, 1], t[:, 0]], 1); SF = P - n * r   # the surface lies one radius below the path of the centre
    lead = SF[0] - t[0] * np.linspace(1.05, .05, 12)[:, None]; PF = np.vstack([lead, SF]); AR = np.r_[np.linspace(-1.05, -.05, 12), arc]; keep = np.arange(0, len(PF), 2); PF, AR = PF[keep], AR[keep]
    me = bpy.data.meshes.new('pan'); bm = bmesh.new(); XE = D + d['flat'] + 2.6; XS = PF[0][0] - .55; prof = [(XS, PF[0][1] + .02), *map(tuple, PF), (XE, Z0), (XE, 0), (XS, 0)]; vs = [bm.verts.new((a, y - TH / 2, b)) for a, b in prof]; f = bm.faces.new(vs); g = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, verts=[v for v in g['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(0, TH, 0)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); o = bpy.data.objects.new('pan', me); sc.collection.objects.link(o)
    me.materials.append(mat('lacq%d' % q, tuple(.008 + v * .035 for v in c), .20, .8)); mo = o.modifiers.new('b', 'BEVEL'); mo.width = .05; mo.segments = 3; smooth(o)
    gm, val = arcglow('arc%d' % q, c, arc[-1]); GLOW.append(val); arcmesh(PF, AR, y - .17, y + .17, .012, gm); arcmesh(PF, AR, y - TH / 2 + .02, 0, -.02, gm, .07)
    lip = mat('lip%d' % q, (.72, .50, .22), .22, 0, Metallic=1)
    for s_ in (-.60, .60): arcmesh(PF, AR, y + s_, 0, .0, lip, .06)   # two low brass rails keep the ball in its lane
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=96, ring_count=48); b = bpy.context.object; bpy.ops.object.shade_smooth(); b.rotation_mode = 'XYZ'; BALL.append(b)
    m = mat('ball%d' % q, c, .07, 1, Emission_Color=(*c, 1), Emission_Strength=.16); nt = m.node_tree; N = nt.nodes.new; K = nt.links.new; tc = N('ShaderNodeTexCoord'); sx = N('ShaderNodeSeparateXYZ'); ab = N('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; lt = N('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = .15 * r; mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (*c, 1); mx.inputs[7].default_value = (.95, .93, .88, 1)
    K(tc.outputs['Object'], sx.inputs[0]); K(sx.outputs['X'], ab.inputs[0]); K(ab.outputs[0], lt.inputs[0]); K(lt.outputs[0], mx.inputs['Factor']); K(mx.outputs[2], nt.nodes['Principled BSDF'].inputs['Base Color']); K(mx.outputs[2], nt.nodes['Principled BSDF'].inputs['Emission Color']); b.data.materials.append(m)   # a pale band round the ball shows that it rolls
    # the pin that holds the ball: it stands out of the track just in front of it and drops into the track
    pc = P[0] + t[0] * (r + .10); pn = cyl(.09, 1.5, (0, 0, 0), pinmat(), .02, 24); ang = math.atan2(n[0][0], n[0][1]); pn.rotation_euler = (0, ang, 0); PINS.append((pn, pc, n[0], y))
    # the bumper: a soft pad on a lamp that answers the hit
    X = D + d['flat'] + r; box('post', (1.0, TH - .2, .34), (X + .45, y, Z0 + .16), lip, .06); lm = glow('lamp%d' % q, (1, .93, .84), .12, (.10, .10, .12)); LAMP.append(lm); box('lamp', (.62, TH - .35, 2.2), (X + .31, y, Z0 + 1.30), lm, .22, 6)
def pose(q, s):   # centre of the ball and the arc rolled, at race time s
    L = LN[q]; P, arc = PTS[q]
    if s <= 0: a = 0.
    elif s < L['finish']: a = float(np.interp(s / d['dt'], np.arange(len(L['s'])), L['s']))
    else:   # the pad takes the speed out: one small rebound, rolled out on the flat
        e = s - L['finish']; v0, dec = 2.6, 9.; e = min(e, v0 / dec); a = arc[-1] - (v0 * e - dec * e * e / 2)
    return float(np.interp(a, arc, P[:, 0])), float(np.interp(a, arc, P[:, 1])), a
LG = [area((-16, -22, 30), (4, 0, 8), 12, 12, 9000, (1, .80, .62)), area((26, 6, 26), (6, 0, 6), 4, 20, 7000, (.42, .55, 1)), area((-14, 10, 20), (3, 0, 8), 4, 14, 3500, (1, .42, .60))]
[setattr(o, 'visible_glossy', False) for o in LG]
SB = area((8, -30, 16), (8, 0, 8), 2.2, 26, 500, (1, .95, .9)); SB.visible_diffuse = False
RL = [area((D + 4, y, 9), (D, 9, 9), 3, 3, 0, c) for y, c in zip(LY, COL)]; WR = area((D + 1, 6, 1.0), (D - 2, 17, 13), 16, 3, 0, COL[1]); WR.visible_glossy = False
WC = bpy.data.collections.new('wall_only'); [WC.objects.link(o) for o in sc.objects if o.type == 'MESH' and o.name.split('.')[0] in ('wall', 'wains', 'rail')]; assert len(WC.objects) == 3; WR.light_linking.receiver_collection = WC   # the wash is for the wall; on the floor it drew a hard wedge
cam = bpy.data.cameras.new('c'); C = bpy.data.objects.new('c', cam); sc.collection.objects.link(C); sc.camera = C; cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 24; cam.dof.use_dof = True; cam.clip_start = .05; cam.clip_end = 500
ease = lambda u: (lambda v: v * v * (3 - 2 * v))(max(0, min(1, u))); lerp = lambda a, b, u: a + (b - a) * u
def look(loc, tgt, lens, foc, f): loc, tgt = Vector(loc), Vector(tgt); C.location = loc; C.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens; cam.dof.focus_distance = (Vector(foc) - loc).dot((tgt - loc).normalized()); cam.dof.aperture_fstop = f
def emis(m, v, c): b = m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Strength'].default_value = v; b.inputs['Emission Color'].default_value = (*c, 1)
def setframe(fr):
    t = fr / FPS; s = simt(t); hitg = 0
    for q in range(3):
        x, z, a = pose(q, s); BALL[q].location = (x, LY[q], z); BALL[q].rotation_euler = (0, a / r, 0); GLOW[q].outputs[0].default_value = a if s > 0 else -2
        pn, pc, n, y = PINS[q]; k = ease((s + .045) / .045) if t < CUTS[1] else ease((s + .09) / .08); u = .35 - 1.15 * k; pn.location = (pc[0] + n[0] * (u - r), y, pc[1] + n[1] * (u - r))
        h = s - FIN[q]; W0 = (1, .93, .84)
        if h < 0: emis(LAMP[q], .12, W0); RL[q].data.energy = 0
        else: w = (1, 1.0, 1)[q]; g = math.exp(-h / .05); emis(LAMP[q], 2.2 + 4 * g, COL[q]); RL[q].data.energy = (220 + 1300 * g) * min(1, h / .002 + .3)
    h = s - FIN[1]; WR.data.energy = 0 if h < 0 else 5200 * (.35 + math.exp(-h / .06)) * min(1, h / .004 + .1)
    def orbit(az, el, dist, tgt, lens, foc, f): a, e = math.radians(az), math.radians(el); look((tgt[0] + dist * math.sin(a) * math.cos(e), tgt[1] - dist * math.cos(a) * math.cos(e), tgt[2] + dist * math.sin(e)), tgt, lens, foc, f)
    if t < CUTS[0]:     # one move: the whole course, then down with the balls
        u = ease(t / 2.7); w = ease((t - 2.5) / 3.1); orbit(lerp(lerp(44, 40, u), 31, w), lerp(lerp(19, 18, u), 15, w), lerp(lerp(44, 41, u), 34.5, w), (lerp(7.9, 9.5, w), 0, lerp(lerp(6.9, 7.0, u), 5.6, w)), 41, (3, 0, 9) if w < .01 else (lerp(3, 9, w), 0, lerp(9, 5, w)), 4)
    elif t < CUTS[1]:   # at the bumpers, the balls come at us
        u = ease((t - CUTS[0]) / (CUTS[1] - CUTS[0])); loc = (lerp(7.5, 9.0, u), lerp(-17.0, -15.5, u), lerp(21.5, 20.5, u)); look(loc, (lerp(12.4, 14.2, u), .5, lerp(3.6, 2.9, u)), lerp(37, 43, u), (15.5, -.5, 2.6), 5.6)
    else:               # the same race in real time
        u = ease((t - CUTS[1]) / (END - CUTS[1])); orbit(lerp(30, 34, u), lerp(24, 22, u), lerp(42, 40.5, u), (8.1, 0, 6.4), 41, (6, 0, 6), 4)
setup(A)
if os.environ.get('META'):   # where the lane names go: a point on each ramp, per frame
    from bpy_extras.object_utils import world_to_camera_view as wv
    o = []
    for fr in range(int(END * FPS)):
        setframe(fr); bpy.context.view_layer.update(); o.append([[round(v, 4) for v in wv(sc, C, Vector((float(np.interp(a_, PTS[q][1], PTS[q][0][:, 0])), LY[q], float(np.interp(a_, PTS[q][1], PTS[q][0][:, 1])))))[:2]] for q, a_ in enumerate((8.0, 11.0, 14.0))])
    json.dump(o, open(os.environ['META'], 'w')); sys.exit()
print('TOTAL', int(END * FPS), FIN); run(A, setframe, [*BALL, *[p[0] for p in PINS], C], int(END * FPS), cuts=CUTS)
