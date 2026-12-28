"""Library shared by the four shot units. All scene geometry is built in world space."""
import os,sys,time,json,math,warnings,hashlib
from math import pi,tau,cos,sin,radians,exp
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector as V, Euler, Matrix, Quaternion
warnings.filterwarnings('ignore',category=DeprecationWarning)
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT.parent/'丰收_样片_v01';cache=BASE/'work'/'cache'
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
args={q.split('=')[0]:q.split('=',1)[-1] for q in argv}
shot=args.get('shot','B')
clock=time.time()
def log(*v):print(' %s %6.1fs |'%(shot,time.time()-clock),*v,flush=True)
sc=next(s for s in bpy.data.scenes if s.name.startswith('05 '))
bpy.context.window.scene=sc
sc.frame_start=0;sc.frame_end=623;sc.frame_set(266)
def src(prefix):
    return next(c for c in sc.collection.children if c.name.startswith(prefix))
BEAST,WEB,JET,SKY,CAM,WING=[src(n+' ') for n in ('01','02','03','04','05','06')]
def obj(st):return next(o for o in bpy.data.objects if o.name.startswith(st))
def material(st):return next(o for o in bpy.data.materials if o.name.startswith(st))
hero=obj('A   /   乘客')
ff=hero.data
def group(label,base=None):
    c=bpy.data.collections.new(label)
    (base or sc.collection).children.link(c);return c
def sleep_collection(*cls):
    for c in cls:
        if c.name in sc.collection.children: sc.collection.children.unlink(c)
def off(ob):
    ob.hide_render=True;ob.hide_viewport=True
def plain(o,keep=True):
    o.visible_shadow=False
    o.visible_glossy=False
    o.visible_diffuse=False
    if not keep:o.visible_transmission=False
    return o
def arr(a):return np.asarray(a,np.float64)
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1.e-8)
def mag(x):return np.linalg.norm(x,axis=-1)
def xyz(x,y,z):return np.stack(np.broadcast_arrays(x,y,z),axis=-1)
def cr(v,w):return np.cross(v,w)
def lerp(a,b,t):return arr(a)+(arr(b)-arr(a))*t
def sq(x):return np.clip(x,0.,1.)
def smooth(x):x=sq(x);return x*x*(3-2*x)
def E(f,a,b):
    x=min(1.,max(0.,(f-a)/max(b-a,.0001)))
    return x*x*(3.-2.*x)
def bump(f,a,b,c):return E(f,a,b)*(1.-E(f,b,c))
def spring(f,t,rate=.17,freq=.938,phase=0):
    return 0 if f<t else math.exp(-rate*(f-t))*math.sin((f-t)*freq+phase)
def ease(f,k): # monotonic between key poses, with configurable cubic or custom ease
    if f<=k[0][0]:return k[0][1]
    for j in range(len(k)-1):
        t0,v=k[j][:2];t1,w=k[j+1][:2]
        if f<=t1:
            p=(f-t0)/(t1-t0)
            v0=k[max(0,j-1)];v1=k[min(len(k)-1,j+2)]
            m=(w-v0[1])/(t1-v0[0])*(t1-t0) if j else 0.
            n=(v1[1]-v)/(v1[0]-t0)*(t1-t0) if j+2<len(k) else 0.
            if (w-v)*(v-v0[1])<=0:m=0.
            if (w-v)*(v1[1]-w)<=0:n=0.
            return v+(w-v)*p*p*(3-2*p)+p*(1-p)*(m*(1-p)-n*p)
    return k[-1][1]
def rot(angles):return np.asarray(Euler(angles,'XYZ').to_matrix())
def ax(angle,v):return np.asarray(Matrix.Rotation(float(angle),3,V(v)))
def look(o,target):
    o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
def locrot(ob,loc,rotation,scale=1):
    ob.rotation_mode='QUATERNION'
    ob.location=loc;ob.rotation_quaternion=Matrix(rotation).to_quaternion()
    ob.scale=(scale,)*3 if np.ndim(scale)==0 else scale
def addob(obj,c,parent=None):
    c.objects.link(obj)
    if parent is not None:obj.parent=parent
    return obj
def empty(label,c,parent=None,loc=(0.,0.,0.)):
    o=addob(bpy.data.objects.new(label,None),c,parent)
    o.location=loc
    return o
