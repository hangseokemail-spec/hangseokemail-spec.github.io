import bpy,numpy as np,math
def reset(w=1366,h=1024,scale=1.,spp=48,exp=0.,dist=45,px=100.):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=spp;s.cycles.use_denoising=True
    s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.02
    s.cycles.max_bounces=6;s.cycles.transparent_max_bounces=24
    s.render.resolution_x=w;s.render.resolution_y=h;s.render.resolution_percentage=int(100*scale)
    s.render.film_transparent=True;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=exp
    c=bpy.data.cameras.new('c');o=bpy.data.objects.new('c',c);s.collection.objects.link(o);s.camera=o
    o.location=(0,-dist,0);o.rotation_euler=(math.pi/2,0,0);c.sensor_width=36;c.lens=36*dist/(w/px)
    s.world=bpy.data.worlds.new('w');s.world.use_nodes=True
    return s
def world(col,st):
    b=bpy.context.scene.world.node_tree.nodes['Background'];b.inputs[0].default_value=(*col,1);b.inputs[1].default_value=st
def area(loc,to,size,en,col):
    from mathutils import Vector
    l=bpy.data.lights.new('l','AREA');l.energy=en;l.size=size;l.color=col
    o=bpy.data.objects.new('l',l);bpy.context.scene.collection.objects.link(o);o.location=loc
    o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
def mesh(name,v,f,mat=None,smooth=True,uv=None,attrs=None):
    m=bpy.data.meshes.new(name);v=np.asarray(v,dtype=np.float32)
    m.from_pydata(v.tolist(),[],[tuple(int(i) for i in x) for x in f]);
    if smooth:m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool))
    if uv is not None:
        l=np.zeros(len(m.loops),np.int32);m.loops.foreach_get('vertex_index',l)
        u=m.uv_layers.new(name='uv');u.data.foreach_set('uv',np.asarray(uv,np.float32)[l].ravel())
    for k,a in (attrs or {}).items():setattr_(m,k,a)
    m.update();o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o)
    if mat:m.materials.append(mat)
    return o
def setattr_(m,k,a):
    a=np.asarray(a,np.float32)
    if a.ndim==1:x=m.attributes.new(k,'FLOAT','POINT');x.data.foreach_set('value',a)
    else:x=m.attributes.new(k,'FLOAT_COLOR','POINT');x.data.foreach_set('color',np.c_[a,np.ones(len(a),np.float32)].ravel())
def ellipsoid(c,r,rot=None,n=48,m=32):
    v=[];f=[]
    for i in range(m+1):
        t=math.pi*i/m
        for j in range(n):
            p=2*math.pi*j/n;v.append((r[0]*math.sin(t)*math.cos(p),r[1]*math.sin(t)*math.sin(p),r[2]*math.cos(t)))
    v=np.array(v)
    if rot is not None:v=v@np.array(rot).T
    v+=np.array(c)
    for i in range(m):
        for j in range(n):f.append((i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n))
    return v,f
def join(parts):
    V=[];F=[];o=0
    for v,f in parts:
        V.append(np.asarray(v));F+= [tuple(i+o for i in x) for x in f];o+=len(v)
    return np.concatenate(V),F
def catmull(P,n):
    P=np.asarray(P,float);Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]);out=[]
    for i in range(len(P)-1):
        a,b,c,d=Q[i:i+4]
        for t in np.linspace(0,1,40,endpoint=False):out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    out.append(P[-1]);out=np.array(out)
    for _ in range(12):out[1:-1]=(out[:-2]+2*out[1:-1]+out[2:])/4
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(out,axis=0),axis=1))];s=np.linspace(0,L[-1],n)
    return np.stack([np.interp(s,L,out[:,k]) for k in range(out.shape[1])],1),L[-1]
def nz(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
class NT:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name);s.m.use_nodes=True;s.t=s.m.node_tree;s.b=s.t.nodes['Principled BSDF']
    def n(s,ty,ins=None,**kw):
        x=s.t.nodes.new('ShaderNode'+ty)
        for k,v in kw.items():setattr(x,k,v)
        for k,v in (ins or {}).items():s.set(x,k,v)
        return x
    def set(s,x,k,v):
        i=x.inputs[k]
        if isinstance(v,bpy.types.NodeSocket):s.t.links.new(v,i)
        elif isinstance(v,(tuple,list)) and len(v)==3 and i.type=='RGBA':i.default_value=(*v,1)
        else:i.default_value=v
    def p(s,**kw):
        for k,v in kw.items():s.set(s.b,k.replace('_',' '),v)
    def math(s,op,a,b=0.,c=0.,clamp=False):
        x=s.n('Math',operation=op,use_clamp=clamp);s.set(x,0,a);s.set(x,1,b)
        if len(x.inputs)>2:s.set(x,2,c)
        return x.outputs[0]
    def step(s,v,a,b,lo=0.,hi=1.):
        x=s.n('MapRange',{'Value':v,'From Min':a,'From Max':b,'To Min':lo,'To Max':hi},interpolation_type='SMOOTHSTEP');return x.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        x=s.n('MixRGB',{0:f,1:a,2:b},blend_type=mode);return x.outputs[0]
    def attr(s,k,col=False):return s.n('Attribute',attribute_name=k).outputs['Color' if col else 'Fac']
    def noise(s,scale,det=3.,co=None,dist=0.):
        i={'Scale':scale,'Detail':det,'Distortion':dist}
        if co is not None:i['Vector']=co
        return s.n('TexNoise',i).outputs[0]
