import bpy,sys,numpy as np
from PIL import Image
n,src=sys.argv[1:3];bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=src)
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=int(sys.argv[3]) if len(sys.argv)>3 else 24;sc.cycles.device='CPU'
ms=[o for o in sc.objects if o.type=='MESH' and len(o.data.polygons)>800];o=ms[0]
for q in sc.objects:q.select_set(False)
for q in list(sc.objects):
    if q.type=='MESH' and q not in ms:bpy.data.objects.remove(q)
o.select_set(True);bpy.context.view_layer.objects.active=o
for p in o.data.polygons:p.use_smooth=True
if not sc.world:sc.world=bpy.data.worlds.new('w')
H=max(o.dimensions);sc.world.light_settings.distance=H*.16
for t in['ao','pt']:
    im=bpy.data.images.new(t,1024,1024,float_buffer=True);m=o.data.materials[0];m.use_nodes=True;nt=m.node_tree;node=nt.nodes.new('ShaderNodeTexImage');node.image=im;nt.nodes.active=node
    for x in nt.nodes:x.select=False
    node.select=True
    if t=='pt':
        g=nt.nodes.new('ShaderNodeNewGeometry');e=nt.nodes.new('ShaderNodeEmission');nt.links.new(g.outputs['Pointiness'],e.inputs[0]);out=[x for x in nt.nodes if x.type=='OUTPUT_MATERIAL'][0];nt.links.new(e.outputs[0],out.inputs[0]);sc.cycles.samples=2
    bpy.ops.object.bake(type='AO' if t=='ao' else 'EMIT',margin=10)
    a=np.array(im.pixels[:],dtype='f4').reshape(1024,1024,4)[::-1,:,0];Image.fromarray((np.clip(a,0,1)*65535).astype('uint16')).save(f'{n}_{t}.png');print(n,t,a.min(),a.mean(),a.max())
