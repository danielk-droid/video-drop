#!/usr/bin/env python3
"""3D ray-traced 'Which one survives?' (Blender/Cycles via `pip install bpy pymunk`).

Brittle objects are Voronoi-fractured into solid 3D pieces driven by Bullet rigid bodies; soft ones
squash and rebound; a press or drop weight does the testing. Text and sound are added afterwards.

usage: build_survive3d.py --objects melon,steel,glass --part 62 --out part62.mp4
       [--hook1 .. --hook2 .. --trap press|weight --seed N --bg 0..3]
       [--preview 0,30,60]  (frame numbers; writes PNGs into --out as a folder)
       [--res 720 --samples 20]
"""
import argparse, json, math, os, random, subprocess, sys, time
import numpy as np, cv2
import bpy, bmesh
from mathutils import Vector, noise as mnoise
from bpy_extras.object_utils import world_to_camera_view

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_survive as B2   # text drawing and sound synthesis

FPS = 30
SURVIVORS = ('jelly', 'rubber', 'steel', 'phone')
KIND = dict(melon='wet', glass='glass', jelly='soft', egg='egg', brick='stone', steel='steel', can='metal',
            ice='ice', wood='wood', rubber='soft', phone='steel')
HEIGHT = dict(melon=1.7, glass=1.65, jelly=1.4, egg=1.75, brick=1.0, steel=1.55, can=1.9, ice=1.5, wood=1.55, rubber=1.6, phone=1.85)
STRAIN = dict(melon=0.22, glass=0.06, egg=0.09, brick=0.06, can=0.50, ice=0.09, wood=0.12)
BG = [(0.030, 0.018, 0.014), (0.012, 0.020, 0.040), (0.036, 0.012, 0.022), (0.010, 0.030, 0.022)]
SPACING = 2.15
REST = 3.35        # underside of the head when raised


# ---------------------------------------------------------------- materials
def mat(name, color, rough=0.5, metal=0.0, trans=0.0, ior=1.45, coat=0.0, sss=0.0, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    p.inputs['Transmission Weight'].default_value = trans
    p.inputs['IOR'].default_value = ior
    p.inputs['Coat Weight'].default_value = coat
    if sss:
        p.inputs['Subsurface Weight'].default_value = sss
        p.inputs['Subsurface Scale'].default_value = 0.25
    if emit:
        p.inputs['Emission Color'].default_value = (*color, 1)
        p.inputs['Emission Strength'].default_value = emit
    return m


def textured(m, c1, c2, scale=4.0, bump=0.0, detail=6.0, stretch=(1, 1, 1), lo=0.35, hi=0.65, bscale=None):
    """noise-mixed base colour and optional bump, in object coordinates"""
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = stretch
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = detail
    rp = nt.nodes.new('ShaderNodeValToRGB')
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = lo, hi
    rp.color_ramp.elements[0].color = (*c1, 1)
    rp.color_ramp.elements[1].color = (*c2, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'], rp.inputs['Fac'])
    nt.links.new(rp.outputs['Color'], p.inputs['Base Color'])
    if bump:
        n2 = nt.nodes.new('ShaderNodeTexNoise')
        n2.inputs['Scale'].default_value = bscale or scale * 4
        n2.inputs['Detail'].default_value = 4
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = 0.08
        nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
        nt.links.new(n2.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], p.inputs['Normal'])
    return m


def object_materials(n):
    """(outer, inner, crack-line) materials"""
    dark = mat('crk_d', (0.02, 0.008, 0.005), 0.8)
    light = mat('crk_l', (0.85, 0.95, 1.0), 0.2, emit=0.6)
    if n == 'melon':
        o = mat('melon', (0.05, 0.2, 0.03), 0.28, coat=0.3)
        nt = o.node_tree
        p = nt.nodes['Principled BSDF']
        tc = nt.nodes.new('ShaderNodeTexCoord')
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(tc.outputs['Object'], sep.inputs[0])

        def math_(op, a, b=None):
            nd = nt.nodes.new('ShaderNodeMath')
            nd.operation = op
            for k, v in enumerate((a, b)):
                if v is None:
                    continue
                if isinstance(v, (int, float)):
                    nd.inputs[k].default_value = v
                else:
                    nt.links.new(v, nd.inputs[k])
            return nd.outputs[0]
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = 3.5
        nz.inputs['Detail'].default_value = 8
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        ang = math_('ARCTAN2', sep.outputs['X'], sep.outputs['Y'])
        s = math_('SINE', math_('ADD', math_('MULTIPLY', ang, 13.0), math_('MULTIPLY', nz.outputs['Fac'], 14.0)))
        rp = nt.nodes.new('ShaderNodeValToRGB')
        rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = 0.45, 0.62
        rp.color_ramp.elements[0].color = (0.11, 0.30, 0.04, 1)
        rp.color_ramp.elements[1].color = (0.006, 0.05, 0.008, 1)
        nt.links.new(math_('ADD', math_('MULTIPLY', s, 0.5), 0.5), rp.inputs['Fac'])
        nt.links.new(rp.outputs['Color'], p.inputs['Base Color'])
        i = textured(mat('flesh', (0.6, 0.01, 0.02), 0.22, sss=0.25), (0.38, 0.004, 0.012), (0.85, 0.045, 0.05), 5, 0.5)
        return o, i, dark
    if n == 'glass':
        g = mat('glass', (0.80, 0.97, 0.94), 0.015, trans=1.0, ior=1.5)
        return g, g, light
    if n == 'ice':
        o = mat('ice', (0.78, 0.92, 1.0), 0.12, trans=0.95, ior=1.31)
        textured(o, (0.55, 0.78, 0.95), (0.96, 0.99, 1.0), 2.2, 0.35, bscale=5)
        return o, o, light
    if n == 'egg':
        o = textured(mat('shell', (0.7, 0.45, 0.25), 0.42), (0.55, 0.30, 0.15), (0.74, 0.47, 0.27), 7, 0.15, bscale=45)
        return o, mat('yolk', (0.95, 0.42, 0.0), 0.12, sss=0.2, coat=0.5), dark
    if n == 'brick':
        o = textured(mat('brick', (0.4, 0.08, 0.04), 0.85), (0.22, 0.035, 0.018), (0.55, 0.13, 0.055), 5, 0.9, bscale=16)
        i = textured(mat('brick_in', (0.45, 0.12, 0.06), 0.95), (0.35, 0.07, 0.035), (0.70, 0.22, 0.10), 11, 1.0, bscale=22)
        return o, i, dark
    if n == 'wood':
        o = textured(mat('wood', (0.35, 0.16, 0.05), 0.5, coat=0.15), (0.17, 0.062, 0.016), (0.52, 0.27, 0.09), 2.4, 0.25,
                     stretch=(0.35, 3.5, 3.5), bscale=9)
        i = textured(mat('wood_in', (0.6, 0.38, 0.17), 0.8), (0.45, 0.25, 0.09), (0.78, 0.55, 0.28), 4, 0.8, stretch=(0.2, 6, 6))
        return o, i, dark
    if n == 'can':
        o = mat('can_red', (0.55, 0.008, 0.012), 0.22, metal=0.85, coat=0.6)
        return o, mat('alu', (0.72, 0.74, 0.78), 0.25, metal=1.0), dark
    if n == 'steel':
        o = textured(mat('chrome', (0.62, 0.64, 0.68), 0.09, metal=1.0), (0.55, 0.57, 0.62), (0.70, 0.72, 0.75), 3, 0.03, bscale=60)
        return o, o, dark
    if n == 'jelly':
        o = mat('jelly', (0.62, 0.10, 0.85), 0.08, trans=0.88, ior=1.36, coat=0.5, emit=0.04)
        return o, o, dark
    if n == 'phone':          # generic old push-button phone, no logo
        o = textured(mat('phone', (0.012, 0.030, 0.095), 0.34, coat=0.5), (0.010, 0.026, 0.082), (0.016, 0.040, 0.12), 6, 0.05, bscale=50)
        return o, o, dark
    o = textured(mat('rubber', (0.01, 0.11, 0.8), 0.3, coat=0.4), (0.006, 0.09, 0.66), (0.012, 0.15, 0.9), 5, 0.08, bscale=40)
    return o, o, dark


# ---------------------------------------------------------------- geometry
def new_obj(name, bm, mats, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    if smooth:
        me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def rbox(sx, sy, sz, r, seg=5):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, segments=seg, profile=0.5, affect='EDGES')
    return bm


def lathe(profile, seg=64):
    """solid of revolution from (radius, z) points, bottom to top"""
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)]
             for r, z in profile]
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    return bm


