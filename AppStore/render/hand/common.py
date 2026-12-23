import bpy, numpy as np, os, math
from mathutils import Vector
H=os.path.dirname(os.path.abspath(__file__)); C=H+'/cache'
def mesh(name,v,f,uv=None,ft=None):
    me=bpy.data.meshes.new(name); n=len(f); k=f.shape[1]
    me.vertices.add(len(v)); me.vertices.foreach_set('co',v.astype('f4').ravel())
    me.loops.add(n*k); me.loops.foreach_set('vertex_index',f.astype('i4').ravel())
    me.polygons.add(n); me.polygons.foreach_set('loop_start',np.arange(0,n*k,k,dtype='i4'))
    me.polygons.foreach_set('use_smooth',np.ones(n,bool))
    if uv is not None:
        l=me.uv_layers.new(name='UVMap'); l.uv.foreach_set('vector',uv[ft.ravel()].astype('f4').ravel())
    me.update(); o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); return o
def engine(samples=64,size=(1000,1000),pct=100):
    s=bpy.context.scene; s.render.engine='CYCLES'; p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='METAL'; p.get_devices()
    for d in p.devices: d.use=d.type=='METAL'
    s.cycles.device='GPU'; s.cycles.samples=samples; s.cycles.use_denoising=True; s.view_settings.view_transform='Standard'
    s.render.resolution_x,s.render.resolution_y=size; s.render.resolution_percentage=pct
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; return s
def bg(c,k=1): 
    n=bpy.context.scene.world.node_tree.nodes['Background']; n.inputs[0].default_value=(*c,1); n.inputs[1].default_value=k
def area(at,aim,size,power,c=(1,1,1)):
    l=bpy.data.lights.new('l','AREA'); l.size=size; l.energy=power; l.color=c; q=bpy.data.objects.new('l',l); bpy.context.collection.objects.link(q); q.location=at; q.rotation_euler=(Vector(aim)-Vector(at)).to_track_quat('-Z','Y').to_euler(); q.visible_camera=False
def cam(d,target,dist,lens,up='Y'):
    k=bpy.data.cameras.new('c'); q=bpy.data.objects.new('c',k); bpy.context.collection.objects.link(q); bpy.context.scene.camera=q; k.lens=lens; k.clip_end=5000
    d=Vector(d).normalized(); q.location=Vector(target)+d*dist; q.rotation_euler=(-d).to_track_quat('-Z',up).to_euler(); return q
def shoot(path): bpy.context.scene.render.filepath=path; bpy.ops.render.render(write_still=True)
