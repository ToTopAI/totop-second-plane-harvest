"""The Harvest • SH05, v12 full 3D asset. Blender 5.2.
Inherited the v10 setae and mouthpart study, v11 camera and silk rig.
Standalone build. No texture dependencies or live Python drivers.
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P make_spider.py -- save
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
density=float(args.get('hair','.35' if quick else '1.3'))
start_clock=time.time()
def log(*a):
    print('   [SPIN %5.1fs]'%(time.time()-start_clock), *a,flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.name='05  /  捕网蛛     ·     V12  /  乘客视角'
sc.render.engine='CYCLES'
sc.render.fps=24
sc.render.filter_size=1.06
sc.frame_start=192
sc.frame_end=299
sc.render.film_transparent=False
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.render.image_settings.color_depth='8'
sc.render.image_settings.compression=30
sc.cycles.max_bounces=6
sc.cycles.diffuse_bounces=1
sc.cycles.glossy_bounces=2
sc.cycles.transmission_bounces=4
sc.cycles.transparent_max_bounces=6
sc.cycles.volume_bounces=1
sc.cycles.use_denoising=True
sc.cycles.denoiser='OPENIMAGEDENOISE'
sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=.013
sc.cycles.sample_clamp_indirect=2.5
sc.cycles.sample_clamp_direct=32
sc.render.use_persistent_data=True
sc.render.use_motion_blur=False
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=.41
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
Rot=np.array(Euler((.247,.337,.342),'XYZ').to_matrix())
offset=arr((-.183,-.083,.203))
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
# Organic cuticle: a dark keratin lobe interrupted by dry facets and patches of condensation.
chitin=paint('01 / 头胸 · 风化甲质',(.013,.00955,.0075),.548,1.397,0,60,.332,.627,.095)
plate=paint('02 / 硬节 · 茶褐黑',(.013,.0096,.0082),.427,1.44,0,96,.34,.576,.166)
fold=paint('03 / 柔膜 · 折面',(.009,.0048,.0041),.64,1.41,0,85,.32,.43)
rim=paint('04 / 眼环 · 湿润',(.012,.007,.0059),.297,1.46,0,114,.22,.42,.224)
horn=paint('05 / 钩尖 · 琥珀黑',(.019,.0102,.00587),.269,1.5,0,154,.157,.309,.178)
fangbase=paint('06 / 螯节 · 黑褐',(.025,.0107,.0073),.399,1.46,0,110,.306,.61,.118)
lens=paint('07 / 角膜下层色素',(.0021,.0032,.0044),.203,1.38,0,47,.006,.073,0)
roughhide=paint('08 / 腹膜 · 纹带',(.016,.0137,.0125),.665,1.4,0,52,.38,.63,.0)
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
    rr.elements[1].position=1.;rr.elements[1].color=(*(arr(tone)*3.1),1)
    rr.elements.new(.9).color=(*(arr(tone)*1.72),1)
    rr.elements.new(.65).color=(*(arr(tone)*.8),1)
    lin(t,hi,'Random',ramp,0);lin(t,ramp,'Color',h,'Color')
    lin(t,h,0,o,'Surface')
    return m
soft=fibre('绒底 · charcoal',(.003,.0026,.0021),.505)
guard=fibre('披毛 · burnt umber',(.0101,.0074,.00596),.373)
quill=fibre('触毛 · hazel',(.032,.021,.014),.301)
silver=fibre('霜色 · silver tips',(.155,.119,.088),.356)
russet=fibre('锈褐 · russet',(.085,.0325,.0153),.337)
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
for m in (chitin,plate,rim,horn):
    sh=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
    for x in m.node_tree.nodes:
        if x.type=='BUMP':
            x.inputs['Distance'].default_value*=.38 if m!=horn else .095
            x.inputs['Strength'].default_value*=.81
    sh.inputs['Coat Weight'].default_value={chitin:.028,plate:.116,horn:.204,rim:.16}[m]
    sh.inputs['Coat Roughness'].default_value=.376 if m==chitin else .194 if m!=horn else .189
# Explicit optical depth. A pigmented backing is recessed under each convex cornea.
cornea,co,coout=mat('09 / 透明角膜 · Convex film')
coh=n(co,'ShaderNodeBsdfGlass',190,70)
coh.inputs['IOR'].default_value=1.396
coh.inputs['Color'].default_value=(.966,.977,.991,1)
coh.inputs['Roughness'].default_value=.079
lin(co,coh,0,coout,'Surface')
cornea.diffuse_color=(.007,.009,.011,1)
def ga(x,q):return np.exp(-(x/q)**2)
def sq(x):return np.clip(x,0.,1.)
def smooth(x):x=sq(x);return x*x*(3-2*x)

# Swept surfaces are displaced in their own fibre coordinates; the relief
# follows the bend even at the more acute bends of the fangs and curved tarsi.
def broken(P,amt,seed=3,smoothness=1.,aspect=1.):
    m=P.mean(axis=1,keepdims=True)
    a=np.linspace(0,2*pi,P.shape[1],endpoint=False)[None,:]
    t=np.linspace(0,1,len(P))[:,None]
    w=a+.032*np.sin(7*a+3*t+seed)+.014*np.sin(17*a-4.7*t+seed*.33)+.013*np.cos(16*t+3*a)
    z=.29*np.sin(5*w+seed+4*t)+.21*np.cos(9*w+seed*.79+t*3.65)+.19*np.cos(18*w-seed*.31+5*t)
    z+=.122*np.sin(29*w+t*5+seed)+.094*np.cos(12*w+np.sin(7*t+2*w)+.51*seed)
    z+=.09*np.cos(33*w+np.sin(7*t+2*w)+.71*seed)+.08*np.sin(24*w-seed+12*t)*np.cos(3*a+4*t)
    z+=.1*np.cos(51*t+5*w+seed)*np.sin(11*t+8*w+2)*smoothness
    return m+(P-m)*(1+amt*z[:,:,None])
# Clumped groom. A short oily undercoat, broken directional lock tips and isolated
# sensory hairs. Hair roots are sampled on real surface polygons, with varying
# cuticle direction and combing around the eyes. All materials stay editable.
def fur(label,P,parent,count,L,W,flow='leg',lift=.44,mask=None,mark=None,spread=.175,shade=None,coatgain=1):
    if density<=0:return
    pn=max(10,int(count*density))
    p,N,t=sample(P,pn)
    h=clen(p-P.mean((0,1)))
    isleg=isinstance(flow,str)
    if isleg:
        A=P.mean(axis=1)
        D=unit(np.gradient(A,axis=0))[np.minimum((t*len(A)).astype(int),len(A)-1)]
        k=.42+.58*smooth(np.minimum(t+.017,1.075-t)/.19)
        keep=(t>.046)&(t<.961)
    else:
        D=flow(p,N) if callable(flow) else np.broadcast_to(arr(flow),p.shape).copy()
        k=np.ones_like(t)
        keep=k>0
    if mask:
        a=mask(p,N)
        k*=np.maximum(.13,a)
        keep&=(a>.045)&(rng.uniform(size=pn)<np.clip(a*2.85,.15,1.))
    if mark:
        markings=mark(p,N,t)
    else:markings=np.zeros_like(t)
    p,N,t,D,k,markings=[q[keep] for q in (p,N,t,D,k,markings)]
    if len(p)==0:return
    x,y,z=p.T
    gust=xyz(np.sin(22*y+12*x)+.63*np.cos(33*z+14*x+np.cos(y*37)),np.cos(18*z-21*y)+.42*np.sin(43*x+43*y),np.sin(15*x+19*z)+.71*np.sin(42*y+34*z))
    D=unit(D-(D*N).sum(1,keepdims=True)*N)
    side=unit(np.cross(D,N))
    wave=(np.sin(52*x-27*y+39*z+gust[:,0]*2.)+.58*np.sin(38*x+71*y+11*z+1.8*gust[:,2]))
    D=unit(D+gust*spread+side*(.16*wave)[:,None])
    D=unit(D-(D*N).sum(1,keepdims=True)*N)
    side=unit(np.cross(D,N))
    # shared clump centres move across the surface in a spatially coherent comb.
    rd=rng.random(len(p));markpick=rng.random(len(p))
    colour=np.where(rd<.55,0,np.where(rd<.946,1,2))
    colour[(markpick<markings)&(rd>.38)]=3
    colour[(markpick<-markings)&(rd>.29)]=4
    data=[(soft,.578,.752,.88,5),(guard,1.,1.,1.,6),(quill,1.49,1.36,1.40,7),(silver,1.19,.85,1.17,6),(russet,1.04,.93,.94,6)]
    for ty,(ma,sl,sw,sh,ns) in enumerate(data):
        use=colour==ty;nn=np.count_nonzero(use)
        if nn==0:continue
        out=N[use];tangent=D[use];lat=side[use]
        rand=lambda a:rng.normal(0,a,(nn,1))
        l0=(L*k[use,None]*sl*np.clip(1+.14*wave[use,None]+rand(.181),.39,1.647))
        width=W*sw*np.clip(1+rand(.249),.39,1.666)*min(1.48,max(1.,(1./density)**.23))*coatgain
        fwd=unit(tangent+lat*rand(.146 if ty!=2 else .22))
        w0=np.clip(1.+rand(.256)+.12*gust[use,:1],.375,1.73)*lift*sh
        sway=rand(.084)*lat+rand(.032)*out
        bend=rand(.055)*lat+rand(.036)*out
        root=p[use]-out*width*1.85
        rake=lat*wave[use,None]*.067
        curl=rand(.026)*lat
        pts=[]
        for a0 in np.linspace(0,1,ns):
            reach=a0*(.817+.183*a0)
            pts.append(root+l0*(fwd*reach+out*w0*a0*(1.704-.982*a0)+rake*sin(a0*2.7)*a0+sway*a0*a0+bend*sin(5.2*a0)*a0+curl*sin(8.29*a0)*a0))
        hairs=np.stack(pts,1)
        if label.startswith(('眼周','头胸','面缘')):
            good=np.full(len(hairs),True)
            for center,r in markers:
                v=hairs-center
                good&=~np.any((np.sum(v*v,axis=-1)<(r*.99)**2),axis=1)
            hairs=hairs[good];width=width[good]
        strands(label+'  /  '+['绒','梳毛','触毛','斑纹','暗褐'][ty],hairs,width*(1.-np.linspace(0,1,ns)**1.43+.021),ma,coat,parent)
def spurs(label,starts,directions,lengths,radii,p,coll):
    # Each tactile seta narrows from an inset bulb to a fine hook
    for i,(a0,d0,ll,r0) in enumerate(zip(starts,directions,lengths,radii)):
        d0=unit(d0)
        sk=unit(np.cross(d0,[.094,-.91,.12]))
        roots=np.array([a0+d0*ll*q+sk*ll*.074*sin(q*3.76) for q in [-.096,.042,.28,.65,1.]])
        tube(label+' '+str(i),roots,[r0*.55,r0,r0*.665,r0*.317,.00023],horn,coll,p,11,9,.855,.059)

# A broad prosoma with a high ocular mound derived from the v10 hair study.
# Scattered ocelli over the plate break the straight line seen on the former test.
specs=[(.216,.217,.141),(.497,.414,.085),(.674,.215,.096),(.476,.097,.064)]
def prosoma(x,y,z):
    aperture=smooth((-y-.22)/.55)
    neck=ga(x,.145)*ga(y-.26,.38)*np.maximum(z,0.)
    phi=np.arctan2(y,x)
    bowl=ga(z-.056,.61)*ga(x,.895)*aperture
    w=.013*np.sin(9*phi+2*z)+.010*np.cos(14*phi-z*2.1)
    w*=1-z*z
    ridges=.038*np.cos(13*phi+z*2.96+.52*np.cos(4*phi))*(1-z*z)*(.945-.89*aperture)
    pebbles=.0068*np.cos(24*x+8*y-13*z)*np.sin(11*y+16*z)+.0028*np.sin(43*x+21*z+1.4*np.cos(9*y))*np.cos(69*z+30*y)
    pebbles+=.0016*np.cos(82*y-14*z+25*x)*np.sin(116*x-112*z+9*y)
    ocular=.054*ga(z-.237,.344)*ga(x,.548)*aperture
    eyezone=np.zeros_like(x+y+z)
    for xi,zi,r in specs:
        q=((np.abs(1.243*x)-xi)**2+(.791*z-zi)**2)/r**2
        eyezone+=.023*ga(q-1.55,1.48)-.032*np.exp(-q*1.2)
    thoracic=1+.051*np.maximum(-y,0)+.033*np.maximum(y,0)
    fx=1.243*x*thoracic*(1+w+ridges+pebbles)
    fy=1.196*y*(1+.255*x*x*np.maximum(-y,0)+.39*ridges+pebbles)+.028*z
    fy-=ocular+.039*bowl+eyezone*aperture+.047*ga(x,.18)*ga(z+.151,.351)*aperture
    fz=.791*z*(1-.071*y+1.18*w+pebbles+.57*ridges)-.112*neck+.089*y-.022*x*x
    return xyz(fx,fy,fz)
def shell(x,z):
    xx=x/1.243;zz=z/.791
    return prosoma(xx,-math.sqrt(max(.0,1-xx**2-zz**2)),zz)
def dorsal(v,a,b):return prosoma(*v.transpose(2,0,1))
head=oval('Prosoma    /    前体与眼丘',(0,0,0),(1,1,1),chitin,body,thorax,392,219,dorsal,True)
iris_material=paint('眼底 · 蓝黑晶层',(.0014,.0022,.0034),.338,1.25,.031,108,.013,.212,.016)
for s in [-1,1]:
    for j,(x,z,r) in enumerate(specs):
        z+=s*[.004,.013,-.007,.003][j];x*=s
        cp=shell(x,z)
        no=unit(np.cross(shell(x+.018,z)-shell(x-.018,z),shell(x,z+.018)-shell(x,z-.018)))
        aim=unit(np.array([x*1.184,-1.,(z-.21)*1.638]))
        A=unit(.45*no+.55*aim)
        U=unit(np.cross((0,0,1),A));B=np.cross(A,U)
        lab=('L' if s>0 else 'R')+'.'+str(j+1)
        cc=G(cp)
        markers.append((cc,r))
        u=np.linspace(0,2*pi,110,endpoint=False)
        angle=np.cos(u)[:,None]*U+np.sin(u)[:,None]*B
        for k,(ma,profile) in enumerate([(plate,[(1.78,-.85),(1.63,-.21),(1.46,.073),(1.29,.185),(1.173,.242),(1.047,.231),(.937,.096)]),
                        (rim,[(1.28,.145),(1.186,.217),(1.123,.258),(1.079,.282),(1.034,.304),(1,.306),(.962,.265),(.907,.159)]),
                        (fold,[(1.042,.218),(1.017,.286),(.997,.308),(.951,.312),(.938,.274),(.91,.232),(.89,.12)])]):
            grid=[]
            for idx,(rr,dist) in enumerate(profile):
                scallop=.015*np.sin(8*u+s*j)+.008*np.cos(17*u-.26*idx)+.008*np.sin(23*u+1.56*j)
                fat=.071*np.sin(3*u-.7*j)+.036*np.sin(7*u+1.23*j)+.02*np.sin(18*u+.2*idx)
                grid.append(G(cp+r*((rr+scallop*(1.-.33*k))[:,None]*angle+(dist+fat*(1-.27*k)+.113*np.sin(u)*(1.-.32*k))[:,None]*A)))
            grid=np.asarray(grid)
            surface(['Orbital pad ','Limbus ','Meniscus '][k]+lab,grid,ma,eyes,thorax,False)
            if k==0:
                def skirt(p,nor):
                    v=unit(p-cc)
                    return v+.64*s*np.cross(Rot@A,v)+arr((s*.51,-.23,-.27))
                fur('眼周.'+lab,grid[:5],thorax,int(4700*r),.033+.18*r,.00108,skirt,.226,None,None,.19)
        # A convex clear dome, a pigmented scleral cup, and a deep concave pupil.
        az=np.linspace(0,tau,104,endpoint=False)
        ang=np.cos(az)[:,None]*U+np.sin(az)[:,None]*B
        def optical(phi,rr,stretch,dz):
            rad=np.cos(phi)[:,None,None]
            ax=np.sin(phi)[:,None,None]
            return G(cp+r*(ang[None,:,:]*rad*rr+A*(ax*stretch+dz)))
        phi=np.linspace(-pi*.498,pi*.4998,70)
        cor=optical(phi,1.,.836,.007)
        coob=surface('Cornea   /   '+lab,cor,cornea,eyes,thorax)
        coob.visible_shadow=False
        # Small non-uniformities inside the transparent medium remain behind the specular.
        cup=optical(phi,.971,.699,-.096)
        cup-=r*(((np.sin(phi)[:,None]-.706).clip(0)/.294)**1.34)[:,:,None]*(Rot@A)*.189
        surface('Tapetum   /   '+lab,cup,iris_material,eyes,thorax)
def maskcap(p,nor):
    x,y,z=back(p).T
    m=sq(.41+.52*np.abs(x)+.126*y-.045*z+.113*np.cos(16*x-7*z)+.13*np.sin(21*x-3*z+13*y))*1.05
    m+=.316*ga(z+.21,.21)*ga(x,.74)
    for cc,r in markers:
        m=np.minimum(m,smooth((clen(p-cc)-r*1.069)/(.041+r*.35)))
    return m
def combcap(p,nor):
    x,y,z=back(p).T
    v=np.tanh(4.8*(z-.133+.036*np.cos(x*6)))
    return xyz(x*1.71,1.024+.498*v+.323*x*x,v*.79-.277*np.abs(x)-.131)@Rot.T
def crown_mark(p,nor,t):
    x,y,z=back(p).T
    wave=np.cos(19*x+29*z)*np.sin(21*z+5*y)
    perim=.555*ga(np.abs(x)-.79+.12*np.sin(y*4)+.033*wave,.123)*smooth((z+.66)*1.8)
    brow=.268*ga(z-.432-.11*np.sin(x*4.36)+.044*wave,.12)*smooth(-y)
    return perim+brow+.033
fur('头胸底绒',head,thorax,77200,.119,.00131,combcap,.421,maskcap,crown_mark,.226)
def faceonly(p,n):
    x,y,z=back(p).T
    return maskcap(p,n)*smooth((-y-.463)*2.58)
fur('面缘散须',head,thorax,22400,.179,.00162,combcap,.392,faceonly,crown_mark,.32)
def abdomen(v,a,b):
    x,y,z=v.transpose(2,0,1)
    roll=.054*np.cos(12*y+.7*z+.39*x)+.021*np.cos(26*y-.9*z)
    w=1+.186*y+.027*np.cos(9*a+1.27*b)*(1-z*z)+roll*np.abs(x)+.0066*np.sin(25*y+13*z)*np.cos(17*x)
    return xyz(x*w,y-.041*z*z,z*w+.054*np.sin(y*2.2)+.137*y+.031*np.cos(9*x)*(1-y*y))
rump=oval('Opisthosoma   /   腹部',(-.125,2.55,.505),(1.515,1.945,1.314),roughhide,body,abdroot,181,119,abdomen,True)
def saddle(p,n,t):
    x,y,z=back(p).T
    x+=.125;y-=2.55;z-=.505
    band=ga(abs(x)-.844-.1*np.cos(3.6*y)-.2*y,.165)
    rib=.515+.45*np.cos(11.93*y+2.08*z+4*np.abs(x)+.27*np.cos(y*37+x*13))
    return np.where(rib>.38,.032+(band*.91+.37*ga(z-.206,.133)+.34*ga(z-1.,.45))*rib,-.3*ga(z-.16,.63))
fur('腹部·侧带',rump,abdroot,58500,.187,.00193,lambda p,no:xyz((back(p)[:,0]+.125)*.37,1.12,.1*back(p)[:,2]-.169)@Rot.T,.342,None,saddle,.199)
oval('Pedicel   /   腹柄',(-.16,1,.17),(.564,.723,.461),fold,body,thorax,49,32,None,True)
oval('Ventral sternum   /   胸板',(0,.03,-.47),(.739,.798,.332),plate,body,thorax,73,47,None,True)
for s in [-1,1]:
    for idx,d in enumerate([.155,.389]):
        tube('Spinneret '+str(idx)+'.'+str(s),[(s*d-.14,3.889,-.028),(s*d-.14,4.11,-.072),(s*d*1.18-.14,4.21,-.109),(s*d*1.24-.14,4.44-.1*idx,-.202)],[.178,.144,.084,.043],plate,body,abdroot,27,16,1,.047,True)
log('Prosoma and eyes',len(markers))

# Fine directional abrasion on the toothed edge.
keratin=horn.copy();keratin.name='10 / 角质 · 磨痕与锋缘'
t=keratin.node_tree
princ=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED')
coord=n(t,'ShaderNodeAttribute',-1540,1000)
coord.attribute_name='axial'
detail=n(t,'ShaderNodeTexNoise',-1226,1016);lin(t,coord,'Vector',detail,0)
detail.inputs['Scale'].default_value=65.;detail.inputs['Detail'].default_value=3.1;detail.inputs['Roughness'].default_value=.593;detail.inputs['Distortion'].default_value=.456
nrm=princ.inputs['Normal'].links[0].from_node
brush=n(t,'ShaderNodeBump',-80,844);brush.inputs['Distance'].default_value=.0047;brush.inputs['Strength'].default_value=.325
lin(t,nrm,0,brush,'Normal');lin(t,detail,'Fac',brush,'Height');lin(t,brush,0,princ,'Normal');lin(t,brush,0,princ,'Coat Normal')
var=n(t,'ShaderNodeMapRange',-483,1078);var.inputs[1].default_value=.23;var.inputs[2].default_value=.749
var.inputs[3].default_value=.168;var.inputs[4].default_value=.349
lin(t,detail,0,var,0);lin(t,var,0,princ,'Roughness')
edge=n(t,'ShaderNodeMapRange',-185,1337);edge.inputs[1].default_value=.315;edge.inputs[2].default_value=.714
edge.inputs[3].default_value=.109;edge.inputs[4].default_value=.3
lin(t,detail,0,edge,0);lin(t,edge,0,princ,'Coat Roughness')

# The articulated jaw roots are tapered ellipsoids, dense on the outer side.
# Fangs curve inward out of an exposed recess. They rotate independently of the bases.
palps={};fangs={};teeth={};pincers=[]
for s in (-1,1):
    lab='L' if s>0 else 'R'
    pivot=control('Chelicera.'+lab,G((s*.419,-.901,-.245)),thorax)
    fangs[s]=pivot
    def jawshape(v,a,b):
        x,y,z=v.transpose(2,0,1)
        broad=1+.207*z-.172*z*z+.037*np.cos(6*a+.971*z)*(1-z*z)
        ridges=.039*np.cos(19*a+1.064*z+.4*np.sin(8*a))+.017*np.cos(34*a-1.56*z)
        thick=1.+ridges*(1.-z*z)
        return xyz(x*broad*thick+.071*s*z+.031*s*z*z,y*(1+.126*z+.032*np.cos(7*a))*thick+.274*z+.256*z*z,z+.031*np.sin(4*a-.1)*(1-z*z))
    mid=arr((s*.425,-1.145+.121*s,-.663+.038*s))
    q=oval('Paturon   /   毛螯.'+lab,mid,(.402,.423,.638),fangbase,jaws,pivot,156,104,jawshape,True)
    def jawflow(p,nor):
        x,y,z=back(p).T
        return xyz((x-mid[0])*1.13-.136*s,.021+.37*(y+1.17),-1)@Rot.T
    def jawtrim(p,nor):
        x,y,z=back(p).T
        return (.276+.816*smooth((z+1.284)*4.17))*(.357+.706*smooth((abs(x)-.135)*3.281))*(.813+.219*smooth((y+1.54)*4.19))
    def pins(p,n,t):
        x,y,z=back(p).T
        a=.214*.5*(1+np.cos(17*x+4*z+np.sin(24*z+19*x)))*ga(z+.69,.41)
        return np.where((abs(x)>.541) | (z>-.667),a+.021,-.495*ga(z+.989,.217)-.076)
    fur('颚须 · '+lab,q,pivot,23200,.167,.00165,jawflow,.259,jawtrim,pins,.125)
    fur('侧须 · '+lab,q,pivot,1720,.249,.00201,jawflow,.508,jawtrim,pins,.28)
    mount=arr((s*.421,-1.218+.086*s,-1.023+.042*s))
    tooth=control('Fang.'+lab,G(mount),pivot,size=.064)
    teeth[s]=tooth
    oval('Fang socket.'+lab,mount+[0,0,-.063],(.212,.236,.194),fold,jaws,pivot,60,38,None,True)
    def pin(x,y,z):return [s*x,y+s*.128,z+.057*s]
    h=G([mount+[0,0,.049],pin(.438,-1.222,-1.14),pin(.448,-1.286,-1.282),pin(.413,-1.403,-1.427),pin(.336,-1.54,-1.565),pin(.203,-1.674,-1.702),pin(.079,-1.761,-1.776)])
    blade=broken(sweep(h,[.117,.171,.16,.122,.0795,.034,.0006],112,81,.812,.023,.073,axis=[0,1,0]),.043,74+s,.251)
    peg=surface('Hook   /   内扣螯牙.'+lab,blade,keratin,jaws,tooth)
    # Tangential fine relief is measured around the real surface; UV tracks the bend.
    P=np.linspace(0,tau,blade.shape[1],endpoint=False)[None,:]
    Q=np.linspace(0,1,len(blade))[:,None]
    param=xyz(.21*np.sin(P+.038*np.sin(5.87*Q+P)),.21*np.cos(P),Q*.089+.134*s)
    a=peg.data.attributes.new('axial','FLOAT_VECTOR','POINT')
    a.data.foreach_set('vector',np.asarray(param,dtype='float32').ravel())
    pincers.append((lab,h))
    # A flank of closely packed stridulatory setae and the inner tooth comb.
    a=np.linspace(.19,1.47,20)
    start=G(xyz(s*(.146+.017*np.cos(4*a)),-1.404+.082*s-.077*np.cos(a),-.668-.334*np.sin(a)))
    direct=unit(xyz(s*(-.45-.24*np.cos(a)),-.38,-.93+np.sin(a)*.41)@Rot.T)
    spurs('Retromargin '+lab,start,direct,rng.uniform(.042,.083,20),rng.uniform(.005,.0095,20),pivot,jaws)
    # Clearly smaller pedipalps, not extra legs. One tucked back, one testing the silk.
    if s<0:
        pp=G([(-.729,-.597,-.172),(-.978,-.883,-.216),(-1.094,-1.174,-.39),(-1.046,-1.392,-.557),(-1.034,-1.566,-.754),(-1.057,-1.693,-.967),(-1.015,-1.789,-1.069)])
    else:
        pp=G([(.731,-.56,-.204),(.943,-.775,-.244),(1.042,-1.059,-.304),(1.078,-1.241,-.463),(.964,-1.398,-.671),(.804,-1.527,-.779),(.733,-1.615,-.874)])
    pa=control('Palp.base.'+lab,pp[0],thorax)
    for j,(p0,p1,r0,r1) in enumerate(zip(pp[:-1],pp[1:],[.154,.174,.143,.137,.117,.088],[.148,.138,.132,.105,.087,.037])):
        if j==3:palps[s]=pa=control('Palp.tibia.'+lab,p0,pa)
        if j==4:pa=control('Palp.tarsus.'+lab,p0,pa)
        d=p1-p0
        mid0=(p0+p1)*.5+arr((.019*s,-.027,.011))*(.58 if j<4 else 1)
        seg=broken(sweep([p0-.22*d,lerp(p0,mid0,.44),mid0,lerp(mid0,p1,.69),p1+.116*d],[r0*.77,r0,r0*.71+r1*.397,r1*.72+r0*.279,r1*.849],62,26,.934,.066),.059,1.49*j)
        surface('Palp '+lab+'.'+str(j),seg,plate,jaws,pa)
        oval('Palp joint '+lab+'.'+str(j),p0,[r0*.858]*3,fold,jaws,pa,29,20)
        def pale(p,n,t):return .247*ga(t-.21,.14)-.282*ga(t-.776,.2)
        fur('触肢.'+lab+str(j),seg,pa,1670,.135-j*.0083,.00187,'leg',.565,None,pale,.183)
        p,nor,t=sample(seg,5+j)
        spurs('Palp guards',p,.56*nor+unit(d),rng.uniform(.063,.141,len(p)),rng.uniform(.0033,.0098,len(p)),pa,jaws)
    hook=pp[-1]+arr([[-s*.012,.025,.049],[0,-.01,-.008],[-s*.012,-.025,-.064],[-s*.054,-.05,-.107],[-s*.091,-.066,-.114]])
    tube('Palpal claw '+lab,hook,[.024,.031,.024,.013,.0007],horn,jaws,pa,31,22,.748,.035)
log('Paired chelicerae and palps')

# ---- One articulated 7-segment chain per leg. Left is the animal's left. -------
# The endpoints were blocked against the portrait film gate. Y separates legs in depth.
sockets=[[0.716,-0.664,-0.224],[0.913,-0.249,-0.264],[0.905,0.231,-0.212],[0.723,0.565,-0.151]]
paths={
'L1':[[1.091591,-0.721478,-0.585888],[1.511826,-1.132326,-0.442251],[3.292849,-2.47156,0.549278],[3.800858,-2.607521,0.148826],[1.870514,-2.795848,-1.0536],[0.835806,-1.688764,-1.521723],[0.462,-2.068,-1.93]],
'R1':[[-1.02801,-1.476032,0.202399],[-1.282573,-1.972263,0.436871],[-1.937214,-3.153126,2.46806],[-1.546589,-3.531082,2.844201],[0.686667,-3.986766,2.73264],[2.18318,-4.045775,2.210755],[2.779799,-4.031372,1.904033]],
'L2':[[1.088934,0.025629,-0.630941],[1.477933,-0.115838,-0.378173],[2.856137,-0.632503,0.828069],[3.429705,-0.651355,0.678693],[4.200016,-0.746412,-1.036905],[4.102596,-1.032818,-2.205378],[3.75599,-1.196944,-2.753546]],
'R2':[[-1.473436,-0.886545,0.322013],[-1.857165,-0.978692,0.040082],[-3.673663,-1.54447,0.080572],[-3.993266,-1.452593,-0.410408],[-4.019727,-1.907753,-2.237378],[-3.768829,-2.636372,-3.166363],[-3.531826,-2.856481,-3.751976]],
'L3':[[0.964931,0.68841,-0.402532],[1.26226,0.789122,-0.095655],[2.517804,1.288586,1.488286],[2.898403,1.554225,1.7421],[4.531021,1.959461,1.098716],[5.179663,2.010245,0.10233],[5.292927,1.888706,-0.49811]],
'R3':[[-1.640115,-0.238957,0.566293],[-2.078242,-0.23427,0.539027],[-3.809892,0.179852,1.6182],[-4.215006,0.405767,1.363865],[-5.283296,0.16305,-0.065626],[-5.375875,-0.024207,-1.237149],[-5.167993,-0.222523,-1.789946]],
'L4':[[0.653814,1.128212,-0.16486],[0.930404,1.430195,0.2345],[1.5423,2.313501,2.325565],[1.666525,2.898636,2.609167],[3.098839,3.838496,3.540638],[4.139893,4.600266,3.537163],[4.786336,4.764952,3.312204]],
'R4':[[-1.567143,0.337576,0.661122],[-2.028128,0.643518,0.806299],[-3.778325,1.614233,2.039882],[-3.764,2.130773,2.453675],[-5.074307,3.573115,2.381228],[-5.183935,4.763108,1.895432],[-4.820443,5.18213,1.461945]]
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
    factor=[1.796,1.474,1.412,1.52][i]
    for j,name in enumerate(seg_ids):
        a=pts[j];b=pts[j+1];delta=b-a;L=clen(delta);t=unit(delta)
        ctrl=control(lab+'.'+str(j+1)+'   /   '+name,a,ctrl,size=.092 if j<5 else .057)
        artic[lab].append(ctrl)
        r0=arr([.196,.165,.153,.173,.157,.119,.082])[j]*factor
        r1=arr([.182,.144,.149,.141,.106,.073,.047])[j]*factor
        if j<2:
            r0*=.83;r1*=.89
        bend=unit(np.cross((0,-1,0),t))*([0.,-.02,.058,.038,.077,.037,.037][j])*s
        if j in (2,4):bend+=arr((0,-.027,0))
        if j==6:bend*=.48
        pth=[a-t*r0*.15,a+delta*.118,lerp(a,b,.34)+bend*.71,lerp(a,b,.66)+bend,b-delta*.109,b+t*r1*.11]
        rad=[r0*.768,r0*1.038,r0*.914+r1*.222,r1*.62+r0*.348,r1,r1*.75]
        grid=broken(sweep(pth,rad,84 if j>1 else 42,49 if j>1 else 21,.913,.072),.052,4.*j+i)
        shaft=surface(lab+'   /   '+name,grid,chitin if j not in (0,1,3) else plate,legs,ctrl)
        shaft['end_point']=b.tolist()
        shaft['rest_length']=float(L)
        ctrl['rest_length']=float(L)
        ball=oval('Hinge '+lab+'.'+str(j),a,(r0*.864,r0*.91,r0*.856),fold,legs,ctrl,43,32)
        # Feathered joint overlaps: two opposed patches hide the hinge where the segments fold.
        trav=pts[j]-pts[max(0,j-1)]
        flowjoint=unit(t+.59*unit(trav))
        def hinge_trim(p,n):
            return .513+.521*(.5+.5*np.sin(17*p[:,2]+19*p[:,0]-8*p[:,1]))
        fur('关节窝 '+lab+' '+str(j),ball,ctrl,int(1520*r0+285),.018+.37*r0,.00173,flowjoint,.36,hinge_trim,None,.266)
        # Swept asymmetric lips shelter the soft parts of the joint.
        if j>0:
            cap=grid[1:8].copy()
            local=cap.mean(1,keepdims=True)
            cap=local+(cap-local)*(1.005+.056*np.sin(np.linspace(.22,pi,len(cap))))[:,None,None]
            surface('Condyle '+lab+' '+str(j),cap,plate,legs,ctrl,False)
        def joint_mark(p,n,t):
            d0=t+.041*np.sin(p[:,0]*49+p[:,2]*19)+.062*n[:,1]
            band=.673*ga(d0-.141,.079)+.476*ga(d0-.884,.058) if j>1 else .079
            return np.where(d0>.423,band-.193*ga(d0-.723,.152),band+.049)
        fur(lab+' '+name,grid,ctrl,int((1210*L+417)*factor*(1.25 if lab in ('R1','L1') else 1.)),.037+.469*r0,.001714,'leg',.396,None,joint_mark,.219)
        if j>=2:
            tail,nr,ut=sample(grid,int(9+8.1*L))
            spurs('Guard setae '+lab,tail,.761*nr+.713*t,.73*r0*rng.uniform(.59,1.578,len(tail)),rng.uniform(.004,.013,len(tail)),ctrl,legs)
        if 2<=j<=6:leg_hair_spines(lab+' '+name,grid,ctrl,r0,int(61*L+24))
    tarsal[lab]=ctrl
    fp=pts[-1];T=unit(fp-pts[-2])
    if lab=='L1':
        claw=fp+arr([[.041,.011,.061],[-.005,-.026,-.013],[-.038,-.058,-.098],[-.041,-.061,-.179],[.014,-.059,-.267],[.119,-.034,-.329]])
        footknot=fp+arr((.015,-.021,-.137))
        # Two opposed dorsal hooks and a small central cribellum physically cup the running thread.
        grip=fp+arr([[.041,-.002,.039],[.057,-.007,-.023],[.073,-.014,-.091],[.084,-.016,-.137],[.061,-.015,-.188],[.017,.002,-.206]])
        tube('L1   /   Inner retaining spur',grip,[.042,.043,.034,.021,.012,.0009],horn,legs,ctrl,32,25,.8,.027)
        for ji in range(8):
            c0=lerp(claw[1],claw[2],(ji+.4)/8)
            gf=c0+arr([[0,0,.028],[.018,.005,.0],[.033,.029,-.025],[.061,.048,-.037]])*(1-ji*.017)
            tube('L1   /   Catch comb',gf,[.013,.008,.005,.0005],horn,legs,ctrl,13,12,.91,.017)
    else:
        inward=unit(arr([-fp[0],0,-.93-fp[2]])-.21*T)
        claw=fp+1.5*arr([-.055*T,.012*T,.076*T+inward*.014,.104*T+inward*.047,.111*T+inward*.089,.089*T+inward*.139])
    mainshape=tube(lab+'   /   Main hook',claw,[.061,.067,.056,.039,.021,.0006],horn,legs,ctrl,42,36,.743,.026)
    if lab=='L1':
        # The loaded strand rests against the inner surface. The loops surround the original clasp.
        from mathutils.bvhtree import BVHTree
        nr,nc=mainshape.shape[:2]
        faces=[(i*nc+j,i*nc+(j+1)%nc,(i+1)*nc+(j+1)%nc,(i+1)*nc+j)
               for i in range(nr-1) for j in range(nc)]
        knuckle=BVHTree.FromPolygons(mainshape.reshape((-1,3)).tolist(),faces,all_triangles=False)
        fronttouch=arr(knuckle.find_nearest(V(footknot))[0])
    aux=fp+(claw-fp)*.813
    aux[:,1]+=np.linspace(.052,.11,6)
    tube(lab+'   /   Paired hook',aux,[.045,.05,.041,.026,.018,.0009],horn,legs,ctrl,32,29,.778,.025)
    anchors[lab]=claw[3]+arr([0.,.039,0.])
log('Legs',len(artic),'and plucking point',fronttouch)

# ---- The jet is its own object hierarchy; all contact points are in 3D. --------
milk=paint('Airframe enamel',(.457,.488,.545),.31,1.49,.22,0,coatwt=.15,emission=(.026,.031,.045))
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

for s in (-1,1):
    airfoil('Wing '+str(s),[(-.068,0,0),(.074,.179*s,.015),(.098,.204*s,.021),(.116,.204*s,.021),(.059,.045*s,-.006),(.058,0,-.006)],[.004,.0014,.0009,.0009,.004,.005],milk,(0,0,s))
    airfoil('Winglet '+str(s),[(.095,.202*s,.021),(.113,.211*s,.038),(.12,.211*s,.038),(.116,.203*s,.021)],[.0011]*4,milk,(0,s,0))
    airfoil('Tailplane '+str(s),[(.17,0,.009),(.239,.075*s,.017),(.257,.075*s,.017),(.22,0,.009)],[.0022,.0008,.0008,.0022],milk,(0,0,s))
    eng=sweep([(-.068,s*.079,-.021),(-.059,s*.079,-.021),(-.043,s*.079,-.021),(-.025,s*.079,-.021),(-.017,s*.079,-.021)],[.0165,.018,.017,.014,.0104],26,18)
    surface('Nacelle '+str(s),J(eng),milk,plane,jet)
    jm('Inlet '+str(s),(-.0681,s*.079,-.021),(.0016,.0143,.0143),intake,20,12)
    jm('Fan hub '+str(s),(-.0701,s*.079,-.021),(.002,.003,.003),metal)
    jm('Pylon '+str(s),(-.018,s*.079,-.007),(.031,.004,.019),metal)
    for w,x in enumerate(np.linspace(-.181,.136,32)):
        if w in (2,17,34):continue
        jm('Window.%s.%02d'%(s,w),(x,s*.0252,.00328),(.00301,.00147,.00431),smoke,8,7)
airfoil('Vertical stabilizer',[(.125,0,.022),(.215,0,.050),(.24,0,.102),(.26,0,.102),(.249,0,.02)],[.0026,.0024,.0015,.0015,.003],red,(0,1,0))
# Tiny details in the telephoto reference give the grasping claw its scale.
# Built in airframe space, so the windows and surface sling rotate with the aircraft.
fuel=paint('Fuselage shade   /   warm grey',(.198,.228,.266),.346,1.46,.168)
trim=paint('Cowl   /   Glare',(.411,.448,.471),.232,1.54,.625)
seams=paint('Panel line   /   cold',(.145,.178,.236),.371,1.46,.155)
bead=paint('Tail marker   /   red',(.421,.011,.004),.217,1.45,.13,0,emission=(.57,.009,.001))
def panel(lab,a,b,d0,d1,ma,extra=.000323):
    x,h=np.meshgrid(np.linspace(a,b,17),np.linspace(d0,d1,9))
    # Interpolate on the as-built fuselage rings to keep the seams in contact.
    X=fuselage[:,:,0].mean(1);Z=fuselage[:,:,2].mean(1)
    r=np.interp(x,X,(fuselage[:,:,1].max(1)-fuselage[:,:,1].min(1))*.5)+extra
    z=np.interp(x,X,Z)
    co=xyz(x,np.sin(h)*r,z+np.cos(h)*r*.995)
    ny,nx=x.shape
    ff=[[j*nx+k,j*nx+k+1,j*nx+k+1+nx,j*nx+k+nx] for j in range(ny-1) for k in range(nx-1)]
    mesh(lab,J(co),ff,ma,plane,jet,True)
for sign in (-1,1):
    panel('Belly grey',-.22,.164,2.03*sign,3.14*sign,fuel,.000126)
    panel('Cabin belt',-.189,.153,1.409*sign,1.466*sign,seams,.00039)
    panel('Paint line',-.189,.153,1.79*sign,1.816*sign,red,.0003)
    # Raked windshield with three separate panes and distinct posts
    for l,a,b,g1,g2 in [('windscreen',-.246,-.235,.373,.973),('side',-.236,-.226,.821,1.196),('end',-.226,-.217,.982,1.276)]:
        panel('Flight deck '+l,a,b,g1*sign,g2*sign,smoke,.00071)
    for x in [-.196,-.023,.149]:
        door=J([(x-.0048,.0247*sign,-.005),(x-.0048,.022*sign,.012),(x+.0048,.022*sign,.012),(x+.0048,.0247*sign,-.005),(x-.0048,.0247*sign,-.005)])
        tube('Cabin access',door,[.000471]*5,seams,plane,jet,6,24,1,0)
    # Swept wing flaps, spoilers and engine lips
    for h,k in [(0.47,.303),(.73,.767)]:
        p0=lerp((-.068,0,0),(.074,.179*sign,.015),h)
        p1=lerp((.058,0,-.006),(.106,.204*sign,.021),h-.11)
        line=[p0+arr((0,0,.0022)),lerp(p0,p1,.58)+arr((0,0,.0026)),p1+arr((0,0,.0031))]
        tube('Flap cut',J(line),[.000437]*3,seams,plane,jet,5,11,1,0)
    r=np.linspace(0,tau,41);rrr=xyz(-.0681,.079*sign+.0157*np.cos(r),-.021+.0157*np.sin(r))
    tube('Cowl lip',J(rrr),[.00152]*41,trim,plane,jet,8,55,1,0)
    jm('Hot cone',(-.016,sign*.079,-.021),(.0071,.0091,.0091),intake,20,12)
    jm('Red winglet',(.109,.2075*sign,.034),(.008,.0017,.006),red,14,10)
    jm('Lens',(.11,sign*.209,.036),(.0024,.0024,.0024),bead if sign<0 else trim,14,10)
jm('Fuselage light',(.018,0,.0264),(.003,.003,.0018),bead,14,9)
jm('Tail cap',(.245,0,.102),(.0083,.0018,.0019),trim,14,9)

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
    si=1 if k[0]=='L' or k=='R1' else -1
    i=int(k[1])-1
    dest1=p+arr((si*(2.54+i*.15),1.77,2.21+i*.28))
    dest2=p+arr((si*(1.72-i*.14),3.42,-1.69+i*.21))
    if k=='R2':dest2=arr((-.87,2.32,-6.56))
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
area('01   Aperture | edge',(5.672,5.87,4.903),(0,-.5,.1),1830,2.086,1.463,(.78,.889,1.),.89)
area('02   Bounce | wet silk',(-4.05,-3.5,1.86),(-.25,-.55,-.5),82,3.36,4.6,(.81,.863,.936),0)
area('03   Distant cool fill',(1.35,-5.78,3.15),(0,-1,0),32,4.2,1.7,(.965,.878,.79),0)
area('04   Threads | rim',(3.77,-1.38,1.089),(.42,-1.35,-.65),66,.84,3.21,(.91,.954,1.),0)
area('05   Blue reflected haze',(-.51,-1.51,-4.35),(0,0,-.86),25,4.8,3.8,(.45,.625,.78),0)
area('06   Eye line | high slit',(.0,-6.25,3.85),(0,-1,.13),49,5.1,.52,(.887,.927,1.),0)
# A cloudy aperture across the real reflection hemisphere. No painted-on highlights.
# Corneal reflections follow the orientation and curvature of the two lobes.
def outside():
    m,t,o=mat('Distant cloud break   /   光线入口')
    o.location=(1000,40)
    def fk(op,a,b,y=0):
        nn=n(t,'ShaderNodeMath',280,y);nn.operation=op
        for i,p in enumerate([a,b]):
            if isinstance(p,(int,float)):nn.inputs[i].default_value=p
            else:t.links.new(p,nn.inputs[i])
        return nn.outputs[0]
    g=n(t,'ShaderNodeNewGeometry',-1580,112)
    dir=n(t,'ShaderNodeVectorMath',-1360,60);dir.operation='NORMALIZE';lin(t,g,'Position',dir,0)
    v=dir.outputs['Vector']
    axis=n(t,'ShaderNodeVectorMath',-1106,165);axis.operation='DOT_PRODUCT';t.links.new(v,axis.inputs[0])
    axis.inputs[1].default_value=tuple(unit(arr((.49,-.888,.715))))
    axis2=n(t,'ShaderNodeVectorMath',-1106,390);axis2.operation='DOT_PRODUCT';t.links.new(v,axis2.inputs[0])
    axis2.inputs[1].default_value=tuple(unit(arr((-.363,-.17,.954))))
    def noisevec(scale,detail,y):
        a=n(t,'ShaderNodeTexNoise',-1110,y);a.inputs['Scale'].default_value=scale
        a.inputs['Detail'].default_value=detail;a.inputs['Roughness'].default_value=.617
        a.inputs['Distortion'].default_value=.46
        t.links.new(v,a.inputs['Vector'])
        return a.outputs['Fac']
    clouds=noisevec(4.,5.3,-180)
    rimlight=fk('POWER',fk('MAXIMUM',axis.outputs['Value'],0.),9.31)
    patch=fk('ADD',axis2.outputs['Value'],fk('MULTIPLY',fk('SUBTRACT',clouds,.5),1.36))
    light=fk('MULTIPLY',rimlight,fk('ADD',.125,fk('ABSOLUTE',patch,0)))
    ramp=n(t,'ShaderNodeValToRGB',518,80)
    rr=ramp.color_ramp
    rr.elements[0].color=(.018,.026,.034,1);rr.elements[1].color=(29.5,33.,38.,1)
    for q,rgb in [(.048,(.097,.122,.152)),(.147,(.71,1.02,1.44)),(.374,(2.27,3.7,5.17)),(.476,(6.42,7.14,8.85)),(.575,(4.03,5.96,7.26)),(.656,(20.,23.,29.)),(.723,(13.,18.,21.))]:
        rr.elements.new(q).color=(*rgb,1.)
    t.links.new(light,ramp.inputs[0])
    lum=n(t,'ShaderNodeEmission',760,60);lin(t,ramp,0,lum,'Color');lum.inputs[1].default_value=.441
    lin(t,lum,0,o,0)
    if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
    card=surface('Cloud vault   /   光学环境',ellgrid((0,0,0),(39,39,39),64,32),m,setcam,None)
    card.display_type='WIRE'
    for attr in ['visible_camera','visible_diffuse','visible_shadow','visible_volume_scatter','visible_transmission']:setattr(card,attr,False)
outside()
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
rimbox=area('Wet ridges',(3.1,-.733,3.32),(.035,-1.24,-.312),132,1.43,.326,(.727,.813,.93),.48)
kicker=area('Grazing edge',(-1.154,-4.97,1.38),(-.306,-1.388,-1.104),38,.086,.91,(.91,.936,1),.35)
kicker.light_linking.receiver_collection=jaws
jawkey=area('Fang blade',(1.244,-3.292,.49),(0.,-1.409,-1.118),10,.123,1.37,(.832,.924,1),.68)
jawkey.light_linking.receiver_collection=jaws

luc=area('Ocular slit   /   only eyes',(1.84,-5.198,2.442),(.16,-1,.035),4.6,1.34,.479,(.81,.904,1),1)
luc.light_linking.receiver_collection=eyes
pr=area('Narrow crest   /   cuticle',(-2.67,-2.726,3.934),(.025,-.98,-.041),36,1.77,.416,(.87,.922,1),1)
pr.light_linking.receiver_collection=body
for ii,(pt,pw,wh,col) in enumerate([((3.44,-3.29,3.43),148,(2.15,.684),(.82,.91,1)),((-3.73,-3.69,.78),49,(3.23,1.36),(.97,.857,.737)),((2.43,-1.78,-1.18),17,(.72,.64),(1,.915,.829))]):
    mo=area('Fiber bounce '+str(ii),pt,(0,-.88,-.24),pw,*wh,col,.8)
    mo.light_linking.receiver_collection=coat


edger=area('Raking dusk    /    左侧螯节',(-2.51,-3.14,-.28),(-.46,-1.28,-.761),24.73,1.31,.265,(1.,.729,.526),.64)
edger.light_linking.receiver_collection=coat
edger.visible_glossy=True
ribbon=area('Web opening    /    侧光',(2.387,.363,1.985),(-.223,-1.082,-.343),162.8,.743,.255,(.838,.934,1.),.54)
ribbon.light_linking.receiver_collection=jaws
fly=area('Last light   /   飞机',(-1.336,-3.963,1.56),(-.153,-1.565,-2.364),113.,3.336,2.335,(.847,.911,1.),.443)
fly.light_linking.receiver_collection=plane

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
for name,rad in [('01   catch to plane',.0037),('02   catch to wall',.00255),('03   plane to valley',.00225)]:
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
    rope=linecurve('Tension to our wing %02d'%kk,rngW.uniform(.00061,.00152) if kk else .00189,silk if kk<5 else veil,9)
    for j,point in enumerate(rope.data.splines[0].points):
        u0=[0.,.0034,.008,.015,.033,.084,.24,.56,1.][j]
        point.radius=.00521*(1.-u0)+u0
    bridges.append((tiploc,rope,rngW.uniform(-.010,.010,3),rngW.uniform(-.52,.52)))
for k in range(13):
    cen=footknot+np.array([rngW.uniform(-.005,.008),0,rngW.uniform(-.022,.024)])
    ang=np.linspace(0,tau,31,endpoint=True)
    path=cen+xyz(.074*np.cos(ang)-.026,.066*np.sin(ang),.018*np.sin(ang*2.+k*.394)-.034*np.cos(ang))
    tube('Filament wraps foot '+str(k),path,[rngW.uniform(.00068,.00275)]*len(path),silk if k<5 else veil,web,tarsal['L1'],8,48,.941,.12)
for k in range(9):
    cen=J((rngW.uniform(-.063,.071),0,rngW.uniform(-.005,.009)))
    p0=latch+np.array([rngW.uniform(-.005,.005),0,0])
    silkbridge('Belly thread',p0,cen+arr([-.009,-.028,.003]),(-.005,-.005,.0001),rngW.uniform(.0007,.00151),fine,web,jet)
def bindwing(a,f,tension):
    for k,(b,ob,jit,slack) in enumerate(bridges):
        for j,p in enumerate(ob.data.splines[0].points):
            u=[0.,.0034,.008,.015,.033,.084,.24,.56,1.][j]
            v=u/(.015+.985*u)
            sag=arr((slack*.28,.0,-.023-abs(slack)*.35))*(.991-.623*tension)*sin(v*pi)*(.015+.985*u)
            p.co=(*((1-u)*b+u*(a+jit*(k!=0))+sag),1.)
            p.keyframe_insert(data_path='co',frame=f)

# True 3D silk fans, oriented in the live frame of each supporting line.
wrng=np.random.default_rng(7715)
def silk_wisp(name,sigma,radius,number,source):
    bends=[]
    for j in range(number):
        u=np.linspace(0,1,39)
        x0,y0=wrng.normal(0,sigma,2)
        h0=wrng.uniform(-.26,.26);phi=wrng.uniform(0,tau)
        x1=x0*.37*np.sin(u*4+phi)+x0*.67+.00114*np.cos(43*u+phi)
        y1=y0*.67-h0*sigma+.00129*np.sin(28*u+phi)
        v=np.sin(np.pi*u)**.835
        bends.append(xyz(x1*v,y1*v,u))
    rad=wrng.uniform(.31,1.36,(number,1))*radius*(1.+.374*np.sin(17*u)[None,:])
    ob=strands(name,np.asarray(bends),rad,source,web,None)
    ob.rotation_mode='QUATERNION'
    return ob
spanhairs=[]
for i,(q1,q2,stray,width,number) in enumerate([(0,1,.0127,.00078,21),(0,2,.026,.00071,19),(1,3,.042,.00078,17),(0,4,.014,.00059,11),(0,5,.02,.00048,9),(0,6,.019,.00069,11)]):
    ob=silk_wisp('梳丝 · '+str(i),stray,width,number,silk if i in (0,3) else veil)
    spanhairs.append((ob,q1,q2))
def tension_fans(a,b,f,tension):
    points=[a,b,right,left,trace(jet,J((-.116,-.019,.017))),trace(jet,J((.138,.008,.026))),trace(jet,J((.051,-.115,.011)))]
    for i,(strand,ia,ib) in enumerate(spanhairs):
        p=points[ia];d=V(points[ib]-p)
        strand.location=p
        strand.rotation_quaternion=d.to_track_quat('Z','Y')
        width=.892-.51*tension
        strand.scale=(width,width,d.length)
        for key in ['location','rotation_quaternion','scale']:keyed(strand,key,f)
def banded_jet():
    paths=[]
    for _ in range(77):
        a=wrng.uniform(-.109,.071)
        u=np.linspace(0.,1.,35)
        ang=u*wrng.uniform(4.71,7.02)+wrng.uniform(-1.3,1.3)
        envelope=.0269+.000616*np.sin(u*39+wrng.random()*15)
        x=a+u*wrng.uniform(-.03,.07)+.004*np.sin(ang*2.)
        y=np.sin(ang)*envelope;z=np.cos(ang)*envelope
        paths.append(J(xyz(x,y,z)))
    strands('机身绕丝 · 多股',np.array(paths),wrng.uniform(.00019,.000849,(len(paths),1)),veil,web,jet)
    for i in range(21):
        p=J([wrng.uniform(-.155,.157),wrng.uniform(-.016,.016),.026])
        d=J([.037+wrng.uniform(-.004,.032),-.141+wrng.uniform(-.026,.051),.014])
        silkbridge('翼根锁丝',p,d,(.006,.003,-.016),wrng.uniform(.00043,.00077),fine,web,jet)
banded_jet()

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
        foldin=.061*E(f,262,278)-.025*E(f,281,297)
        rotkey(teeth[s],(.016*test,s*(foldin-.041*test),.019*leg_pull),f)
    rotkey(artic['L1'][4],(-.026*leg_pull,.048*leg_pull+.012*bit,.0074*leg_pull),f)
    rotkey(artic['L1'][5],(.008*leg_pull,.034*leg_pull+.021*bit,.018*leg_pull),f)
    rotkey(artic['L1'][6],(.041*leg_pull,-.138*leg_pull+.022*bit,.014*leg_pull),f)
    tug=E(f,271,282)-.26*E(f,282,293)
    sway=math.sin((f-190)*.131)*math.exp(-.023*(f-192))
    lift=E(f,202,208)-.68*E(f,208,217)
    jet.location=jet0+arr((.017*sway+.018*lift+.023*tug,.007*sway,.015*lift+.104*tug))
    jet.rotation_euler=(.146*tug,-.039*sway-.061*lift-.181*E(f,274,285)+.088*E(f,285,297),.029*sway+.062*tug)
    keyed(jet,'location',f);keyed(jet,'rotation_euler',f)
    bpy.context.view_layer.update()
    A=trace(tarsal['L1'],fronttouch);B=trace(jet,latch)
    bindwing(A,f,leg_pull)
    tension_fans(A,B,f,leg_pull)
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
    u=dot((.565,0,-.409),640)
    v=dot((0,0,.544),180)
    w=dot((.544,0,.145),-310)
    def cloud(freq,z,detail,stretch=(1.,.91,1.)):
        v=n(t,'ShaderNodeVectorMath',-1150,z);v.operation='MULTIPLY';v.inputs[1].default_value=stretch;t.links.new(pos,v.inputs[0])
        f=n(t,'ShaderNodeTexNoise',-914,z)
        f.inputs['Scale'].default_value=freq;f.inputs['Detail'].default_value=detail;f.inputs['Roughness'].default_value=.625
        f.inputs['Distortion'].default_value=.78
        t.links.new(v.outputs['Vector'],f.inputs['Vector']);return f.outputs['Fac']
    a=cloud(.444,-680,7.72)
    b=cloud(1.24,-1110,4.)
    c=cloud(.35,-1590,4.,(1,.34,.13))
    shift=plus(plus(u,-1.23),mult(.621,plus(a,-.5)))
    narrow=gauss(shift,.281)
    shaft=plus(mult(narrow,.247),plus(mult(gauss(shift,1.52),.432),mult(gauss(shift,3.7),.167)))
    roll=gauss(plus(v,-4.6),7.05)
    scatter=plus(plus(mult(a,.69),mult(b,.181)),mult(c,.129))
    den=plus(.053,mult(1.19,mult(scatter,scatter)))
    beam=mult(mult(plus(.09,mult(roll,.93)),shaft),den)
    fall=mult(gauss(plus(v,1.4),6.45),gauss(w,7.61))
    shade=plus(plus(.032,mult(1.136,beam)),mult(mult(.169,den),fall))
    # Behind the open chelicerae there is a break through deep banks of cloud.
    brokenedge=plus(plus(v,1.968),plus(mult(1.3,plus(b,-.5)),mult(3.13,plus(a,-.5))))
    wisp=mult(gauss(brokenedge,1.01),gauss(plus(w,.61),1.47))
    keyslit=mult(gauss(plus(shift,.251),.496),gauss(plus(v,1.32),2.02))
    shade=plus(shade,mult(mult(plus(.21,mult(1.3,a)),den),plus(mult(.417,wisp),mult(.207,keyslit))))
    gate=gauss(plus(v,-6.01),1.6)
    opening=mult(mult(gauss(plus(shift,.11),.23),gate),4.1)
    scale=plus(shade,opening)
    pal=n(t,'ShaderNodeValToRGB',2100,120)
    col=pal.color_ramp
    col.elements[0].color=(.0021,.0044,.0069,1)
    col.elements[1].color=(.658,.765,.861,1)
    for p,rgb in [(.087,(.016,.027,.036)),(.169,(.027,.044,.061)),(.271,(.076,.114,.145)),(.48,(.248,.335,.408)),(.75,(.36,.494,.625))]:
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
    target=arr([(1 if k[0]=='L' or k=='R1' else -1)*11.4,6.7,a[2]+1.26])
    sheets('Root > '+k,anchors[k],target,(0,.04,-.44),.033,stray,16)
    sheets('Wall tie '+k,a,b,(.42,.15,-.26),.084,cob,65)
    if k=='R1':continue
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
    out.inputs['Anisotropy'].default_value=.404
    out.inputs['Density'].default_value=.013
    pos=n(t,'ShaderNodeNewGeometry',-1229,40)
    v=n(t,'ShaderNodeVectorMath',-985,410);v.operation='DOT_PRODUCT';v.inputs[1].default_value=(1.,.144,-.723)
    lin(t,pos,'Position',v,0)
    sub=n(t,'ShaderNodeMath',-740,407);sub.operation='SUBTRACT';sub.inputs[1].default_value=1.249
    lin(t,v,'Value',sub,0)
    ab=n(t,'ShaderNodeMath',-543,394);ab.operation='ABSOLUTE';lin(t,sub,0,ab,0)
    dec=n(t,'ShaderNodeMapRange',-328,440);dec.inputs[1].default_value=.02;dec.inputs[2].default_value=1.08
    dec.inputs[3].default_value=.186;dec.inputs[4].default_value=.0053
    lin(t,ab,0,dec,0)
    nt=n(t,'ShaderNodeTexNoise',-752,-78);nt.inputs['Scale'].default_value=1.19;nt.inputs['Detail'].default_value=4.;nt.inputs['Roughness'].default_value=.61
    lin(t,pos,'Position',nt,0)
    no=n(t,'ShaderNodeMapRange',-446,72);no.inputs[1].default_value=.272;no.inputs[2].default_value=.754
    no.inputs[3].default_value=.136;no.inputs[4].default_value=1.25;lin(t,nt,'Fac',no,0)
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
# The second scene shares the animated collection, but is independent of the cabin.
# A real rotating camera for sculpture inspection, no displacement of the animal.
BEAST.asset_mark()
BEAST.asset_data.description='捕网蛛 · 巨型毛蛛。八眼、双钩、四对分节步足、附着毛被与收丝动作。'
for tag in ['Araneae','巨物目击','丰收','毛蛛','V12']:
    BEAST.asset_data.tags.new(tag)
BEAST.instance_offset=(0.,0.,0.)
studio=bpy.data.scenes.new('12  /  捕网蛛      ·     造型棚')
studio.collection.children.link(BEAST)
studio.frame_start=192;studio.frame_end=299;studio.render.fps=24
studio.unit_settings.system='METRIC';studio.unit_settings.scale_length=90
studio.render.engine='CYCLES'
studio.render.resolution_x=1600;studio.render.resolution_y=1216
studio.render.resolution_percentage=100;studio.render.filter_size=1.15
studio.cycles.device=sc.cycles.device;studio.cycles.samples=80
studio.cycles.max_bounces=6;studio.cycles.diffuse_bounces=1;studio.cycles.glossy_bounces=3
studio.cycles.transmission_bounces=5;studio.cycles.use_denoising=True;studio.cycles.denoiser='OPENIMAGEDENOISE'
studio.cycles.use_adaptive_sampling=True;studio.cycles.adaptive_threshold=.013
studio.view_settings.view_transform='AgX';studio.view_settings.look='AgX - Medium High Contrast'
studio.view_settings.exposure=.25
studio.render.filepath='//study/spider_'
studio.world=bpy.data.worlds.new('Inspection chamber  /  造型棚')
studio.world.use_nodes=True
tree=studio.world.node_tree
tree.nodes.clear()
out=n(tree,'ShaderNodeOutputWorld',787,0)
ambient=n(tree,'ShaderNodeBackground',203,274)
ambient.inputs[0].default_value=(.134,.181,.25,1);ambient.inputs[1].default_value=.357
bk=n(tree,'ShaderNodeBackground',205,-84)
ray=n(tree,'ShaderNodeLightPath',158,560)
sw=n(tree,'ShaderNodeMixShader',509,135)
lin(tree,ray,0,sw,0);lin(tree,ambient,0,sw,1);lin(tree,bk,0,sw,2);lin(tree,sw,0,out,'Surface')
coord=n(tree,'ShaderNodeTexCoord',-1014,0)
dist=n(tree,'ShaderNodeVectorMath',-712,0);dist.operation='DISTANCE';dist.inputs[1].default_value=(.514,.51,0.)
lin(tree,coord,'Window',dist,0)
bgr=n(tree,'ShaderNodeValToRGB',-346,117)
bgr.color_ramp.elements[0].color=(.083,.112,.145,1.)
bgr.color_ramp.elements[1].color=(.0043,.007,.012,1.)
bgr.color_ramp.elements[1].position=.75
bgr.color_ramp.elements.new(.48).color=(.032,.042,.055,1.)
lin(tree,dist,'Value',bgr,0);lin(tree,bgr,0,bk,0)
room=group('12.1   造型棚  /  相机与照明',studio.collection)
def strip(label,pos,aim,pw,w,h,rgb):
    d=bpy.data.lights.new(label,'AREA');o=addob(bpy.data.objects.new(label,d),room)
    d.energy=pw;d.color=rgb;d.shape='RECTANGLE';d.size=w;d.size_y=h
    o.location=pos;look(o,aim)
    return o
strip('棚 · 阴天大面',(-3.82,-5.25,7.31),(.42,-.34,-.54),786.,5.73,4.3,(.875,.921,1.))
strip('棚 · 顶光',(4.95,3.2,6.87),(.54,-.86,.63),1457.,2.29,5.59,(.7,.824,1))
strip('棚 · 暖轮廓',(-5.77,3.06,2.69),(-1.34,.37,.21),850.,.82,4.21,(1,.779,.558))
strip('棚 · 反光板',(1.51,-7.12,-2.816),(.38,-.92,-.73),248.,2.3,1.04,(.923,.926,1.))
strip('棚 · 腹光',(-3.41,2.372,-5.82),(-1.24,.83,-.48),342.,3.25,4.12,(.604,.737,.9))
def scamera(label):
    d=bpy.data.cameras.new(label);o=addob(bpy.data.objects.new(label,d),room)
    d.lens=47.6;d.clip_start=.02;d.clip_end=160;d.sensor_fit='HORIZONTAL'
    d.sensor_width=36;d.display_size=.26;d.passepartout_alpha=1
    return o
orb=scamera('D   /   全身环视')
portrait=scamera('E   /   面部检查')
over=scamera('F   /   背面与足节')
portrait.location=(-1.61,-12.99,.905);portrait.data.lens=94.;look(portrait,(.03,-1.24,-.417))
over.location=(1.03,-3.12,25.94);over.data.lens=44.8;look(over,(-.021,.614,.33))
def orbit(theta,tilt=9.,lens=46.8):
    elev=math.radians(tilt);theta=math.radians(theta)
    radius=23.22
    target=arr((0.,.236,-.153))
    orb.location=target+radius*arr((sin(theta)*cos(elev),-cos(theta)*cos(elev),sin(elev)))
    orb.data.lens=lens
    look(orb,target)
orbit(-11)
studio.camera=orb;studio.frame_set(266)
if bpy.context.window:bpy.context.window.scene=sc
sc.camera=hero

# Slanting light striking the suspended particles behind the clasp.
for i,(origin_l,aim_l,power_l,width_l) in enumerate([
        ((5.71,.29,4.97),(-1.25,-.644,-2.96),736.1,.276),
        ((6.92,1.38,5.64),(-1.69,-.351,-3.01),397.3,.097),
        ((4.21,-.678,3.08),(-1.34,-2.353,-2.67),262.12,.106)]):
    d=bpy.data.lights.new('Caustic rays '+str(i),'SPOT')
    d.energy=power_l
    d.color=(.74,.861,1.)
    d.spot_size=width_l;d.spot_blend=.77;d.shadow_soft_size=.086
    lamp=addob(bpy.data.objects.new('漏光 / '+str(i),d),setcam)
    lamp.location=origin_l;look(lamp,aim_l)
    lamp.visible_glossy=False
    lamp.visible_diffuse=False
    lamp.visible_transmission=False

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
setup(1080,88)
record=bpy.data.texts.new('00 · 捕网蛛   /   使用说明')
record.write("""《第二架 Ⅱ · 丰收》    05    捕网蛛 v12