def shape(n):
    """closed mesh centred on x,y with its base at z=0"""
    h = HEIGHT[n]
    if n in ('melon', 'egg', 'steel', 'rubber'):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1)
        rad = dict(melon=0.88, egg=0.66, steel=h / 2, rubber=h / 2)[n]
        for v in bm.verts:
            taper = 1 - 0.13 * v.co.z if n == 'egg' else 1
            v.co = Vector((v.co.x * rad * taper, v.co.y * rad * taper, v.co.z * h / 2 + h / 2))
        return bm
    if n == 'glass':            # solid glass block
        bm = rbox(1.5, 1.2, h, 0.13)
    elif n == 'ice':
        bm = rbox(1.55, 1.25, h, 0.2)
    elif n == 'jelly':
        bm = rbox(1.6, 1.3, h, 0.36, 8)
        bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=2, use_grid_fill=True)
    elif n == 'phone':
        bm = rbox(0.98, 0.55, h, 0.22, 8)
    elif n == 'brick':
        bm = rbox(1.8, 1.0, h, 0.05, 2)
    elif n == 'wood':
        bm = rbox(1.6, 1.2, h, 0.06, 2)
    elif n == 'can':
        pr = [(0.52, 0.0), (0.62, 0.09), (0.64, 0.16)]
        pr += [(0.64, 0.16 + (h - 0.34) * k / 24) for k in range(1, 25)]
        pr += [(0.56, h - 0.07), (0.57, h)]
        return lathe(pr)
    for v in bm.verts:
        v.co.z += h / 2
    return bm


def voronoi(bm_src, seeds, inner_index=1):
    """cut a closed mesh into convex-ish Voronoi cells; cut faces get material inner_index"""
    cells = []
    for i, s in enumerate(seeds):
        bm = bm_src.copy()
        for j, o in sorted(enumerate(seeds), key=lambda q: (q[1] - s).length):
            if i == j:
                continue
            nrm = (o - s).normalized()
            mid = (o + s) / 2
            if not bm.verts or max((v.co - mid).dot(nrm) for v in bm.verts) <= 0:
                continue
            res = bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=mid,
                                         plane_no=nrm, clear_outer=True)
            edges = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
            if edges:
                fill = bmesh.ops.holes_fill(bm, edges=edges, sides=0)
                for f in fill['faces']:
                    f.material_index = inner_index
                    f.smooth = False
        if len(bm.verts) > 3 and bm.faces:
            cells.append(bm)
        else:
            bm.free()
    return cells


