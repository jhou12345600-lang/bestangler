"""title screen: girl1's own walk (girl1.fbx Take 001, 49 frames, in place) with the repaired UVs/texture of girl3d,
rendered in 3/4 profile facing right, lit like the cover's sunset (sun behind-left, warm rim, sky fill). RGBA frames."""
import bpy, sys, math, numpy as np, os
from mathutils import Vector
OUT = sys.argv[1]; FR = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else list(range(1, 49, 2)); H = int(sys.argv[3]) if len(sys.argv) > 3 else 820
AZ = float(os.environ.get('AZ', '62')); SAMP = int(os.environ.get('SAMP', '48'))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='/home/claude/work/title/girl1/girl1.fbx', use_anim=True)
sc = bpy.context.scene; arm = [o for o in sc.objects if o.type == 'ARMATURE'][0]; me = [o for o in sc.objects if o.type == 'MESH'][0]
# --- rebuild the mesh as fan triangles with the repaired UVs (same vertices, same weights)
old = me.data; FC = np.load('/home/claude/work/title/fan_tri.npy'); NU = np.load('/home/claude/work/title/fan_uv.npy')
fvi = np.zeros(len(old.loops), np.int32); old.loops.foreach_get('vertex_index', fvi)
co = np.zeros(len(old.vertices) * 3, np.float32); old.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
tris = fvi[FC]
nm = bpy.data.meshes.new('girl1_tri'); nm.from_pydata(co.tolist(), [], tris.tolist()); nm.update()
uvl = nm.uv_layers.new(name='UV'); uvl.data.foreach_set('uv', NU.reshape(-1).astype(np.float32))
for p in nm.polygons: p.use_smooth = True
NAMES = [vg.name for vg in me.vertex_groups]
W = {}
for v in old.vertices:
    for gg in v.groups: W.setdefault(gg.group, []).append((v.index, gg.weight))
me.data = nm
for nm_ in NAMES:
    if nm_ not in me.vertex_groups: me.vertex_groups.new(name=nm_)
for gi, lst in W.items():
    vg = me.vertex_groups[NAMES[gi]]
    for vi, w in lst: vg.add([vi], w, 'REPLACE')
# --- material: repaired base colour, normal, roughness
mt = bpy.data.materials.new('girl1'); mt.use_nodes = True; N, L = mt.node_tree.nodes, mt.node_tree.links; b = N['Principled BSDF']
def tex(p, non_color=False):
    t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p); t.interpolation = 'Cubic'
    if non_color: t.image.colorspace_settings.name = 'Non-Color'
    return t
tb = tex('/home/claude/char3d/girl/body1_fix.png'); L.new(tb.outputs['Color'], b.inputs['Base Color'])
tn = tex('/home/claude/char3d/girl/body1_n.png', True); nmap = N.new('ShaderNodeNormalMap'); nmap.inputs['Strength'].default_value = .8; L.new(tn.outputs['Color'], nmap.inputs['Color']); L.new(nmap.outputs['Normal'], b.inputs['Normal'])
tr = tex('/home/claude/char3d/girl/body1_mr.png', True); sp = N.new('ShaderNodeSeparateColor'); L.new(tr.outputs['Color'], sp.inputs['Color']); L.new(sp.outputs['Green'], b.inputs['Roughness']); L.new(sp.outputs['Blue'], b.inputs['Metallic'])
b.inputs['Subsurface Weight'].default_value = .08; b.inputs['Subsurface Radius'].default_value = (1, .4, .25); b.inputs['Subsurface Scale'].default_value = .0008
me.data.materials.clear(); me.data.materials.append(mt)
# --- light: the cover's sunset (sun upper left, behind her), warm rim; sky fill from the front; a little ground bounce
sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMP; sc.cycles.use_denoising = True; sc.render.film_transparent = True
sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = float(os.environ.get('EXP', '-0.2'))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.55, .52, .48, 1); bg.inputs['Strength'].default_value = .55
# --- camera: orthographic 3/4 profile, she faces screen-right
dg = bpy.context.evaluated_depsgraph_get(); sc.frame_set(1); dg.update()
ev = me.evaluated_get(dg); M = me.matrix_world; P = np.array([M @ v.co for v in ev.data.vertices])
lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2; ht = hi[2] - lo[2]
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = ht * 1.12; co_ = bpy.data.objects.new('c', cam); sc.collection.objects.link(co_); sc.camera = co_
a = math.radians(AZ); d = ht * 4
tgt = Vector((c[0], c[1], lo[2] + ht * .53))
co_.location = tgt + Vector((math.sin(a) * d, -math.cos(a) * d, ht * .25)); co_.rotation_euler = (tgt - co_.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.resolution_y = H; sc.render.resolution_x = int(H * .5)
# lights fixed to the screen: the cover's sun is upper-left, behind her; sky fill from the viewer; a little bounce from the river
R = co_.matrix_world.to_3x3(); r_, u_, f_ = R @ Vector((1, 0, 0)), R @ Vector((0, 1, 0)), R @ Vector((0, 0, -1))
def sun(frm, e, col, ang=3):
    ld = bpy.data.lights.new('s', 'SUN'); ld.energy = e; ld.color = col; ld.angle = math.radians(ang); o = bpy.data.objects.new('s', ld); sc.collection.objects.link(o)
    o.rotation_euler = (-frm.normalized()).to_track_quat('-Z', 'Y').to_euler()
sun(-r_ * .8 + u_ * .9 + f_ * .55, 3.4, (1, .8, .58))
sun(-f_ * 1 + u_ * .35 + r_ * .25, 1.0, (.86, .9, 1))
sun(-u_ * 1 - f_ * .3, .3, (.6, .72, .55))
for f in FR:
    sc.frame_set(f); sc.render.filepath = f'{OUT}{f:03d}.png'; bpy.ops.render.render(write_still=True)
print('ok', round(ht, 4))
