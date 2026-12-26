"""title screen: 大海鰱 with its own swim loop (Take 001, 13 frames), seen from ~40 deg above, lit by the cover's sunset; RGBA frames"""
import bpy, sys, math, numpy as np, os
from mathutils import Vector
OUT = sys.argv[1]; HEADRIGHT = sys.argv[2] == 'R'; W = int(sys.argv[3]) if len(sys.argv) > 3 else 420
EL = float(os.environ.get('EL', '40')); SAMP = int(os.environ.get('SAMP', '32'))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='/home/claude/work/title/tarpon/大海鰱.fbx', use_anim=True)
sc = bpy.context.scene; me = [o for o in sc.objects if o.type == 'MESH'][0]
sub = me.modifiers.new('s', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
mt = bpy.data.materials.new('tarpon'); mt.use_nodes = True; N, L = mt.node_tree.nodes, mt.node_tree.links; b = N['Principled BSDF']
t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load('/home/claude/char3d/fish/tarpon4x.png'); t.interpolation = 'Cubic'; L.new(t.outputs['Color'], b.inputs['Base Color'])
tn = N.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load('/home/claude/char3d/fish/tarpon_n.png'); tn.image.colorspace_settings.name = 'Non-Color'
nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = .7; L.new(tn.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], b.inputs['Normal'])
b.inputs['Metallic'].default_value = .55; b.inputs['Roughness'].default_value = .28; b.inputs['Coat Weight'].default_value = .4; b.inputs['Coat Roughness'].default_value = .1   # silver scales, wet
me.data.materials.clear(); me.data.materials.append(mt)
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True; sc.render.film_transparent = True
sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = float(os.environ.get('EXP', '-0.3'))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (.42, .58, .55, 1); bg.inputs['Strength'].default_value = .7   # river-green environment for the metal scales
dg = bpy.context.evaluated_depsgraph_get(); sc.frame_set(1); dg.update()
ev = me.evaluated_get(dg); M = me.matrix_world; P = np.array([M @ v.co for v in ev.data.vertices]); lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2; ln = np.ptp(P, 0).max()
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = ln * 1.12; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
az = math.radians(-90 if HEADRIGHT else 90); el = math.radians(EL)
co.location = Vector(c) + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * ln * 4
co.rotation_euler = (Vector(c) - co.location).to_track_quat('-Z', 'Y').to_euler()
R = co.matrix_world.to_3x3(); r_, u_, f_ = R @ Vector((1, 0, 0)), R @ Vector((0, 1, 0)), R @ Vector((0, 0, -1))
def sun(frm, e, col):
    ld = bpy.data.lights.new('s', 'SUN'); ld.energy = e; ld.color = col; ld.angle = math.radians(4); o = bpy.data.objects.new('s', ld); sc.collection.objects.link(o)
    o.rotation_euler = (-frm.normalized()).to_track_quat('-Z', 'Y').to_euler()
sun(-r_ * .7 + u_ * 1.0 + f_ * .4, 3.0, (1, .82, .6)); sun(-f_ + u_ * .3, .8, (.85, .92, 1))
sc.render.resolution_x = W; sc.render.resolution_y = int(W * .6)
for f in ([int(x) for x in os.environ['FRAMES'].split(',')] if os.environ.get('FRAMES') else range(1, 14)):
    sc.frame_set(f); sc.render.filepath = f'{OUT}{f:03d}.png'; bpy.ops.render.render(write_still=True)
print('ok')