def make_seeds(n, rng):
    h = HEIGHT[n]
    cnt = dict(glass=46, ice=34, egg=26, melon=30, brick=26, wood=18)[n]
    w = dict(glass=(0.75, 0.6), ice=(0.77, 0.62), egg=(0.62, 0.62), melon=(0.85, 0.85), brick=(0.9, 0.5), wood=(0.8, 0.6))[n]
    out = []
    for _ in range(cnt):
        if n == 'wood':        # long splinters
            out.append(Vector((rng.uniform(-0.15, 0.15) * rng.choice((1, 4)), rng.uniform(-w[1], w[1]), rng.uniform(0, h))))
        else:
            z = h * (1 - rng.random() ** 1.5)      # denser where the press hits
            out.append(Vector((rng.uniform(-w[0], w[0]), rng.uniform(-w[1], w[1]), z)))
    return out


def crack_lines(cells, name, material):
    """edges where a cut face meets the outer skin, as thin tubes"""
    segs = []
    for bm in cells:
        for e in bm.edges:
            if len(e.link_faces) == 2 and {f.material_index for f in e.link_faces} == {0, 1}:
                a, b = (v.co.copy() for v in e.verts)
                segs.append((a, b))
            elif len(e.link_faces) == 2 and name in ('glass', 'ice') and e.calc_face_angle(0) > 0.5:
                a, b = (v.co.copy() for v in e.verts)
                if random.random() < 0.25:
                    segs.append((a, b))
    return segs


