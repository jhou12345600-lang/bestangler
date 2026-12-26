"""大海鰱.fbx -> tarpon.glb for the title screen: the official 30-bone rig, skin, UVs and its own swim (Take 001, frames 1-13;
frame 13 equals frame 1, so the clip loops without a seam). curve1 / locator1 / ikHandle1 empties are removed (the swim is baked
on the bones). 1.6 m long, rotation/scale applied, head along +X, back up; texture = official 大海鰱.png upscaled, plus a
normal map generated from it (no normal map in the pack)."""
import bpy, numpy as np, math, sys, os
from mathutils import Vector, Quaternion, Matrix
OUT = sys.argv[-1]; HERE = '/home/claude/work/glb/'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='/home/claude/work/up1226/t/大海鰱.fbx', use_anim=True)
sc = bpy.context.scene; sc.render.fps = 24
arm = bpy.data.objects['Armature']; me = bpy.data.objects['fish']; src = arm.animation_data.action
for o in list(bpy.data.objects):
    if o not in (arm, me): bpy.data.objects.remove(o, do_unlink=True)
for a in list(bpy.data.actions):
    if a != src: bpy.data.actions.remove(a)
me.name = 'Tarpon'
# material
m = bpy.data.materials.new('tarpon'); N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']
t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(HERE + 'tex/tarpon_base.png'); L.new(t.outputs['Color'], b.inputs['Base Color'])
tn = N.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(HERE + 'tex/tarpon_normal.png'); tn.image.colorspace_settings.name = 'Non-Color'
nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = .7; L.new(tn.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], b.inputs['Normal'])
b.inputs['Metallic'].default_value = .5; b.inputs['Roughness'].default_value = .3
me.data.materials.clear(); me.data.materials.append(m)
bpy.context.view_layer.objects.active = me
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
# orientation + scale from the rest mesh
dg = bpy.context.evaluated_depsgraph_get(); arm.data.pose_position = 'REST'; dg.update()
ev = me.evaluated_get(dg); P = np.array([me.matrix_world @ v.co for v in ev.data.vertices])
hv = [v.index for v in me.data.vertices if any(me.vertex_groups[g.group].name in ('head', 'Top_Jaw', 'Jaw') and g.weight > .5 for g in v.groups)]
c = P.mean(0); hd = P[hv].mean(0) - c; hd[2] = 0; hd /= np.linalg.norm(hd)
length = np.ptp(P, 0).max(); S = 1.6 / length
yaw = -math.atan2(hd[1], hd[0])                      # turn the head onto +X
arm.data.pose_position = 'POSE'
arm.matrix_world = Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(S, 4) @ arm.matrix_world
for o in (arm, me): o.select_set(True)
bpy.context.view_layer.objects.active = arm
k = arm.scale[0] if False else None
s_before = (Matrix.Scale(S, 4) @ Matrix.Scale(0.01, 4)).to_scale()[0]
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
def fcurves(act): return [fc for l in act.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
for fc in fcurves(src):
    if fc.data_path.endswith('location'):
        for kp in fc.keyframe_points: kp.co[1] *= s_before; kp.handle_left[1] *= s_before; kp.handle_right[1] *= s_before
# re-key as 'swim' with hemisphere-consistent quaternions (frames 1..13 -> 0..12)
PB = arm.pose.bones
for pb in PB: pb.rotation_mode = 'QUATERNION'
K = []
for f in range(1, 14):
    sc.frame_set(f); bpy.context.view_layer.update(); K.append({pb.name: (pb.location.copy(), pb.rotation_quaternion.copy(), pb.scale.copy()) for pb in PB})
swim = bpy.data.actions.new('swim'); arm.animation_data.action = swim; prev = {}
for i, k_ in enumerate(K):
    for pb in PB:
        l, q, s = k_[pb.name]
        if pb.name in prev and prev[pb.name].dot(q) < 0: q = -q
        prev[pb.name] = q; pb.location, pb.rotation_quaternion, pb.scale = l, q, s
        for p in ('location', 'rotation_quaternion', 'scale'): pb.keyframe_insert(p, frame=i)
bpy.data.actions.remove(src); swim.use_fake_user = True
# bounds check
sc.frame_set(0); dg.update(); P = np.array([me.matrix_world @ v.co for v in me.evaluated_get(dg).data.vertices])
print('posed bbox', P.min(0).round(3), P.max(0).round(3))
arm.animation_data.action = None
for pb in PB: pb.location, pb.rotation_quaternion, pb.scale = Vector(), Quaternion(), Vector((1, 1, 1))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='WEBP', export_image_quality=88,
    export_animation_mode='ACTIONS', export_force_sampling=True, export_optimize_animation_size=True, export_yup=True,
    export_skins=True, export_morph=False, export_lights=False, export_cameras=False, export_apply=False, export_materials='EXPORT')
print('exported', OUT, os.path.getsize(OUT), 'scale', S)
