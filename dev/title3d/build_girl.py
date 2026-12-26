"""girl1.fbx -> girl1.glb for the title screen.
- keeps the official skeleton (49 bones), skin weights and walk (Take 001); cameras, lights, IK-handle empties and the empty
  Jennifer/transform groups are removed (none drive the skin: the walk is baked on the bones).
- the official UVs are broken on ~700 triangles (same result in Blender and three.js FBXLoader); uses the repaired set fan_uv2.npy.
- the missing body-bump1.bmp is NOT in the pack: its reference is dropped and a normal map generated from body1.bmp is used instead.
- real-world scale (1.65 m), Y-up, faces +Z; skin limited to 4 influences, weights normalised, joint weights smoothed.
- clips: walk (frames 2-49, a seamless loop: frame 1 has flipped leg-bone rolls) and idle (authored here: breathing, head
  micro-motion, weight shift with planted feet via temporary leg IK, relaxed arms taken from the walk's mean arm pose).
- eyes split to their own material so the game can blink them with a small closed-lid texture (no eyelid geometry to morph)."""
import bpy, numpy as np, math, sys, os
from mathutils import Vector, Quaternion, Matrix
OUT = sys.argv[-1]
HERE = '/home/claude/work/glb/'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='/home/claude/work/up1226/g/girl1.fbx', use_anim=True)
sc = bpy.context.scene; sc.render.fps = 24
arm = bpy.data.objects['Armature']; me = bpy.data.objects['polySurface1']
walk_src = arm.animation_data.action
# ---- 1. clean the scene (keep only armature + skinned mesh)
for o in list(bpy.data.objects):
    if o not in (arm, me): bpy.data.objects.remove(o, do_unlink=True)
for a in list(bpy.data.actions):
    if a != walk_src: bpy.data.actions.remove(a)
# ---- 2. mesh with repaired UVs (same vertices and weights), eyes as a second material
old = me.data; FC = np.load('/home/claude/work/title/fan_tri.npy'); NU = np.load(HERE + 'fan_uv2.npy').reshape(-1, 3, 2)
fvi = np.zeros(len(old.loops), np.int32); old.loops.foreach_get('vertex_index', fvi)
co = np.zeros(len(old.vertices) * 3, np.float32); old.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
T = fvi[FC]
inpatch = lambda t: all(.6 < NU[t][k][0] < .74 and .47 < NU[t][k][1] < .57 for k in range(3))
EYE = [t for t in range(len(T)) if inpatch(t) and co[T[t]][:, 1].mean() > 6.4 and abs(co[T[t]][:, 0].mean()) < .24]
nm = bpy.data.meshes.new('girl1'); nm.from_pydata(co.tolist(), [], T.tolist()); nm.update()
uvl = nm.uv_layers.new(name='UV'); uvl.data.foreach_set('uv', NU.reshape(-1).astype(np.float32))
for p in nm.polygons: p.use_smooth = True
NAMES = [vg.name for vg in me.vertex_groups]; W = {}
for v in old.vertices:
    for g in v.groups: W.setdefault(g.group, []).append((v.index, g.weight))
me.data = nm; me.name = 'Girl1'
for n in NAMES:
    if n not in me.vertex_groups: me.vertex_groups.new(name=n)
for gi, lst in W.items():
    vg = me.vertex_groups[NAMES[gi]]
    for vi, w in lst: vg.add([vi], w, 'REPLACE')
# ---- 3. materials
def mat(name, base, nrm=None, mr=None, ext='EXTEND'):
    m = bpy.data.materials.new(name); N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']
    def tex(p, nc=False):
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p); t.extension = ext
        if nc: t.image.colorspace_settings.name = 'Non-Color'
        return t
    L.new(tex(base).outputs['Color'], b.inputs['Base Color'])
    if nrm:
        n = N.new('ShaderNodeNormalMap'); L.new(tex(nrm, True).outputs['Color'], n.inputs['Color']); L.new(n.outputs['Normal'], b.inputs['Normal'])
    if mr:
        sp = N.new('ShaderNodeSeparateColor'); L.new(tex(mr, True).outputs['Color'], sp.inputs['Color'])
        L.new(sp.outputs['Green'], b.inputs['Roughness']); L.new(sp.outputs['Blue'], b.inputs['Metallic'])
    return m
