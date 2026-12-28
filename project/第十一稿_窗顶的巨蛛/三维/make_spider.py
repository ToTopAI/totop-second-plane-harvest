"""Shot 05, The Harvest. Build the window spider, rig and a proof camera in Blender 5.2.
No external texture maps, compositing plates, add-ons or network accesses.
Example: blender -b --factory-startup -P make_spider.py -- save frame=276
"""
import bpy, sys, math, time, os, random, json
from math import cos,sin,pi,tau
from mathutils import Vector as V, Matrix, Euler
from pathlib import Path
import numpy as np
args = {q.split('=')[0]:q.split('=',1)[-1] for q in sys.argv[sys.argv.index('--')+1:]} if '--' in sys.argv else {}
ROOT=Path(__file__).resolve().parent
rng=np.random.default_rng(163181)
random.seed(551)
quick='draft' in args
density=float(args.get('hair','.35' if quick else '1'))
start_clock=time.time()
def log(*a):
    print('   [SPIN %5.1fs]'%(time.time()-start_clock), *a,flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.name='05   /   窗顶的巨蛛   ·   Passenger POV'
sc.render.engine='CYCLES'
sc.render.fps=24
sc.render.filter_size=1.14
sc.frame_start=192
sc.frame_end=299
sc.render.film_transparent=False
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.render.image_settings.color_depth='8'
sc.render.image_settings.compression=30
sc.cycles.max_bounces=4
sc.cycles.diffuse_bounces=1
sc.cycles.glossy_bounces=2
sc.cycles.transmission_bounces=2
sc.cycles.transparent_max_bounces=6
sc.cycles.volume_bounces=1
sc.cycles.use_denoising=True
sc.cycles.denoiser='OPENIMAGEDENOISE'
sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=.018
sc.cycles.sample_clamp_indirect=2.5
sc.cycles.sample_clamp_direct=16
sc.render.use_persistent_data=True
sc.render.use_motion_blur=False
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=.15
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=90.0
bpy.context.preferences.filepaths.save_version=0
try:
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='OPTIX'
    pref.get_devices()
    for d in pref.devices: d.use=d.type=='OPTIX'
    if any(d.use for d in pref.devices): sc.cycles.device='GPU'
except Exception as ex: log('CPU',ex)

def group(label,base=None):
    c=bpy.data.collections.new(label)
    (base or sc.collection).children.link(c)
    return c
BEAST=group('01   巨蛛   /   Aranea')
body=group('01.1   躯干与腹部',BEAST)
eyes=group('01.2   八眼与眼缘',BEAST)
jaws=group('01.3   螯肢、螯牙与触肢',BEAST)
legs=group('01.4   四对步足与趾钩',BEAST)
coat=group('01.5   定向毛发   /   Groom',BEAST)
controls=group('01.6   关节控制   /   Pivots',BEAST)
web=group('02   受力丝与支点')
plane=group('03   红尾客机   /   Size reference')
bg=group('04   巢穴试光   /   Silk and mist')
setcam=group('05   机位与灯光')
def arr(a): return np.asarray(a,dtype=np.float64)
def unit(x): return x/np.maximum(1.e-10,np.linalg.norm(x,axis=-1,keepdims=True))
def clen(x): return np.linalg.norm(x,axis=-1)
def mat_pt(m,p): return np.array(m @ V(p))
Rot=np.array(Euler((.228,.31,.403),'XYZ').to_matrix())
offset=arr((-.135,0,.192))
def G(p): return arr(p)@Rot.T+offset
def back(p): return (arr(p)-offset)@Rot
def xyz(x,y,z):return np.stack(np.broadcast_arrays(x,y,z),axis=-1)
def lerp(a,b,t):return arr(a)+(arr(b)-arr(a))*t
pvt={}
def addob(obj,c,parent=None):
    c.objects.link(obj)
    if parent is not None:
        obj.parent=parent
        obj.matrix_parent_inverse=Matrix.Translation(-V(pvt[parent.name]))
    return obj
def control(name,pos,parent=None,c=None,size=.067):
    o=addob(bpy.data.objects.new(name,None),c or controls,parent)
    pvt[o.name]=arr(pos)
    o.location=pos
    o.empty_display_size=size
    o.empty_display_type='CIRCLE'
    o.show_in_front=False
    return o
origin=control('SPIDER   /   Move complete animal',(0,0,0),size=1.5)
thorax=control('Thorax   /   胸甲',G((0,0,0)),origin,size=.57)
abdroot=control('Abdomen   /   腹柄',G((0,.935,.005)),thorax,size=.34)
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
chitin=paint('Pelt   /   Carbon, layered cuticle',(.012,.013,.015),.367,1.5,0,68,.53,.71,.125)
plate=paint('Plate   /   Creased umber',(.012,.012,.013),.344,1.53,0,104,.581,.65,.19)
fold=paint('Membrane   /   Joints',(.009,.006,.0052),.54,1.45,0,92,.5,.45)
rim=paint('Limbus   /   Eyelid edge',(.012,.012,.014),.334,1.52,0,107,.422,.51,.18)
lens=paint('Lens   /   Wet pigment, no baked highlight',(.003,.004,.005),.139,1.44,0,47,.024,.27,.14)
horn=paint('Horn   /   Hooked obsidian',(.011,.011,.013),.225,1.54,.04,99,.326,.57,.235)
def fibre(label,tone,rough):
    m,t,o=mat(label);m.diffuse_color=(*tone,1)
    h=n(t,'ShaderNodeBsdfHairPrincipled',170,50)
    h.parametrization='COLOR'
    if hasattr(h,'model'):h.model='CHIANG'
    h.inputs['Roughness'].default_value=rough
    h.inputs['Radial Roughness'].default_value=rough+.06
    h.inputs['IOR'].default_value=1.43
    h.inputs['Random Roughness'].default_value=.16
    hi=n(t,'ShaderNodeHairInfo',-750,100)
    ramp=n(t,'ShaderNodeValToRGB',-492,120)
    rr=ramp.color_ramp
    rr.elements[0].position=.18;rr.elements[0].color=(*(arr(tone)*.19),1)
    rr.elements[1].position=1.;rr.elements[1].color=(*(arr(tone)*4.5),1)
    rr.elements.new(.9).color=(*(arr(tone)*1.72),1)
    rr.elements.new(.65).color=(*(arr(tone)*.8),1)
    lin(t,hi,'Random',ramp,0);lin(t,ramp,'Color',h,'Color')
    lin(t,h,0,o,'Surface')
    return m
soft=fibre('Groom   /   Coal undercoat',(.006,.006,.006),.41)
guard=fibre('Groom   /   Nut-brown guard hairs',(.016,.015,.014),.32)
quill=fibre('Groom   /   Light-catching bristles',(.032,.027,.023),.289)
log('Shading ready')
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
def sample(P,N):
    # True area based sampling on the sculpted surface. No latitudinal clumps on poles.
    p=P[:-1];a=np.roll(p,-1,1)-p;b=P[1:]-p
    area=clen(np.cross(a,b)).ravel()
    r=rng.choice(area.size,N,p=area/area.sum())
    i,j=np.divmod(r,p.shape[1]);k=(j+1)%p.shape[1]
    u,v=rng.random((2,N,1))
    e=P[i,j];f=P[i,k];g=P[i+1,j];h=P[i+1,k]
    pos=(1-v)*(e*(1-u)+f*u)+v*(g*(1-u)+h*u)
    normal=unit(np.cross((f-e)*(1-v)+(h-g)*v,(g-e)*(1-u)+(h-f)*u))
    return pos,normal,(i+v.ravel())/(P.shape[0]-1)
markers=[]
def groom(label,P,parent,count,length,width,flow='leg',lift=.45,keep=None,spread=.17,thick=1):
    if density<=0:return
    pos,norm,t=sample(P,max(8,int(count*density)))
    if isinstance(flow,str) and flow=='leg':
        axis=P.mean(axis=1)
        D=unit(np.gradient(axis,axis=0))[np.minimum((t*len(P)).astype(int),len(P)-1)]
        k=np.minimum(1,(np.minimum(t,1-t)+.035)*8.5)
        valid=(t>.035)&(t<.959)
    else:
        D=flow(pos,norm) if callable(flow) else np.broadcast_to(arr(flow),pos.shape).copy()
        k=np.full_like(t,1.)
        valid=k>0
    if keep:
        gain=keep(pos,norm);valid&=gain>.03;k*=gain
    pos=pos[valid];norm=norm[valid];t=t[valid];D=D[valid];k=k[valid,None]
    N=len(pos)
    if N<1:return
    x,y,z=pos.T
    # Broken directional locks and tapered hairs. Comb field is continuous in world space.
    wav=xyz(np.sin(y*32+x*17)+.5*np.cos(z*75+x*31),np.cos(z*27-y*24)+.55*np.sin(70*x+y*34),np.sin(x*32.3+z*16.2)+.53*np.sin(64*y+42*z))
    D=unit(D+wav*spread)
    D=unit(D-(D*norm).sum(axis=1,keepdims=True)*norm)
    side=unit(np.cross(D,norm))
    selector=rng.random(N)
    for ll,material,mask,scale,wd,lo in [(0,soft,selector<.56,.59,.76,.79),(1,guard,(selector>=.56)&(selector<.96),1.,1.,1.),(2,quill,selector>=.96,1.63,1.56,1.47)]:
        num=int(mask.sum())
        if num==0:continue
        base=pos[mask];out=norm[mask];fwd=D[mask];lat=side[mask]
        rand=lambda s:rng.normal(0,s,(num,1))
        L=length*k[mask]*scale*np.clip(1+rand(.2)+.174*wav[mask,:1],.39,1.6)
        W=width*wd*thick*1.02*np.clip(1+rand(.23),.45,1.6)
        if density<.7:W*=min(1.4,(1/density)**.24)
        fwd=unit(fwd+lat*rand(.19+.04*ll))
        normal_weight=lift*lo*np.clip(1+rand(.28),.44,1.85)
        tip=rand(.104)*lat+rand(.072)*out
        bend=rand(.055)*lat+rand(.052)*out
        P0=base-out*W*1.6
        pts=[]
        samples=5 if ll==0 else 6
        for u in np.linspace(0,1,samples):
            pt=P0+L*(fwd*(u*(.79+.21*u))+out*normal_weight*(u*(1.54-.61*u))+tip*u**2+bend*np.sin(4.75*u)*u)
            pts.append(pt)
        strand=strands(label+[' · 绒',' · 披毛',' · 感毛'][ll],np.stack(pts,1),W*(1-np.linspace(0,1,samples)**1.12+.035),material,coat,parent)

# irregular desquamation, weathered surface and extra microrelief
def scale_shell(m,f,amt):
    t=m.node_tree;shader=next(s for s in t.nodes if s.type=='BSDF_PRINCIPLED')
    uv=next(s for s in t.nodes if s.type=='TEX_COORD')
    old=next(s for s in t.nodes if s.type=='BUMP')
    old.inputs['Distance'].default_value=.89/f
    old.inputs['Strength'].default_value=.67
    no=n(t,'ShaderNodeTexNoise',-1471,-730);lin(t,uv,'Object',no,'Vector')
    no.inputs['Scale'].default_value=12.6;no.inputs['Detail'].default_value=4.8;no.inputs['Roughness'].default_value=.68
    d=n(t,'ShaderNodeVectorMath',-1180,-716);d.operation='SCALE';d.inputs['Scale'].default_value=.092;lin(t,no,'Color',d,0)
    u=n(t,'ShaderNodeVectorMath',-923,-714);u.operation='ADD';lin(t,d,0,u,0);lin(t,uv,'Object',u,1)
    v=n(t,'ShaderNodeTexVoronoi',-693,-810);v.feature='DISTANCE_TO_EDGE'
    v.inputs['Scale'].default_value=f*.33
    lin(t,u,0,v,'Vector')
    h=n(t,'ShaderNodeMapRange',-392,-717);h.inputs['From Min'].default_value=.006;h.inputs['From Max'].default_value=.107
    lin(t,v,'Distance',h,0)
    bump=n(t,'ShaderNodeBump',-146,-669)
    bump.inputs['Strength'].default_value=amt
    bump.inputs['Distance'].default_value=.301/f
    lin(t,h,0,bump,'Height');lin(t,old,0,bump,'Normal');lin(t,bump,0,shader,'Normal')
    shader.inputs['Coat Weight'].default_value=.088
    shader.inputs['Coat Roughness'].default_value=.235
for m,scal,amt in [(chitin,51,.54),(plate,76,.46),(horn,112,.22),(rim,72,.16)]:scale_shell(m,scal,amt)

# ---- Wide, compressed shield. One continuous surface forms both ridges over
# the recessed eye field. Longitudinal folds trail from shield to the abdomen.
def S(t):return np.sign(t)*np.abs(t)**.849
def shape_at(a,b):
    q=np.cos(b)
    y=np.sin(a)
    x=np.cos(a)
    zz=np.sin(b)
    u=S(x)*q
    v=S(y)*q
    z=S(zz)
    front=np.maximum(0,-y)**4
    w=np.abs(u)
    def g(d,sd):return np.exp(-np.square(d/sd))
    eye=.351-.14*w-.32*w**3
    groove=g(z-eye,.26)*front
    rim=g(z-eye-.293,.14)*front
    cheek=g(z-eye+.286,.123)*front
    arch=g(z-eye-.601,.117)*front
    base=(1-.041*z)*(.994+.104*(-v))
    ridge=(.114*rim+.126*cheek-.057*groove-.025*arch)
    ridge+=.092*g(u,.104)*front*g(z+.021,.421)
    fold=(.021*np.cos(13.*a+1.52*b)+.012*np.sin(21*a+2*b))*(1-z*z)*(.4+.77*(1-front))
    fold+=.011*np.sin(25*z+3*u+5*v)*np.sin(11*v+3*u)+.0047*np.sin(67*z-9*u+6*v)*np.cos(19*v+8*u)
    fold+=.0017*np.sin(101*u-13*z+1.8*np.sin(32*v))*np.sin(127*z+30*v)
    fold+=.0037*np.sin(54*u-26*v+21*z+2.3*np.cos(19*z+11*u))*np.cos(27*z-5*v)*np.cos(64*z-19*u)
    r=base+fold+ridge
    neck=.058*g(u,.125)*g(v-.04,.418)*np.maximum(z,0)
    return xyz(1.094*u*r,1.001*v*r,.662*z*(1+fold*1.6)+.051*v-neck-.035*w*w)
aa,bb=np.meshgrid(np.linspace(0,tau,368,endpoint=False),np.linspace(-pi*.4999,pi*.4999,183))
head=G(shape_at(aa,bb))
surface('Keel   /   头胸甲与眼窝',head,chitin,body,thorax)
def armor_edge(label,path,r0,par=thorax,collection=body):
    rads=[r0*(.018+.96*sin(pi*t)**.584) for t in np.linspace(0,1,len(path))]
    return tube(label,path,rads,plate,collection,par,22,58,.662,.19)
for s in (-1,1):
    # Molded ridges run past and behind the ocular field; the outer tips form a flange.
    for j,(tilt,rad) in enumerate([(.498,.016),(.037,.019),(.668,.009),(.764,.007)]):
        pts=[]
        for w in np.linspace(.067,1.76-j*.062,18):
            h=tilt-.185*w+.103*w*w+.032*math.sin(w*11+j)
            pos=shape_at(-pi/2+s*w,h)
            pts.append(G(pos+arr((.009*s,-.005,.0009))))
        armor_edge('Scute '+str(j)+'.'+str(s),pts,rad)
    for j in range(7):
        # Individual raised strakes instead of a continuous polished sphere.
        p=np.linspace(-1.39+abs(j-3)*.096,.6,19)
        q=np.linspace(.548+.082*j,.519+.045*j,19)+.127*np.sin(p*3.31+j*.55)
        a=-pi/2+s*(p+pi/2+.76-.076*j)
        P=G(shape_at(a,q))
        armor_edge('Plica '+str(s)+'.'+str(j),P,.009+.0045*cos(j*4.34))
markers=[]
for s in [-1,1]:
    for index,(ang,ht,r) in enumerate([(.122,.298,.058),(.223,.221,.035),(.337,.244,.073),(.478,.211,.034)]):
        a=-pi/2+ang*s
        cen=shape_at(a,ht)
        N=unit(np.cross(shape_at(a+.009,ht)-shape_at(a-.009,ht),shape_at(a,ht+.007)-shape_at(a,ht-.007)))
        A=unit(.45*N+.55*arr((s*ang,-1.,.067)))
        U=unit(np.cross((0,0,1),A));B=np.cross(A,U)
        cp=cen+A*(.278*r)
        cc=G(cp);lab=('L' if s>0 else 'R')+'.'+str(index+1)
        markers.append((cc,r))
        for jj,(ma,k,d) in enumerate([
            (chitin,[1.66,1.406,1.225,1.148,1.055,1.025],[-.85,-.193,.068,.172,.208,.214]),
            (rim,[1.127,1.041,1.011,.984,.962,.906],[.123,.237,.277,.291,.251,.208])]):
            theta=np.linspace(0,tau,72,endpoint=False)
            angv=np.cos(theta)[:,None]*U+np.sin(theta)[:,None]*B
            ring=[]
            for ii,(rk,dep) in enumerate(zip(k,d)):
                nr=.016*np.sin(7*theta+cp[0]*6)+.012*np.cos(13*theta+jj)+.005*np.sin(29*theta+ii*.3)
                nz=.065*np.sin(4*theta+.25)+.043*np.sin(8*theta+jj)+.019*np.sin(23*theta)
                ring.append(G(cp+r*((rk+nr)[:,None]*angv+(dep+nz)[:,None]*A)))
            surface(('Rim ' if jj==0 else 'Cuticle collar ')+lab,np.array(ring),ma,eyes,thorax,False)
        oval('Cornea   /   '+lab,cp,(r,r*.95,r*.933),lens,eyes,thorax,76,52,None,True)
def faceflow(p,nor):
    x,y,z=back(p).T
    return xyz(x*1.48,1.+.21*x*x,-.093+.36*np.tanh(z*5.21))@Rot.T
def headmask(p,nor):
    x,y,z=back(p).T
    m=np.clip(.095+(np.abs(x)*.805+np.abs(z)*.43+y*.48-.18),.08,.77)
    for c0,r in markers:m=np.minimum(m,np.clip((clen(p-c0)-r*1.33)/.057,.0,1.))
    return m
groom('甲侧',head,thorax,8300,.17,.0016,faceflow,.295,headmask,.29)
def spurs(label,starts,directions,lengths,radii,p,coll):
    for i,(a0,d0,ll,r0) in enumerate(zip(starts,directions,lengths,radii)):
        d0=unit(d0)
        sk=unit(np.cross(d0,[.094,-.91,.12]))
        roots=np.array([a0+d0*ll*q+sk*ll*.064*sin(q*3.76) for q in [-.066,.042,.27,.65,1]])
        tube(label+' '+str(i),roots,[r0*.552,r0,r0*.57,r0*.238,.00035],horn,coll,p,11,9,.807,.102)
for s in [-1,1]:
    points=np.linspace(.515,1.64,21)+rng.normal(0,.019,21)
    spurs('Supraorbital bristles',G(shape_at(-pi/2+s*points,.79+rng.normal(0,.056,len(points)))),
          arr([(s*rng.uniform(.25,.81),rng.uniform(.08,.76),rng.uniform(.224,1.)) for i in points])@Rot.T,
          rng.uniform(.133,.332,len(points)),rng.uniform(.0066,.021,len(points)),thorax,body)
def abdomen(v,a,b):
    x,y,z=v.transpose(2,0,1)
    w=1+.072*y+.034*np.cos(11*y+.3*z)*np.abs(x)+.017*np.cos(18*y+.5*x)*np.abs(x)+.013*np.cos(18*a+1.8*b)*(1-z*z)
    return xyz(x*w,y,z*w+.039*np.sin(y*2.1)+.068*y)
rump=oval('Opisthosoma   /   腹部',(-.618,2.334,.466),(1.398,1.923,1.327),chitin,body,abdroot,178,126,abdomen,True)
groom('腹侧',rump,abdroot,16200,.128,.00197,lambda p,d:xyz(back(p)[:,0]*.49,1.36,-.031+back(p)[:,2]*.06)@Rot.T,.253,None,.21)
oval('Pedicel   /   腹柄',(0,1,.08),(.542,.648,.43),fold,body,thorax,44,28,None,True)
oval('Ventral sternum   /   胸板',(0,.03,-.388),(.704,.766,.224),plate,body,thorax,69,42,None,True)
for s in [-1,1]:
    for idx,d in enumerate([.18,.43]):
        tube('Spinneret '+str(idx)+'.'+str(s),[(s*d-.32,3.71,-.08),(s*d-.32,3.951,-.074),(s*d*1.18-.32,4.119,-.084),(s*d*1.24-.32,4.27-.1*idx,-.086)],[.172,.135,.095,.052],plate,body,abdroot,26,16,1,.047,True)


# ---- Hardened chelicerae. Left near, right flexed into depth.
palps={};fangs={}
def striate(P,amp,phase):
    u=np.linspace(0,tau,P.shape[1],endpoint=False)[None,:]
    t=np.linspace(0,1,P.shape[0])[:,None]
    m=P.mean(axis=1,keepdims=True)
    b1=(.44*np.sin(17*u+1.76*t+phase)+.244*np.sin(31*u-.34*t+phase*.4)+.177*np.sin(51*u+t*2)+.187*np.sin(26*u+1.03*t)+.13*np.sin(71*u+2.4*t))
    b2=(.22*np.cos(11*u+np.sin(14*t+phase))+.119*np.cos(39*u+np.sin(49*t+u*3)))
    return m+(P-m)*(1+amp*(b1+b2)[:,:,None])
pincers=[]
for s in (-1,1):
    lab='L' if s>0 else 'R'
    pivot=control('Chelicera.'+lab,G((s*.421,-.788,-.181)),thorax)
    fangs[s]=pivot
    start=G((s*.402,-.839,-.258))
    a0=G((s*.442,-.987,-.288))
    if s<0:
        base=arr((-.254,-1.498,-.467))
        basepath=arr([start+arr((0,.087,.172)),start,a0,(-.212,-1.229,-.261),(-.246,-1.391,-.37),base,base+arr((.0,-.022,-.048))])
        hookpath=arr([base+arr((0.,.073,.15)),base+arr((.0,.016,.028)),(-.345,-1.592,-.665),(-.439,-1.761,-.927),(-.474,-1.845,-1.223),(-.438,-1.899,-1.545),(-.373,-1.946,-1.766),(-.284,-1.975,-1.93)])
    else:
        base=arr((.563,-1.007,-.65))
        basepath=arr([start+arr((0,.106,.15)),start,a0,(.551,-.88,-.423),(.57,-.945,-.554),base,base+arr((-.016,-.022,-.041))])
        hookpath=arr([base+arr((.026,.022,.159)),base+arr((.005,-.004,.016)),(.587,-1.132,-.792),(.553,-1.308,-.981),(.489,-1.5,-1.115),(.392,-1.744,-1.246),(.289,-1.988,-1.322),(.202,-2.177,-1.371)])
    basis=striate(sweep(basepath,[.157,.229,.278,.295,.3,.286,.253],180,66,.968,.025,.047),.157,2*s)
    surface('Paturon   /   螯基.'+lab,basis,plate,jaws,pivot)
    groom('螯基.'+lab,basis,pivot,1550,.082,.00141,'leg',.265,None,.212)
    ring=basis[-16:].copy()
    centers=ring.mean(axis=1,keepdims=True)
    ring=centers+(ring-centers)*(1+.026*np.sin(np.linspace(0,pi,len(ring))))[:,None,None]
    surface('Hardened lip '+lab,ring,rim,jaws,pivot,False)
    mk=oval('Fang socket.'+lab,base,(.252,.218,.176),fold,jaws,pivot,52,39)
    tooth=control('Fang.'+lab,base,pivot,size=.078)
    radii=[.168,.211,.209,.182,.139,.091,.038,.0015]
    blade=striate(sweep(hookpath,radii,111,88,.811,.014,.071,axis=[0,1,0]),.044,.4*s)
    surface('Hook   /   黑螯牙.'+lab,blade,horn,jaws,tooth)
    pincers.append((lab,hookpath))
    starts=[];directions=[];lengths=[];r0s=[]
    for j in np.linspace(27,69,21,dtype=int):
        v=blade[j]
        d=unit(np.array([-s,-.18,-.06]))
        ii=np.argmax(v@d)
        cc=v[ii]
        starts.append(cc)
        directions.append(arr((-.57*s,-.09,-1.))+rng.normal(0,.132,3))
        lengths.append((1-(j-27)/62)*rng.uniform(.072,.126))
        r0s.append((1-(j-27)/73)*rng.uniform(.0089,.0176))
    spurs('Inner comb.'+lab,starts,directions,lengths,r0s,tooth,jaws)
    st=G((s*.753,-.546,-.11))
    if s<0:
        pp=arr([st,(-.794,-.993,-.126),(-.954,-1.178,-.253),(-.939,-1.396,-.402),(-.865,-1.571,-.556),(-.857,-1.701,-.84),(-.872,-1.779,-1.154)])
    else:
        pp=arr([st,(.876,-.395,-.339),(.994,-.542,-.418),(1.112,-.686,-.561),(1.193,-.774,-.704),(1.22,-.92,-.927),(1.144,-1.085,-1.146)])
    pa=control('Palp.base.'+lab,pp[0],thorax)
    for j,(p0,p1,r0,r1) in enumerate(zip(pp[:-1],pp[1:],[.143,.148,.122,.119,.107,.061],[.132,.121,.105,.105,.064,.0012])):
        if j==3:palps[s]=pa=control('Palp.tibia.'+lab,p0,pa)
        if j==4:pa=control('Palp.tarsus.'+lab,p0,pa)
        vv=p1-p0
        mid=(p0+p1)*.5+arr((.018*s,-.009,.008))*(.58 if j<4 else 1.)
        seg=striate(sweep([p0-.15*vv,lerp(p0,mid,.29),mid,lerp(mid,p1,.74),p1+.046*vv],[r0*.70,r0,r0*.66+r1*.45,r1*.756+r0*.234,r1],64,22,.874,.116),.078,1.76*j)
        surface('Palp '+lab+'.'+str(j),seg,plate if j<5 else horn,jaws,pa)
        if j<5:
            oval('Palp joint '+lab+'.'+str(j),p0,[r0*.87]*3,fold,jaws,pa)
            groom('触肢.'+lab+str(j),seg,pa,485,.113,.00183,'leg',.354,None,.242)
            pp0,nn0,tt=sample(seg,7)
            spurs('Palp guards',pp0,.39*nn0+unit(vv),rng.uniform(.046,.139,len(pp0)),rng.uniform(.0035,.0115,len(pp0)),pa,jaws)
log('Corneas and paired blades',len(markers),len(coat.objects))

# ---- One articulated 7-segment chain per leg. Left is the animal's left. -------
# The endpoints were blocked against the portrait film gate. Y separates legs in depth.
sockets=[(.625,-.549,-.181),(.832,-.222,-.156),(.832,.159,-.14),(.664,.554,-.133)]
paths={
'L1':[(1.076,-.648,-.333),(1.376,-.827,-.147),(2.754,-1.3,.298),(2.572,-1.377,-.20),(.857,-1.929,-1.531),(.566,-2.025,-2.089),(.664,-2.121,-2.54)],
'L2':[(1.03,-.32,-.19),(1.26,-.409,-.056),(2.694,-.497,.339),(2.93,-.52,.115),(3.324,-.63,-1.08),(3.212,-.83,-1.809),(3.017,-.94,-2.168)],
'L3':[(.917,.407,.055),(1.095,.566,.232),(3.01,1.206,1.185),(3.337,1.327,1.103),(4.234,1.39,.121),(4.033,1.42,-.573),(3.856,1.41,-.924)],
'L4':[(.737,.822,.229),(.983,1.08,.57),(2.431,1.998,2.184),(2.739,2.337,2.404),(3.651,2.781,2.948),(4.097,3.057,2.965),(4.34,3.27,2.773)],
'R1':[(-1.018,-.816,-.244),(-1.319,-.941,-.262),(-2.249,-1.234,.168),(-2.461,-1.397,-.08),(-3.32,-2.119,-2.365),(-2.529,-2.423,-4.212),(-1.832,-2.577,-4.977)],
'R2':[(-1.263,-.41,-.118),(-1.48,-.29,-.061),(-2.231,.148,.718),(-2.513,.171,.639),(-3.474,.252,-.201),(-3.676,.107,-.895),(-3.656,-.028,-1.32)],
'R3':[(-1.29,-.316,.294),(-1.877,-.99,.79),(-2.827,-2.623,2.01),(-2.45,-3.322,2.64),(.198,-3.966,2.487),(2.612,-3.799,1.65),(3.609,-3.317,.932)],
'R4':[(-.998,.693,.32),(-1.204,.841,.526),(-2.02,1.328,2.763),(-2.322,1.58,3.056),(-3.633,1.816,3.629),(-4.2,2.057,3.562),(-4.423,2.125,3.251)]
}
tarsal={};artic={};anchors={};fronttouch=None
seg_ids=['Coxa','Trochanter','Femur','Patella','Tibia','Metatarsus','Tarsus']
def leg_hair_spines(label,P,ctrl,radius,n):
    # sparse outer guard spines protrude further than the undercoat
    if density<=0:return
    pt,nn,t=sample(P,int(n*min(1.,density*1.6)))
    mask=(t>.17)&(t<.92)
    pt=pt[mask];nn=nn[mask];t=t[mask]
    axis=P.mean(axis=1)
    D=unit(np.gradient(axis,axis=0))[np.minimum((t*len(P)).astype(int),len(P)-1)]
    ln=rng.uniform(.99,1.71,(len(pt),1))*radius
    curve=np.stack([pt+ln*(D*v+.635*nn*(1.45*v-.51*v*v)) for v in (0,.29,.66,1.)],1)
    strands('Tactile spines '+label,curve,(.0039+radius*.004)*arr([1,.849,.493,.024]),quill,coat,ctrl)
for lab,points in paths.items():
    s=1 if lab[0]=='L' else -1
    i=int(lab[1])-1
    first=np.array(sockets[i]);first[0]*=s
    pts=arr([G(first),*points])
    ctrl=thorax
    artic[lab]=[]
    factor=1.794 if lab=='R3' else [1.391,1.106,1.271,1.337][i]
    for j,name in enumerate(seg_ids):
        a=pts[j];b=pts[j+1];delta=b-a;L=clen(delta);t=unit(delta)
        ctrl=control(lab+'.'+str(j+1)+'   /   '+name,a,ctrl,size=.092 if j<5 else .057)
        artic[lab].append(ctrl)
        r0=arr([.196,.165,.153,.173,.157,.119,.082])[j]*factor
        r1=arr([.182,.144,.149,.141,.106,.073,.047])[j]*factor
        bend=unit(np.cross((0,-1,0),t))*([0.,-.02,.058,.038,.077,.037,.037][j])*s
        if j in (2,4):bend+=arr((0,-.027,0))
        if j==6:bend*=.48
        grid=tube(lab+'   /   '+name,[a-t*r0*.15,a+t*r0*.5,lerp(a,b,.38)+bend*.82,lerp(a,b,.66)+bend,b-t*r1*.52,b+t*r1*.16],[r0*.819,r0,r0*.87+r1*.24,r1*.73+r0*.30,r1,r1*.79],chitin if j not in [0,1,3] else plate,legs,ctrl,54 if j>1 else 32,35 if j>1 else 18,.916,.134)
        ball=oval('Hinge '+lab+'.'+str(j),a,(r0*.84,r0*.892,r0*.859),fold,legs,ctrl,32,22)
        # flared annulus at the end of each segment protects the membranous joint
        if j>0:
            cap=tube('Condyle '+lab+'.'+str(j),[a,a+t*r0*.27,a+t*r0*.43,a+t*r0*.68],[r0*.902,r0*1.03,r0*1.046,r0*.954],plate,legs,ctrl,38,13,.964,.063)
        groom(lab+' '+name,grid,ctrl,int((453*L+231)*factor),.027+.596*r0,.00195,'leg',.296,None,.28)
        if j>=2:
            tail,nr,ut=sample(grid,int(8+7.2*L))
            spurs('Guard hook '+lab,tail,.67*nr+.65*t,.72*r0*rng.uniform(.61,1.844,len(tail)),rng.uniform(.007,.019,len(tail)),ctrl,legs)
        if 2<=j<=6:leg_hair_spines(lab+' '+name,grid,ctrl,r0,int(57*L+14))
    tarsal[lab]=ctrl
    fp=pts[-1];T=unit(fp-pts[-2])
    if lab=='L1':
        claw=fp+arr([[.016,.0,.043],[-.01,-.004,-.006],[-.006,-.011,-.063],[.027,-.014,-.118],[.077,-.015,-.153],[.121,-.011,-.143]])
        fronttouch=pts[-2]+arr((-.092,-.067,.027))
    else:
        inward=unit(arr([-fp[0],0,-.93-fp[2]])-.21*T)
        claw=fp+arr([-.055*T,.012*T,.076*T+inward*.014,.104*T+inward*.047,.111*T+inward*.089,.089*T+inward*.139])
    tube(lab+'   /   Main hook',claw,[.044,.05,.04,.028,.014,.0014],horn,legs,ctrl,28,32,.807,.033)
    aux=fp+(claw-fp)*.831
    aux[:,1]+=np.linspace(.021,.058,6)
    tube(lab+'   /   Paired hook',aux,[.036,.034,.029,.021,.012,.0013],horn,legs,ctrl,24,25,.781,.026)
    anchors[lab]=claw[3]+arr([0.,.031,0.])
log('Legs',len(artic),'and plucking point',fronttouch)

# ---- The jet is its own object hierarchy; all contact points are in 3D. --------
milk=paint('Airframe enamel',(.52,.56,.633),.293,1.49,.22,0,coatwt=.15,emission=(.038,.052,.07))
metal=paint('Aluminium   /   edges',(.37,.398,.42),.298,1.5,.65)
red=paint('Vertical stabilizer   /   vermilion',(.63,.0105,.008),.319,1.49,.12,0,coatwt=.2,emission=(.088,.004,.002))
smoke=paint('Cockpit and cabin glazing',(.008,.019,.03),.21,1.53,.2,0,coatwt=.35)
intake=paint('Nacelle   /   fan',(.012,.015,.019),.5)
silk=paint('Silk   /   taut cable',(.341,.416,.51),.286,1.49,.23,0,coatwt=.16,emission=(.132,.158,.191))
veil=paint('Silk   /   thinner branches',(.265,.31,.362),.379,1.53,.19,0,coatwt=.11,emission=(.041,.052,.076))
fine=paint('Silk   /   under tension',(.578,.626,.715),.316,1.47,.22,0,coatwt=.12,emission=(.143,.156,.169))
jet0=arr((-.155,-1.565,-2.338))
jet=control('JET   /   Red tail',jet0,None,plane,size=.15)
Jmat=np.array(Euler((.315,-.368,.771),'XYZ').to_matrix())
def J(p):return jet0+arr(p)@Jmat.T
def jm(label,p0,rad,m,az=20,mer=12):
    p=ellgrid(p0,rad,az,mer)
    return surface(label,J(p),m,plane,jet)
def airfoil(label,points,thickness,ma,up):
    half=arr(thickness)[:,None]*arr(up)
    m=len(points);vtx=np.concatenate([arr(points)+half,arr(points)-half])
    faces=[list(range(m)),list(reversed(range(m,m*2)))]+[[i,m+i,m+(i+1)%m,(i+1)%m] for i in range(m)]
    return mesh(label,J(vtx),faces,ma,plane,jet,False)
# 47.5 m twinjet, upswept nose and aft pressure cone
xg=[-.263,-.253,-.238,-.22,-.19,-.15,-.116,.006,.12,.161,.208,.245,.264]
zg=[-.0037,-.002,-.0008,.0,0,0,0,0,.001,.003,.008,.014,.016]
rr=[.0008,.013,.02,.0236,.0244,.0248,.0248,.0248,.0247,.022,.015,.0076,.002]
fuselage=sweep(np.stack([xg,np.zeros(len(xg)),zg],1),rr,50,72,1.02,.0,0)
surface('Fuselage   /   front points down-left',J(fuselage),milk,plane,jet)
jm('Flight deck',(-.231,0,.0089),(.0153,.0237,.0091),smoke,32,18)
for s in (-1,1):
    airfoil('Wing '+str(s),[(-.068,0,0),(.074,.179*s,.015),(.098,.204*s,.021),(.116,.204*s,.021),(.059,.045*s,-.006),(.058,0,-.006)],[.004,.0014,.0009,.0009,.004,.005],milk,(0,0,s))
    airfoil('Winglet '+str(s),[(.095,.202*s,.021),(.113,.211*s,.038),(.12,.211*s,.038),(.116,.203*s,.021)],[.0011]*4,milk,(0,s,0))
    airfoil('Tailplane '+str(s),[(.17,0,.009),(.239,.075*s,.017),(.257,.075*s,.017),(.22,0,.009)],[.0022,.0008,.0008,.0022],milk,(0,0,s))
    eng=sweep([(-.068,s*.079,-.021),(-.059,s*.079,-.021),(-.043,s*.079,-.021),(-.025,s*.079,-.021),(-.017,s*.079,-.021)],[.0165,.018,.017,.014,.0104],26,18)
    surface('Nacelle '+str(s),J(eng),milk,plane,jet)
    jm('Inlet '+str(s),(-.0681,s*.079,-.021),(.0016,.0143,.0143),intake,20,12)
    jm('Fan hub '+str(s),(-.0701,s*.079,-.021),(.002,.003,.003),metal)
    jm('Pylon '+str(s),(-.018,s*.079,-.007),(.031,.004,.019),metal)
    for w,x in enumerate(np.linspace(-.188,.136,37)):
        if w in (2,17,34):continue
        jm('Window.%s.%02d'%(s,w),(x,s*.02483,.00328),(.00286,.00103,.00364),smoke,8,7)
airfoil('Vertical stabilizer',[(.125,0,.022),(.215,0,.050),(.24,0,.102),(.26,0,.102),(.249,0,.02)],[.0026,.0024,.0015,.0015,.003],red,(0,1,0))
# The critical line is fitted directly to the moving claw and sling with animated
# shape keys. Auxiliary fibers share the exact same anchors.
latch=J((.032,.0,.0324))
for j0,x0 in enumerate([-.052,-.043,.052,.065]):
    rope=J([(.032,0,.0324),(x0,-.021,.016),(x0,-.027,-.004),(x0,-.012,-.023),(x0,.009,-.026),(x0,.026,-.004),(x0,.017,.021),(.032,0,.0324)])
    tube('Underbody sling '+str(j0),rope,[.0014]*8,silk,web,jet,9,36,.85,.02)
def silkbridge(lab,a,b,sag,w,ma,coll=web,par=None):
    path=[a,lerp(a,b,.27)+arr(sag)*.817,lerp(a,b,.5)+sag,lerp(a,b,.79)+arr(sag)*.74,b]
    return tube(lab,path,[w*1.23,w,w*.9,w,w*1.2],ma,coll,par,9,24,.904,.03)
supports={}
# Feet clasp a pair of anchor strands, arranged in depth, with different loads.
for k,p in anchors.items():
    if k=='L1':continue
    si=1 if k[0]=='L' or k=='R3' else -1
    i=int(k[1])-1
    dest1=p+arr((si*(2.54+i*.15),1.77,2.21+i*.28))
    dest2=p+arr((si*(1.72-i*.14),3.42,-1.69+i*.21))
    if k=='R1':dest2=arr((1.23,1.97,-6.103))
    for m,b in enumerate([dest1,dest2]):
        silkbridge('Foot contact '+k+'.'+str(m),p,b,(0,.05,-.054),.006,veil)
        for ix in range(4):
            spread=rng.normal(0,.11,3)
            silkbridge(k+' filament',p+rng.normal(0,.012,3),b+spread,(.0,.028,-.091-rng.uniform(.0,.09)),rng.uniform(.0009,.0032),veil)
    supports[k]=(dest1,dest2)
log('Airliner and silk attachments')

# ---- scene light and fully optical phone zoom --------------------------------
def look(o,target):o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
def area(label,pos,aim,power,sizex,sizey,color,spec=.1,spread=pi):
    d=bpy.data.lights.new(label,'AREA')
    o=addob(bpy.data.objects.new(label,d),setcam)
    d.energy=power;d.color=color;d.shape='RECTANGLE';d.size=sizex;d.size_y=sizey;d.spread=spread
    d.specular_factor=spec
    if spec<.001:o.visible_glossy=False
    o.location=pos;look(o,aim)
    return o
area('01   Aperture | edge',(5.672,5.87,4.903),(0,-.5,.1),693,2.44,1.483,(.78,.889,1.),.89)
area('02   Bounce | wet silk',(-4.05,-3.5,1.86),(-.25,-.55,-.5),108,3.0,4.85,(.70,.814,1.),0)
area('03   Distant cool fill',(1.35,-5.78,3.15),(0,-1,0),158,6.,2.4,(.965,.878,.79),0)
area('04   Threads | rim',(3.77,-1.38,1.089),(.42,-1.35,-.65),66,.84,3.21,(.91,.954,1.),0)
area('05   Blue reflected haze',(-.51,-1.51,-4.35),(0,0,-.86),60,4.8,3.8,(.45,.625,.78),0)
area('06   Eye line | high slit',(.0,-6.25,3.85),(0,-1,.13),49,5.1,.52,(.887,.927,1.),0)
# A single irregular opening reflected in the corneas, seen by glossy rays only.
card,nt,oo=mat('Day crack   /   Thin distant sky')
ce=n(nt,'ShaderNodeEmission',0,0)
ce.inputs['Color'].default_value=(.73,.856,1.,1);ce.inputs['Strength'].default_value=24.
lin(nt,ce,0,oo,0)
if hasattr(card.cycles,'emission_sampling'):card.cycles.emission_sampling='NONE'
def sky_opening():
    X=np.linspace(-7,8.3,90)
    h=1.28*np.sin(np.linspace(0,pi,len(X)))**.75
    z=6.4+.077*X+.28*np.cos(.5*X)
    a=xyz(X,-10.,z-.52*h+.054*np.sin(18*X))
    b=xyz(X,-10.,z+.49*h+.08*np.cos(11*X))
    obj=mesh('Sliver of daylight reflected in the eyes',np.concatenate([a,b[::-1]]),[list(range(len(b)*2))],card,setcam)
    for attr in ['visible_camera','visible_diffuse','visible_shadow','visible_volume_scatter','visible_transmission']:setattr(obj,attr,False)
sky_opening()
sc.world=bpy.data.worlds.new('Ambient from the nest')
sc.world.use_nodes=True
wn=sc.world.node_tree;ws=wn.nodes.get('Background')
ws.inputs[0].default_value=(.32,.427,.59,1)
ws.inputs[1].default_value=.123
wo=wn.nodes.get('World Output')
lightpath=n(wn,'ShaderNodeLightPath',-350,-120)
mix=n(wn,'ShaderNodeMixShader',270,-80)
sky=n(wn,'ShaderNodeBackground',-22,-224)
sky.inputs[0].default_value=(.13,.19,.258,1);sky.inputs[1].default_value=.78
lin(wn,lightpath,0,mix,0);lin(wn,ws,0,mix,1);lin(wn,sky,0,mix,2);lin(wn,mix,0,wo,0)
def camera(name,pos,aim,f,focus,fstop):
    d=bpy.data.cameras.new(name)
    o=addob(bpy.data.objects.new(name,d),setcam)
    o.location=pos;look(o,aim);d.lens=f;d.clip_start=.025;d.clip_end=220
    d.sensor_fit='HORIZONTAL';d.sensor_width=36;d.display_size=.36
    d.dof.use_dof=True;d.dof.focus_distance=focus;d.dof.aperture_fstop=fstop
    d.passepartout_alpha=1
    return o
hero=camera('A   /   乘客手动变焦',(0,-24.,.09),(-.016,-1.23,-1.235),242.,22.92,3.9)
full=camera('B   /   全身检查',(0,-24,.09),(-.28,-1.23,-.4),88.,23.,2.8)
side=camera('C   /   四分之三',(12.0,-17.9,5.9),(.28,.49,-.48),72,21.8,2.65)
sc.camera=hero
hero.data.sensor_width=2.
rimbox=area('Wet ridges',(3.1,-.733,3.32),(.035,-1.24,-.312),266,.871,.253,(.727,.813,.93),.48)
kicker=area('Grazing edge',(-1.154,-4.97,1.38),(-.306,-1.388,-1.104),58,.082,.661,(.91,.936,1),.35)
kicker.light_linking.receiver_collection=jaws
jawkey=area('Fang blade',(1.244,-3.292,.49),(0.,-1.409,-1.118),19,.069,.722,(.832,.924,1),.68)
jawkey.light_linking.receiver_collection=jaws

luc=area('Ocular slit   /   only eyes',(1.84,-5.198,2.442),(.16,-1,.035),79,1.81,.229,(.81,.904,1),1)
luc.light_linking.receiver_collection=eyes
pr=area('Narrow crest   /   cuticle',(-2.67,-3.17,2.782),(.025,-.98,-.041),89,.721,.118,(.87,.922,1),1)
pr.light_linking.receiver_collection=body
for ii,(pt,pw,wh,col) in enumerate([((3.44,-3.29,3.43),238,(3.55,.87),(.82,.91,1)),((-3.73,-3.69,.78),126,(1.75,.68),(.78,.839,.93)),((2.43,-1.78,-1.18),40,(.72,.64),(1,.915,.829))]):
    mo=area('Fiber bounce '+str(ii),pt,(0,-.88,-.24),pw,*wh,col,.8)
    mo.light_linking.receiver_collection=coat

# ---- Starboard outer wing and membrane in true near depth, about 30 m away.
near=group('06   舷窗外   /   Reference wing')
def wingp(u,v,h=0):
    u,v=np.broadcast_arrays(np.array(u),np.array(v))
    x=-2.668+6.953*u+.865*v+.48*u*v+.262*np.exp(-24*v-42*u)
    z=-3.989-.772*u-(1.529+6.145*u)*v-.71*v*v-.199*np.exp(-17*v-32*u)-.084*np.exp(-23*v)
    # Dihedral and trailing edge. Re-project the loft onto an almost horizontal airfoil.
    alt=.0388+.0028*u-.00094*np.sin(v*3.141)**.66+.00062*np.exp(-83*v)
    d=(alt*22.77)/(.09-z)
    return xyz(x*d/22.77,-24+d,.09-alt+.0001+h*d/22.77)
wingmetal=paint('Wing box   /   wet silver',(.047,.066,.092),.366,1.45,.21,4560,.154,.35,.028,emission=(.006,.01,.016))
wear=paint('Wing box   /   brushed edges',(.073,.102,.134),.315,1.42,.32,2867,.19,.49,.06,emission=(.041,.052,.057))
gasket=paint('Wing box   /   joint',(.021,.022,.024),.5,1.48,.36,0,emission=(.001,.003,.004))
rivet=paint('Wing box   /   rivets',(.254,.294,.344),.205,1.49,.52)
wp=wingp(.026,.066,.011)
# Leading and trailing edges use flight-surface panel seams at actual physical depth.
def tile(name,us,vs,ms):
    u,v=np.meshgrid(us,vs)
    p=wingp(u,v)
    zt=len(us)
    fs=[[j*zt+i,j*zt+i+1,(j+1)*zt+i+1,(j+1)*zt+i] for j in range(len(vs)-1) for i in range(len(us)-1)]
    return mesh(name,p,[k[::-1] for k in fs],ms,near)
tile('Wing   /   upper',np.linspace(0,1.34,60),np.linspace(.049,1,94),wingmetal)
tile('Leading edge',np.linspace(0,1.34,60),np.linspace(0,.049,23),wear)
tile('End cap',np.linspace(-.006,.001,8),np.linspace(0,1,49),wear)
def fixedrod(label,points,width,material,c=near,sections=7):
    m=bpy.data.curves.new(label,'CURVE')
    m.dimensions='3D';m.bevel_depth=width;m.bevel_resolution=1
    sp=m.splines.new('POLY');sp.points.add(len(points)-1)
    for p,pt in zip(sp.points,points):p.co=(*pt,1)
    m.materials.append(material)
    return addob(bpy.data.objects.new(label,m),c)
for u in [.021,.169,.382,.664,.915]:
    fixedrod('Rib',wingp(u,np.linspace(.055,.994,81),.0106),.000033,gasket)
for v in [.049,.129,.163,.343,.586,.617,.658,.871]:
    fixedrod('Lap seam',wingp(np.linspace(.0,1.21,94),v,.0086),.000032 if v not in [.617,.129] else .000058,gasket)
    rr=wingp(np.linspace(.006,1.03,109),v+.007,.0091)
    strands('Rivet row',np.stack((rr,rr+arr((0,0,.000032))),1),.000065,rivet,near,None)
rngW=np.random.default_rng(1521)
pN=wingp(rngW.random(1667),rngW.uniform(.02,.84,1667),.0103)
strands('Micro beads',np.stack([pN,pN+arr((0,.000009,.000018))],1),rngW.uniform(.000007,.000037,(len(pN),1)),wear,near,None)
for j in range(28):
    q=rngW.uniform(.006,.094)
    uv=np.linspace(.01,rngW.uniform(.43,1),42)
    strand=wingp(q+.028*np.sin(8.26*uv+j)*np.exp(-1.867*uv)+uv**1.437*rngW.uniform(.026,.133)+.0039*np.sin(31.*uv+j),uv,.015+rngW.uniform(.0,.021))
    fixedrod('Snagged at tip',strand,rngW.uniform(.000006,.000027),silk)
winglight=area('Cloud bounce on wet panels',(-.012,-23.607,.102),(.0,-23.852,.052),.0055,.141,.06,(.792,.927,1),.71)
winglight.light_linking.receiver_collection=near
beacon=area('Fuselage beacon',(.022,-23.713,.077),(.014,-23.821,.051),.0048,.006,.014,(1.,.031,.012),.845)
beacon.light_linking.receiver_collection=near
winglight.visible_camera=False;beacon.visible_camera=False
for k in range(5):
    ls=np.linspace(.0,1.2,100)
    s0=np.linspace(0.0,1,100)
    edge=wingp(ls,.988)
    fixedrod('Stringer',edge-arr((0,.0,k*.00016)),.000132,metal)
# Outer edge of the window just outside the widest framing.
inner=paint('Window   /   seal',(.001,.0016,.002),.62,1.1,0,emission=(.0011,.00168,.0023))
frameR=np.linspace(-12.09,12.09,134)
P=xyz((-3.414+.0135*frameR**2)*.085/22.77,-24+.085,.09+frameR*.085/22.77)
fixedrod('Port gasket',P,.000994,inner)
fixedrod('Window interior lining',P+arr((-.001319,.0006,0)),.00073,fold)
fixedrod('Window interior trim',P+arr((-.00246,0,0)),.00092,gasket)
fixedrod('Window rim edge',P+arr((.000902,-.00045,0)),.0000985,gasket)
# Light trapped on the two layers of window glass.
glow=paint('Window   /   reflection',(.016,.011,.008),.64,1.08,0,0,emission=(.278,.162,.092))
for i in range(2):
    v=arr([(-2.482+i*.288)*.089/22.77,-24+.089,.09+(2.559-i*.343)*.089/22.77])
    oval('Faint cabin light',v,(.000217,.000013,.000108),glow,near,None,18,10)
log('Wingtip',wp)

# Frayed matted silk snags across the wet wing, with a few strands trailing downstream.
for j in range(61):
    u0=rngW.uniform(.008,.09); vv=rngW.uniform(.013,.061)
    u=np.linspace(u0,rngW.uniform(.11,.895),39)
    v=vv+.009*np.sin(17*u+j)+rngW.uniform(-.04,.085)*(u-u0)+.044*np.sin((u-u0)*4)
    fixedrod('Feathering',wingp(u,np.maximum(.0,v),.019+.006*np.cos(u*56)),rngW.uniform(.000004,.000026),veil)

# Polarised view through plexiglas: suppress the reflected sky patch on near metal.
for material,factor in [(wingmetal,.062),(wear,.091),(rivet,.335)]:
    nt=material.node_tree
    out=next(s for s in nt.nodes if s.type=='OUTPUT_MATERIAL')
    shader=next(s for s in nt.nodes if s.type=='BSDF_PRINCIPLED')
    new=n(nt,'ShaderNodeMixShader',600,-10)
    dim=n(nt,'ShaderNodeEmission',245,380)
    dim.inputs['Color'].default_value=(.004,.006,.009,1)
    new.inputs[0].default_value=factor
    lin(nt,dim,0,new,1);lin(nt,shader,0,new,2);lin(nt,new,0,out,0)
beacon.data.energy=.027
for f in range(192,300,2):
    beacon.data.energy=.00014+.015*max(0,1-abs(f-202)/4)
    beacon.data.keyframe_insert(data_path='energy',frame=f)

# ---- Single scene, same sensor centre. Focal length + small framing corrections.
# None of the animal's scales are animated. Contact vertices are solved at every frame.
def E(f,start,end):
    u=min(1,max(0,(f-start)/max(1,end-start)))
    return u*u*(3-2*u)
def keyed(o,prop,f):
    o.keyframe_insert(data_path=prop,frame=f)
def rotkey(ob,angles,f):
    ob.rotation_euler=angles
    keyed(ob,'rotation_euler',f)
def trace(ob,pt):
    return arr(ob.matrix_world @ V(arr(pt)-pvt[ob.name]))
def linecurve(label,radius,ma,points=7):
    data=bpy.data.curves.new(label,'CURVE')
    data.dimensions='3D';data.bevel_depth=radius;data.bevel_resolution=2
    data.resolution_u=2;data.use_fill_caps=True
    sp=data.splines.new('POLY');sp.points.add(points-1)
    data.materials.append(ma)
    return addob(bpy.data.objects.new(label,data),web)
left=arr((-5.24,-.54,-.775))
right=arr((5.21,-.168,-.392))
spanlist=[]
for name,rad in [('01   catch to plane',.0045),('02   catch to wall',.0039),('03   plane to valley',.0037)]:
    parts=[]
    for i in [0,1,2,3]:
        ob=linecurve(name+'.'+str(i),rad*[1.,.54,.42,.225][i],silk if i in (0,1) else fine)
        parts.append(ob)
    spanlist.append(parts)
def setsegment(parts,aa,bb,f,slack):
    for i,ob in enumerate(parts):
        for j,p in enumerate(ob.data.splines[0].points):
            u=j/6
            bend=arr([.001*i*cos(5*u),.002*i,-slack+[0,.009,-.009,.022][i]])*sin(pi*u)
            p.co=(*((1-u)*aa+u*bb+bend),1.)
            p.keyframe_insert(data_path='co',frame=f)
# ---- Lashing: a fixed near anchor on the wing; the far end rotates around the foot.
bridges=[]
for kk in range(15):
    tiploc=wp if not kk else wingp(rngW.uniform(.009,.081),rngW.uniform(.016,.126),.028)
    rope=linecurve('Tension to our wing %02d'%kk,rngW.uniform(.00077,.00184) if kk else .0023,silk if kk<8 else veil,9)
    for j,point in enumerate(rope.data.splines[0].points):
        u0=[0.,.0034,.008,.015,.033,.084,.24,.56,1.][j]
        point.radius=.017*(1.-u0)+u0
    bridges.append((tiploc,rope,rngW.uniform(-.018,.018,3),rngW.uniform(-.35,.35)))
for k in range(12):
    cen=arr((.566,-2.025,-2.089))+np.array([.0,.0,rngW.uniform(-.044,.049)])
    ang=np.linspace(0,tau,28,endpoint=True)
    path=cen+xyz(.114*np.cos(ang),.112*np.sin(ang),.026*np.cos(ang+k*.192)+.007*np.sin(ang*2.))
    tube('Filament wraps foot '+str(k),path,[rngW.uniform(.00099,.00324)]*len(path),silk,web,tarsal['L1'],8,48,.941,.12)
for k in range(9):
    cen=J((rngW.uniform(-.063,.071),0,rngW.uniform(-.005,.009)))
    p0=latch+np.array([rngW.uniform(-.005,.005),0,0])
    silkbridge('Belly thread',p0,cen+arr([-.009,-.028,.003]),(-.005,-.005,.0001),rngW.uniform(.0007,.00151),fine,web,jet)
def bindwing(a,f,tension):
    for k,(b,ob,jit,slack) in enumerate(bridges):
        for j,p in enumerate(ob.data.splines[0].points):
            u=[0.,.0034,.008,.015,.033,.084,.24,.56,1.][j]
            v=u/(.015+.985*u)
            sag=arr((slack*.28,.0,-.023-abs(slack)*.35))*(.982-.86*tension)*sin(v*pi)*(.015+.985*u)
            p.co=(*((1-u)*b+u*(a+jit*(k!=0))+sag),1.)
            p.keyframe_insert(data_path='co',frame=f)

for frame,label in [(192,'05A · 顺丝看'),(210,'第一次放大'),(221,'05B · 看清整只'),(240,'第二次放大'),(253,'05C · 眼缘合焦'),(271,'爪尖回勾'),(275,'红尾机受力'),(295,'窗框一震')]:
    sc.timeline_markers.new(label,frame=frame)
def action(f):
    second=f/24.
    # Fast first pull, a correction, slower deliberate second zoom.
    focus1=E(f,210,221);focus2=E(f,240,252)
    takeup=E(f,267,278);settle=E(f,278,286)
    leg_pull=takeup-settle*.138+.04*E(f,287,298)
    bit=E(f,199,204)-.78*E(f,204,211)
    breath=.01*math.sin(2*pi*(f-212)/97)
    rotkey(abdroot,(breath*.72,.003*leg_pull,.0026*math.cos(second*2.1)),f)
    for s in (-1,1):
        test=E(f,252+s,263+s)-.68*E(f,271+s,282+s)
        rotkey(palps[s],(.046*test,s*(-.108*test-.073*bit),s*.012*test),f)
        rotkey(fangs[s],(.006*math.cos(f*.17+s),-.024*test*s,.008*s*leg_pull),f)
    rotkey(artic['L1'][4],(-.029*leg_pull,.064*leg_pull+.017*bit,.0074*leg_pull),f)
    rotkey(artic['L1'][5],(.008*leg_pull,.044*leg_pull+.024*bit,.018*leg_pull),f)
    rotkey(artic['L1'][6],(.041*leg_pull,.126*leg_pull+.078*bit,.014*leg_pull),f)
    tug=E(f,271,282)-.26*E(f,282,293)
    sway=math.sin((f-190)*.131)*math.exp(-.023*(f-192))
    lift=E(f,202,208)-.68*E(f,208,217)
    jet.location=jet0+arr((.017*sway+.018*lift+.023*tug,.007*sway,.015*lift+.104*tug))
    jet.rotation_euler=(.146*tug,-.039*sway-.061*lift-.154*E(f,274,285)+.088*E(f,285,297),.029*sway+.062*tug)
    keyed(jet,'location',f);keyed(jet,'rotation_euler',f)
    bpy.context.view_layer.update()
    A=trace(tarsal['L1'],fronttouch);B=trace(jet,latch)
    bindwing(A,f,leg_pull)
    setsegment(spanlist[0],A,B,f,.017*(1-leg_pull))
    setsegment(spanlist[1],A,right,f,.013*(1-leg_pull))
    setsegment(spanlist[2],B,left,f,.038*(1-.78*tug))
    if f in (196,230,265,279,295):log('POSE',f,'claw',A.round(4),'latch',B.round(4))
    # Fixed eye point at the seat except for a small frame shake. No punch-in of a flat image.
    lens1=122.+64.7*focus1+1.96*(E(f,217,220)-E(f,220,224))
    hero.data.lens=(lens1+120.1*focus2)/18
    keyed(hero.data,'lens',f)
    aim=lerp((-.047,-1.23,-1.171),(-.038,-1.23,-1.02),focus1)
    aim[0]-=.152*(E(f,210,218)-E(f,219,227))
    aim[2]+=.067*(E(f,215,220)-E(f,220,225))
    aim=lerp(aim,(-.001,-1.23,-.96),focus2)
    aim[0]+=.087*(E(f,240,248)-E(f,249,255))
    aim[2]-=.116*(E(f,241,248)-E(f,249,257))
    aim[2]+=.048*leg_pull
    shake=(.02*(1-focus1)+.011*(1-focus2)+.006)
    aim[0]+=shake*(sin(.713*f)+.59*sin(.219*f)+.212*cos(f*1.371))
    aim[2]+=shake*(sin(.461*f)+.42*cos(.92*f))
    impact=E(f,294,296)-.46*E(f,296,298)
    aim[0]+=.111*impact;aim[2]-=.194*impact
    look(hero,aim)
    hero.rotation_euler.rotate_axis('Z',.008*sin(f*.192)+.035*impact-.022*(E(f,211,217)-E(f,217,228)))
    keyed(hero,'rotation_euler',f)
    hero.data.dof.focus_distance=22.96-.177*focus1-.081*focus2-21.42*(E(f,239,244)-E(f,244,253))
    hero.data.dof.aperture_fstop=(23.7*(1.-E(f,220,238))+6.91)-5.61*(E(f,239,244)-E(f,244,253))
    keyed(hero.data.dof,'focus_distance',f);keyed(hero.data.dof,'aperture_fstop',f)
for f in range(192,300):action(f)
log('Animation keys and strands ready')

# ---- Layered silk chamber. No image planes. World-space radiance varies with
# height, light-slit angle and evolving noise, independent of the phone zoom.
def fogshader():
    m,t,o=mat('Cold aperture   /   scattered light')
    o.location=(2910,40)
    pos=n(t,'ShaderNodeNewGeometry',-1380,0).outputs['Position']
    def inp(node,slot,v):
        if isinstance(v,(float,int)):node.inputs[slot].default_value=float(v)
        else:t.links.new(v,node.inputs[slot])
    ix={}
    def mathn(op,a,b=None):
        x=round((max(getattr(getattr(s,'node',None),'location',(-1200,0))[0] for s in (a,b))+160)/160)*160
        j=ix.get(x,0);ix[x]=j+1
        r=n(t,'ShaderNodeMath',x,840-j*176);r.operation=op
        inp(r,0,a)
        if b is not None:inp(r,1,b)
        return r.outputs[0]
    def plus(a,b):return mathn('ADD',a,b)
    def mult(a,b):return mathn('MULTIPLY',a,b)
    def gauss(a,width):
        b=mult(a,1/width)
        return mathn('EXPONENT',mult(-1,mult(b,b)))
    def dot(v,x):
        r=n(t,'ShaderNodeVectorMath',-1130,x);r.operation='DOT_PRODUCT';r.inputs[1].default_value=v;t.links.new(pos,r.inputs[0]);return r.outputs['Value']
    u=dot((.544,0,-.281),640)
    v=dot((0,0,.544),180)
    w=dot((.544,0,.145),-310)
    def cloud(freq,z,detail,stretch=(1.,.91,1.)):
        v=n(t,'ShaderNodeVectorMath',-1150,z);v.operation='MULTIPLY';v.inputs[1].default_value=stretch;t.links.new(pos,v.inputs[0])
        f=n(t,'ShaderNodeTexNoise',-914,z)
        f.inputs['Scale'].default_value=freq;f.inputs['Detail'].default_value=detail;f.inputs['Roughness'].default_value=.625
        f.inputs['Distortion'].default_value=.78
        t.links.new(v.outputs['Vector'],f.inputs['Vector']);return f.outputs['Fac']
    a=cloud(.401,-680,6.5)
    b=cloud(1.24,-1110,4.)
    c=cloud(.35,-1590,4.,(1,.34,.13))
    shift=plus(plus(u,-1.49),mult(.443,plus(a,-.5)))
    narrow=gauss(shift,.37)
    shaft=plus(mult(narrow,.177),plus(mult(gauss(shift,1.52),.432),mult(gauss(shift,3.7),.167)))
    roll=gauss(plus(v,-4.6),7.05)
    scatter=plus(plus(mult(a,.69),mult(b,.181)),mult(c,.129))
    den=plus(.106,mult(scatter,scatter))
    beam=mult(mult(plus(.09,mult(roll,.93)),shaft),den)
    fall=mult(gauss(plus(v,1.4),6.45),gauss(w,7.61))
    shade=plus(plus(.032,mult(.867,beam)),mult(mult(.245,den),fall))
    gate=gauss(plus(v,-6.01),1.6)
    opening=mult(mult(gauss(plus(shift,.11),.23),gate),4.1)
    scale=plus(shade,opening)
    pal=n(t,'ShaderNodeValToRGB',2100,120)
    col=pal.color_ramp
    col.elements[0].color=(.0021,.0044,.0069,1)
    col.elements[1].color=(.569,.714,.909,1)
    for p,rgb in [(.087,(.016,.027,.036)),(.169,(.045,.066,.088)),(.271,(.102,.151,.186)),(.48,(.22,.311,.416)),(.75,(.36,.494,.625))]:
        col.elements.new(p).color=(*rgb,1)
    t.links.new(shade,pal.inputs[0])
    e=n(t,'ShaderNodeEmission',2450,120)
    lin(t,pal,'Color',e,0);inp(e,1,plus(1.18,mult(5.9,opening)));lin(t,e,0,o,0)
    if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
    return m
mist=fogshader()
backing=mesh('Distant mist   /   纵深散射幕',[(-55,18,-43),(55,18,-43),(55,18,46),(-55,18,46)],[(0,1,2,3)],mist,bg)
backing.visible_shadow=False
backing.visible_diffuse=False
backing.visible_glossy=False
def silkmat(name,albedo,lum):
    m,t,o=mat(name)
    bs=n(t,'ShaderNodeBsdfPrincipled',244,0)
    bs.inputs['Base Color'].default_value=(*(arr(albedo)*.33),1)
    bs.inputs['Specular IOR Level'].default_value=.283
    bs.inputs['Roughness'].default_value=.417
    bs.inputs['Sheen Weight'].default_value=.25
    p=n(t,'ShaderNodeNewGeometry',-1140,272)
    v=n(t,'ShaderNodeVectorMath',-910,345)
    v.operation='DOT_PRODUCT';v.inputs[1].default_value=(.992,0,-.52);lin(t,p,'Position',v,0)
    sub=n(t,'ShaderNodeMath',-682,370);sub.operation='SUBTRACT';sub.inputs[1].default_value=1.911
    lin(t,v,'Value',sub,0)
    av=n(t,'ShaderNodeMath',-496,370);av.operation='ABSOLUTE';lin(t,sub,0,av,0)
    mp=n(t,'ShaderNodeMapRange',-288,374);mp.inputs[1].default_value=.01;mp.inputs[2].default_value=4.75;mp.inputs[3].default_value=lum*1.145;mp.inputs[4].default_value=lum*.11
    lin(t,av,0,mp,0);lin(t,mp,0,bs,'Emission Strength');bs.inputs['Emission Color'].default_value=(.705,.848,1.,1)
    lin(t,bs,0,o,0)
    if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
    return m
cob=silkmat('Matted silk   /   shadow',(.073,.088,.11),.058)
stray=silkmat('Gossamer   /   mist',(.215,.236,.265),.121)
bright=silkmat('Gossamer   /   slit',(.295,.358,.44),.285)
silkrng=np.random.default_rng(38126)
def fray(label,guide,bundle=.12,count=160,w=.0025,depth=.12,ma=cob,dev=.025):
    nr=count;npnt=38
    path,_=polycurve(guide,[1.]*len(guide),npnt)
    P=np.broadcast_to(path,(nr,npnt,3)).copy()
    u=np.linspace(0,1,npnt)[None,:,None]
    R=silkrng.normal
    spans=R(0,1,(nr,1,3))*[bundle,depth,bundle*.74]
    free=R(0,1,(nr,1,3))*[bundle*.51,depth*.74,bundle*.77]
    h=silkrng.uniform(0,1,(nr,1,1))
    W=silkrng.uniform(.5,2,(nr,1,1))
    q=1+np.sin(u*pi)*np.sin(2.6*pi*u+1.27)*.807
    P+=spans*q*(.35+.75*h)+free*np.sin(pi*u)
    P+=R(0,1,(nr,1,3))*dev*np.sin(6.*u+16.5*h)
    P+=R(0,1,(nr,1,3))*dev*.58*np.sin(21.*u*W+8.*h)
    P+=R(0,.0023,(nr,npnt,3))
    P+=.119*R(0,1,(nr,1,3))*np.sin(pi*u)**3*(h>.75)
    rad=.43*w*silkrng.uniform(.22,1.49,(nr,1))*(.84+.3*np.sin((u[:,:,0]*3.1+h[:,:,0])*4.))
    x=strands(label,P,rad,ma,bg,None)
    x.visible_shadow=False;x.visible_glossy=False
    return x
def sheets(label,a,b,slump,thick,ma=cob,ct=124):
    c=lerp(a,b,.53)+slump
    d=lerp(a,c,.39)+arr(slump)*.26
    e=lerp(c,b,.62)+arr(slump)*.21
    return fray(label,[a,d,c,e,b],thick,ct,.0028+min(.0039,.012*thick),max(.06,thick),ma,min(.038,thick*.26))
# Support strands now continue all the way back into the canopy.
for k,(a,b) in supports.items():
    target=arr([(1 if k[0]=='L' or k=='R3' else -1)*11.4,6.7,a[2]+1.26])
    sheets('Root > '+k,anchors[k],target,(0,.04,-.44),.033,stray,16)
    sheets('Wall tie '+k,a,b,(.42,.15,-.26),.084,cob,65)
    if k=='R3':continue
    sheets('Weblet '+k,b,target,(.13,-.49,-.54),.094,cob,67)
    for j in range(6):
        u=sin(.11*(j+1));q=anchors[k]
        p=lerp(q,a,u);p[2]-=.04
        sec=lerp(q,b,(1-u)*.939)
        silkbridge('Cross brace '+k,p,sec,(.017,.04,-.099),.00189,veil,bg)
for i,(a,b,c,d,thick,ma,cnt) in enumerate([
[(-14,5,-.8),(-5.9,4.1,2.55),(-2,4.14,4.25),(6.88,4.8,8.77),.22,cob,310],
[(-11.5,3,1.44),(-5.11,4.,4.1),(-.445,3.65,5.25),(6.74,4,10.98),.218,stray,150],
[(-13,2.1,.64),(-6.25,4.65,3.19),(-2.7,5.34,5.21),(-.25,4.86,11),.315,cob,325],
[(-11,1.46,-2.36),(-6.99,1.,-.863),(-4.423,2.125,3.25),(-3.56,2.55,12.03),.135,cob,173],
[(8.85,2.43,10.7),(6.16,2.61,4.84),(4.34,3.27,2.77),(.88,5.4,1.86),.122,stray,108],
[(10,5.6,10.7),(5.9,5,1.38),(4.2,5.66,-.66),(1.4,5.96,-1.3),.176,cob,145],
[(10.86,.46,4.65),(5.25,.21,-.396),(2.17,2.,-2.7),(-7.2,3.22,-4.729),.156,cob,85],
[(-11.,3.1,4.06),(-4.2,1.2,-1.56),(-1.92,1.7,-2.336),(4.,4.1,-2.9),.036,cob,37],
[(-10.,2.85,.98),(-3.07,-1.7,-2.64),(.66,1.7,-4.41),(6.54,1.38,-5.14),.079,stray,70],
[(-9.,1.53,-1.35),(-4.1,1.3,-3.04),(-.8,2.53,-4.904),(9.72,2.7,-6.66),.192,cob,274],
[(-10.,3.1,-6.73),(-1.57,2.49,-6.15),(4.7,1.67,-3.14),(9.2,-.42,.21),.216,cob,290],
[(-10.,-.45,-5.946),(-5.31,.73,-6.15),(.91,2.4,-5.75),(7.,1.46,-2.65),.074,stray,112],
[(-9.89,5.1,-7.82),(-4.51,4.71,-6.18),(-1.4,3.8,-5.21),(7.63,3.66,-2.26),.06,cob,57],
[(-4.,5.,3.13),(1.8,4.6,3.68),(4.77,4.61,6.55),(6.42,4.51,9.19),.132,stray,150],
[(-8.38,2.11,2.21),(-6.7,-.1,-.75),(-5.24,-.54,-.775),(-3.07,-1.77,-2.61),.08,cob,120],
[(9.21,1.,5.4),(5.21,-.168,-.392),(4.886,.172,-2.8),(3.76,3.5,-9),.13,cob,117]]):
    fray('Silk canopy %02d'%i,[a,b,c,d],thick,cnt,.0032,thick,ma,.032)
    fray('Selvedge %02d'%i,[a,b,c,d],thick*.16,11,.0023,.029,stray,.009)
for j in range(12):
    side0=(-1)**j
    a=arr([side0*silkrng.uniform(7,17),silkrng.uniform(5,12),silkrng.uniform(-6,15)])
    b=arr([side0*silkrng.uniform(-8,12),silkrng.uniform(5,12),silkrng.uniform(-9,13)])
    if abs(a[2]+b[2])<6:a[2]+=9
    sheets('Distant veil',a,b,(0.,-.44,-1.23),silkrng.uniform(.07,.33),cob,70)
# Very distant flecks, physically in depth, most invisible and only lit in the light slit
p=silkrng.uniform([-7,-1.0,-7.75],[7,9,7.75],(3000,3))
p=p[np.abs(p[:,0]-.52*p[:,2]-1.91)<2.3]
r=silkrng.uniform(.00045,.0062,(len(p),1))
particles=strands('Motes',np.stack([p,p+silkrng.uniform(-.005,.005,p.shape)],1),r,bright,bg,None)
particles.visible_shadow=False
log('Nest ready')

# ---- Air volume. An inclined slit disperses light behind the fangs.
def volume_haze():
    m,t,o=mat('Haze   /   aperture dust')
    out=n(t,'ShaderNodeVolumePrincipled',317,0)
    out.inputs['Color'].default_value=(.325,.408,.496,1)
    out.inputs['Anisotropy'].default_value=.352
    out.inputs['Density'].default_value=.013
    pos=n(t,'ShaderNodeNewGeometry',-1229,40)
    v=n(t,'ShaderNodeVectorMath',-985,410);v.operation='DOT_PRODUCT';v.inputs[1].default_value=(1.,.12,-.52)
    lin(t,pos,'Position',v,0)
    sub=n(t,'ShaderNodeMath',-740,407);sub.operation='SUBTRACT';sub.inputs[1].default_value=.921
    lin(t,v,'Value',sub,0)
    ab=n(t,'ShaderNodeMath',-543,394);ab.operation='ABSOLUTE';lin(t,sub,0,ab,0)
    dec=n(t,'ShaderNodeMapRange',-328,440);dec.inputs[1].default_value=.02;dec.inputs[2].default_value=1.35
    dec.inputs[3].default_value=.064;dec.inputs[4].default_value=.003
    lin(t,ab,0,dec,0)
    nt=n(t,'ShaderNodeTexNoise',-752,-78);nt.inputs['Scale'].default_value=1.84;nt.inputs['Detail'].default_value=4.;nt.inputs['Roughness'].default_value=.61
    lin(t,pos,'Position',nt,0)
    no=n(t,'ShaderNodeMapRange',-446,72);no.inputs[1].default_value=.272;no.inputs[2].default_value=.754
    no.inputs[3].default_value=.194;no.inputs[4].default_value=1.27;lin(t,nt,'Fac',no,0)
    den=n(t,'ShaderNodeMath',-35,163);den.operation='MULTIPLY'
    lin(t,no,0,den,0);lin(t,dec,0,den,1);lin(t,den,0,out,'Density')
    lin(t,out,0,o,'Volume')
    pts=[(x,y,z) for z in (-10,10) for y in (-3.65,6.91) for x in (-10,10)]
    ob=mesh('Beam scatter',pts,[[0,2,3,1],[4,5,7,6],[0,1,5,4],[2,6,7,3],[0,4,6,2],[1,3,7,5]],m,bg,None,False)
    ob.display_type='WIRE'
if 'nofog' not in args:volume_haze()

# ---- Interior threads. Only the near veil is attached to the grasped point.
def drifting_veil():
    # Split, braided, looped fibres extend beyond the edge rather than ending in space.
    for lab,points,amp,ct,ma in [
      ('Slant', [(-5.58,.8,1.166),(-2.152,.535,.497),(-1.548,.391,-.259),(-1.178,.453,-2.43),(-.19,.6,-3.57),(2.46,1.51,-3.88),(5.38,1.34,-3.69)],.028,31,cob),
      ('Sail', [(-6.7,-.19,2.35),(-3.712,-.31,.355),(-1.92,-.27,-.068),(-.84,.01,-.127),(1.728,1.69,.88),(4.99,4.,4.21)],.03,20,cob),
      ('Tethers', [(-3.175,1.12,-5.273),(-1.82,1.28,-3.48),(.037,2.334,-2.89),(2.476,2.41,-2.051),(4.66,2.41,-.89)],.047,33,cob),
      ('Hinge', [(-4.97,-.446,-1.82),(-2.37,-.44,-2.518),(-1.22,-.59,-3.155),(-.016,-.267,-3.287),(2.9,-.307,-1.44),(4.557,-.376,.166)],.067,41,stray),
      ('Canopy', [(-5.8,1.,.125),(-2.,.5,1.726),(.88,1.,2.237),(2.629,.33,4.61),(5.2,2.1,6.01)],.092,38,stray),
      ('Rake', [(-1.74,.4,4.16),(1.25,.86,2.01),(2.28,.522,.64),(2.58,.41,-.77),(2.979,.4,-2.606)],.044,34,stray),
      ('Torn silk', [(-3.14,-.01,-4.1),(-1.935,.663,-2.779),(.641,1.05,-1.16),(1.743,.68,-.698),(4.42,.78,.251)],.028,11,cob),
      ('Ridge', [(-3.64,-1.27,3.344),(-2.111,-1.31,2.232),(-.558,-1.118,1.411),(.646,-.941,1.38),(1.87,-.57,2.65),(3.55,.05,4.186)],.037,26,stray)]:
        fray(lab,points,amp,ct,.0034,amp*.79,ma,.023)
        fray(lab+' peripheral',points,amp*2.71,ct//2,.0023,.066,cob,.05)
drifting_veil()
# Real guide points saved in the file allow a non-destructive validation after reopening.
sc['study']='05 | 8.00 – 12.50 s | one live camera + two model inspection cameras'
sc['wing_anchor']=wp.tolist()
sc['front_contact']=fronttouch.tolist()
sc['foot_rest']=pvt[tarsal['L1'].name].tolist()
sc['sling_rest']=latch.tolist()
sc['jet_rest']=jet0.tolist()
sc['focal_ratio']=306.8/122.
sc['substance']='All geometry and shaders are generated in Blender. The concept art is not embedded.'
for a in [hero.data,full.data,side.data]:
    a.clip_start=.018

def setup(w,samp):
    sc.render.resolution_x=w
    sc.render.resolution_y=round(w*16/9)
    sc.cycles.samples=samp
sc.frame_set(int(args.get('frame','266')))
setup(1080,56)
if 'save' in args:
    sc.render.filepath='//test/05_'
    sc.render.use_persistent_data=False
    for screen in bpy.data.screens:
        for ar in screen.areas:
            if ar.type=='VIEW_3D':
                v=ar.spaces.active
                v.overlay.show_overlays=False
                v.clip_end=1000
                v.region_3d.view_perspective='CAMERA'
                v.region_3d.view_camera_zoom=4.
                v.shading.light='STUDIO'
                v.shading.color_type='MATERIAL'
                v.shading.show_cavity=True
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'05_窗顶的巨蛛.blend'),compress=True)
    log('BLEND written')
    sc.render.use_persistent_data=True
if 'render' in args:
    if 'cpu' in args:sc.cycles.device='CPU'
    setup(int(args.get('w','468')),int(args.get('s','8')))
    for key in args['render'].split(','):
        sc.camera={'A':hero,'B':full,'C':side}.get(key,hero)
        if key.isnumeric():sc.frame_set(int(key))
        sc.render.filepath=str(ROOT/(args.get('name','dev')+'_'+key+'.png'))
        log('Render',sc.render.filepath)
        bpy.ops.render.render(write_still=True)
log('End',len(bpy.data.objects),'objects',sum(o.get('fiber_count',0) for o in coat.objects),'fibers')
