import bpy, math, numpy as np, sys
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/home/claude/work/glb/girl1.glb')
sc=bpy.context.scene; arm=[o for o in sc.objects if o.type=='ARMATURE'][0]; me=[o for o in sc.objects if o.type=='MESH']
idle=bpy.data.actions.get('idle') or [a for a in bpy.data.actions if a.name.startswith('idle')][0]
arm.animation_data.action=idle
if hasattr(arm.animation_data,'action_slot') and idle.slots: arm.animation_data.action_slot=idle.slots[0]
sc.frame_set(0)
sc.render.engine='CYCLES'; sc.cycles.samples=48; sc.cycles.use_denoising=True; sc.render.film_transparent=True
sc.view_settings.view_transform='Standard'; sc.view_settings.exposure=-.2
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']; bg.inputs['Color'].default_value=(.55,.52,.48,1); bg.inputs['Strength'].default_value=.55
dg=bpy.context.evaluated_depsgraph_get(); P=np.vstack([np.array([m.matrix_world@v.co for v in m.evaluated_get(dg).data.vertices]) for m in me]); lo,hi=P.min(0),P.max(0); c=(lo+hi)/2; ht=hi[2]-lo[2]
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=ht*1.12; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
a=math.radians(-62); tgt=Vector((c[0],c[1],lo[2]+ht*.53)); d=ht*4
co.location=tgt+Vector((math.sin(a)*d,-math.cos(a)*d,ht*.25)); co.rotation_euler=(tgt-co.location).to_track_quat('-Z','Y').to_euler()
sc.render.resolution_y=1120; sc.render.resolution_x=560
R=co.matrix_world.to_3x3(); r_,u_,f_=R@Vector((1,0,0)),R@Vector((0,1,0)),R@Vector((0,0,-1))
def sun(frm,e,col):
    ld=bpy.data.lights.new('s','SUN'); ld.energy=e; ld.color=col; ld.angle=math.radians(3); o=bpy.data.objects.new('s',ld); sc.collection.objects.link(o); o.rotation_euler=(-frm.normalized()).to_track_quat('-Z','Y').to_euler()
sun(-r_*.8+u_*.9+f_*.55,3.4,(1,.8,.58)); sun(-f_+u_*.35+r_*.25,1.0,(.86,.9,1)); sun(-u_-f_*.3,.3,(.6,.72,.55))
sc.render.filepath='/home/claude/work/glb/still.png'; bpy.ops.render.render(write_still=True)
print('ok', ht)