def tube_object(segs, material, radius):
    cu = bpy.data.curves.new('cr', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = 1
    for a, b in segs:
        s = cu.splines.new('POLY')
        s.points.add(1)
        s.points[0].co = (*a, 1)
        s.points[1].co = (*b, 1)
    cu.materials.append(material)
    ob = bpy.data.objects.new('cr', cu)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- timeline
def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def timeline(names, trap, pace=1.0):
    plan, t = [], 0.0
    for i, n in enumerate(names):
        surv = n in SURVIVORS
        move = 0.0 if i == 0 else 0.34 * pace
        if trap == 'press':
            down = 0.16 if i == 0 else 0.34 * pace
            load = 0.85 if surv else {'brick': 0.65, 'can': 0.8, 'wood': 0.65}.get(n, 0.55)
        else:
            down = 0.42 if i == 0 else 0.62 * pace
            load = 0.5 if surv else 0.07
        after = 0.55 * pace
        p = dict(i=i, n=n, move=t, down=t + move, touch=t + move + down, burst=t + move + down + load)
        p['end'] = p['burst'] + after
        p['up'] = p['end'] + 0.26 * pace
        plan.append(p)
        t = p['up'] - 0.10 * pace
    return plan, plan[-1]['up'] + 0.95


def head_height(p, t, trap):
    """underside of the head, and the object's current compressed height fraction"""
    n = p['n']
    h = HEIGHT[n]
    surv = n in SURVIVORS
    end_y = {'jelly': h * 0.30, 'rubber': h * 0.42, 'steel': h - 0.015, 'phone': h - 0.012, 'can': h * 0.18}.get(n, h * 0.13)
    burst_y = h if surv else h * (1 - STRAIN[n])
    if t < p['down']:
        return REST
    if t < p['touch']:
        u = (t - p['down']) / (p['touch'] - p['down'])
        start = h + 0.55 if p['i'] == 0 else REST
        if trap == 'weight':
            hold = 0.35
            return start if u < hold else start + (h - start) * ((u - hold) / (1 - hold)) ** 2
        return start + (h - start) * (1 - (1 - u) ** 1.5)
    if t < p['burst']:
        u = (t - p['touch']) / (p['burst'] - p['touch'])
        if surv:
            return h + (end_y - h) * smooth(u)
        return h + (burst_y - h) * (1 - (1 - u) ** 2.2)
    if t < p['end']:
        if surv:
            return end_y
        return burst_y + (end_y - burst_y) * smooth((t - p['burst']) / 0.2)
    u = (t - p['end']) / (p['up'] - p['end'])
    return end_y + (REST - end_y) * min(1.0, u) ** 1.3


# ---------------------------------------------------------------- scene
class Scene:
    def __init__(self, args):
        self.a = args
        self.rng = random.Random(args.seed)
        random.seed(args.seed)
        self.names = args.objects.split(',')
        if sum(n in SURVIVORS for n in self.names) != 1:
            raise SystemExit('need exactly one survivor (jelly, rubber or steel)')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = self.sc = bpy.context.scene
        N = len(self.names)
        self.xs = [(i - (N - 1) / 2) * SPACING for i in range(N)]
        self.plan, self.dur = timeline(self.names, args.trap, args.pace)
        self.nfr = int(self.dur * FPS)
        sc.frame_start, sc.frame_end = 0, self.nfr - 1
        sc.render.fps = FPS
        self.events = []
        self.static()
        self.camera_lights()
        bpy.ops.rigidbody.world_add()
        w = sc.rigidbody_world
        w.substeps_per_frame, w.solver_iterations = 12, 20
        w.point_cache.frame_start, w.point_cache.frame_end = 0, self.nfr - 1
        sc.gravity = (0, 0, -16)
        self.rigid(self.floor, 'PASSIVE', 'BOX')
        self.press()
        self.objects()
        self.animate()

    def rigid(self, ob, kind, shape_, kinematic=False, mass=1.0):
        self.sc.rigidbody_world.collection or setattr(self.sc.rigidbody_world, 'collection', bpy.data.collections.new('rb'))
        self.sc.rigidbody_world.collection.objects.link(ob)
        rb = ob.rigid_body
        rb.type = kind
        rb.collision_shape = shape_
        rb.kinematic = kinematic
        rb.friction, rb.restitution = 0.8, 0.15
        rb.use_margin, rb.collision_margin = True, 0.004
        rb.mass = mass
        rb.linear_damping, rb.angular_damping = 0.08, 0.18

    def static(self):
        sc = self.sc
        tint = BG[self.a.bg % len(BG)]
        world = bpy.data.worlds.new('w')
        sc.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes['Background']
        bg.inputs['Color'].default_value = (*[c * 2.2 for c in tint], 1)
        bg.inputs['Strength'].default_value = 1.0
        # steel bed
        floor_m = textured(mat('bed', (0.18, 0.19, 0.21), 0.30, metal=1.0), (0.10, 0.105, 0.115), (0.26, 0.27, 0.29), 1.4, 0.12,
                           stretch=(0.25, 7, 1), bscale=14)
        bm = rbox(24, 18, 1.0, 0.06, 2)
        self.floor = new_obj('floor', bm, [floor_m])
        self.floor.location = (0, -3.2, -0.5)
        wall_m = textured(mat('wall', tint, 0.75), tuple(c * 1.2 for c in tint), tuple(c * 4.5 for c in tint), 0.55, 0.6, bscale=3)
        wall = new_obj('wall', rbox(30, 0.4, 20, 0.05, 1), [wall_m])
        wall.location = (0, 5.6, 6)

    def camera_lights(self):
        sc = self.sc
        cam = bpy.data.cameras.new('c')
        cam.lens = 70
        cam.sensor_fit = 'HORIZONTAL'
        cam.sensor_width = 36
        self.cam = bpy.data.objects.new('cam', cam)
        sc.collection.objects.link(self.cam)
        width = (len(self.names) - 1) * SPACING + 2.6
        dist = width * 70 / 36
        aim = Vector((0, 0, 2.05))
        self.cam.location = aim + Vector((0, -dist * math.cos(0.23), dist * math.sin(0.23)))
        self.cam.rotation_euler = (aim - self.cam.location).to_track_quat('-Z', 'Y').to_euler()
        self.cam_home = self.cam.location.copy()
        cam.dof.use_dof = True
        cam.dof.focus_distance = (Vector((0, -0.5, 0.9)) - self.cam.location).length
        cam.dof.aperture_fstop = 0.9
        sc.camera = self.cam

        def area(loc, power, size, color):
            l = bpy.data.lights.new('a', 'AREA')
            l.energy, l.size, l.color = power, size, color
            o = bpy.data.objects.new('a', l)
            sc.collection.objects.link(o)
            o.location = loc
            o.rotation_euler = (Vector((0, 0, 0.8)) - o.location).to_track_quat('-Z', 'Y').to_euler()
            return o
        area((-5.5, -5.5, 7.0), 900, 2.6, (1.0, 0.90, 0.78))      # warm key
        area((6.0, -2.0, 3.0), 220, 4.0, (0.70, 0.80, 1.0))       # cool fill
        area((3.5, 3.6, 5.5), 750, 1.6, (0.60, 0.75, 1.0))        # rim
        area((-4.5, 3.4, 2.2), 260, 1.2, (1.0, 0.62, 0.35))       # warm kicker, lights glass from behind
        area((0, 2.8, 1.2), 90, 5.0, (1.0, 0.95, 0.9))            # backlight strip

    def press(self):
        steel = textured(mat('head', (0.33, 0.35, 0.38), 0.32, metal=1.0), (0.24, 0.25, 0.28), (0.42, 0.44, 0.47), 3, 0.08, bscale=30)
        chrome = mat('rod', (0.75, 0.77, 0.8), 0.12, metal=1.0)
        yellow = mat('haz_y', (0.85, 0.50, 0.01), 0.4)
        black = mat('haz_k', (0.012, 0.012, 0.012), 0.45)
        w = 1.96
        self.head_h = 1.05 if self.a.trap == 'weight' else 0.55
        self.head = new_obj('head', rbox(w, 1.55, self.head_h, 0.05, 3), [steel])
        self.rigid(self.head, 'PASSIVE', 'BOX', kinematic=True)
        parts = []
        # hazard stripes on the front face
        n = 9
        step = (w - 0.08) / n
        for k in range(n):
            bm = bmesh.new()
            x0 = -(w - 0.08) / 2 + k * step
            skew = 0.0 if k in (0, n - 1) else 0.09
            pts = [(x0 - skew, -0.11), (x0 + step - skew, -0.11), (x0 + step + skew, 0.11), (x0 + skew, 0.11)]
            bm.faces.new([bm.verts.new((px, -0.779, pz - 0.07)) for px, pz in pts])
            parts.append(new_obj('hz', bm, [yellow if k % 2 == 0 else black]))
        for sx in (-0.8, 0.8):
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.055)
            b = new_obj('bolt', bm, [chrome], True)
            b.location = (sx, -0.78, 0.15)
            parts.append(b)
        if self.a.trap == 'press':
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=0.33, radius2=0.33, depth=9)
            rod = new_obj('rod', bm, [chrome])
            rod.location = (0, 0, 4.5 + self.head_h / 2)
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=0.47, radius2=0.47, depth=0.28)
            col = new_obj('collar', bm, [steel])
            col.location = (0, 0, self.head_h / 2 + 0.14)
            parts += [rod, col]
        else:
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.055, radius2=0.055, depth=9)
            cable = new_obj('cable', bm, [black])
            cable.location = (0, 0, 4.5 + self.head_h / 2)
            parts.append(cable)
        for p in parts:
            p.parent = self.head

    def objects(self):
        self.obj = []
        for i, n in enumerate(self.names):
            o_m, i_m, c_m = object_materials(n)
            src = shape(n)
            for f in src.faces:
                f.smooth = n not in ('brick', 'wood')
            rec = dict(n=n, shards=[], cracks=[])
            if n not in SURVIVORS and n != 'can':
                cells = voronoi(src, make_seeds(n, self.rng))
                segs = crack_lines(cells, n, c_m)
                h = HEIGHT[n]
                # cracks spread from the contact face downwards in 5 stages
                for stage in range(5):
                    lim_hi, lim_lo = h * (1.01 - stage * 0.19), h * (1.01 - (stage + 1) * 0.19)
                    part = [(a, b) for a, b in segs if lim_lo <= (a.z + b.z) / 2 < lim_hi or (stage == 0 and (a.z + b.z) / 2 >= lim_hi)]
                    if part:
                        t = tube_object(part, c_m, 0.006 if n in ('glass', 'ice') else 0.011)
                        t.location = (self.xs[i], 0, 0)
                        rec['cracks'].append((stage, t))
                if n == 'egg':          # hollow shell: drop the cut faces, then pool white and yolk
                    for bm in cells:
                        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == 1], context='FACES')
                    cells = [bm for bm in cells if bm.faces]
                    self.egg_pool(i)
                for bm in cells:
                    c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
                    bmesh.ops.translate(bm, verts=bm.verts, vec=-c)
                    ob = new_obj(f'{n}_s', bm, [o_m, i_m])
                    ob.location = c + Vector((self.xs[i], 0, 0))
                    rec['shards'].append((ob, c))
            body = new_obj(n, src, [o_m, i_m], smooth=False)
            body.location = (self.xs[i], 0, 0)
            rec['body'] = body
            rec['base'] = [v.co.copy() for v in body.data.vertices]
            self.extras(n, rec, body, i_m)
            self.obj.append(rec)

    def egg_pool(self, i):
        fb = int(round(self.plan[i]['burst'] * FPS))
        white = mat('albumen', (0.92, 0.93, 0.85), 0.03, trans=0.92, ior=1.35)
        yolk = mat('yolkdome', (0.95, 0.36, 0.0), 0.08, sss=0.2, coat=0.7)
        for m, rx, rz, dy, wob in ((white, 1.05, 0.07, 0.0, 0.28), (yolk, 0.40, 0.20, -0.12, 0.04)):
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1)
            for v in bm.verts:
                k = 1 + wob * mnoise.noise(Vector((v.co.x * 2.2, v.co.y * 2.2, 0.3)))
                v.co = Vector((v.co.x * rx * k, v.co.y * rx * 0.75 * k, v.co.z * rz))
            ob = new_obj('pool', bm, [m], True)
            ob.location = (self.xs[i], dy, 0.04 if rz < 0.1 else 0.12)
            self.show(ob, 0, False)
            self.show(ob, fb, True)
            for f, sc_ in ((fb, 0.45), (fb + 4, 0.85), (fb + 14, 1.0), (fb + 40, 1.08)):
                ob.scale = (sc_, sc_, 1)
                ob.keyframe_insert('scale', frame=f)

    def extras(self, n, rec, body, inner):
        """details that stay on the intact object"""
        add = []
        if n == 'brick':
            dk = mat('hole', (0.07, 0.012, 0.008), 1.0)
            for sx in (-0.5, 0, 0.5):
                bm = bmesh.new()
                bmesh.ops.create_circle(bm, cap_ends=True, segments=32, radius=0.17)
                o = new_obj('hole', bm, [dk])
                o.rotation_euler = (math.pi / 2, 0, 0)
                o.location = (sx, -0.505, 0.5)
                add.append(o)
        if n == 'wood':
            dk = mat('brace', (0.09, 0.032, 0.008), 0.55)
            h = HEIGHT[n]
            for loc, size, rot in (((0, -0.62, 0.11), (1.6, 0.06, 0.2), 0), ((0, -0.62, h - 0.11), (1.6, 0.06, 0.2), 0),
                                   ((-0.7, -0.62, h / 2), (0.2, 0.06, h - 0.4), 0), ((0.7, -0.62, h / 2), (0.2, 0.06, h - 0.4), 0),
                                   ((0, -0.615, h / 2), (1.72, 0.05, 0.17), -0.76)):
                o = new_obj('br', rbox(*size, 0.015, 1), [dk])
                o.location, o.rotation_euler = loc, (0, rot, 0)
                add.append(o)
        if n == 'can':
            white = mat('label', (0.85, 0.85, 0.85), 0.25, metal=0.4, coat=0.5)
            for z, wid in ((0.82, 0.2), (1.12, 0.07)):
                bm = bmesh.new()
                seg = 64
                ra = [bm.verts.new((0.644 * math.cos(2 * math.pi * k / seg), 0.644 * math.sin(2 * math.pi * k / seg),
                                    z + 0.09 * math.sin(2 * math.pi * k / seg * 2))) for k in range(seg)]
                rb_ = [bm.verts.new((v.co.x, v.co.y, v.co.z + wid)) for v in ra]
                for k in range(seg):
                    bm.faces.new((ra[k], ra[(k + 1) % seg], rb_[(k + 1) % seg], rb_[k]))
                o = new_obj('band', bm, [white], True)
                add.append(o)
        if n == 'phone':
            face = -0.279
            bezel = mat('p_bezel', (0.35, 0.37, 0.40), 0.25, metal=1.0)
            screen = mat('p_screen', (0.22, 0.42, 0.14), 0.12, coat=0.8, emit=0.55)
            key = mat('p_key', (0.55, 0.57, 0.60), 0.35)
            black = mat('p_slot', (0.004, 0.004, 0.004), 0.6)
            def part(size, loc, m, r):
                o = new_obj('pp', rbox(*size, r, 3), [m])
                o.location = loc
                add.append(o)
            part((0.70, 0.04, 0.66), (0, face, 1.22), bezel, 0.018)
            part((0.60, 0.04, 0.54), (0, face - 0.012, 1.22), screen, 0.012)
            part((0.28, 0.03, 0.05), (0, face, 1.67), black, 0.012)
            part((0.34, 0.06, 0.11), (0, face, 0.78), key, 0.028)
            for row in range(4):
                for col in range(3):
                    part((0.18, 0.06, 0.09), ((col - 1) * 0.23, face, 0.61 - row * 0.135), key, 0.028)
        for o in add:
            o.parent = body
        rec['extra'] = add

    # ---- animation + physics
    def show(self, ob, f, visible):
        ob.hide_render = not visible
        ob.hide_viewport = not visible
        ob.keyframe_insert('hide_render', frame=f)
        ob.keyframe_insert('hide_viewport', frame=f)

    def deform(self, rec, frac, wobble=0.0):
        """squash the intact mesh to `frac` of its height (bulging out); cans buckle into folds"""
        n = rec['n']
        h = HEIGHT[n]
        out = []
        for co in rec['base']:
            z = co.z / h
            bulge = 1 + (1 - frac) * {'jelly': 0.75, 'rubber': 0.6, 'can': 0.12, 'melon': 0.3}.get(n, 0.12) * math.sin(math.pi * min(1, max(0, z * 0.85 + 0.08)))
            x, y, nz = co.x * bulge, co.y * bulge, co.z * frac
            if n == 'can' and frac < 0.98:
                amp = min(1.0, (1 - frac) * 1.6)
                ang = math.atan2(co.y, co.x)
                k = 1 + amp * (0.17 * math.sin(z * 23 + 2.0 * math.sin(ang * 3)) * math.sin(ang * 4 + z * 7)
                               + 0.12 * mnoise.noise(co * 3.1)) * math.sin(math.pi * min(1, max(0, z)))
                x, y = x * k, y * k
                nz += amp * 0.10 * mnoise.noise(co * 2.3 + Vector((5, 1, 2))) * math.sin(math.pi * min(1, z))
            if wobble:
                x += wobble * z * z * h * 0.22
            out.extend((x, y, nz))
        return out

    def animate(self):
        sc = self.sc
        head, trap = self.head, self.a.trap
        heights = []
        plan = self.plan
        for f in range(self.nfr):
            t = f / FPS
            p = next((q for q in plan if t < q['up']), plan[-1])
            i = p['i']
            if t < p['down']:
                prev = self.xs[max(0, i - 1)]
                x = prev + (p['x'] if 'x' in p else self.xs[i] - prev) * smooth((t - p['move']) / max(1e-3, p['down'] - p['move']))
                hy = REST
            else:
                x = self.xs[i]
                hy = head_height(p, t, trap)
            if t >= plan[-1]['up']:
                x, hy = self.xs[-1], REST
            heights.append((x, hy))
            head.location = (x, 0, hy + self.head_h / 2)
            head.keyframe_insert('location', frame=f)
        self.heights = heights
        for p in plan:
            rec = self.obj[p['i']]
            n = p['n']
            surv = n in SURVIVORS
            h = HEIGHT[n]
            fb = int(round(p['burst'] * FPS))
            ft = int(round(p['touch'] * FPS))
            self.events.append(('motor', p['down'], p['burst'] - p['down']))
            self.events.append(('contact', p['touch'], KIND[n]))
            if surv:
                self.events.append(('survive', p['burst'], KIND[n]))
            else:
                self.events.append(('creak', p['touch'], KIND[n], p['burst'] - p['touch']))
                self.events.append(('burst', p['burst'], KIND[n]))
            # per-frame shape of the intact object
            body = rec['body']
            if n in ('jelly', 'rubber', 'can', 'melon'):
                body.shape_key_add(name='Basis', from_mix=False)
                last = min(self.nfr, int((p['end'] + 1.3) * FPS)) if surv else fb + 1
                for f in range(ft, last):
                    t = f / FPS
                    wob = 0.0
                    if t <= p['end']:
                        frac = min(1.0, heights[f][1] / h)
                    else:
                        q = t - p['end']
                        low = {'jelly': 0.30, 'rubber': 0.42}.get(n, 1.0)
                        frac = 1 - (1 - low) * math.exp(-q * 4.5) * math.cos(q * 20)
                        frac = min(frac, max(0.2, heights[f][1] / h) if abs(heights[f][0] - self.xs[p['i']]) < 1 and heights[f][1] < h and q < 0.1 else frac)
                        wob = math.exp(-q * 3.5) * math.sin(q * 17) * (0.35 if n == 'jelly' else 0.12)
                    key = body.shape_key_add(name=f'f{f}', from_mix=False)
                    key.data.foreach_set('co', self.deform(rec, frac, wob))
                    for ff, val in ((f - 1, 0.0), (f, 1.0), (f + 1, 0.0)):
                        if (ff == f - 1 and f == ft) or (ff == f + 1 and f == last - 1):
                            if ff == f + 1:
                                continue
                        key.value = val
                        key.keyframe_insert('value', frame=ff)
            elif not surv:
                for f in range(ft, fb + 1):
                    body.scale = (1, 1, min(1.0, heights[f][1] / h))
                    body.keyframe_insert('scale', frame=f)
            # shiver while loading
            if not surv:
                for f in range(ft, fb):
                    u = (f - ft) / max(1, fb - ft)
                    dx = 0.022 * u * (1 if f % 2 else -1)
                    body.location = (self.xs[p['i']] + dx, 0, 0)
                    body.keyframe_insert('location', frame=f)
                    for _, tube in rec['cracks']:
                        tube.location = (self.xs[p['i']] + dx, 0, 0)
                        tube.scale = (1.004, 1.004, min(1.0, heights[f][1] / h) * 1.002)
                        tube.keyframe_insert('location', frame=f)
                        tube.keyframe_insert('scale', frame=f)
                for stage, tube in rec['cracks']:
                    start = ft + int((fb - ft) * stage / 5.5) + 1
                    self.show(tube, 0, False)
                    self.show(tube, start, True)
                    self.show(tube, fb, False)
                for o in [body] + rec['extra']:
                    if rec['shards'] or n == 'can':
                        if n != 'can':
                            self.show(o, 0, True)
                            self.show(o, fb, False)
            # shards: held until the burst, then thrown by physics
            sq = (h * (1 - STRAIN.get(n, 0))) / h
            for ob, c in rec['shards']:
                x0 = self.xs[p['i']]
                self.rigid(ob, 'ACTIVE', 'CONVEX_HULL', kinematic=True, mass=0.12)
                ob.rigid_body.collision_margin = 0.002
                rad = Vector((c.x, c.y, 0))
                speed = dict(wet=3.6, glass=5.4, egg=2.6, stone=3.0, ice=4.6, wood=4.2, metal=2.0)[KIND[n]]
                v = rad * speed * self.rng.uniform(0.7, 1.5) + Vector((self.rng.uniform(-1.2, 1.2), self.rng.uniform(-1.1, 1.0), self.rng.uniform(-0.4, 1.8)))
                start = Vector((x0 + c.x * 1.01, c.y * 1.01, c.z * sq))
                spin = Vector([self.rng.uniform(-6, 6) for _ in range(3)])
                # two animated kinematic frames hand Bullet the launch velocity
                for k, ff in enumerate((fb - 1, fb, fb + 1)):
                    ob.location = start + v * (max(0, k - 0) / FPS)
                    ob.rotation_euler = tuple(spin * (k / FPS))
                    ob.keyframe_insert('location', frame=ff)
                    ob.keyframe_insert('rotation_euler', frame=ff)
                ob.rigid_body.keyframe_insert('kinematic', frame=fb)
                ob.rigid_body.kinematic = False
                ob.rigid_body.keyframe_insert('kinematic', frame=fb + 2)
                self.show(ob, 0, False)
                self.show(ob, fb, True)
            if not surv:
                self.splash(p, rec, fb, sq)
            if n in ('steel', 'phone'):
                self.head_cracks(p, ft, fb)
        # camera punch and shake on every impact
        hits = [(p['burst'], 0.09 if p['n'] not in SURVIVORS else 0.06) for p in plan]
        if trap == 'weight':
            hits += [(p['touch'], 0.07) for p in plan]
        for f in range(self.nfr):
            t = f / FPS
            off = Vector()
            for th, amp in hits:
                q = t - th
                if 0 <= q < 0.4:
                    off += Vector((math.sin(q * 97), 0, math.cos(q * 73))) * amp * math.exp(-q * 11)
            self.cam.location = self.cam_home + off
            self.cam.keyframe_insert('location', frame=f)

    def splash(self, p, rec, fb, sq):
        """juice, yolk, grit, sparkle dust: ballistic droplets that stick where they land"""
        n = p['n']
        spec = dict(melon=(300, (0.45, 0.002, 0.008), 0.032, 0.03, 0.35), egg=(120, (0.95, 0.45, 0.0), 0.055, 0.05, 0.2),
                    glass=(130, (0.85, 0.97, 1.0), 0.018, 0.05, 0.95), ice=(150, (0.82, 0.93, 1.0), 0.026, 0.15, 0.8),
                    brick=(210, (0.45, 0.13, 0.06), 0.022, 0.9, 0.0), wood=(110, (0.6, 0.35, 0.13), 0.02, 0.8, 0.0),
                    can=(240, (0.16, 0.035, 0.006), 0.04, 0.03, 0.7))
        cnt, col, size, rough, trans = spec[n]
        m = mat('drop_' + n, col, rough, trans=trans, ior=1.33)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1 if n in ('brick', 'wood', 'glass', 'ice') else 2, radius=1)
        proto = new_obj('drop', bm, [m], smooth=n not in ('brick', 'wood', 'glass', 'ice'))
        proto.hide_render = proto.hide_viewport = True
        x0, h = self.xs[p['i']], HEIGHT[n]
        end = min(self.nfr, fb + 60)
        for k in range(cnt):
            ob = bpy.data.objects.new('d', proto.data)
            self.sc.collection.objects.link(ob)
            ang = self.rng.uniform(0, 2 * math.pi)
            sp = self.rng.gammavariate(2.2, 1.35)
            if n == 'can':      # soda sprays from the top seam
                z0 = h * self.rng.uniform(0.45, 0.8)
                v = Vector((math.cos(ang) * sp * 1.1, math.sin(ang) * sp * 0.9, self.rng.uniform(0.5, 5.5)))
            else:
                z0 = self.rng.uniform(0.05, h * sq)
                v = Vector((math.cos(ang) * sp, math.sin(ang) * sp * 0.55, self.rng.uniform(-0.5, 4.0)))
            pos = Vector((x0 + math.cos(ang) * 0.6, math.sin(ang) * 0.5, z0))
            r = size * self.rng.lognormvariate(0, 0.45)
            delay = self.rng.randrange(0, 8) if n == 'can' else 0
            stuck = False
            self.show(ob, 0, False)
            self.show(ob, fb + delay, True)
            for f in range(fb + delay, end):
                if not stuck:
                    ob.location = pos
                    d = v.normalized() if v.length > 0.01 else Vector((0, 0, 1))
                    ob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
                    stretch = 1 + min(2.2, v.length * 0.22) if trans < 0.5 and rough < 0.5 else 1
                    ob.scale = (r, r, r * stretch)
                else:
                    ob.location = (pos.x, pos.y, 0.006)
                    ob.rotation_euler = (0, 0, ang)
                    flat = rough < 0.5
                    ob.scale = (r * (2.4 if flat else 1), r * (1.9 if flat else 1), r * (0.22 if flat else 0.8))
                for dp in ('location', 'rotation_euler', 'scale'):
                    ob.keyframe_insert(dp, frame=f)
                if stuck:
                    break
                v = v * 0.985 + Vector((0, 0, -16 / FPS))
                pos = pos + v / FPS
                if pos.z <= 0.02:
                    pos.z = 0.006
                    stuck = True

    def head_cracks(self, p, ft, fb):
        """the press cracks against the steel ball"""
        dk = mat('headcrack', (0.005, 0.005, 0.005), 0.9)
        r = random.Random(11)
        for stage in range(3):
            segs = []
            for j in range(4):
                a = Vector(((j - 1.5) * 0.12, -0.781, -self.head_h / 2))
                for q in range(3):
                    b = a + Vector(((j - 1.5) * 0.09 + r.uniform(-0.09, 0.09), 0, r.uniform(0.03, 0.10)))
                    if q == stage:
                        segs.append((a.copy(), b.copy()))
                    a = b
            t = tube_object(segs, dk, 0.012)
            t.parent = self.head
            self.show(t, 0, False)
            self.show(t, ft + int((fb - ft) * (0.35 + 0.22 * stage)), True)

    def bake(self):
        for f in range(self.nfr):
            self.sc.frame_set(f)
            # keep the evaluated transforms so any frame can be rendered later
        self.sc.frame_set(0)


