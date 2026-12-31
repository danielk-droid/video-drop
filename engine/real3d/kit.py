"""Shared Blender helpers: arguments, materials, boxes, light, render loop."""
import bpy, math, sys, os, argparse
from mathutils import Vector
def args(out):
    p = argparse.ArgumentParser(); p.add_argument('--out', default=out); p.add_argument('--w', type=int, default=1080); p.add_argument('--samples', type=int, default=96); p.add_argument('--frames'); p.add_argument('--range'); p.add_argument('--step', type=int, default=1); p.add_argument('--gpu', action='store_true')
    return p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
def mat(name, col=(.8, .8, .8), rough=.4, coat=0, **k):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat
    for a, v in k.items(): b.inputs[a.replace('_', ' ')].default_value = v
    return m
def wood(name, dark, light, rough=.4, scale=(.5, 6, 6), bump=.06):
    m = mat(name, rough=rough); nt = m.node_tree; L = nt.links.new; N = nt.nodes.new; tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale; ns = N('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 1; ns.inputs['Detail'].default_value = 10; ns.inputs['Distortion'].default_value = 1.4
    rp = N('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .30; rp.color_ramp.elements[0].color = (*dark, 1); rp.color_ramp.elements[1].position = .70; rp.color_ramp.elements[1].color = (*light, 1); bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .02
    b = nt.nodes['Principled BSDF']; L(tc.outputs['Object'], mp.inputs[0]); L(mp.outputs[0], ns.inputs['Vector']); L(ns.outputs[0], rp.inputs[0]); L(rp.outputs[0], b.inputs['Base Color']); L(ns.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal']); return m
def smooth(o): bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.shade_smooth_by_angle(angle=.6)
def box(name, size, loc, m, bev=0, seg=3, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.name = name; o.scale = size; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(m); o.rotation_euler = rot
    if bev: q = o.modifiers.new('b', 'BEVEL'); q.width = bev; q.segments = seg; smooth(o)
    return o
def cyl(r, depth, loc, m, bev=0, v=48, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, vertices=v, location=loc, rotation=rot); o = bpy.context.object; o.data.materials.append(m)
    if bev: q = o.modifiers.new('b', 'BEVEL'); q.width = bev; q.segments = 3
    smooth(o); return o
def area(loc, tgt, sx, sy, power, col):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = power; l.color = col; o = bpy.data.objects.new('a', l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return o
def world(strength):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; e = w.node_tree.nodes.new('ShaderNodeTexEnvironment'); hd = [r for r, _, fs in os.walk(bpy.utils.system_resource('DATAFILES')) if 'interior.exr' in fs][0]
    e.image = bpy.data.images.load(os.path.join(hd, 'interior.exr')); w.node_tree.links.new(e.outputs[0], w.node_tree.nodes['Background'].inputs[0]); w.node_tree.nodes['Background'].inputs[1].default_value = strength
def setup(A, fps=30):
    sc = bpy.context.scene; r = sc.render; r.engine = 'CYCLES'; r.resolution_x = A.w; r.resolution_y = A.w * 16 // 9; r.fps = fps; cy = sc.cycles; cy.samples = A.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .06; cy.adaptive_min_samples = 16; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = A.gpu; cy.max_bounces = 6; r.use_persistent_data = True
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    if A.gpu:
        pr = bpy.context.preferences.addons['cycles'].preferences
        for ty in ('OPTIX', 'CUDA'):
            try: pr.compute_device_type = ty; pr.get_devices(); break
            except Exception: pass
        for v in pr.devices: v.use = v.type != 'CPU'
        cy.device = 'GPU'
    r.use_motion_blur = True; r.motion_blur_shutter = .5; r.image_settings.file_format = 'PNG'; os.makedirs(A.out, exist_ok=True)
def run(A, setframe, movers, total, cuts=(), fps=30):
    sc = bpy.context.scene; r = sc.render
    if A.frames: todo = [int(v) for v in A.frames.split(',')]
    else: a, b = (A.range or '0:%d' % total).split(':'); todo = range(int(a), int(b), A.step)
    for fr in todo:
        o = os.path.join(A.out, 'f%04d.png' % fr)
        if os.path.exists(o): continue
        for m in movers: m.animation_data_clear()
        r.use_motion_blur = not any(abs(fr / fps - c) < 1.01 / fps for c in cuts)
        if r.use_motion_blur:
            for q in (0, 1, 2):
                setframe(fr + q - 1)
                for m in movers: m.keyframe_insert('location', frame=q); m.keyframe_insert('rotation_quaternion' if m.rotation_mode == 'QUATERNION' else 'rotation_euler', frame=q)
        setframe(fr); sc.frame_set(1); r.filepath = o; bpy.ops.render.render(write_still=True)
