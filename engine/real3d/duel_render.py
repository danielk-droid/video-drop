"""Blender scene: 40 small dominoes race 7 giants to one finish bar. Runs in Blender (blender -b -P duel_render.py -- args) or with the bpy package.
args: --out DIR --w 1080 --samples 96 --frames 0,40,90 | --range 0:390 --step 1 --gpu"""
import bpy, json, math, sys, os, random, colorsys, argparse
from mathutils import Vector
p = argparse.ArgumentParser(); p.add_argument('--out', default='/tmp/duel'); p.add_argument('--w', type=int, default=1080); p.add_argument('--samples', type=int, default=96)
p.add_argument('--frames'); p.add_argument('--range'); p.add_argument('--step', type=int, default=1); p.add_argument('--gpu', action='store_true')
A = p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:] if 'bpy' in sys.modules and not bpy.app.binary_path.lower().count('blender') else sys.argv[1:])
here = os.path.dirname(os.path.abspath(__file__)); d = json.load(open(os.path.join(here, 'duel.json'))); S = .1   # 1 unit = 10 cm
FPS = 30; DT = d['dt']; SM, GI = d['lanes']; LY = (-1.7, 3.6); FX = d['L'] * S   # lane centre lines, finish
# ---- video time -> simulation time (smooth speed ramps, one key per cut)
KEYS = [(0, .05), (2.1, .95), (5.0, 1.55), (7.9, 2.10), (9.6, 2.345), (10.7, 2.49), (11.0, 2.58), (13.0, 3.4)]
def simt(t):
    for (a, x), (b, y) in zip(KEYS, KEYS[1:]):
        if t <= b: return x + (y - x) * (t - a) / (b - a)
    return KEYS[-1][1]
CUTS = [2.1, 5.0, 7.9, 11.0]; END = 12.6667
def pose(q, i, s):   # lane dict, domino index (n = the ball), simulation time
    F = q['frames']
    if s < 0: a = F[0][i]; return [a[0] + 26 * s, a[1], a[2] - 26 * s / q['r']] if i == q['n'] else a
    k = min(s / DT, len(F) - 1.001); j = int(k); f = k - j; a, b = F[j][i], F[j + 1][i]; return [u + (v - u) * f for u, v in zip(a, b)]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mat(name, col=(.8, .8, .8), rough=.4, coat=0, **k):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat
    for a, v in k.items(): b.inputs[a.replace('_', ' ')].default_value = v
    return m