def mesh(label,pts,faces,material,c,parent=None,smooth=True):
    m=bpy.data.meshes.new(label)
    m.from_pydata(np.ascontiguousarray(pts).reshape((-1,3)).tolist(),[],faces)
    m.update()
    o=addob(bpy.data.objects.new(label,m),c,parent)
    if material: m.materials.append(material)
    if smooth:m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),dtype='bool'))
    return o
def n(nt,typ,x,y):
    node=nt.nodes.new(typ);node.location=(x,y)
    return node
def lin(nt,a,idx,b,sock):nt.links.new(a.outputs[idx],b.inputs[sock])
def mat(label):
    m=bpy.data.materials.new(label);m.use_nodes=True
    t=m.node_tree;t.nodes.clear()
    o=n(t,'ShaderNodeOutputMaterial',650,100)
    return m,t,o
def paint(label,color,rough=.38,ior=1.48,metal=0,grain=0,bump=.25,var=.3,coatwt=0,emission=None):
    m,t,o=mat(label)
    s=n(t,'ShaderNodeBsdfPrincipled',245,90);lin(t,s,0,o,'Surface')
    m.diffuse_color=(*color,1)
    s.inputs['Base Color'].default_value=(*color,1)
    s.inputs['Roughness'].default_value=rough
    s.inputs['IOR'].default_value=ior
    s.inputs['Metallic'].default_value=metal
    s.inputs['Coat Weight'].default_value=coatwt
    s.inputs['Coat Roughness'].default_value=rough*.60
    if emission:
        s.inputs['Emission Color'].default_value=(*emission,1)
        s.inputs['Emission Strength'].default_value=1.
    if grain:
        uv=n(t,'ShaderNodeTexCoord',-1010,0)
        tex=n(t,'ShaderNodeTexNoise',-770,-35)
        tex.inputs['Scale'].default_value=grain
        tex.inputs['Detail'].default_value=3.
        tex.inputs['Roughness'].default_value=.69
        lin(t,uv,'Object',tex,'Vector')
        bu=n(t,'ShaderNodeBump',20,-250)
        bu.inputs['Strength'].default_value=bump
        bu.inputs['Distance'].default_value=.28/grain
        lin(t,tex,'Fac',bu,'Height');lin(t,bu,0,s,'Normal')
        r=n(t,'ShaderNodeMapRange',-242,-30)
        r.inputs['From Min'].default_value=.31
        r.inputs['From Max'].default_value=.69
        r.inputs['To Min'].default_value=max(.03,rough*(1-var*.93))
        r.inputs['To Max'].default_value=rough*(1+var*.89)
        lin(t,tex,'Fac',r,'Value');lin(t,r,'Result',s,'Roughness')
        mar=n(t,'ShaderNodeTexNoise',-740,320)
        mar.inputs['Scale'].default_value=grain*.077
        mar.inputs['Detail'].default_value=5
        lin(t,uv,'Object',mar,'Vector')
        ramp=n(t,'ShaderNodeValToRGB',-339,310)
        for j,(at,mul) in enumerate([(.25,1-var),(.72,1+var)]):
            e=ramp.color_ramp.elements[j];e.position=at
            e.color=(*(np.array(color)*mul),1)
        lin(t,mar,'Fac',ramp,0);lin(t,ramp,'Color',s,'Base Color')
    return m
def surface(label,P,material,c,parent,close=True,flip=False,loop=False):
    a,b=P.shape[:2]
    r,k=np.indices((a if loop else a-1,b))
    i=(r*b+k).ravel()
    j=(r*b+(k+1)%b).ravel()
    f=np.stack([i,j,(j+b)%(a*b),(i+b)%(a*b)],axis=1)
    if flip:f=f[:,::-1]
    faces=f.tolist()
    if close and not loop:
        faces.extend([list(range(b))[::-1 if not flip else 1],list(range((a-1)*b,a*b))[::-1 if flip else 1]])
    return mesh(label,P,faces,material,c,parent)
def ellgrid(center,r,az=56,mer=36,shape=None,globalize=False):
    ph=np.linspace(-.5*pi+.002,.5*pi-.002,mer)[:,None]
    th=np.linspace(0,tau,az,endpoint=False)[None,:]
    v=xyz(np.cos(ph)*np.cos(th),np.cos(ph)*np.sin(th),np.sin(ph))
    if shape:v=shape(v,th,ph)
    p=arr(center)+v*arr(r)
    return G(p) if globalize else p
