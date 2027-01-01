"""Story 23 "The Note", four inserts. SHOT=note (a note in Zoe's red coat), star (close on the star it is signed with), list (Grandma's shopping list, same star), gnote (a note in Grandma's green coat).
1 unit = 2 cm. Coat cloth, pocket and paper are real surfaces; x right, z up, the camera looks along +y."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, math, random
from mathutils import Vector, noise as mn
from kit import *
A = args('/tmp/n23'); SHOT = os.environ.get('SHOT', 'note'); FPS = 30; LEN = {'note': 4.0, 'star': 2.6, 'list': 4.2, 'gnote': 3.4}[SHOT]
FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'drama', 'fonts'); KAL = os.path.join(FD, 'Kalam-Regular.ttf'); KID = os.path.join(FD, 'PatrickHand-Regular.ttf')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
ink = mat('ink', (.012, .045, .20), .5); star_ink = mat('star', (.80, .10, .03), .45); pink = mat('pink', (.72, .03, .22), .5)
def paper():
    m = mat('paper', (.90, .85, .74), .8); nt = m.node_tree; n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3; n.inputs['Detail'].default_value = 10; b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .18; b.inputs['Distance'].default_value = .03; nt.links.new(n.outputs[0], b.inputs['Height']); nt.links.new(b.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal']); return m
def text(s, font, size, x, z, m, par, al='CENTER'):
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.font = bpy.data.fonts.load(font, check_existing=True); c.size = size; c.align_x = al; c.align_y = 'CENTER'; c.extrude = .0015; c.offset = .006; c.space_line = .92; o = bpy.data.objects.new('t', c); sc.collection.objects.link(o); o.rotation_euler = (math.pi / 2, 0, 0); o.location = (x, -.0105, z); c.materials.append(m); o.parent = par; return o
def star(x, z, r, m, par, w=.035):   # an outlined star in felt pen: ten strokes of one width with round ends, a little uneven. It is the clue, so it is the same everywhere
    R_ = random.Random(7); P = []
    for k in range(10): q = r * (1.08 if k % 2 == 0 else .50) * R_.uniform(.95, 1.05); a = math.tau * k / 10 + R_.uniform(-.035, .035); P.append((x + q * math.sin(a), -.009, z + q * math.cos(a)))
    c = bpy.data.curves.new('st', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = w; c.bevel_resolution = 6; c.use_fill_caps = True; me = bpy.data.meshes.new('dots'); bm = bmesh.new()
    for p, q in zip(P, P[1:] + P[:1]):
        s = c.splines.new('POLY'); s.points.add(1); s.points[0].co = (*p, 1); s.points[1].co = (*q, 1); g = bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=w); bmesh.ops.translate(bm, verts=g['verts'], vec=p)
    bm.to_mesh(me); d = bpy.data.objects.new('dots', me); [setattr(f, 'use_smooth', True) for f in me.polygons]; o = bpy.data.objects.new('st', c)
    for b in (o, d): sc.collection.objects.link(b); b.scale = (1, .10, 1); b.data.materials.append(m); b.parent = par
    return o
def sheet(w, h, x, y, z, tilt, lean, curl=0):   # a sheet of paper hanging from its top edge at (x, y, z)
    e = bpy.data.objects.new('sh', None); sc.collection.objects.link(e); e.location = (x, y, z); e.rotation_euler = (lean, tilt, 0); me = bpy.data.meshes.new('pp'); bm = bmesh.new(); nx, nz = 24, 40
    v = [[bm.verts.new((w * (i / nx - .5), -curl * max(0, (j / nz - .72) / .28) ** 2, -h * j / nz)) for i in range(nx + 1)] for j in range(nz + 1)]
    for j in range(nz):
        for i in range(nx): bm.faces.new((v[j][i], v[j + 1][i], v[j + 1][i + 1], v[j][i + 1]))
    bm.to_mesh(me); o = bpy.data.objects.new('pp', me); sc.collection.objects.link(o); me.materials.append(paper()); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .02; so.offset = 0; so.thickness = .014; es = o.modifiers.new('e', 'EDGE_SPLIT'); es.split_angle = .6; [setattr(f, 'use_smooth', True) for f in me.polygons]; o.parent = e; return e
def wool(name, c, c2):
    m = mat(name, c, .95, 0, Sheen_Weight=.6, Sheen_Roughness=.45, Sheen_Tint=(*[min(1, v * 3 + .1) for v in c], 1)); nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, math.radians(45), 0); w = []
    for d_, rz in (('X', 1), ('Z', 1)): q = N('ShaderNodeTexWave'); q.wave_type = 'BANDS'; q.bands_direction = d_; q.inputs['Scale'].default_value = 5.2; q.inputs['Distortion'].default_value = 1.6; q.inputs['Detail'].default_value = 3; q.inputs['Detail Scale'].default_value = 2; L(tc.outputs['Object'], mp.inputs[0]); L(mp.outputs[0], q.inputs[0]); w.append(q)
    mx = N('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L(w[0].outputs['Fac'], mx.inputs[0]); L(w[1].outputs['Fac'], mx.inputs[1]); fz = N('ShaderNodeTexNoise'); fz.inputs['Scale'].default_value = 16; fz.inputs['Detail'].default_value = 8; L(tc.outputs['Object'], fz.inputs[0]); ad = N('ShaderNodeMath'); L(mx.outputs[0], ad.inputs[0]); L(fz.outputs[0], ad.inputs[1])
    rp = N('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .30; rp.color_ramp.elements[0].color = (*c2, 1); rp.color_ramp.elements[1].position = 1.0; rp.color_ramp.elements[1].color = (*c, 1); hf = N('ShaderNodeMath'); hf.operation = 'MULTIPLY'; hf.inputs[1].default_value = .62; L(ad.outputs[0], hf.inputs[0]); L(hf.outputs[0], rp.inputs[0]); b = nt.nodes['Principled BSDF']; L(rp.outputs[0], b.inputs['Base Color'])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; bp.inputs['Distance'].default_value = .05; L(ad.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal']); return m
def fold(x, z):   # a coat hangs in soft vertical folds; the cloth under the sewn pocket stays flatter
    k = min(1, max(0, (abs(x) - 3.6) / 3.2)); k = k * k * (3 - 2 * k); b = min(1, max(0, (-7.0 - z) / 4)); k = max(k, .8 * b); q = x * 1.15 + 1.6 * mn.noise(Vector((x * .1, 1, z * .05))) + .05 * z
    return (.12 + k) * (.62 * math.sin(q) + .9 * mn.noise(Vector((x * .22 + 3, .3, z * .05)))) + .10 * mn.noise(Vector((x * .5, 2, z * .2)))
def cloth(x0, x1, z0, z1, f, m, n=(120, 160), cut=None, th=.10):
    me = bpy.data.meshes.new('cl'); bm = bmesh.new(); g = [[bm.verts.new((x0 + (x1 - x0) * i / n[0], f(x0 + (x1 - x0) * i / n[0], z0 + (z1 - z0) * j / n[1]), z0 + (z1 - z0) * j / n[1])) for i in range(n[0] + 1)] for j in range(n[1] + 1)]
    for j in range(n[1]):
        for i in range(n[0]): bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
    if cut: bmesh.ops.delete(bm, geom=[v for v in bm.verts if not cut(v.co.x, v.co.z)], context='VERTS')
    bm.normal_update(); bm.to_mesh(me); o = bpy.data.objects.new('cl', me); sc.collection.objects.link(o); me.materials.append(m); [setattr(q, 'use_smooth', True) for q in me.polygons]; s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = th; s.offset = 0; b = o.modifiers.new('b', 'BEVEL'); b.width = .03; b.segments = 3; b.limit_method = 'ANGLE'; return o
if SHOT in ('note', 'star', 'gnote'):
    zoe = SHOT != 'gnote'; c, c2 = ((.46, .012, .026), (.13, .003, .008)) if zoe else ((.030, .26, .17), (.006, .07, .05)); W_ = wool('wool', c, c2); cloth(-16, 16, -22, 20, fold, W_, (200, 240))
    hw, zt, zb, rc = 4.3, 2.0, -7.4, 1.5   # patch pocket: open at the top, rounded at the bottom
    def inside(x, z, g=0):
        hx = hw - g; 
        if abs(x) > hx or z > zt or z < zb + g: return False
        dx, dz = abs(x) - (hx - rc), (zb + g + rc) - z; return not (dx > 0 and dz > 0 and dx * dx + dz * dz > rc * rc)
    def puff(x, z):   # sewn down at the sides and the bottom, standing off at the open top
        e = min(1, max(0, (hw - abs(x)) / 1.6)); q = min(1, max(0, (z - zb) / 2.5)); u = max(0, (z - zb) / (zt - zb)); return fold(x, z) - .13 - (.16 + .80 * u) * (e * (2 - e)) * (q * (2 - q))
    cloth(-hw, hw, zb, zt, puff, W_, (150, 170), inside, .16); cloth(-hw + .02, hw - .02, zt - .95, zt + .05, lambda x, z: puff(x, min(z, zt)) - .07, W_, (150, 24), None, .14)   # hem
    th = mat('thread', tuple(min(1, v * 1.7 + .05) for v in c), .6)
    def stitch(p, q): o = cyl(.035, (q - p).length * .62, (p + q) / 2, th, .012, 12); o.rotation_euler = (q - p).to_track_quat('Z', 'Y').to_euler()
    g = .32; path = [(-(hw - g), zt - 1.1 - k * .3) for k in range(int((zt - 1.1 - zb - rc) / .3) + 1)] + [(-(hw - g) + (rc - g) * (1 - math.cos(a)), zb + rc - (rc - g) * math.sin(a)) for a in [math.pi / 2 * i / 6 for i in range(1, 7)]]; lx, lz = path[-1]; path += [(lx + .3 * k, lz) for k in range(1, int(-lx / .3) + 1)]; full = path + [(-x, z) for x, z in path[::-1]]
    for a, b in zip(full, full[1:]): stitch(Vector((a[0], puff(*a) - .10, a[1])), Vector((b[0], puff(*b) - .10, b[1])))
    for k in range(int(2 * (hw - .1) / .3)): x = -hw + .15 + .3 * k; stitch(Vector((x, puff(x, zt - .8) - .155, zt - .8)), Vector((x + .3, puff(x + .3, zt - .8) - .155, zt - .8)))
    bt = mat('button', (.28, .13, .05) if zoe else (.75, .55, .28), .25, .6, Metallic=0 if zoe else .9)
    for z in (9.5, -1.5, -12.5):   # the front edge of the coat with its buttons
        x = -8.6; fb = min(fold(x + a_, z + b_) - .16 - .03 * math.sin(x + a_) for a_ in (-.9, 0, .9) for b_ in (-.9, 0, .9)); o = cyl(.95, .30, (x, fb - .17, z), bt, .10, 64, (math.pi / 2, 0, 0))
        for a in range(4): cyl(.11, .04, (x + .26 * (-1) ** a, fb - .33, z + .26 * (-1) ** (a // 2)), mat('hole', (.02, .01, .01), .8), 0, 16, (math.pi / 2, 0, 0))
    cloth(-11.2, -6.4, -22, 20, lambda x, z: fold(x, z) - .16 - .03 * math.sin(x), W_, (30, 200), None, .16)
    # the note leans out of the pocket between coat and pocket
    N_ = sheet(5.6, 8.0, .25, fold(.25, 6.6) - .34, 6.9, math.radians(-5 if zoe else 6), math.radians(-1.2)); N_.location.y = fold(.25, 0) - .30
    if zoe: text("You've got", KAL, 1.20, 0, -1.25, ink, N_); text('this!', KAL, 1.20, -.55, -2.55, ink, N_); star(1.55, -2.50, .62, star_ink, N_, .075)
    else: text("You've got", KID, 1.25, 0, -1.15, pink, N_); text('this, Grandma!', KID, .98, 0, -2.40, pink, N_); star(0, -3.75, .56, star_ink, N_, .075)
    key = area((-15, -9, 13), (0, 0, 1.5), 3.5, 3.5, 3600, (1, .86, .70)); area((14, -6, 4), (0, 0, 0), 2, 9, 520, (.55, .70, 1)); area((0, -16, -6), (0, 0, 0), 8, 4, 160, (1, .75, .6)); world(.12)
    V = {'note': ((1.2, -36, 2.6), (-.5, 0, .2), (.5, -21, 4.3), (.1, 0, 2.3)), 'star': ((1.0, -15, 4.6), (.5, 0, 4.2), (1.45, -8.2, 4.5), (1.62, 0, 4.42)), 'gnote': ((-1.6, -33, 2.4), (.3, 0, .6), (-.5, -19.5, 4.4), (.2, 0, 3.1))}[SHOT]; foc = lambda loc: abs(loc.y) - .7
else:
    door = mat('enamel', (.05, .30, .30), .16, 1); nt = door.node_tree; n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 5; b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .03; nt.links.new(n.outputs[0], b.inputs['Height']); nt.links.new(b.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal'])
    box('door', (34, 1.4, 60), (0, .72, 0), door, .5, 6); box('freezer', (34, 1.4, 30), (0, .72, 45.5), door, .5, 6); chrome = mat('chrome', (.85, .85, .86), .12, 0, Metallic=1)
    o = cyl(.55, 20, (-7.9, -2.2, -4), chrome, .2); [cyl(.42, 2.2, (-7.9, -1.1, z), chrome, .05, 32, (math.pi / 2, 0, 0)) for z in (-12.5, 4.5)]
    N_ = sheet(9.4, 14.2, .6, -.05, 7.4, math.radians(2.5), math.radians(-.4), 1.1)
    for k in range(1, 9): o = box('ln', (8.6, .003, .025), (0, -.0078, -2.9 - 1.15 * (k - 1)), mat('ln', (.45, .62, .78), .8)); o.parent = N_
    text("Grandma's list", KAL, 1.22, -.1, -2.15, ink, N_); [text(s, KAL, 1.12, -3.5, -3.55 - 1.15 * k, ink, N_, 'LEFT') for k, s in enumerate(('milk', 'eggs', 'tea', 'apples'))]; star(2.45, -5.3, 1.12, star_ink, N_, .11)
    mg = mat('magnet', (.95, .50, .05), .2, 1); o = cyl(.85, .45, (.45, -.30, 6.75), mg, .14, 64, (math.pi / 2, 0, 0)); cyl(.55, .1, (.45, -.55, 6.75), mat('mg2', (.98, .78, .35), .3, 1), .04, 64, (math.pi / 2, 0, 0))
    o = cyl(.8, .45, (8.2, -.25, 9.5), mat('mg3', (.75, .06, .10), .2, 1), .14, 64, (math.pi / 2, 0, 0))
    k_ = area((-12, -16, 16), (0, 0, 0), 6, 6, 3600, (1, .86, .70)); k_.visible_glossy = False; area((15, -12, 2), (0, 0, 0), 2, 12, 380, (.60, .75, 1)); world(.14)
    V = ((-2.2, -46, 2.0), (-.2, 0, -.6), (.9, -25, 1.4), (1.2, 0, 1.5)); foc = lambda loc: abs(loc.y) - .05
cam = bpy.data.cameras.new('c'); C = bpy.data.objects.new('c', cam); sc.collection.objects.link(C); sc.camera = C; cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 24; cam.lens = 50; cam.dof.use_dof = True; cam.clip_start = .05
ease = lambda u: (lambda v: v * v * (3 - 2 * v))(max(0, min(1, u)))
def setframe(fr):
    t = fr / FPS; L = LEN; u = .8 * ease(t / (L * .72)) + .2 * t / L; a, b, c_, d_ = map(Vector, V); loc = a.lerp(c_, u); tgt = b.lerp(d_, u); C.location = loc; C.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cam.dof.focus_distance = foc(loc); cam.dof.aperture_fstop = 2.2 if SHOT != 'star' else 4
setup(A); run(A, setframe, [C], int(LEN * FPS + .5))
