"""The dark evening room the newer test videos share: glossy walnut table (top at z = 0), painted wall, window light, warm lamps far out of focus."""
import bpy, math, random
from mathutils import Vector
from kit import *
def glow(name, col, s, base=None, rough=.3): return mat(name, base or tuple(v * .25 for v in col), rough, .5, Emission_Color=(*col, 1), Emission_Strength=s)
def stage(wall_y=16, lamps=True, seed=3, win=(-5, 15), span=60):
    sc = bpy.context.scene; out = {}
    tw = wood('table', (.030, .011, .007), (.105, .040, .020), .16, (.16, 2.2, 2.2), .05); tw.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = .5
    for q in range(-7, 8): box('plank', (span * 2, 3.9, 1), (0, q * 4 - 4, -.5), tw, .035)
    navy = mat('navy', (.020, .024, .075), .7); nt = navy.node_tree; n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 20; n.inputs['Detail'].default_value = 6; b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .08; b.inputs['Distance'].default_value = .03; nt.links.new(n.outputs[0], b.inputs['Height']); nt.links.new(b.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal'])
    box('wall', (span * 2, .4, 90), (0, wall_y + .2, 30), navy); box('wains', (span * 2, .3, 9), (0, wall_y - .1, 4.5), mat('wn', (.032, .036, .10), .45)); box('rail', (span * 2, .6, .6), (0, wall_y - .2, 9.2), mat('rl', (.045, .05, .13), .35), .12)
    # moonlight through a window behind the camera: four soft panes on the wall
    S = Vector((-26, -46, 44)); aim = Vector((win[0], wall_y, win[1])); d = (aim - S).normalized(); sl = bpy.data.lights.new('win', 'SPOT'); sl.energy = 90000; sl.color = (.36, .52, 1); sl.spot_size = .55; sl.spot_blend = .1; sl.shadow_soft_size = .30; so = bpy.data.objects.new('win', sl); sc.collection.objects.link(so); so.location = S; so.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); so.visible_glossy = False
    ink = mat('ink', (.01, .01, .01), .9); M = bpy.data.objects.new('mask', None); sc.collection.objects.link(M); M.location = S + d * 20; M.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bars = [((14, 30, .05), (-9.05, 0, 0)), ((14, 30, .05), (9.05, 0, 0)), ((30, 12, .05), (0, 8.9, 0)), ((30, 12, .05), (0, -8.9, 0)), ((.34, 8, .05), (0, 0, 0)), ((6, .34, .05), (0, 0, 0))]
    for s, l in bars: o = box('m', s, l, ink); o.parent = M; o.visible_camera = o.visible_glossy = o.visible_diffuse = False
    out['window'] = sl
    if lamps:   # a string of warm bulbs along the wall, far behind the focus
        R = random.Random(seed); bm = glow('bulb', (1, .50, .18), 14); cord = mat('cord', (.02, .02, .03), .6)
        for q in range(-9, 10):
            x = q * 3.1 + R.uniform(-.3, .3); z = 28.5 - 2.2 * math.cos(q * .9) + R.uniform(-.3, .3); bpy.ops.mesh.primitive_uv_sphere_add(radius=.34, location=(x, wall_y - 1.0, z), segments=24, ring_count=12); bpy.context.object.data.materials.append(bm); bpy.ops.object.shade_smooth(); cyl(.15, .5, (x, wall_y - 1.0, z + .5), cord, 0, 16)
    world(.10); sc.world.cycles_visibility.glossy = False
    return out
def tube(pts, r, m, res=6):   # a smooth round strip through 3D points, UV runs along it
    c = bpy.data.curves.new('tb', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = res; c.use_fill_caps = True; s = c.splines.new('POLY'); s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    o = bpy.data.objects.new('tb', c); bpy.context.scene.collection.objects.link(o); c.materials.append(m); return o
