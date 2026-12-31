"""Three short story inserts: SHOT=cake (a slice is missing), crumbs (a trail across the counter), slice (the saved slice, one candle, two forks)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, math, random
from mathutils import Vector, noise
from kit import *
A = args('/tmp/cake'); SHOT = os.environ.get('SHOT', 'cake'); FPS = 30; rnd = random.Random(3); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene   # 1 unit = 10 cm
frost = mat('frost', (.95, .36, .50), .45, 0, Subsurface_Weight=.25); cream = mat('cream', (.95, .90, .82), .45, 0, Subsurface_Weight=.25); china = mat('china', (.9, .9, .88), .12, .6); steel = mat('steel', (.8, .8, .82), .15, Metallic=1)
def crumbly(name, c, sc_=46, h=.7):
    m = mat(name, c, .9); nt = m.node_tree; n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc_; n.inputs['Detail'].default_value = 8; b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = h; b.inputs['Distance'].default_value = .03; r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .35; r.color_ramp.elements[0].color = (*[v * .74 for v in c], 1); r.color_ramp.elements[1].position = .6; r.color_ramp.elements[1].color = (*c, 1)
    t = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(t.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs[0], b.inputs['Height']); nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color']); nt.links.new(b.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal']); return m
sponge = crumbly('sponge', (.82, .52, .20)); airy = crumbly('airy', (1.0, .68, .28), 90, .6); airy.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = .45; airy.node_tree.nodes['Principled BSDF'].inputs['Subsurface Radius'].default_value = (.03, .018, .008); airy.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .1
def wedge(r0, r1, z0, z1, a0, a1, m, n=96):   # a solid slab of cake between two angles
    me = bpy.data.meshes.new('w'); bm = bmesh.new(); k = max(4, int(n * (a1 - a0) / math.tau)); ring = []
    for i in range(k + 1):
        a = a0 + (a1 - a0) * i / k; ring.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1))])
    for p, q in zip(ring, ring[1:]):
        for j in range(4): bm.faces.new((p[j], p[(j + 1) % 4], q[(j + 1) % 4], q[j]))
    bm.faces.new(ring[0][::-1]); bm.faces.new(ring[-1]); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); o = bpy.data.objects.new('w', me); sc.collection.objects.link(o); me.materials.append(m); q = o.modifiers.new('b', 'BEVEL'); q.width = .02; q.segments = 3; q.limit_method = 'ANGLE'; smooth(o); return o
def buttercream(m):   # soft spatula strokes running round the cake, plus a fine grain
    nt = m.node_tree; N = nt.nodes.new; L_ = nt.links.new; p = nt.nodes['Principled BSDF']; tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.8, .8, 4.2); n1 = N('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 1.6; n1.inputs['Detail'].default_value = 1; n1.inputs['Distortion'].default_value = .25; n2 = N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 60; n2.inputs['Detail'].default_value = 4
    b1 = N('ShaderNodeBump'); b1.inputs['Strength'].default_value = .5; b1.inputs['Distance'].default_value = .05; b2 = N('ShaderNodeBump'); b2.inputs['Strength'].default_value = .10; b2.inputs['Distance'].default_value = .006
    L_(tc.outputs['Object'], mp.inputs[0]); L_(mp.outputs[0], n1.inputs['Vector']); L_(tc.outputs['Object'], n2.inputs['Vector']); L_(n1.outputs[0], b1.inputs['Height']); L_(n2.outputs[0], b2.inputs['Height']); L_(b1.outputs[0], b2.inputs['Normal']); L_(b2.outputs[0], p.inputs['Normal']); p.inputs['Roughness'].default_value = .48
buttercream(frost)
def ball(r, loc, m, sq=1): bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=20, ring_count=12); o = bpy.context.object; o.scale.z = sq; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
def swirl(x, y, z, m, s=1):   # cream piped through a star nozzle: twisted ridges closing to a tip
    me = bpy.data.meshes.new('sw'); bm = bmesh.new(); rows = []; nu, nv = 72, 34; ph = rnd.uniform(0, 6)
    for v in range(nv + 1):
        t = v / nv; r0 = .108 * s * (1 - t) ** .72 * (1 + .10 * math.sin(t * math.pi * 5)) * min(1, .72 + t * 4); h = .235 * s * t ** 1.08
        rows.append([bm.verts.new((r0 * (1 + .20 * (1 - t * .5) * math.cos(7 * (a := math.tau * u / nu) + 5.2 * t + ph)) * math.cos(a) + .014 * s * t * t, r0 * (1 + .20 * (1 - t * .5) * math.cos(7 * a + 5.2 * t + ph)) * math.sin(a), h)) for u in range(nu)])
    for p, q in zip(rows, rows[1:]):
        for u in range(nu): bm.faces.new((p[u], p[(u + 1) % nu], q[(u + 1) % nu], q[u]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); o = bpy.data.objects.new('sw', me); sc.collection.objects.link(o); o.location = (x, y, z - .004); me.materials.append(m)
    for f in me.polygons: f.use_smooth = True
def crumb(s, x, y, z, m):   # an irregular torn crumb, not a ball
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=s, location=(x, y, z + s * .55)); o = bpy.context.object; off = Vector([rnd.uniform(-50, 50) for _ in range(3)])
    for v in o.data.vertices: n = v.co.normalized(); v.co *= (.85 + .42 * noise.noise(n * 1.3 + off) + .16 * noise.noise(n * 3 + off) - .22 * max(0, noise.noise(n * 7 + off)) + .07 * noise.noise(n * 16 + off)) if m is sponge else (.8 + .45 * noise.noise(n * 1.1 + off) + .08 * noise.noise(n * 2.4 + off))
    o.scale = (rnd.uniform(.8, 1.35), rnd.uniform(.7, 1.1), rnd.uniform(.55, .8)); o.rotation_euler = (0, 0, rnd.uniform(0, 6)); o.data.materials.append(airy if m is sponge else m); bpy.ops.object.shade_smooth(); return o
FL = []
def candle(x, y, z, c, h=.62):
    cyl(.028, h, (x, y, z + h / 2), mat('cand', c, .5, 0, Subsurface_Weight=.3), .006, 24); cyl(.004, .05, (x, y, z + h + .02), mat('wick', (.03, .02, .02), .9), 0, 8)
    if SHOT == 'cake': return   # nobody has lit the candles an hour before the party
    fm = bpy.data.materials.new('fl'); fm.use_nodes = True; nt = fm.node_tree; nt.nodes.clear(); N = nt.nodes.new; K = nt.links.new   # blue at the wick, orange skin, pale gold heart, see-through edges
    tc = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); mr = N('ShaderNodeMapRange'); mr.inputs[1].default_value = -.034; mr.inputs[2].default_value = .092; body = N('ShaderNodeValToRGB'); skin = N('ShaderNodeValToRGB'); lw = N('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .35
    for rp, st in ((body, ((0, (.05, .16, 1, 1)), (.16, (.55, .22, .10, 1)), (.36, (1, .52, .10, 1)), (.62, (1, .40, .05, 1)), (1, (1, .20, .02, 1)))), (skin, ((0, (.03, .10, 1, 1)), (.22, (.9, .16, .03, 1)), (1, (1, .13, .01, 1))))):
        for q, (ps_, cl) in enumerate(st): e = rp.color_ramp.elements[q] if q < 2 else rp.color_ramp.elements.new(ps_); e.position = ps_; e.color = cl
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; em = N('ShaderNodeEmission'); em.inputs[1].default_value = 2.3; tr = N('ShaderNodeBsdfTransparent'); ms = N('ShaderNodeMixShader'); pw = N('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.2; out = N('ShaderNodeOutputMaterial')
    K(tc.outputs['Object'], sp.inputs[0]); K(sp.outputs[2], mr.inputs[0]); K(mr.outputs[0], body.inputs[0]); K(mr.outputs[0], skin.inputs[0]); K(lw.outputs['Facing'], mx.inputs[0]); K(body.outputs[0], mx.inputs[6]); K(skin.outputs[0], mx.inputs[7]); K(mx.outputs[2], em.inputs[0]); K(lw.outputs['Facing'], pw.inputs[0]); K(pw.outputs[0], ms.inputs[0]); K(em.outputs[0], ms.inputs[1]); K(tr.outputs[0], ms.inputs[2]); K(ms.outputs[0], out.inputs[0])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.032, location=(x, y, z + h + .093), segments=48, ring_count=32); o = bpy.context.object
    for v in o.data.vertices:
        if v.co.z > 0: v.co.z *= 2.9; k = max(0, 1 - v.co.z / .0935); v.co.x *= k ** .55; v.co.y *= k ** .55
    o.data.materials.append(fm); bpy.ops.object.shade_smooth(); FL.append((o, o.location.copy(), rnd.random() * 9))
    l = bpy.data.lights.new('p', 'POINT'); l.energy = 24; l.color = (1, .50, .18); l.shadow_soft_size = .05; p = bpy.data.objects.new('p', l); sc.collection.objects.link(p); p.parent = o; p.visible_glossy = False; p.location = (0, -.06, .17)   # rides on the flame, so the warm light moves when it sways
def cake(a0, a1, cx=0, cy=0):
    o = [wedge(.0, 1.15, .06, .36, a0, a1, sponge), wedge(.0, 1.15, .36, .42, a0, a1, cream), wedge(.0, 1.15, .42, .72, a0, a1, sponge), wedge(.0, 1.15, .72, .78, a0, a1, cream), wedge(.0, 1.15, .78, 1.06, a0, a1, sponge), wedge(.0, 1.23, 1.06, 1.14, a0, a1, frost), wedge(1.15, 1.23, .04, 1.08, a0, a1, frost)]
    return o
def fork(x, y, rot):
    e = bpy.data.objects.new('f', None); sc.collection.objects.link(e); ps = [box('h', (1.05, .07, .025), (-.75, 0, .03), steel, .012), box('n', (.16, .17, .025), (-.16, 0, .04), steel, .012)] + [box('t', (.34, .022, .02), (.08, -.066 + .044 * q, .045), steel, .006) for q in range(4)]
    for p in ps: p.parent = e
    e.location = (x, y, 0); e.rotation_euler = (0, 0, rot)
top = wood('counter', (.10, .045, .022), (.26, .13, .06), .22, (.8, 7, 7)); box('counter', (16, 12, .5), (0, -2.4, -.25), top, .03)
tile = mat('tile', (.80, .62, .42), .18, .4); grout = mat('grout', (.42, .30, .20), .9); box('wall', (18, .3, 12), (0, 3.6, 4), grout)
for i in range(-12, 13):
    for j in range(0, 12): box('t', (.72, .06, .36), (i * .75 + (.375 if j % 2 else 0), 3.44, .22 + j * .39), tile, .015, 2)
box('board', (2.4, .12, 3.2), (-3.6, 3.2, 1.6), wood('bd', (.30, .17, .08), (.55, .36, .20)), .06, rot=(-.10, 0, 0)); cyl(.42, 1.5, (3.3, 2.7, .75), china, .06); 
for q in range(5): a = cyl(.045, 2.2, (3.3 + .16 * math.cos(q * 1.3), 2.7 + .16 * math.sin(q * 1.3), 1.9), wood('sp%d' % q, (.35, .2, .1), (.6, .42, .24)), .02, 16, rot=(.12 * math.sin(q * 1.3), .16 * math.cos(q * 1.3), 0))
COL = [(.10, .45, .75), (.95, .70, .12), (.20, .62, .35), (.82, .20, .35), (.45, .28, .72)]
if SHOT == 'cake':
    cyl(1.62, .06, (0, 0, .03), china, .025, 96); GAP = math.radians(48); a0 = -math.pi / 2 - .35 + GAP / 2; a1 = a0 + math.tau - GAP; cake(a0, a1); ball(.045, (0, .012, 1.118), frost, .55)
    for i in range(22):
        a = a0 + .1 + (a1 - a0 - .2) * i / 21; swirl(1.07 * math.cos(a), 1.07 * math.sin(a), 1.14, cream)
    for i in range(6): a = a0 + .55 + (a1 - a0 - 1.1) * i / 5; candle(.62 * math.cos(a), .62 * math.sin(a), 1.13, COL[i % 5])
    for i in range(170):
        a = rnd.uniform(a0 + .08, a1 - .08); q = rnd.uniform(.1, .92); o = box('s', (.055, .016, .016), (q * math.cos(a), q * math.sin(a), 1.148), mat('sp', COL[i % 5], .4), .006, 2, rot=(0, 0, rnd.uniform(0, 3)))
    for i in range(46): a = a0 - GAP / 2 + rnd.uniform(-.34, .34); q = rnd.uniform(.35, 2.3); s = rnd.uniform(.012, .042); crumb(s * 1.1, q * math.cos(a), q * math.sin(a), .06 if q < 1.6 else 0, sponge)
    area((-4.5, -3.5, 6), (0, 0, .6), 3.5, 3.5, 330, (1, .82, .62)); L = 3.4; C0, C1, T = (-1.0, -5.9, 2.9), (-.55, -4.2, 2.05), (0, -.1, .80); lens = 40
elif SHOT == 'crumbs':
    x = -2.3
    for i in range(150):
        t = rnd.random() ** .85; px = -2.4 + 6.6 * t; py = -.5 + .42 * math.sin(px * 1.1) + rnd.gauss(0, .10); s = rnd.uniform(.012, .062) * (1.2 - .4 * t); crumb(s, px, py, 0, sponge if i % 9 else frost if i % 2 else cream)
    for i in range(420):   # the fine dust that always comes with real crumbs
        t = rnd.random() ** .8; px = -2.4 + 6.6 * t; crumb(rnd.uniform(.004, .011), px, -.5 + .42 * math.sin(px * 1.1) + rnd.gauss(0, .17), 0, sponge)
    cyl(1.62, .06, (-4.0, .1, .03), china, .025, 96); [setattr(o, 'location', (-4.0, .1, 0)) for o in cake(.4, .4 + math.tau - .84)]
    area((3.2, 2.6, 1.7), (-.6, -.3, 0), .7, .7, 190, (1, .70, .40)); area((-4.5, -3.5, 5), (0, 0, 0), 3, 3, 230, (1, .88, .74)); L = 3.0; C0, C1, T = (-2.35, -2.15, .62), (-.95, -2.0, .50), None; lens = 40
else:
    cyl(1.05, .05, (0, 0, .025), china, .02, 96); cyl(.72, .02, (0, 0, .056), china, .01, 96); ps = cake(math.pi / 2 - .42, math.pi / 2 + .42)
    for o in ps: o.location = (0, -.62, .02)
    for a in (-.26, 0, .26): swirl(1.07 * math.sin(a), 1.07 * math.cos(a) - .62, 1.16, cream)
    candle(0, .0, 1.15, COL[0], .5); fork(-1.29, .45, math.pi / 2 + .22); fork(1.22, .45, math.pi / 2 + .05)
    for i in range(14):
        q = rnd.uniform(.25, .9); w = q * .36; box('s', (.055, .016, .016), (rnd.uniform(-w, w), q - .62, 1.168), mat('sp', COL[i % 5], .4), .006, 2, rot=(0, 0, rnd.uniform(0, 3)))
    area((-4.5, -3.0, 5), (0, 0, .5), 3.5, 3.5, 200, (1, .80, .58)); L = 4.0; C0, C1, T = (1.5, -5.3, 2.4), (1.0, -4.6, 2.0), (0, -.15, .66); lens = 40
world(.13); area((5, 1.5, 3.2), (0, 0, .5), 1.6, 3, 150, (1, .55, .50)); area((3, -6, 5), (0, 0, .5), 4, 3, 45, (.75, .85, 1))
for q in range(26):   # party lights strung along the wall: soft glowing discs far out of focus
    u = q / 25; sag = .55 * math.sin(math.pi * ((u * 3) % 1)); g = [(1, .62, .22), (1, .38, .42), (1, .80, .45)][q % 3]; bm_ = mat('bulb%d' % (q % 3), g, .4, Emission_Color=(*g, 1), Emission_Strength=7); ball(.055, (-5.2 + 10.4 * u, 3.15, (3.35 if SHOT != 'crumbs' else 1.75) - sag), bm_)
cam = bpy.data.cameras.new('c'); C = bpy.data.objects.new('c', cam); sc.collection.objects.link(C); sc.camera = C; cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 24; cam.lens = lens; cam.dof.use_dof = True; cam.dof.aperture_fstop = 2.4 if SHOT == 'crumbs' else .55; cam.clip_start = .01
def setframe(fr):
    t = fr / FPS; u = t / L; u = u * u * (3 - 2 * u) * .75 + u * .25; loc = Vector(C0).lerp(Vector(C1), u); tgt = Vector(T) if T else Vector((loc.x + .55, -.30, .10)); C.location = loc; C.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cam.dof.focus_distance = (tgt - loc).length - (.9 if SHOT == 'cake' else .22 if SHOT == 'crumbs' else 0)
    for o, p, s in FL: k = math.sin(t * 9 + s) * .5 + math.sin(t * 14.7 + s * 2) * .5; o.rotation_euler = (.10 * k, .08 * math.sin(t * 7.3 + s), 0); o.scale = (1.35, 1.35, 1.35 + .14 * k)
setup(A); sc.render.motion_blur_shutter = .5 if SHOT != 'crumbs' else .15; sc.cycles.max_bounces = 8; run(A, setframe, [C, *[q[0] for q in FL]], int(L * FPS))