me.data.materials.append(mat('girl1_body', HERE + 'tex/girl1_base.png', HERE + 'tex/girl1_normal.png', HERE + 'tex/girl1_mr.png'))
me.data.materials.append(mat('girl1_eye', HERE + 'tex/girl1_eye.png'))
E0 = np.array([.6, .47]); ES = np.array([.14, .10])     # eye patch -> its own small texture
for t in EYE:
    nm.polygons[t].material_index = 1
    for li in nm.polygons[t].loop_indices: uvl.data[li].uv = tuple((np.array(uvl.data[li].uv) - E0) / ES)
print('eye tris', EYE)
# ---- 4. skin hygiene: max 4 influences, normalised; smooth weights only across the joint boundaries (shoulder, elbow, wrist, knee)
bpy.context.view_layer.objects.active = me; me.select_set(True)
JOINTS = {'shoulder': ('joint17', 'hand_r', 'joint21', 'hand_l'), 'elbow': ('hand_r', 'joint19', 'hand_l', 'joint23'),
          'wrist': ('joint19', 'plam_r', 'joint23', 'plam_l'), 'knee': ('foot_l', 'joint12', 'foot_r', 'joint9')}
mix = set()
for v in nm.vertices:
    gs = {me.vertex_groups[g.group].name: g.weight for g in v.groups if g.weight > .02}
    for a, b, c, d in JOINTS.values():
        if (a in gs and b in gs) or (c in gs and d in gs): mix.add(v.index)
