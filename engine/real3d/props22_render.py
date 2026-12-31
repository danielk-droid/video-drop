"""Story 22 "The Lamp", three inserts in one hallway: SHOT=lamp (the lamp nobody may turn off), keys (three hooks, one empty), off (the last key is home, the lamp clicks off).
SHOT=rack renders the key rack alone on a transparent ground (it is laid into the wide room picture, so the room and the inserts agree)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, math
from mathutils import Vector
from kit import *
A = args('/tmp/p22'); SHOT = os.environ.get('SHOT', 'lamp'); FPS = 30; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene   # 1 unit = 10 cm; the table top is z = 0, the wall y = 1.9
FONT = bpy.data.fonts.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'drama', 'fonts', 'Poppins-Bold.ttf'))
OFF = 2.60 if SHOT == 'off' else 1e9   # the second the lamp clicks off
brass = mat('brass', (.83, .56, .22), .24, 0, Metallic=1); steel = mat('steel', (.80, .79, .76), .22, 0, Metallic=1); cream = mat('cream', (.92, .87, .78), .55); ink = mat('ink', (.035, .03, .05), .6)
navy = mat('navy', (.026, .024, .062), .75); panel = mat('panel', (.74, .67, .62), .5); glaze = mat('glaze', (.012, .15, .135), .10, .9)
nt = navy.node_tree; n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 26; n.inputs['Detail'].default_value = 6; b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .10; b.inputs['Distance'].default_value = .02; nt.links.new(n.outputs[0], b.inputs['Height']); nt.links.new(b.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal'])   # painted plaster, not plastic
room = []; Q = room.append
Q(box('wall', (30, .3, 24), (0, 2.05, 4), navy)); Q(box('wains', (30, .1, 12), (0, 1.87, -2.95), panel)); Q(box('rail', (30, .26, .34), (0, 1.78, 3.05), panel, .06)); Q(box('rail2', (30, .16, .14), (0, 1.80, 2.80), panel, .04))
for x in (-9.3, -3.95, 1.4, 6.75): Q(box('pn', (4.0, .08, 5.4), (x + .9, 1.80, -1.15), panel, .035))
Q(box('table', (17, 3.3, .72), (0, .15, -.36), wood('tw', (.10, .030, .014), (.30, .105, .042), .26, (.35, 5, 5), .05), .07))
for x in (-5.2, 5.2): bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(x, 0, .46), segments=64, ring_count=32); o = bpy.context.object; o.scale = (1.04, .9, .46); o.data.materials.append(mat('gourd', (.80, .42, .07), .22, .6)); bpy.ops.object.shade_smooth(); Q(o)   # the same bowl shapes as in the wide room
def text(s, size, loc, m, rot=(math.pi / 2, 0, 0), ext=.006):
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.font = FONT; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = ext; c.space_line = .95; o = bpy.data.objects.new('t', c); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; c.materials.append(m); return o
def turned(profile, loc, m, nu=96):   # a shape spun round the z axis
    me = bpy.data.meshes.new('l'); bm = bmesh.new(); rows = [[bm.verts.new((r * math.cos(a := math.tau * u / nu), r * math.sin(a), z)) for u in range(nu)] for r, z in profile]
    for p, q in zip(rows, rows[1:]):
        for u in range(nu): bm.faces.new((p[u], p[(u + 1) % nu], q[(u + 1) % nu], q[u]))
    bm.to_mesh(me); o = bpy.data.objects.new('l', me); sc.collection.objects.link(o); o.location = loc; me.materials.append(m); smooth(o); return o
# ---- the lamp ----
Q(turned([(.001, .0), (.40, .0), (.42, .05), (.36, .10)] + [(.76 * math.sin(a), .92 - .86 * math.cos(a)) for a in [math.radians(28 + 138 * i / 40) for i in range(41)]] + [(.12, 1.80), (.001, 1.80)], (0, 0, 0), glaze)); Q(cyl(.085, .40, (0, 0, 1.95), brass, .02, 32)); Q(cyl(.15, .06, (0, 0, 1.80), brass, .02, 32))
sh = bpy.data.materials.new('shade'); sh.use_nodes = True; nt = sh.node_tree; nt.nodes.clear(); N = nt.nodes.new; K = nt.links.new   # linen: lets the bulb through, weave visible
tc = N('ShaderNodeTexCoord'); wv = N('ShaderNodeTexNoise'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (14, 14, 60); wv.inputs['Scale'].default_value = 1.6; wv.inputs['Detail'].default_value = 5; rp = N('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = (.72, .60, .45, 1); rp.color_ramp.elements[1].color = (.98, .90, .76, 1)
tl = N('ShaderNodeBsdfTranslucent'); df = N('ShaderNodeBsdfDiffuse'); mx = N('ShaderNodeMixShader'); mx.inputs[0].default_value = .55; out = N('ShaderNodeOutputMaterial')
K(tc.outputs['Object'], mp.inputs[0]); K(mp.outputs[0], wv.inputs['Vector']); K(wv.outputs[0], rp.inputs[0]); K(rp.outputs[0], tl.inputs[0]); K(rp.outputs[0], df.inputs[0]); K(df.outputs[0], mx.inputs[1]); K(tl.outputs[0], mx.inputs[2]); K(mx.outputs[0], out.inputs[0])
Q(turned([(1.33 - .37 * i / 24, 2.02 + 1.86 * i / 24) for i in range(25)], (0, 0, 0), sh)); trim = mat('trim', (.80, .68, .50), .8)
for r, z in ((1.335, 2.03), (.965, 3.87)): bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=.028, location=(0, 0, z), major_segments=96); o = bpy.context.object; o.data.materials.append(trim); bpy.ops.object.shade_smooth(); Q(o)
bl = bpy.data.lights.new('bulb', 'POINT'); bl.shadow_soft_size = .22; bl.color = (1, .60, .27); BULB = bpy.data.objects.new('bulb', bl); sc.collection.objects.link(BULB); BULB.location = (0, 0, 2.85); BULB.visible_camera = False
# ---- the note that leans on the lamp ----
if SHOT != 'rack':
    e = bpy.data.objects.new('note', None); sc.collection.objects.link(e); ps = [box('card', (1.72, .025, 1.06), (0, 0, .53), cream, .008), text('LEAVE IT ON', .262, (0, -.016, .68), ink), text('love, Mom', .215, (0, -.016, .33), mat('red', (.62, .06, .10), .6))]
    for p in ps: p.parent = e
    e.location = (.10, -1.16, .008); e.rotation_euler = (-.36, 0, .07)
# ---- the key rack: CHLOE, MOM, DAD ----
RX, RZ = -3.05, 4.95; HX = (RX - 1.12, RX, RX + 1.12); HZ = RZ - .18
box('rack', (3.7, .14, 1.05), (RX, 1.83, RZ), wood('rw', (.16, .065, .028), (.42, .20, .09), .35, (.5, 6, 6)), .05)
for x, name in zip(HX, ('CHLOE', 'MOM', 'DAD')):
    box('pl', (.90, .03, .30), (x, 1.75, RZ + .27), cream, .012); text(name, .205, (x, 1.732, RZ + .265), ink)
    cyl(.13, .04, (x, 1.75, HZ), brass, .012, 32, (math.pi / 2, 0, 0))
    c = bpy.data.curves.new('hk', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = .034; c.bevel_resolution = 6; s = c.splines.new('NURBS'); pts = [(0, 1.75, 0), (0, 1.60, 0), (0, 1.50, -.10), (0, 1.40, -.13), (0, 1.32, -.04), (0, 1.31, .08)]; s.points.add(len(pts) - 1); s.use_endpoint_u = True; s.order_u = 4
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    o = bpy.data.objects.new('hk', c); sc.collection.objects.link(o); o.location = (x, 0, HZ); c.materials.append(brass)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.05, location=(x, 1.31, HZ + .09)); bpy.context.object.data.materials.append(brass); bpy.ops.object.shade_smooth()
def torus(R, r, loc, m, rot=(0, 0, 0)): bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot, major_segments=64, minor_segments=14); o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
def flat(outline, holes, depth, m, loc=(0, 0, 0), bev=.008):   # a plate cut to an outline, facing the viewer
    c = bpy.data.curves.new('fl', 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = depth / 2; c.bevel_depth = bev; c.bevel_resolution = 2
    for pl in (outline, *holes): s = c.splines.new('POLY'); s.points.add(len(pl) - 1); s.use_cyclic_u = True; [setattr(p, 'co', (x, y, 0, 1)) for p, (x, y) in zip(s.points, pl)]
    o = bpy.data.objects.new('fl', c); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (math.pi / 2, 0, 0); c.materials.append(m); return o
ring = lambda r, cx=0, cy=0, n=40: [(cx + r * math.cos(math.tau * i / n), cy + r * math.sin(math.tau * i / n)) for i in range(n)]
def key(m):   # bow with a hole, shaft, cut teeth; hangs from (0, 0, 0) downwards
    bow = [(.20 * math.sin(a), -.22 - .20 * math.cos(a + math.pi) * -1) for a in [math.radians(22 + 316 * i / 40) for i in range(41)]]
    bow = [(.21 * math.sin(math.radians(q)), -.21 + .21 * math.cos(math.radians(q))) for q in range(-158, 159, 6)]
    teeth = [(.062, -1.12), (0, -1.20), (-.062, -1.12), (-.062, -1.06), (-.012, -1.02), (-.062, -.96), (-.026, -.90), (-.062, -.85), (-.004, -.79), (-.062, -.72), (-.062, -.42)]
    return flat(bow + [(.062, -.42)] + teeth, [ring(.055, 0, -.10)[::-1]], .036, m)
SP = .26   # key and charm fan out a little, so both read
worn = mat('worn', (.86, .85, .82), .40, 0, Metallic=.85); gold = mat('gold', (.90, .62, .26), .38, 0, Metallic=.85)
def bunch(x, metal, fob, kind):
    e = bpy.data.objects.new('bunch', None); sc.collection.objects.link(e); e.location = (x, 1.40, HZ - .10); R = .24; ps = [torus(R, .020, (0, 0, -R + .03), steel, (math.pi / 2, 0, 0))]; e.rotation_mode = 'XYZ'
    piv = []
    for sgn, y in ((-1, -.012), (1, .05)):   # key to the left, charm to the right, both on the ring
        h = bpy.data.objects.new('h', None); sc.collection.objects.link(h); h.parent = e; h.location = (sgn * .10, y, -2 * R + .055 if sgn < 0 else -2 * R + .06); h.rotation_euler = (0, -sgn * SP, .25 * sgn); piv.append(h)
        if sgn < 0: k = key(metal); k.parent = h; k.location = (0, -.03, .10)
        else:
            m = mat('fob', fob, .28, .7); torus(.05, .012, (0, 0, -.02), steel, (0, math.pi / 2, 0)).parent = h
            if kind == 'star': o = flat([((.27 if i % 2 == 0 else .125) * math.sin(math.pi * i / 5), -.31 + (.27 if i % 2 == 0 else .125) * math.cos(math.pi * i / 5)) for i in range(10)], [], .05, m, bev=.022)
            elif kind == 'heart': o = flat([(.0155 * 16 * math.sin(a) ** 3, -.32 + .0155 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))) for a in [math.tau * i / 60 for i in range(60) if abs(i - 30) > 4 or i == 30]], [], .05, m, bev=.012)
            else: o = flat([(-.13, -.12), (-.08, -.07), (.08, -.07), (.13, -.12), (.13, -.66), (-.13, -.66)], [ring(.032, 0, -.13)[::-1]], .04, mat('leather', fob, .55), bev=.016)
            o.parent = h
    for p in ps: p.parent = e
    return e, piv
KEYS = [bunch(HX[0], worn, (.90, .16, .42), 'star'), bunch(HX[1], gold, (.03, .46, .40), 'heart')]
if SHOT == 'off': KEYS.append(bunch(HX[2], gold, (.62, .20, .035), 'tag'))
# ---- light: the lamp is the hero, cool night light from the hall window stays when it is off ----
moon = area((-7.5, -7, 9), (-2.0, 1.5, 3.2), 3.2, 3.2, 150 if SHOT != 'rack' else 420, (.42, .58, 1))
GL = 62 if SHOT == 'keys' else 34; glint = area((RX - 1.5, -4.5, 6.2), (RX, 1.4, 4.3), 1.6, 2.6, GL, (1, .72, .46)); note_l = area((1.2, -7.5, 2.6), (0, -1, .5), 1.2, 1.2, 26, (1, .80, .60))   # the front of the keys
if SHOT != 'rack':   # moonlight falls through a window behind the viewer: four soft panes on the wall
    S = Vector((-9.5, -13, 11.5)); aim = Vector((-1.7, 1.9, 5.1)); d = (aim - S).normalized(); sl = bpy.data.lights.new('win', 'SPOT'); sl.energy = 9000; sl.color = (.45, .62, 1); sl.spot_size = .7; sl.spot_blend = .1; sl.shadow_soft_size = .16; so = bpy.data.objects.new('win', sl); sc.collection.objects.link(so); so.location = S; so.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); so.visible_glossy = False
    rect = lambda x0, x1, y0, y1: [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]; g = flat(rect(-5, 5, -5, 5)[::-1], [rect(x, x + .86, y, y + 1.12) for x in (-.92, .06) for y in (-1.18, .06)], .02, ink, S + d * 7, 0); g.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); g.visible_camera = g.visible_glossy = g.visible_diffuse = False
fill = area((5.5, -7, 5), (0, 0, 2.5), 5, 5, 55, (1, .62, .42)); world(.05)
if SHOT == 'rack': [setattr(o, 'hide_render', True) for o in room]; sc.render.film_transparent = True; bl.energy = 0
BASE = 430; L = {'lamp': 3.2, 'keys': 4.4, 'off': 5.0, 'rack': .1}[SHOT]
cam = bpy.data.cameras.new('c'); C = bpy.data.objects.new('c', cam); sc.collection.objects.link(C); sc.camera = C; cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 24; cam.lens = 45; cam.dof.use_dof = SHOT != 'rack'; cam.dof.aperture_fstop = 1.7 if SHOT == 'off' else .9; cam.clip_start = .01
ease = lambda u: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(max(0, min(1, u)))
def view(t):
    """camera place, target, focus point"""
    if SHOT == 'lamp': u = .75 * ease(t / L) + .25 * t / L; return Vector((-1.1, -11.2, 3.0)).lerp(Vector((-.55, -8.6, 2.6)), u), Vector((-.35, 0, 1.75)).lerp(Vector((-.12, 0, 1.28)), u), Vector((0, -.95, 1.2))
    if SHOT == 'keys':   # rests on CHLOE, on MOM, then on the empty hook
        x = HX[0] + .40 + .72 * ease((t - .55) / .75) + 1.12 * ease((t - 1.45) / .90); z = ease((t - 1.9) / 2.4); return Vector((x + .55 - .45 * z, -4.6 + 1.0 * z, 4.75)), Vector((x, 1.5, RZ - .55 + .14 * z)), Vector((x, 1.45, RZ))
    if SHOT == 'off': u = ease((t - .35) / 1.75); d = max(0, t - 2.1) * .10; return Vector((HX[2] + .25, -3.6, 4.7)).lerp(Vector((-1.55, -11.9 + d, 3.6)), u), Vector((HX[2], 1.5, RZ - .70)).lerp(Vector((-1.62, 1.2, 1.95)), u), Vector((HX[2], 1.45, RZ)).lerp(Vector((-1.4, .7, 3)), u)
    return Vector((RX, -16, RZ - .5)), Vector((RX, 1.6, RZ - .5)), Vector((RX, 1.6, RZ))
if SHOT == 'rack': cam.lens = 24 * 17.8 / 4.4
def setframe(fr):
    t = fr / FPS; loc, tgt, foc = view(t); C.location = loc; d = tgt - loc; C.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.dof.focus_distance = (foc - loc).dot(d.normalized())
    if SHOT != 'rack': k = max(0, min(1, 1 - (t - OFF) / .10)); bl.energy = BASE * k * k * (1 + .004 * math.sin(t * 5)); fill.data.energy = 55 * (.10 + .90 * k); note_l.data.energy = 26 * (.05 + .95 * k); glint.data.energy = GL * (.25 + .75 * k); glint.data.color = (.6 + .4 * k, .72, 1 - .54 * k)
    if SHOT == 'off': sl.energy = 9000 * (1 + 2.2 * ease((t - OFF) / 1.1)); moon.data.energy = 150 * (1 + .7 * ease((t - OFF) / 1.1))   # the eye gets used to the dark
    if SHOT == 'off':   # Dad has just let go: the bunch swings on the hook and comes to rest
        q = math.exp(-1.15 * t); KEYS[2][0].rotation_euler = (0, .34 * q * math.cos(6.4 * t + .5), 0)
        for s, h in zip((-1, 1), KEYS[2][1]): h.rotation_euler = (0, -s * SP + .24 * math.exp(-1.0 * t) * math.cos(9.1 * t + .4 * s), .25 * s)
setup(A); sc.cycles.max_bounces = 8
if SHOT == 'rack': sc.render.resolution_y = A.w; sc.render.image_settings.color_mode = 'RGBA'
run(A, setframe, [C] + ([KEYS[2][0], *KEYS[2][1]] if SHOT == 'off' else []), int(L * FPS + .5), cuts=())