# ---------------------------------------------------------------- render
def setup_render(sc, res, samples):
    r = sc.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y = res, res * 16 // 9
    r.image_settings.file_format = 'PNG'
    r.use_persistent_data = True
    r.use_motion_blur = True
    r.motion_blur_shutter = 0.4
    c = sc.cycles
    c.device = 'CPU'
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.04
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 16, 2, 4, 14
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 4.0
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = 0.15


def overlay(img, S, args, f):
    t = f / FPS
    W = 1080
    B2.text(img, args.hook1, 215, 104, (255, 255, 255))
    B2.text(img, args.hook2, 345, 134, (255, 214, 60))
    sc = S.sc
    pos = []
    for x in S.xs:
        v = world_to_camera_view(sc, S.cam, Vector((x, -0.75, 0)))
        pos.append((int(v.x * W), int((1 - v.y) * 1920)))
    n = len(S.names)
    for i, (px, py) in enumerate(pos):
        p = S.plan[i]
        dead = p['n'] not in SURVIVORS
        B2.text(img, str(i + 1), py + 95, 108, (255, 214, 60), x=px)
        shown = p['burst'] + (0.12 if dead else 0.65)
        if t > shown:
            pop = 1 + 0.5 * math.exp(-(t - shown) * 14)
            B2.text(img, 'GONE' if dead else 'SURVIVED', py + 200, 58 if n == 3 else 48,
                    (255, 92, 92) if dead else (110, 240, 130), x=px, k=pop)
    if t < S.plan[0]['burst']:
        B2.text(img, 'PICK ONE NOW', pos[0][1] + 230, 76, (255, 255, 255), k=1 + 0.05 * math.sin(t * 13))
    if t > S.plan[-1]['burst'] + 0.75:
        B2.text(img, 'DID YOU GET IT?', pos[0][1] + 330, 70, (255, 255, 255))
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--objects', required=True)
    ap.add_argument('--part', type=int, default=0)
    ap.add_argument('--out', required=True)
    ap.add_argument('--hook1', default='ONLY ONE')
    ap.add_argument('--hook2', default='SURVIVES')
    ap.add_argument('--trap', default='press', choices=['press', 'weight'])
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--pace', type=float, default=1.0)   # <1 tightens the gaps between tests
    ap.add_argument('--bg', type=int, default=0)
    ap.add_argument('--preview', default='')
    ap.add_argument('--res', type=int, default=648)
    ap.add_argument('--samples', type=int, default=14)
    args = ap.parse_args()
    S = Scene(args)
    sc = S.sc
    setup_render(sc, args.res, args.samples)
    frames_dir = args.out if args.preview else args.out + '.frames'
    os.makedirs(frames_dir, exist_ok=True)
    wanted = sorted(int(v) for v in args.preview.split(',')) if args.preview else list(range(S.nfr))
    print(json.dumps({'frames': S.nfr, 'duration': round(S.dur, 2), 'bursts': [int(p['burst'] * FPS) for p in S.plan]}), flush=True)
    t0, done = time.time(), 0
    # physics must be stepped in order, so walk every frame and render the wanted ones
    for f in range(max(wanted) + 1):
        sc.frame_set(f)
        out = os.path.join(frames_dir, f'f{f:04d}.png')
        if f not in wanted or (os.path.exists(out) and not args.preview):
            continue
        raw = out + '.raw.png'
        sc.render.filepath = raw
        bpy.ops.render.render(write_still=True)
        img = cv2.imread(raw)[..., ::-1]
        img = cv2.resize(img, (1080, 1920), interpolation=cv2.INTER_LANCZOS4)
        blur = cv2.GaussianBlur(img, (0, 0), 1.2)
        img = cv2.addWeighted(img, 1.35, blur, -0.35, 0)           # light sharpen
        img = np.ascontiguousarray(overlay(img, S, args, f))
        cv2.imwrite(out, img[..., ::-1])
        os.remove(raw)
        done += 1
        print(f'frame {f} done, avg {(time.time() - t0) / done:.1f}s', flush=True)
    if args.preview:
        return
    wav = args.out + '.wav'
    ev = dict(events=S.events, dur=S.dur)
    B2.synth(ev, args, wav)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(frames_dir, 'f%04d.png'),
                    '-i', wav, '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-pix_fmt', 'yuv420p',
                    '-af', 'loudnorm=I=-14:TP=-1.2', '-ar', '44100', '-c:a', 'aac', '-b:a', '192k', '-shortest',
                    '-movflags', '+faststart', args.out], check=True)
    os.remove(wav)
    print(json.dumps({'part': args.part, 'out': args.out, 'size_mb': round(os.path.getsize(args.out) / 1e6, 1)}))


if __name__ == '__main__':
    main()