for v in nm.vertices: v.select = v.index in mix
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_more(); bpy.ops.object.mode_set(mode='OBJECT')
nm.use_paint_mask_vertex = True
bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
bpy.ops.object.vertex_group_smooth(group_select_mode='ALL', factor=.35, repeat=2)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
print('joint-smoothed verts', len(mix))
# ---- 5. scale / axes: 1.65 m tall, rotation applied (glTF exporter makes it Y-up, front -Y -> +Z)
dg = bpy.context.evaluated_depsgraph_get(); arm.data.pose_position = 'REST'; dg.update()
P = np.array([me.matrix_world @ v.co for v in me.evaluated_get(dg).data.vertices]); H = P[:, 2].max() - P[:, 2].min()
S = 1.65 / H; arm.data.pose_position = 'POSE'
arm.scale = arm.scale * S
for o in (arm, me): o.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
k = 0.01 * S          # bone-space translations scale with the object scale that was just applied
def fcurves(act):
    if hasattr(act, 'fcurves') and len(act.fcurves): return list(act.fcurves)
    return [fc for l in act.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
for fc in fcurves(walk_src):
    if fc.data_path.endswith('location'):
        for kp in fc.keyframe_points: kp.co[1] *= k; kp.handle_left[1] *= k; kp.handle_right[1] *= k
print('scale factor', S, 'applied', k)
# ---- 6. clips
bpy.context.view_layer.objects.active = arm
for o in bpy.data.objects: o.select_set(o == arm)
PB = arm.pose.bones
for pb in PB: pb.rotation_mode = 'QUATERNION'
def sample(frame):
    sc.frame_set(frame); bpy.context.view_layer.update()
    return {pb.name: (pb.location.copy(), pb.rotation_quaternion.copy(), pb.scale.copy()) for pb in PB}
def write(action, keys, step=1):      # keys: list of {bone: (loc, quat, scale)}, one per output frame
    arm.animation_data.action = action
    prev = {}
    for i, k in enumerate(keys):
        f = i * step
        for pb in PB:
            l, q, s = k[pb.name]
            if pb.name in prev and prev[pb.name].dot(q) < 0: q = -q          # same hemisphere -> no 360 spin
            prev[pb.name] = q
            pb.location, pb.rotation_quaternion, pb.scale = l, q, s
            pb.keyframe_insert('location', frame=f); pb.keyframe_insert('rotation_quaternion', frame=f); pb.keyframe_insert('scale', frame=f)
# walk: source frames 2..49 then frame 2 again at the end -> a seamless 2.0 s loop
W = [sample(f) for f in range(2, 50)]; W.append(W[0])
walk = bpy.data.actions.new('walk'); arm.animation_data.action = None
write(walk, W)
# mean walk pose for the upper body (relaxed arms/hands/head), rest pose for the legs
def qmean(qs):
    A = np.array([[q.w, q.x, q.y, q.z] for q in qs]); A[A @ A[0] < 0] *= -1
    m = A.mean(0); m /= np.linalg.norm(m); return Quaternion(m.tolist())
def lmean(ls): return Vector(np.mean([list(l) for l in ls], 0).tolist())
LEG = {'foot_l', 'joint12', 'joint13', 'joint14', 'joint15', 'foot_r', 'joint9', 'joint10', 'joint11', 'joint16'}
BASE = {}
for pb in PB:
    n = pb.name
    if n in LEG: BASE[n] = (Vector((0, 0, 0)), Quaternion(), Vector((1, 1, 1)))
    elif n == 'joint1': BASE[n] = (Vector((0, 0, 0)), qmean([w[n][1] for w in W[:48]]), Vector((1, 1, 1)))
    else: BASE[n] = (lmean([w[n][0] for w in W[:48]]), qmean([w[n][1] for w in W[:48]]), Vector((1, 1, 1)))
# idle: 8 s loop @24 fps, keys every 2 frames. Leg IK keeps both feet planted while the hips shift.
idle = bpy.data.actions.new('idle'); arm.animation_data.action = idle
def set_base():
    for pb in PB: pb.location, pb.rotation_quaternion, pb.scale = BASE[pb.name]
    bpy.context.view_layer.update()
    rot_world(PB['foot_l'], Vector((0, 1, 0)), -math.radians(3.0)); rot_world(PB['foot_r'], Vector((0, 1, 0)), math.radians(3.0))   # feet a little closer than the A-pose
def rot_world(pb, axis, ang):
    M = pb.matrix.copy(); h = M.translation.copy()
    pb.matrix = Matrix.Translation(h) @ Matrix.Rotation(ang, 4, axis) @ Matrix.Translation(-h) @ M; bpy.context.view_layer.update()
set_base()
cons = []
def empty_at(name, m):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.matrix_world = m; return e
AM = arm.matrix_world
for shin, ankle in (('joint12', 'joint13'), ('joint9', 'joint10')):
    a = PB[ankle]; knee = PB[shin]; fwd = Vector((0, -1, 0))
    mt_ = (AM @ a.matrix).copy(); mt_.translation = AM @ knee.tail     # IK goal = where the shin's tail is now (FBX bone tails do not meet the child heads)
    tgt = empty_at('t_' + ankle, mt_)
    pole = empty_at('p_' + shin, Matrix.Translation(AM @ knee.head + fwd * .5))
    c = knee.constraints.new('IK'); c.target = tgt; c.pole_target = pole; c.chain_count = 2; c.use_tail = True
    # pole angle that keeps the base pose unchanged
    best = None
    ref = {n: PB[n].matrix.copy() for n in (shin, PB[shin].parent.name)}
    for ang in range(-180, 181, 5):
        c.pole_angle = math.radians(ang); bpy.context.view_layer.update()
        e2 = sum(PB[n].matrix.to_quaternion().rotation_difference(ref[n].to_quaternion()).angle for n in ref)
        if best is None or e2 < best[0]: best = (e2, ang)
    for ang in np.arange(best[1] - 5, best[1] + 5.01, .5):
        c.pole_angle = math.radians(ang); bpy.context.view_layer.update()
        e2 = sum(PB[n].matrix.to_quaternion().rotation_difference(ref[n].to_quaternion()).angle for n in ref)
        if e2 < best[0]: best = (e2, ang)
    c.pole_angle = math.radians(best[1]); cons.append(c)
    r = a.constraints.new('COPY_ROTATION'); r.target = tgt; cons.append(r)     # foot keeps its ground orientation
    print('IK', shin, 'pole', best[1], 'err', round(best[0], 4))
bpy.context.view_layer.update()
TAU = 2 * math.pi; L = 8.0; FPS = 24
def wave(t, *terms): return sum(a * math.sin(TAU * (t / L) * n + p) for a, n, p in terms)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
D = math.radians
for f in range(0, int(L * FPS) + 1, 2):
    t = f / FPS
    set_base()
    shift = wave(t, (1, 1, 0))                       # weight shift, one slow cycle per loop
    breath = wave(t, (1, 2, 0))                      # two breaths per loop (4 s each)
    hip = PB['joint1']; M = hip.matrix.copy()
    M.translation += Vector((.016 * shift, 0, -.006 * abs(shift) - .004)); hip.matrix = M; bpy.context.view_layer.update()
    rot_world(hip, Y, D(2.2) * shift)                # pelvis tilts over the standing leg
    rot_world(PB['joint2'], Y, -D(1.6) * shift)      # spine counters, keeps the head over the feet
    rot_world(PB['joint3'], X, -D(1.1) * breath)     # chest rises with the breath
    rot_world(PB['joint4'], X, -D(.6) * breath)
    rot_world(PB['joint17'], Y, D(1.0) * breath); rot_world(PB['joint21'], Y, -D(1.0) * breath)   # shoulders lift a touch
    rot_world(PB['neck'], Z, D(2.5) * wave(t, (1, 1, 1.3), (.45, 3, .4)))           # small looks around
    rot_world(PB['head'], X, D(1.4) * wave(t, (1, 2, 2.1), (.5, 5, .2)) + D(.6) * breath)
    rot_world(PB['head'], Y, D(1.6) * wave(t, (1, 1, 2.6), (.4, 4, 1.1)) - D(1.2) * shift)
    for side, s in (('hand_r', 1), ('hand_l', -1)):  # arms hang and drift with the body
        rot_world(PB[side], Y, s * D(1.2) * shift + D(.8) * wave(t, (1, 2, 1 + s)))
    for pb in PB:
        pb.keyframe_insert('location', frame=f); pb.keyframe_insert('rotation_quaternion', frame=f); pb.keyframe_insert('scale', frame=f)
# bake the IK result into plain keys, drop the helpers
bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.select_all(action='SELECT')
bpy.ops.nla.bake(frame_start=0, frame_end=int(L * FPS), step=2, only_selected=True, visual_keying=True, clear_constraints=True, use_current_action=True, bake_types={'POSE'})
bpy.ops.object.mode_set(mode='OBJECT')
for o in list(bpy.data.objects):
    if o.type == 'EMPTY': bpy.data.objects.remove(o, do_unlink=True)
# ---- 6b. pose clips for the V4 title (used additively in the game, relative to 'base'):
#   base   : the standing base pose (reference for the additive clips)
#   lookH_low / lookH_high : neck + head turned ~65 deg to her left side (towards the lake), eyes on the water / up at a jumping fish
#   lookB  : spine and shoulders follow (~25 deg) -- the game blends head first, body after, as a person turns
#   lean   : a small forward lean (reacting to the fish)
def pose_action(name, fn):
    act = bpy.data.actions.new(name); arm.animation_data.action = act
    for f in (0, 1):
        set_base(); fn()
        for pb in PB:
            pb.keyframe_insert('location', frame=f); pb.keyframe_insert('rotation_quaternion', frame=f); pb.keyframe_insert('scale', frame=f)
    act.use_fake_user = True
def head_turn(pitch):
    rot_world(PB['neck'], X, D(pitch * .3)); rot_world(PB['head'], X, D(pitch * .7))
    rot_world(PB['neck'], Z, D(24)); rot_world(PB['head'], Z, D(40))
def body_turn():
    rot_world(PB['joint2'], Z, D(7)); rot_world(PB['joint3'], Z, D(10)); rot_world(PB['joint4'], Z, D(7))
def lean():
    rot_world(PB['joint2'], X, D(4)); rot_world(PB['joint3'], X, D(4)); rot_world(PB['joint4'], X, D(2))
pose_action('base', lambda: None)
pose_action('lookH_low', lambda: head_turn(9))
pose_action('lookH_high', lambda: head_turn(-7))
pose_action('lookB', body_turn)
pose_action('lean', lean)
bpy.data.actions.remove(walk_src)
for a in bpy.data.actions: a.use_fake_user = True
print('actions', [(a.name, tuple(a.frame_range)) for a in bpy.data.actions])
# ---- 7. export
arm.animation_data.action = None
for pb in PB: pb.location, pb.rotation_quaternion, pb.scale = Vector(), Quaternion(), Vector((1, 1, 1))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='WEBP', export_image_quality=88,
    export_animation_mode='ACTIONS', export_force_sampling=True, export_optimize_animation_size=True, export_yup=True,
    export_skins=True, export_morph=False, export_lights=False, export_cameras=False, export_apply=False,
    export_normals=True, export_tangents=False, export_materials='EXPORT')
print('exported', OUT, os.path.getsize(OUT))
