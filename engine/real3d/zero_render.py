"""Story 24 "The Zero", three inserts on the teacher's desk. SHOT=zero (Zoe's test, a red 0), rose (two tests, the same answer five), ten (the 0 crossed out, 10/10).
x right, y away from the camera, z up; 1 unit = 2 cm. Every paper lies flat on the wooden desk."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, math, random
from mathutils import Vector, noise as mn
from kit import *
A = args('/tmp/z24'); SHOT = os.environ.get('SHOT', 'zero').rstrip('2'); FPS = 30; LEN = {'zero': 3.6, 'rose': 4.6, 'ten': 3.6}[SHOT]
FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'drama', 'fonts'); KAL = os.path.join(FD, 'Kalam-Regular.ttf'); KID = os.path.join(FD, 'PatrickHand-Regular.ttf'); PRN = os.path.join(FD, 'Poppins-Bold.ttf')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
blue = mat('blue', (.012, .045, .30), .5); pen = mat('pencil', (.06, .05, .06), .6); dark = mat('dark', (.02, .02, .03), .6); redm = mat('red', (.72, .012, .015), .42); line = mat('line', (.42, .58, .76), .8)
pm = mat('paper', (.88, .85, .77), .8); nt = pm.node_tree; n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3; n.inputs['Detail'].default_value = 10; b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .16; b.inputs['Distance'].default_value = .03; nt.links.new(n.outputs[0], b.inputs['Height']); nt.links.new(b.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal'])
wd = wood('desk', (.10, .035, .014), (.34, .145, .055), .30, (.25, 2.6, 2.6), .07)
for q in range(-7, 8): box('plank', (90, 5.9, 1), (0, q * 6, -.5), wd, .05)
def text(s, font, size, x, y, m, par, al='LEFT', rot=0, off=.006):
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.font = bpy.data.fonts.load(font, check_existing=True); c.size = size; c.align_x = al; c.align_y = 'CENTER'; c.extrude = .0012; c.offset = off; o = bpy.data.objects.new('t', c); sc.collection.objects.link(o); o.location = (x, y, .016); o.rotation_euler = (0, 0, rot); c.materials.append(m); o.parent = par; return o
def stroke(pts, w, m, par, cyc=False):   # a felt-pen line through the points, flat on the paper; returns the curve, so that it can be drawn on
    c = bpy.data.curves.new('s', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = w; c.bevel_resolution = 5; c.use_fill_caps = True; s = c.splines.new('NURBS'); s.points.add(len(pts) - 1); s.use_endpoint_u = True; s.order_u = 3
    for p, q in zip(s.points, pts): p.co = (q[0], q[1], 0, 1)
    o = bpy.data.objects.new('s', c); sc.collection.objects.link(o); o.data.materials.append(m); o.location = (0, 0, .016); o.scale = (1, 1, .12); o.parent = par; return c
def sheet(x, y, rot, lift=0, seed=1):   # an A5 test paper (7.4 x 10.5) lying on the desk, its corners a touch off the wood
    e = bpy.data.objects.new('sh', None); sc.collection.objects.link(e); e.location = (x, y, .02 + lift); e.rotation_euler = (0, 0, rot); me = bpy.data.meshes.new('pp'); bm = bmesh.new(); w, h = 7.6, 10.6; nx, ny = 30, 40
    def zc(i, j): a = max(0, abs(i / nx - .5) * 2 - .86) / .14; b_ = max(0, abs(j / ny - .5) * 2 - .88) / .12; return (0 if SHOT == 'rose' else .10) * (a * b_) ** 1.0 * (1 + .6 * math.sin(seed * 7 + i + j * 2))
    v = [[bm.verts.new((w * (i / nx - .5), h * (j / ny - .5), zc(i, j))) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx): bm.faces.new((v[j][i], v[j][i + 1], v[j + 1][i + 1], v[j + 1][i]))
    bm.to_mesh(me); o = bpy.data.objects.new('pp', me); sc.collection.objects.link(o); me.materials.append(pm); [setattr(f, 'use_smooth', True) for f in me.polygons]; so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .016; so.offset = -1; o.parent = e; return e
ANS = ('blue', '7', 'a whale', 'Friday')
def test(name, hand, ink, x, y, rot, lift=0, seed=1, grade=None):
    e = sheet(x, y, rot, lift, seed); text('Name:', PRN, .46, -3.3, 4.45, dark, e, off=0); text(name, hand, .95, -1.65, 4.50, ink, e); o = box('ul', (3.2, .02, .002), (-.15, 4.05, .016), dark); o.parent = e
    for k in range(5): yy = 2.55 - 1.22 * k; text('%d.' % (k + 1), PRN, .50, -3.3, yy, dark, e, off=0); o = box('ln', (6.0, .02, .002), (.25, yy - .42, .016), line); o.parent = e; text((*ANS, None)[k] or "My grandma is Rose.", hand, .80 if k < 4 else .70, -2.6, yy - .02, ink, e)
    return e
def zero(e, x=2.25, y=3.35, z=1.55): text('0/10', KAL, z, x, y, redm, e, 'CENTER', .06, .020)
ring = None; X1 = X2 = None
if SHOT == 'zero':
    e = test('Zoe', KID, pen, 0, 0, math.radians(-4)); zero(e); text('Cheating!', KAL, .95, 1.75, 1.95, redm, e, 'CENTER', .10, .012); V = ((.5, -9.5, 17.5), (.3, .8, 0), (.72, -8.3, 15.9), (.50, .75, 0))
elif SHOT == 'rose':
    a = test('Brianna', KAL, blue, -2.75, .25, math.radians(3), 0, 2); c = test('Zoe', KID, pen, 3.05, -.25, math.radians(-3), .035, 3); V = ((.3, -11.5, 25.5), (.2, .2, 0), (-.72, -9.6, 21.8), (-.72, -1.0, 0))
    ring = [stroke([(-.95 + 2.55 * math.cos(q), -2.34 + .62 * math.sin(q)) for q in [2.4 - math.tau * 1.04 * k / 30 for k in range(31)]], .055, redm, s_) for s_ in (a, c)]
else:
    e = test('Zoe', KID, pen, 0, 0, math.radians(-4)); zero(e, 2.35, 3.75, 1.2); X1 = stroke([(1.15, 3.35), (2.35, 3.72), (3.55, 4.10)], .075, redm, e); text('10/10', KAL, 1.9, 1.15, 1.95, redm, e, 'CENTER', .09, .022); text('Sorry, Zoe!', KAL, .84, 1.75, .28, redm, e, 'CENTER', .06, .010); V = ((.3, -10.5, 19.5), (.2, .2, 0), (.5, -9.3, 17.6), (.42, .25, 0))
# a red pen and a pencil lie on the desk, touching it
def pencil(x, y, rot, m, tip):
    g = bpy.data.objects.new('g', None); sc.collection.objects.link(g); g.location = (x, y, .19); g.rotation_euler = (0, 0, rot); o = cyl(.19, 6.4, (0, 0, 0), m, .03, 6 if tip == 'w' else 32, (0, math.pi / 2, 0)); o.parent = g
    bpy.ops.mesh.primitive_cone_add(radius1=.185, radius2=.02, depth=.75, location=(3.55, 0, 0), rotation=(0, math.pi / 2, 0)); k = bpy.context.object; k.data.materials.append(mat('tp', (.75, .50, .28) if tip == 'w' else (.75, .75, .78), .4, 0, Metallic=0 if tip == 'w' else 1)); k.parent = g
pencil(*((5.6, 1.5, 1.25) if SHOT != 'rose' else (.2, -7.4, .10)), mat('penr', (.70, .01, .015), .18, 1), 'm')
pencil(*((-5.7, -1.0, 1.72) if SHOT != 'rose' else (-.8, 7.5, -.08)), mat('penc', (.95, .50, .03), .3, .6), 'w')
area((-15, 9, 15), (0, 0, 0), 4, 4, 3900, (1, .84, .64)); k = area((13, -6, 13), (0, 0, 0), 7, 7, 700, (.62, .76, 1)); k.visible_glossy = False; world(.16)
cam = bpy.data.cameras.new('c'); C = bpy.data.objects.new('c', cam); sc.collection.objects.link(C); sc.camera = C; cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 24; cam.lens = 50; cam.dof.use_dof = True; cam.dof.aperture_fstop = 3.2; cam.clip_start = .05
ease = lambda u: (lambda v: v * v * (3 - 2 * v))(max(0, min(1, u)))
def setframe(fr):
    t = fr / FPS; u = .85 * ease(t / (LEN * .6)) + .15 * t / LEN; a, b, c_, d_ = map(Vector, V); loc = a.lerp(c_, u); tgt = b.lerp(d_, u); C.location = loc; C.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cam.dof.focus_distance = (tgt - loc).length
    if ring:
        for q, c in enumerate(ring): c.bevel_factor_end = ease((t - 1.5 - .55 * q) / .5); c.bevel_depth = .055 if c.bevel_factor_end > 0 else 0
setup(A); run(A, setframe, [C], int(LEN * FPS + .5))