05 场景   |   舷窗内的手机
192–299 帧，24 fps。202 看窗框和机翼，231 第一次拉近，266 看面部，283 看趾钩收网。
A 是原位变焦镜头。B 和 C 是模型检查机位。默认停在第 266 帧。按 F12 渲染当前帧。

12 场景   |   造型棚
D 是全身，E 看头胸与螯肢，F 看背面和足节。两个场景共用同一套几何、毛发、材质和动作。
两个场景的时间标尺独立。若要对比，请设在相同帧号。

复用   |   01   巨蛛   /   Aranea
整个集合已标记为资产。01.5 是原生毛发，01.6 为各节的空物体控制器。
蛛丝、客机和前景机翼独立于巨蛛。受力丝端点已逐帧烘焙，修改动作后需重新求解。
无需外置图片、贴图或额外插件。造型和镜头由同目录下的 make_spider.py 构建。
""")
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
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'05_捕网蛛_v12.blend'),compress=True)
    log('BLEND written')
    sc.render.use_persistent_data=True
if 'render' in args:
    if 'cpu' in args:sc.cycles.device='CPU'
    setup(int(args.get('w','468')),int(args.get('s','8')))
    for key in args['render'].split(','):
        sc.camera={'A':hero,'B':full,'C':side}.get(key,hero)
        if key.isnumeric():sc.frame_set(int(key))
        sc.render.filepath=str(ROOT/(args.get('name','dev')+'_'+key+'.png'))
        log('Render',sc.render.filepath,sc.cycles.device)
        bpy.ops.render.render(write_still=True)
if 'study' in args:
    if bpy.context.window:bpy.context.window.scene=studio
    studio.frame_set(int(args.get('frame','266')))
    studio.render.resolution_x=int(args.get('sw','800'))
    studio.render.resolution_y=round(studio.render.resolution_x*.76)
    studio.cycles.samples=int(args.get('ss','15'))
    studio.render.use_persistent_data=True
    for code in args['study'].split(','):
        if code=='face':studio.camera=portrait
        elif code=='top':studio.camera=over
        else:
            vals=[float(q) for q in code.split('/')]
            studio.camera=orb;orbit(*vals)
        studio.render.filepath=str(ROOT/(args.get('name','study')+'_'+code.replace('/','-')+'.png'))
        log('Study',code,studio.render.filepath)
        bpy.ops.render.render(write_still=True,scene=studio.name)
    if bpy.context.window:bpy.context.window.scene=sc

log('End',len(bpy.data.objects),'objects',sum(o.get('fiber_count',0) for o in coat.objects),'fibers')