def oval(label,cen,r,ma,c,par,az=32,mer=20,shape=None,glob=False):
    p=ellgrid(cen,r,az,mer,shape,glob)
    surface(label,p,ma,c,par)
    return p
def polycurve(path,rad,count):
    path=arr(path)
    t=np.linspace(0,len(path)-1,count);i=np.minimum(np.floor(t).astype(int),len(path)-2)
    def cubic(d):
        a=d[np.maximum(0,i-1)];b=d[i];c=d[i+1];e=d[np.minimum(len(d)-1,i+2)]
        w=(t-i).reshape((count,)+(1,)*(b.ndim-1))
        return b+.5*w*(c-a+w*(2*a-5*b+4*c-e+w*(3*b-3*c+e-a)))
    return cubic(path),np.maximum(cubic(arr(rad)),.00015)
def sweep(pts,radii,N=32,steps=28,aspect=1,ridged=.0,twist=.12,axis=None):
    mid,R=polycurve(pts,radii,steps)
    T=unit(np.gradient(mid,axis=0))
    if axis is None:axis=np.eye(3)[np.argmin(abs(T[0]))]
    U=[unit(np.cross(T[0],axis))]
    for tang in T[1:]:
        u=U[-1];U.append(unit(u-tang*np.dot(tang,u)))
    U=arr(U);W=np.cross(T,U)
    t=np.linspace(0,1,steps)[:,None]
    a=np.linspace(0,tau,N,endpoint=False)[None,:]+twist*t
    rad=R[:,None]*(1+ridged*(.42*np.cos(5*a+1.6*t)+.26*np.sin(11*a+t)+.33*np.cos(3*a-1.5*t)+.13*np.sin(21*a+3*t)))
    return mid[:,None,:]+(rad*np.cos(a))[:,:,None]*U[:,None,:]+(rad*np.sin(a)*aspect)[:,:,None]*W[:,None,:]
def tube(label,coords,r,ma,c,par,res=32,steps=26,aspect=1,ridge=.03,local=False):
    p=sweep(G(coords) if local else coords,r,res,steps,aspect,ridge)
    surface(label,p,ma,c,par)
    return p
def strands(name,P,R,material,c,par):
    n,q=P.shape[0:2]
    if n==0:return None
    m=bpy.data.hair_curves.new(name)
    m.add_curves([q]*n)
    m.attributes['position'].data.foreach_set('vector',np.asarray(P,dtype=np.float32).ravel())
    a=m.attributes.new('radius','FLOAT','POINT')
    a.data.foreach_set('value',np.asarray(np.broadcast_to(R,(n,q)),dtype=np.float32).ravel())
    m.materials.append(material)
    ob=addob(bpy.data.objects.new(name,m),c,par)
    ob['fiber_count']=n
    return ob

def emit(label,tone,power=1):
    m,t,o=mat(label)
    lamp=n(t,'ShaderNodeEmission',430,53)
    lamp.inputs[0].default_value=(*tone,1);lamp.inputs[1].default_value=power
    lin(t,lamp,0,o,0)
    if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
    return m
def shader(m,kind='BSDF_PRINCIPLED'):return next(t for t in m.node_tree.nodes if t.type==kind)
def opacity(ma,factor):
    m=ma.copy();m.name=ma.name+' / 半透'
    t=m.node_tree;out=shader(m,'OUTPUT_MATERIAL');surf=out.inputs[0].links[0].from_node
    tr=n(t,'ShaderNodeBsdfTransparent',302,-359)
    mix=n(t,'ShaderNodeMixShader',704,126);mix.inputs[0].default_value=factor
    lin(t,tr,0,mix,1);lin(t,surf,0,mix,2);lin(t,mix,0,out,0)
    return m,mix.inputs[0]
def lamp(label,pos,aim,power,w,h,col,gloss=.65,kind='AREA',c=None):
    d=bpy.data.lights.new(label,kind);o=addob(bpy.data.objects.new(label,d),c or env)
    d.energy=power;d.color=col
    if kind=='AREA':
        d.shape='RECTANGLE';d.size=w;d.size_y=h;d.specular_factor=gloss
    elif kind=='SUN':d.angle=w
    elif kind=='SPOT':d.spot_size=w;d.spot_blend=h;d.shadow_soft_size=.13
    o.location=pos;look(o,aim)
    if gloss==0:o.visible_glossy=False
    return o