def box(name, size, loc, m, bev=0, seg=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.name = name; o.scale = size; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(m)
    if bev: q = o.modifiers.new('b', 'BEVEL'); q.width = bev; q.segments = seg; q.harden_normals = False; bpy.ops.object.shade_smooth_by_angle(angle=.6)
    return o
# floor: oak planks
fl = mat('floor', rough=.13, coat=.6); nt = fl.node_tree; L = nt.links.new; b = nt.nodes['Principled BSDF']; tc = nt.nodes.new('ShaderNodeTexCoord'); br = nt.nodes.new('ShaderNodeTexBrick')
br.inputs['Scale'].default_value = 1; br.inputs['Brick Width'].default_value = 14; br.inputs['Row Height'].default_value = 1.4; br.inputs['Mortar Size'].default_value = .012; br.inputs['Color1'].default_value = (.030, .022, .024, 1); br.inputs['Color2'].default_value = (.055, .038, .036, 1); br.inputs['Mortar'].default_value = (.05, .025, .012, 1); br.offset = .37
mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.12, 2.6, 1); ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 1.6; ns.inputs['Detail'].default_value = 9; ns.inputs['Distortion'].default_value = 1.1
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = .75; rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .32; rp.color_ramp.elements[0].color = (.42, .36, .30, 1); rp.color_ramp.elements[1].position = .68; rp.color_ramp.elements[1].color = (1.1, 1.05, 1, 1)
bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .12; bp.inputs['Distance'].default_value = .02
L(tc.outputs['Object'], br.inputs['Vector']); L(tc.outputs['Object'], mp.inputs['Vector']); L(mp.outputs[0], ns.inputs['Vector']); L(ns.outputs[0], rp.inputs[0]); L(br.outputs['Color'], mx.inputs[6]); L(rp.outputs[0], mx.inputs[7]); L(mx.outputs[2], b.inputs['Base Color']); L(ns.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
box('floor', (110, 60, 1), (30, 0, -.5), fl)
wall = mat('wall', (.030, .034, .085), .75); white = mat('trim', (.05, .05, .11), .4); dark = mat('dark', (.05, .05, .06), .4)
box('back', (1, 60, 30), (76, 0, 15), wall); box('left', (110, 1, 30), (30, 24, 15), wall); box('left0', (1, 60, 30), (-22, 0, 15), wall)
box('sk1', (.18, 60, 1.2), (75.45, 0, .6), white, .04); box('sk2', (110, .18, 1.2), (30, 23.45, .6), white, .04)
# door (203 cm) in the end wall: the scale reference
box('door', (.5, 8.6, 20.3), (75.4, 9, 10.15), mat('doorp', (.06, .06, .13), .35), .05)
for z, h in ((15.2, 7.4), (5.6, 8.2)):
    for y in (7, 11): box('pan', (.2, 2.9, h), (75.1, y, z), white, .09)
for y in (4.2, 13.8): box('fr', (.7, .9, 21.2), (75.3, y, 10.6), white, .06)
box('fr', (.9, 10.9, 1.0), (75.25, 9, 21.25), white, .06); bpy.ops.mesh.primitive_uv_sphere_add(radius=.35, location=(74.7, 5.6, 9.6), segments=32, ring_count=16); bpy.context.object.data.materials.append(mat('brass', (.75, .52, .22), .25, Metallic=1)); bpy.ops.object.shade_smooth()
# ceiling, right wall and window wall: seen by the camera, but they let the soft room light through
ceil = mat('ceil', (.02, .022, .05), .9); shell = [box('ceiling', (110, 70, 1), (30, 0, 28.5), ceil), box('right', (110, 1, 30), (30, -36, 15), wall), box('sk3', (110, .3, 1.2), (30, -35.4, .6), white)]
em = mat('win', (0, 0, 0), .5); em.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (.92, .96, 1, 1); em.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = .25
for x in (6, 26, 46): shell += [box('win', (11, .2, 15), (x, -35.3, 15), em), box('wf', (12.4, .5, .7), (x, -35.2, 22.8), white), box('wf', (12.4, 1.2, .7), (x, -35, 7.2), white), box('wf', (.7, .5, 16), (x - 5.8, -35.2, 15), white), box('wf', (.7, .5, 16), (x + 5.8, -35.2, 15), white), box('wf', (.35, .4, 15), (x, -35.1, 15), white)]
for o in shell: o.visible_shadow = False; o.visible_diffuse = False
# picture and sideboard on the left wall
box('pic', (12, .3, 9), (44, 23.3, 15.5), dark, .05); box('art', (10.6, .1, 7.6), (44, 23.1, 15.5), mat('art', (.86, .80, .68), .7))
for x, z, r_, c in ((42, 15, 2.3, (.75, .22, .10)), (45.6, 16.4, 1.6, (.10, .22, .33)), (46.4, 13.6, .9, (.85, .55, .12))):
    bpy.ops.mesh.primitive_cylinder_add(radius=r_, depth=.06, vertices=96, location=(x, 23.02 - r_ * .01, z), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(mat('ac', c, .7))
wood = mat('walnut', (.16, .08, .045), .35); box('sb', (17, 4.4, 5.6), (44, 21, 4.1), wood, .12)
for x in (37, 51):
    for y in (19.5, 22.5): box('leg', (.35, .35, 1.4), (x, y, .7), dark)
for x in (38.4, 44, 49.6): box('dr', (5.2, .15, 4.6), (x, 18.75, 4.1), mat('dr', (.20, .105, .06), .35), .06)
bpy.ops.mesh.primitive_uv_sphere_add(radius=1.5, location=(39, 21, 8.3), segments=48, ring_count=24); bpy.context.object.name = 'vase'; bpy.context.object.data.materials.append(mat('vase', (.85, .80, .70), .3, .5)); bpy.ops.object.shade_smooth()
# dominoes
PALS = ([(1, .74, .14), (1, .50, .10), (1, .26, .14), (1, .16, .30)], [(.62, .20, 1), (.34, .28, 1), (.12, .48, 1), (.05, .84, .95)])   # small: warm, giants: cool
def grad(PAL, u): q = u * (len(PAL) - 1); k = min(int(q), len(PAL) - 2); f = q - k; return tuple((a + (b - a) * f) ** 2.0 for a, b in zip(PAL[k], PAL[k + 1]))
PIPS = {1: [(0, 0)], 2: [(-1, 1), (1, -1)], 3: [(-1, 1), (0, 0), (1, -1)], 4: [(-1, 1), (1, 1), (-1, -1), (1, -1)], 5: [(-1, 1), (1, 1), (0, 0), (-1, -1), (1, -1)], 6: [(-1, 1), (1, 1), (-1, 0), (1, 0), (-1, -1), (1, -1)]}
def pips(o, i, w_, h_, c):   # real domino faces: dots and a middle groove, inlaid in a darker resin on both sides
    pm = mat('pip%d' % i, tuple(v * .10 for v in c), .15, 1)
    for sd in (-1, 1):
        x_ = sd * w_ * .5
        for half, n in ((1, 1 + i % 6), (-1, 1 + (i * 2 + 2) % 6)):
            for a, b_ in PIPS[n]:
                bpy.ops.mesh.primitive_cylinder_add(radius=h_ * .036, depth=h_ * .003, vertices=48, location=(x_, a * h_ * .135, half * h_ * .245 + b_ * h_ * .135), rotation=(0, math.pi / 2, 0)); q = bpy.context.object; bpy.ops.object.shade_smooth_by_angle(angle=.6); q.data.materials.append(pm); q.parent = o
        g = box('groove', (h_ * .003, h_ * .40, h_ * .010), (x_, 0, 0), pm); g.parent = o
DO = []
def inner(m, c):   # light inside the resin: strong at the foot, fading upwards, brighter towards the edges
    nt = m.node_tree; N = nt.nodes.new; L_ = nt.links.new; tc = N('ShaderNodeTexCoord'); sx = N('ShaderNodeSeparateXYZ'); rp = N('ShaderNodeValToRGB'); e = [min(1, v ** 1.35) for v in c]
    rp.color_ramp.elements[0].position = 0; rp.color_ramp.elements[0].color = (*[min(1, v * 1.25 + .02) for v in e], 1); rp.color_ramp.elements[1].position = 1; rp.color_ramp.elements[1].color = (*[v * .20 for v in e], 1); L_(tc.outputs['Generated'], sx.inputs[0]); L_(sx.outputs['Z'], rp.inputs[0])
    lw = N('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .35; mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'ADD'; mx.inputs[7].default_value = (*[v * .8 for v in e], 1); L_(lw.outputs['Facing'], mx.inputs['Factor']); L_(rp.outputs[0], mx.inputs[6]); L_(mx.outputs[2], nt.nodes['Principled BSDF'].inputs['Emission Color'])
MBS = []
for q, PAL, y in zip((SM, GI), PALS, LY):
    w, h = q['w'], q['h']; row = []
    for i in range(q['n']):
        c = grad(PAL, i / (q['n'] - 1)); o = box('dom', (w * S, h * .5 * S, h * S), (0, 0, 0), mat('m', c, .12, 1, Transmission_Weight=.25, IOR=1.45, Emission_Color=(*c, 1), Emission_Strength=0), h * S * .012, 4); inner(o.data.materials[0], c); pips(o, i, w * S, h * S, c); row.append(o)
    DO.append(row); bpy.ops.mesh.primitive_uv_sphere_add(radius=q['r'] * S, segments=64, ring_count=32); b = bpy.context.object; bpy.ops.object.shade_smooth(); b.data.materials.append(mat('steel', (.90, .91, .94), .32, Metallic=1)); MBS.append(b)
# finish: a low bar across both lanes (it is in the simulation) with a checkered strip behind it; each half stays white until its lane touches it
WIN = grad(PALS[1], .75); LOSE = grad(PALS[0], .35)
def glow(name): return mat(name, (.02, .02, .03), .3, Emission_Color=(1, .95, .88, 1), Emission_Strength=.9)
g0, g1 = glow('gs'), glow('gg'); BW, BH = d['bar'][0] * S, d['bar'][1] * S; YA, YB, YM = -4.2, 7.6, .35
box('bar0', (BW, YM - YA, BH), (FX, (YA + YM) / 2, BH / 2), g0, .02); box('bar1', (BW, YB - YM, BH), (FX, (YB + YM) / 2, BH / 2), g1, .02)
cw, cb = mat('chw', (.75, .74, .72), .2, .5), mat('chb', (.01, .01, .012), .2, .5); cn = 16; cs = (YB - YA) / cn
for a in range(3):
    for b_ in range(cn): box('chk', (cs, cs, .02), (FX + .45 + cs * (a + .5), YA + cs * (b_ + .5), .011), cw if (a + b_) % 2 else cb)
box('start', (.12, YB - YA, .02), (-.35, (YA + YB) / 2, .011), mat('sl', (.02, .02, .02), .4, Emission_Color=(1, .95, .88, 1), Emission_Strength=.5))
# light: big soft window from the camera side, warm fill, interior reflections
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; e = w.node_tree.nodes.new('ShaderNodeTexEnvironment'); hd = [r for r, _, fs in os.walk(bpy.utils.system_resource('DATAFILES')) if 'interior.exr' in fs][0]
e.image = bpy.data.images.load(os.path.join(hd, 'interior.exr')); w.node_tree.links.new(e.outputs[0], w.node_tree.nodes['Background'].inputs[0]); w.node_tree.nodes['Background'].inputs[1].default_value = .10; w.cycles_visibility.glossy = False
def area(loc, tgt, size, sy, power, col):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = size; l.size_y = sy; l.energy = power; l.color = col; o = bpy.data.objects.new('a', l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return o
LG = [area((10, -30, 24), (20, 0, 3), 26, 14, 9000, (1, .84, .68)), area((30, 22, 21), (24, 0, 3), 60, 4, 15000, (.45, .58, 1)), area((72, 10, 20), (30, 0, 5), 12, 10, 7000, (1, .50, .66)), area((-10, -10, 8), (0, 0, 0), 8, 6, 700, (1, .84, .64))]
for o in LG: o.visible_glossy = False
SB = area((20, -33, 13), (20, 0, 8), 5, 22, 260, (1, .95, .9)); SB.visible_diffuse = False; FL = area((44, 1.7, 13.6), (43, 1.7, 0), 1, 11, 0, WIN); FL.visible_glossy = False; WL = area((-10, 0, 1.5), (-22, 1, 12), 3, 40, 0, WIN); WL.visible_glossy = False; WL2 = area((30, 13, 1.5), (30, 24, 12), 60, 3, 0, WIN); WL2.visible_glossy = False   # room reaction: the walls take the winner's colour   # one tall soft strip, only for the highlight that runs along the resin
KC = area((-19, -9, 17), (0, 0, 2), 9, 6, 0, (.95, .97, 1)); KC.visible_diffuse = False   # bright card behind the first camera: only seen as a reflection, so the steel balls read as steel
cam = bpy.data.cameras.new('c'); C = bpy.data.objects.new('c', cam); sc.collection.objects.link(C); sc.camera = C; cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 24; cam.dof.use_dof = True; cam.clip_start = .005; cam.clip_end = 400
def lerp(a, b, u): return a + (b - a) * u
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
def look(loc, tgt, lens, focus, fstop): C.location = loc; C.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens; cam.dof.focus_distance = focus; cam.dof.aperture_fstop = fstop
FIN = [SM['finish'], GI['finish']]
def front(q, s):   # x of the falling front of a lane, continuous
    k = q['struck']; X = q['x']
    for i in range(q['n'] - 1):
        if s < k[i + 1]: return X[i] + (X[i + 1] - X[i]) * max(0, (s - k[i]) / (k[i + 1] - k[i]))
    return X[-1]
def emis(m, v, c=None):
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Strength'].default_value = v
    if c: b.inputs['Emission Color'].default_value = (*c, 1)
def mixc(a, b, u): return tuple(x + (y - x) * u for x, y in zip(a, b))
def setframe(fr):
    t = fr / FPS; s = simt(t)
    KC.data.energy = 5000 if t < CUTS[0] else 0
    for l, q in enumerate((SM, GI)):
        for i, o in enumerate(DO[l]):   # a domino lights up the moment it is struck, flares, then settles to a steady glow
            h = s - q['struck'][i]; emis(o.data.materials[0], .10 if h < 0 else .10 + min(1, h / .03) * ((.50, .20)[l] + (.75, .50)[l] * math.exp(-h / .16)))
            x, z, a = pose(q, i, s); o.location = (x * S, LY[l], z * S); o.rotation_euler = (0, -a, 0)
        x, z, a = pose(q, q['n'], s); MBS[l].location = (x * S, LY[l], z * S); MBS[l].rotation_euler = (0, -a, 0)
    W0 = (1, .95, .88)   # finish light: each half answers its own lane
    for m_, f, c in ((g0, FIN[0], LOSE), (g1, FIN[1], WIN)):
        h = s - f; emis(m_, .9 if h < 0 else 2.6 + 5 * math.exp(-h / .12), W0 if h < 0 else c)
    h = s - FIN[1]; FL.data.energy = 0 if h < 0 else 3000 * (.30 + math.exp(-h / .18)) * min(1, h / .01 + .2); k = 0 if h < 0 else min(1, h / .02) * (.45 + math.exp(-h / .15)); WL.data.energy = 5200 * k; WL2.data.energy = 5200 * k
    for o in bpy.data.objects:      # the sideboard is hidden from the finish shot on, where only its edge would show
        if o.name.split('.')[0] in ('sb', 'leg', 'dr', 'vase'): o.hide_render = t >= CUTS[2]
    fs, fg = front(SM, s) * S, front(GI, s) * S; ds = s - FIN[1]
    if t < CUTS[0]:      # behind the start line: two balls, two sizes, one gate at the far end
        u = ease(t / CUTS[0]); loc = Vector((lerp(-17, -14, u), lerp(-10.5, -9.4, u), lerp(6.4, 5.4, u))); look(loc, (lerp(5, 6, u), 1.5, lerp(4.6, 4.4, u)), 19, (loc - Vector((0, 0, 3))).length, 9)
    elif t < CUTS[1]:    # alongside the small lane, the giants topple behind it
        u = ease((t - CUTS[0]) / (CUTS[1] - CUTS[0])); fx = lerp(front(SM, .95), front(SM, 1.55), (s - .95) / .60) * S; loc = Vector((fx + 5.5, -13.5, 3.4)); look(loc, (fx - 1.6, 1, 5.2), 20, (loc - Vector((fx, -1.7, 1.5))).length, 6.3)
    elif t < CUTS[2]:    # from the finish, both fronts run at the camera: the overtake
        u = ease((t - CUTS[1]) / (CUTS[2] - CUTS[1])); loc = Vector((lerp(56, 59, u), lerp(-9.5, -7.5, u), lerp(15, 12, u))); look(loc, (lerp(29, 36, u), 1.6, lerp(3.4, 3.8, u)), 24, (loc - Vector((max(fs, fg), 0, 3))).length, 9)
    elif t < CUTS[3]:    # low at the bar: the last giant comes down, the small lane arrives after it
        u = ease((t - CUTS[2]) / (CUTS[3] - CUTS[2])); w_ = ease((t - 8.5) / 1.1); loc = Vector((lerp(60.5, 61.5, u), lerp(-5.5, -4.8, u), lerp(4.6, 5.6, u))); tgt = Vector((41, lerp(1.7, 2.7, w_), lerp(5.6, 3.2, ease((s - 2.15) / .25))))
        if ds > 0: k = .13 * math.exp(-ds * 14); loc.z += k * math.sin(ds * 170); tgt.z += 2 * k * math.sin(ds * 150 + 1)
        look(loc, tgt, lerp(20, 16.5, w_), (loc - Vector((43, 0, 2))).length, 9)
    else:                # high, the whole course
        u = ease((t - CUTS[3]) / (END - CUTS[3])); loc = Vector((lerp(66, 70, u), lerp(-14.5, -17, u), lerp(20.5, 24, u))); look(loc, (30, 4.0, -.8), 21, (loc - Vector((36, 0, 0))).length, 11)
r = sc.render; r.engine = 'CYCLES'; r.resolution_x = A.w; r.resolution_y = A.w * 16 // 9; r.fps = FPS; cy = sc.cycles; cy.samples = A.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .06; cy.adaptive_min_samples = 16; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = A.gpu; cy.max_bounces = 6; r.use_persistent_data = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = 0
if A.gpu:
    pr = bpy.context.preferences.addons['cycles'].preferences
    for ty in ('OPTIX', 'CUDA'):
        try: pr.compute_device_type = ty; pr.get_devices(); break
        except Exception: pass
    for v in pr.devices: v.use = v.type != 'CPU'
    cy.device = 'GPU'
r.use_motion_blur = True; r.motion_blur_shutter = .5; r.image_settings.file_format = 'PNG'; os.makedirs(A.out, exist_ok=True)
def go(fr):
    o = os.path.join(A.out, 'f%04d.png' % fr)
    if os.path.exists(o): return
    # real motion blur: key the previous and next frame around this one; hard cuts get no blur across them
    obs = [*DO[0], *DO[1], *MBS, C]; near = any(abs(fr / FPS - c) < 1.01 / FPS for c in CUTS)
    for o_ in obs: o_.animation_data_clear()
    if near: r.use_motion_blur = False; sc.frame_set(1); setframe(fr)
    else:
        r.use_motion_blur = True
        for q in (0, 1, 2):
            setframe(fr + q - 1)
            for o_ in obs: o_.keyframe_insert('location', frame=q); o_.keyframe_insert('rotation_euler', frame=q)
        setframe(fr); sc.frame_set(1)
    r.filepath = o; bpy.ops.render.render(write_still=True)
if A.frames: todo = [int(v) for v in A.frames.split(',')]
else: a, b_ = (A.range or '0:%d' % int(END * FPS)).split(':'); todo = range(int(a), int(b_), A.step)
for fr in todo: go(fr)
