"""Shared Blender helpers for the Strange Logic art (run inside Blender, see README.md)."""
import math, os, sys
import bpy, bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "assets")

def args():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

DRAFT = bool(os.environ.get("DRAFT"))             # DRAFT=1: half size, few samples, for a quick look

def reset(samples, w, h, transparent):
    if DRAFT: samples, w, h = samples // 4, w // 2, h // 2
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == kind]
            if gpus:
                for d in prefs.devices: d.use = d.type == kind
                sc.cycles.device = "GPU"
                break
        except TypeError:
            continue
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.film_transparent = transparent
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    return sc

def mat(name, color, rough=.6, metal=0.0, emit=0.0, coat=0.0, sss=0.0, trans=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Subsurface Weight"].default_value = sss
    b.inputs["Transmission Weight"].default_value = trans
    if emit:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m

def rgb(r, g, b):
    """sRGB 0-255 to linear"""
    return tuple(((c / 255) / 12.92 if c / 255 <= .04045 else ((c / 255 + .055) / 1.055) ** 2.4) for c in (r, g, b))

def link(ob, m=None, smooth=True):
    if ob.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(ob)
    if m: ob.data.materials.append(m)
    if smooth and ob.type == "MESH":
        for p in ob.data.polygons: p.use_smooth = True
    return ob

def mesh(name, verts, faces, m=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces); me.update()
    return link(bpy.data.objects.new(name, me), m, smooth)

def ball(loc, r, m=None, seg=48, rot=None):
    r = r if isinstance(r, (tuple, list)) else (r, r, r)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1)
    me = bpy.data.meshes.new("ball"); bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new("ball", me), m)
    ob.matrix_world = Matrix.Translation(loc) @ (rot or Matrix()) @ Matrix.Diagonal((*r, 1))
    return ob

def box(loc, size, m=None, bevel=.02, rot=(0, 0, 0), seg=3):
    """size is the full width/depth/height; loc is the centre"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((*size, 1)), verts=bm.verts)
    me = bpy.data.meshes.new("box"); bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new("box", me), m)
    ob.location, ob.rotation_euler = loc, rot
    if bevel:
        b = ob.modifiers.new("b", "BEVEL"); b.width = min(bevel, min(size) * .49); b.segments = seg
        b.harden_normals = True
    return ob

def cyl(loc, r, h, m=None, r2=None, rot=(0, 0, 0), bevel=.01, seg=48):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    me = bpy.data.meshes.new("cyl"); bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new("cyl", me), m)
    ob.location, ob.rotation_euler = loc, rot
    if bevel:
        b = ob.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 3; b.limit_method = "ANGLE"; b.harden_normals = True
    return ob

def tube(points, radii, m=None, res=10, caps=True):
    """smooth tapered tube through the points, with round ends"""
    cu = bpy.data.curves.new("tube", "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = 1.0; cu.bevel_resolution = 6; cu.resolution_u = res; cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(points) - 1)
    for b, p, r in zip(sp.bezier_points, points, radii):
        b.co = p; b.radius = r; b.handle_left_type = b.handle_right_type = "AUTO"
    ob = bpy.data.objects.new("tube", cu); bpy.context.scene.collection.objects.link(ob)
    if m: cu.materials.append(m)
    if caps:
        for p, r in ((points[0], radii[0]), (points[-1], radii[-1])):
            if r > .012: ball(p, r * .995, m, 24)
    return ob

def fuse(obs, voxel, smooth, m):
    """melt several objects into one sculpted shape"""
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    bm = bmesh.new()
    for o in obs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(o.matrix_world); bm.from_mesh(me); bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new("fused"); bm.to_mesh(me); bm.free()
    for o in obs: bpy.data.objects.remove(o)
    me.materials.clear()
    ob = link(bpy.data.objects.new("fused", me), m)
    r = ob.modifiers.new("r", "REMESH"); r.mode = "VOXEL"; r.voxel_size = voxel; r.use_smooth_shade = True
    if smooth:
        s = ob.modifiers.new("s", "SMOOTH"); s.factor = .5; s.iterations = smooth
    return ob

def area(loc, target, size, power, color=(1, 1, 1), size_y=None):
    li = bpy.data.lights.new("area", "AREA"); li.energy = power; li.color = color; li.size = size
    if size_y: li.shape = "RECTANGLE"; li.size_y = size_y
    ob = bpy.data.objects.new("area", li); bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob

def point(loc, power, color=(1, 1, 1), r=.08):
    li = bpy.data.lights.new("point", "POINT"); li.energy = power; li.color = color; li.shadow_soft_size = r
    ob = bpy.data.objects.new("point", li); bpy.context.scene.collection.objects.link(ob); ob.location = loc
    return ob

def world(color, strength):
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
    n = w.node_tree.nodes["Background"]
    n.inputs[0].default_value = (*color, 1); n.inputs[1].default_value = strength

def render(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