def world(rgb,energy):
    w=bpy.data.worlds.new('Ambient air')
    w.use_nodes=True;sc.world=w;node=w.node_tree.nodes.get('Background')
    node.inputs[0].default_value=(*rgb,1);node.inputs[1].default_value=energy
    return node
def point(o,xyz):o.location=xyz;return o
def writepos(o,P):
    if o.type=='MESH':
        o.data.vertices.foreach_set('co',np.ascontiguousarray(P,dtype='f').ravel());o.data.update()
    else:
        o.data.attributes['position'].data.foreach_set('vector',np.ascontiguousarray(P,dtype='f').ravel());o.data.update_tag()
def mesharr(name,v,f,ms,ix,c):
    me=bpy.data.meshes.new(name)
    me.vertices.add(len(v));me.vertices.foreach_set('co',np.ascontiguousarray(v,dtype=np.float32).reshape(-1))
    me.loops.add(f.size);me.loops.foreach_set('vertex_index',np.ascontiguousarray(f,dtype=np.int32).reshape(-1))
    me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,f.shape[1],dtype=np.int32))
    for ma in ms:me.materials.append(ma)
    me.polygons.foreach_set('material_index',np.ascontiguousarray(ix,dtype=np.int32))
    me.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool));me.update()
    return addob(bpy.data.objects.new(name,me),c)
def curvearr(name,p,r,ms,ix,c):
    x=strands(name,p,r,ms[0],c,None)
    for ma in ms[1:]:x.data.materials.append(ma)
    attr=x.data.attributes.get('material_index') or x.data.attributes.new('material_index','INT','CURVE')
    attr.data.foreach_set('value',np.ascontiguousarray(ix,dtype='i'))
    return x
def instance(name,source,c= None,parent=None):
    o=empty(name,c or env,parent);o.instance_type='COLLECTION';o.instance_collection=source;return o
def loft(label,p,m,c,par=None,flip=False):
    h,w=p.shape[:2];i,j=np.indices((h-1,w-1));a=(i*w+j).ravel()
    ff=np.stack([a,a+1,a+w+1,a+w],axis=1)
    return mesh(label,p,(ff[:,::-1] if flip else ff).tolist(),m,c,par)
env=group('S · 环境和光')
cables=group('T · 动态载荷')
models=group('G · 飞机与蛛群')
O=arr((0.,-24.,.09))
def space(x,z,d,origin=O):return origin+arr([x*d/23.,d,z*d/23.])
def basis(ax,ay):
    ex=unit(arr(ax));ez=unit(cr(ex,arr(ay)));ey=cr(ez,ex);return np.array([ex,ey,ez]).T
def aiming(o,eye,dir,factor=1.,bank=0.,focus=22.,fstop=14.):
    o.location=eye;look(o,arr(eye)+arr(dir));o.rotation_euler.rotate_axis('Z',bank)
    o.data.lens=122./18.*factor;o.data.sensor_width=2.
    o.data.dof.use_dof=True;o.data.dof.focus_distance=focus;o.data.dof.aperture_fstop=fstop
def phone(f,x,z,ratio=1.,roll=0.,j=.04,focus=22.,fs=14.):
    a=j*(.7*sin(f*.781)+.41*sin(f*.31)+.58*sin(f*.144))
    b=j*(.6*cos(f*.587)+.44*cos(f*.236)+.61*cos(f*.19))
    aiming(hero,O,(x+a,22.77,z+b),ratio,roll+.173*j*sin(f*.203),focus,fs)
def box(label,lo,hi,m,c,parent=None):
    x0,y0,z0=lo;x1,y1,z1=hi
    return mesh(label,[(x,y,z)for z in (z0,z1) for y in (y0,y1)for x in (x0,x1)],[[0,2,3,1],[4,5,7,6],[0,1,5,4],[2,6,7,3],[0,4,6,2],[1,3,7,5]],m,c,parent,False)
def to_screen(x,cam=None):
    from bpy_extras.object_utils import world_to_camera_view
    v=world_to_camera_view(sc,cam or hero,V(x))
    return [round(v[0],5),round(1-v[1],5),round(v[2],4)]
def getmat(o):return o.data.materials[0]
def fixedmat(prefix):return getmat(obj(prefix))
