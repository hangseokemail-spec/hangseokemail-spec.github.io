# 길 위에 떨어지는 소품 그늘과 등불 빛을 한 장으로 굽는다: python light.py plan.bin 나갈.webp
# 그림 한 점의 세계 자리: x=(u-.5)*28, z=v*205-190. 값 .5 가 '그대로', 어두우면 그늘, 밝으면 등불
import bpy,sys,numpy as np,math
from PIL import Image
from scipy.ndimage import gaussian_filter
src,out=sys.argv[1:3];W,H=256,2048
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
a=np.fromfile(src,np.float32);n=int(a[0]);gl=a[1:1+n*3].reshape(-1,3);p=a[1+n*3:].reshape(-1,3)
b=lambda q:np.stack([q[:,0],-q[:,2],q[:,1]],1) # 게임 (x,y,z) → 블렌더 (x,-z,y)
v=b(p);k=len(v)//3;m=bpy.data.meshes.new('o');m.vertices.add(len(v));m.vertices.foreach_set('co',v.ravel());m.loops.add(len(v));m.loops.foreach_set('vertex_index',np.arange(len(v)));m.polygons.add(k);m.polygons.foreach_set('loop_start',np.arange(k)*3);m.polygons.foreach_set('loop_total',np.full(k,3));m.update()
def mat(c):
    t=bpy.data.materials.new('m');t.use_nodes=True;q=t.node_tree.nodes['Principled BSDF'];q.inputs['Base Color'].default_value=(*c,1);q.inputs['Roughness'].default_value=1;q.inputs['Specular IOR Level'].default_value=0;return t
m.materials.append(mat((.35,.3,.28)));o=bpy.data.objects.new('o',m);S.collection.objects.link(o)
# 받는 바닥. 뒤집힌 면이 없게 위를 본다
f=bpy.data.meshes.new('f');X=[(-14,190),(14,190),(14,-15),(-14,-15)];f.from_pydata([(x,y,.03) for x,y in X],[],[(3,2,1,0)]);uv=f.uv_layers.new();T={0:(0,0),1:(1,0),2:(1,1),3:(0,1)}
for l in f.loops:uv.data[l.index].uv=T[l.vertex_index]
fm=mat((1,1,1));f.materials.append(fm);fo=bpy.data.objects.new('f',f);S.collection.objects.link(fo)
im=bpy.data.images.new('i',W,H,alpha=False,float_buffer=True);t=fm.node_tree.nodes.new('ShaderNodeTexImage');t.image=im;fm.node_tree.nodes.active=t
# 보이지 않는 높은 곳의 큰 톱니들: [자리 u, x, 반지름, 이 수]. 태엽실 바닥에 톱니 그늘을 드리운다
import math as M
for u,x,R,T in [(98,1.5,5.2,16),(104.5,-3.5,3.4,11),(126,3.5,4,13),(136,-2.5,6.4,18),(143.5,4,3.4,11),(161,-6,6,16),(173,5,7,20)]:
    c=[];N=T*4
    for i in range(N):
        q=R*(1 if i%4 in(1,2) else .86);c.append((M.cos(i/N*2*M.pi)*q,M.sin(i/N*2*M.pi)*q))
    V=[];F=[]
    for i,(px,py) in enumerate(c):V.append((px,py,0))
    for i in range(N):a_=i/N*2*M.pi;V.append((M.cos(a_)*R*.68,M.sin(a_)*R*.68,0))
    F+=[(i,(i+1)%N,N+(i+1)%N,N+i) for i in range(N)]
    for j in range(5):
        a_=j*2*M.pi/5+.3;d=(M.cos(a_),M.sin(a_));e=(-d[1]*R*.07,d[0]*R*.07);b_=len(V);V+=[(e[0],e[1],0),(-e[0],-e[1],0),(d[0]*R*.7-e[0],d[1]*R*.7-e[1],0),(d[0]*R*.7+e[0],d[1]*R*.7+e[1],0)];F.append((b_,b_+1,b_+2,b_+3))
    g=bpy.data.meshes.new('g');g.from_pydata(V,[],F);h=bpy.data.objects.new('g',g);S.collection.objects.link(h);h.location=(x-11*.9,u-8*.9,13*.9)
sun=bpy.data.lights.new('s','SUN');sun.energy=1.9;sun.angle=.035;so=bpy.data.objects.new('s',sun);S.collection.objects.link(so)
from mathutils import Vector
so.rotation_euler=Vector((11,8,-13)).to_track_quat('-Z','Y').to_euler() # 게임 해는 (-8,17,7)에 있다. 그늘이 길까지 닿게 조금 눕힌다
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.62,.74,1,1);w.node_tree.nodes['Background'].inputs[1].default_value=.55
S.render.engine='CYCLES';S.cycles.samples=int(sys.argv[3]) if len(sys.argv)>3 else 48;S.cycles.max_bounces=2;S.view_settings.view_transform='Raw'
fo.select_set(True);bpy.context.view_layer.objects.active=fo
def go():
    bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},margin=0,use_clear=True);q=np.zeros(W*H*4,np.float32);im.pixels.foreach_get(q);return q.reshape(H,W,4)[:,:,:3].copy()
base=go();sun.energy=0;[setattr(q,'hide_render',True) for q in S.collection.objects if q!=fo];w.node_tree.nodes['Background'].inputs[1].default_value=0
for x,y,z in gl:
    l=bpy.data.lights.new('p','POINT');l.energy=230;l.color=(1,.66,.3);l.shadow_soft_size=.25;q=bpy.data.objects.new('p',l);q.location=(x,-z,min(y,1.35)+.5);S.collection.objects.link(q)
lamp=go()
open_=np.median(base.reshape(-1,3)[base.mean(2).ravel()>np.percentile(base.mean(2),70)],0);r=base/open_ # 트인 곳이 1
r=.3+.82*np.clip((r-.3)/.7,0,1.02)**1.25;k=r*.5+lamp/(1+lamp)*1.05*(.5+.5*r)
k=gaussian_filter(k,(.6,.6,0));k=np.clip(k,0,1)
Image.fromarray((k*255+.5).astype('uint8')).save(out,quality=80,method=6) # 그림의 첫 줄이 v=0 이라 뒤집지 않고, 게임에서 flipY 를 끈다
import os;print('빛 지도',os.path.getsize(out)//1024,'KB','등',len(gl),'트인 값',open_)
