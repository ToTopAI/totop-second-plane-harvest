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
start=time.time()
def log(*a):
    print('   [SPIN %5.1fs]'%(time.time()-start), *a,flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.name='05   /   牵丝   ·   Passenger POV'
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
sc.cycles.volume_bounces=0
sc.cycles.use_denoising=True
sc.cycles.denoiser='OPENIMAGEDENOISE'
sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=.025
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
Rot=np.array(Euler((.245,.116,.228),'XYZ').to_matrix())
offset=arr((-.205,0,.175))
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
        r.inputs['From Min'].default_value=.2
        r.inputs['From Max'].default_value=.8
        r.inputs['To Min'].default_value=max(.03,rough*(1-var*.77))
        r.inputs['To Max'].default_value=rough*(1+var*.77)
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
chitin=paint('Pelt   /   Carbon, layered cuticle',(.017,.013,.0135),.50,1.46,0,72,.38,.68,.08)
plate=paint('Plate   /   Creased umber',(.022,.016,.014),.422,1.49,0,89,.37,.52,.12)
fold=paint('Membrane   /   Joints',(.009,.006,.0052),.54,1.45,0,92,.5,.45)
rim=paint('Limbus   /   Eyelid edge',(.021,.014,.012),.375,1.48,0,121,.31,.42,.13)
lens=paint('Lens   /   Wet pigment, no baked highlight',(.0072,.0084,.0098),.159,1.44,0,47,.024,.27,.14)
horn=paint('Horn   /   Hooked obsidian',(.023,.0155,.0125),.284,1.53,.08,129,.17,.4,.15)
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
soft=fibre('Groom   /   Coal undercoat',(.008,.006,.006),.49)
guard=fibre('Groom   /   Nut-brown guard hairs',(.022,.019,.018),.35)
quill=fibre('Groom   /   Light-catching bristles',(.043,.038,.034),.305)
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
        W=width*wd*thick*1.095*np.clip(1+rand(.23),.45,1.6)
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

# ---- body and ocular tubercle -------------------------------------------------
def shield(v,a,b):
    x,y,z=v.transpose(2,0,1)
    seam=.034*np.exp(-((x/.14)**2+(y-.21)**2/.14))
    valley=np.exp(-((y-.14)**2+x*x)*.9)*np.maximum(z,0)
    h=(.022*np.sin(8*a+.8*np.sin(3*b))+.012*np.cos(14*a))*(1-z**2)*(.65+valley)
    w=1+.006*np.cos(21*x-12*y)*np.sin(15*y+4*z)+.0025*np.sin(58*z+17*y-5*x)
    # broadened clypeus, softened lateral grooves and a distinct median fovea
    return xyz(x*(1-.095*y)*(1+h)*w,y*(1-.047*z+.34*x*x*np.maximum(-y,0))*(1+h*.38)*w,z*(1-.072*y+1.75*h)*w-seam*valley*3+.023*y)
head=oval('Dorsal shield   /   头胸甲',(0,0,0),(1.015,1.09,.636),chitin,body,thorax,192,119,shield,True)
def sy(x,z):
    m=z/.659
    y=-math.sqrt(max(.03,1-(x/1.085)**2-m*m))
    return y*(1-.047*m+.34*x*x*(-y))*1.09
def mark_eyes():
    for s in [-1,1]:
        for index,(u,v,r) in enumerate([(.255,.089,.192),(.538,.312,.109),(.596,-.006,.086),(.754,.112,.12)]):
            # Individual glassy lenses, slightly proud of a raised dark sclerite.
            x=u*s;z=v+.008*s*(index%2)
            A=unit(arr((x*.87,-1,z*1.64)))
            U=unit(np.cross((0,0,1),A));B=np.cross(A,U)
            cp=arr((x,sy(x,z),z))+A*(r*-.137)
            cc=G(cp);lab=('L' if s>0 else 'R')+'.'+str(index+1)
            markers.append((cc,r))
            # radius of eye and corresponding surface depth profile
            for jj,(ma,k,d) in enumerate([
            (plate,[1.46,1.35,1.23,1.148,1.055,1.016],[-.28,.019,.16,.23,.267,.264]),
            (rim,[1.064,1.028,.994,.967,.93,.884],[.19,.256,.339,.382,.358,.278])]):
                t=np.linspace(0,tau,88,endpoint=False)
                ang=np.cos(t)[:,None]*U+np.sin(t)[:,None]*B
                ring=[]
                for ii,(rk,dep) in enumerate(zip(k,d)):
                    nr=.016*np.sin(7*t+cp[0]*6)+.012*np.cos(13*t+jj)+.005*np.sin(29*t+ii*.3)
                    nz=.04*np.sin(4*t+.25)+.03*np.sin(8*t+jj)+.012*np.sin(23*t)
                    ring.append(G(cp+r*((rk+nr)[:,None]*ang+(dep+nz)[:,None]*A)))
                surface(('Socket ' if jj==0 else 'Eye rim ')+lab,np.array(ring),ma,eyes,thorax,False)
            # Mask the seam with tufts combed back across the raised eye rims.
            anchors=np.linspace(0,tau,120,endpoint=False)
            ang=np.cos(anchors)[:,None]*U+np.sin(anchors)[:,None]*B
            collar=[]
            for b0 in np.linspace(0,1,7):
                rr=(1.044+b0*.38+.024*np.cos(11*anchors+1.4*b0))
                dep=(.29-.46*b0**1.55+.035*np.sin(7*anchors)+.021*np.cos(17*anchors+b0))
                collar.append(G(cp+r*(rr[:,None]*ang+dep[:,None]*A)))
            def combeye(p,no):
                rel=p-cc
                return unit(rel-np.outer(rel@(Rot@A),Rot@A))+.83*np.cross(Rot@A,unit(rel))*s+np.array((.41*s,0,-.32))
            groom('眼缘.'+lab,np.array(collar)[::-1],thorax,int(4900*r+.5),.05+r*.106,.00114,combeye,.227,None,.25)
            oval('Cornea   /   '+lab,cp,(r,r*.966,r*.976),lens,eyes,thorax,96,64,None,True)
mark_eyes()
def headmask(p,nor):
    m=np.ones(len(p))
    for c,r in markers:m=np.minimum(m,np.clip((clen(p-c)-r*.982)/.049,.0,1.))
    return m
def faceflow(p,no):
    x,y,z=back(p).T
    f=np.clip((z+.015)*5.92,-1,1)
    return xyz(x*1.53, .67+.3*x*x+.7*f, f*.91-.15-.37*np.abs(x))@Rot.T
groom('脸部',head,thorax,36500,.124,.00144,faceflow,.435,headmask,.245)
def abdomen(v,a,b):
    x,y,z=v.transpose(2,0,1)
    # subtle wavy flank folds and a tapered pedicel
    w=1+.157*y+.022*np.cos(13*y+.3*z)*np.abs(x)+.009*np.cos(27*y+.5*x)*np.abs(x)
    return xyz(x*w,y,z*w+.036*np.sin(y*2.1))
rump=oval('Opisthosoma   /   腹部',(-.20,2.29,.34),(1.36,1.69,1.16),chitin,body,abdroot,144,94,abdomen,True)
groom('腹部',rump,abdroot,69500,.172,.0019,lambda p,d:xyz(back(p)[:,0]*.48,1,-.16+back(p)[:,2]*.06)@Rot.T,.4,None,.20)
oval('Pedicel   /   腹柄',(0,1,.08),(.52,.56,.42),fold,body,thorax,44,28,None,True)
oval('Ventral sternum   /   胸板',(0,.03,-.399),(.688,.768,.283),plate,body,thorax,66,42,None,True)
for s in [-1,1]:
    for idx,d in enumerate([.18,.43]):
        tube('Spinneret '+str(idx)+'.'+str(s),[(s*d-.18,3.37,-.12),(s*d-.18,3.72,-.135),(s*d*1.18-.18,3.91,-.16),(s*d*1.24-.18,4-.1*idx,-.173)],[.159,.135,.095,.052],plate,body,abdroot,26,16,1,.047,True)

# ---- jaws, fangs and pedipalps ------------------------------------------------
palps={};fangs={}
for s in [-1,1]:
    lab='L' if s>0 else 'R'
    pivot=control('Chelicera.'+lab,G((s*.342,-.865,-.246)),thorax)
    fangs[s]=pivot
    def jawshape(v,a,b):
        x,y,z=v.transpose(2,0,1)
        return xyz(x*(1+.081*z+.024*np.cos(7*a)*(1-z*z))+.17*s*z-.087*s*z*z,y*(1+.15*z+.019*np.cos(8*a))+.13*z+.14*z*z,z)
    q=oval('Paturon   /   螯基.'+lab,(s*.337,-1.006,-.595),(.316,.339,.568),plate,jaws,pivot,96,68,jawshape,True)
    def jawflow(p,nor):
        x,y,z=back(p).T
        return xyz((x-.344*s)*2.2-.068*s,.045+.4*(y+1),-1)@Rot.T
    groom('螯肢.'+lab,q,pivot,13600,.169,.00182,jawflow,.237,None,.219)
    # each fang seats in its own fleshy collar, with a tapered inner groove
    collar=oval('Fang membrane.'+lab,(s*.295,-1.002,-1.017),(.178,.188,.161),fold,jaws,pivot,44,26,None,True)
    tooth=control('Fang.'+lab,G((s*.353,-1.026,-.955)),pivot,size=.05)
    hook=[(s*.34,-1.00,-.945),(s*.35,-1.055,-1.077),(s*.327,-1.135,-1.216),(s*.261,-1.218,-1.36),(s*.182,-1.281,-1.468),(s*.085,-1.33,-1.57+.029*s)]
    tube('Fang   /   螯牙.'+lab,hook,[.138,.144,.112,.075,.044,.0018],horn,jaws,tooth,64,62,.844,.031,True)
    a0=control('Palp.base.'+lab,G((s*.673,-.54,-.229)),thorax)
    pp=G([(s*.641,-.56,-.24),(s*.811,-.729,-.33),(s*.946,-.871,-.526),(s*.991,-1.057,-.589),(s*.893,-1.175,-.902),(s*.767,-1.269,-1.139),(s*.582,-1.305,-1.369+s*.017)])
    pa=a0
    for j,(p0,p1,r0,r1) in enumerate(zip(pp[:-1],pp[1:],[.117,.119,.103,.11,.106,.059],[.115,.095,.085,.083,.068,.002])):
        if j==3:palps[s]=pa=control('Palp.tibia.'+lab,p0,pa)
        if j==4:pa=control('Palp.tarsus.'+lab,p0,pa)
        desired=(p1-p0)
        mid=(p0+p1)*.5+arr((.022*s,-.019,.012))*(.55 if j<3 else 1)
        seg=tube('Palp '+lab+'.'+str(j),[p0-.13*desired,lerp(p0,mid,.33),mid,lerp(mid,p1,.61),p1+.042*desired],[r0*.80,r0,r0*.62+r1*.48,r1*.72+r0*.22,r1],plate if j<5 else horn,jaws,pa,34,22,.922,.065)
        if j<5:
            oval('Palp joint '+lab+'.'+str(j),p0,[r0*.918]*3,fold,jaws,pa)
            groom('触肢.'+lab+str(j),seg,pa,1500,.115,.00163,'leg',.471,None,.218)
log('Corneas and jaws',len(markers),len(coat.objects))

# ---- One articulated 7-segment chain per leg. Left is the animal's left. -------
# The endpoints were blocked against the portrait film gate. Y separates legs in depth.
sockets=[(.625,-.549,-.181),(.832,-.222,-.156),(.832,.159,-.14),(.664,.554,-.133)]
paths={
'L1':[(.936,-.738,-.351),(1.135,-.946,-.25),(2.075,-1.5,-.015),(1.86,-1.638,-.281),(.917,-1.809,-1.603),(.415,-1.859,-2.01),(.265,-1.9,-2.337)],
'L2':[(1.03,-.32,-.19),(1.26,-.409,-.056),(2.694,-.497,.339),(2.93,-.52,.115),(3.324,-.63,-1.08),(3.212,-.83,-1.809),(3.017,-.94,-2.168)],
'L3':[(.917,.407,.055),(1.095,.566,.232),(3.01,1.206,1.185),(3.337,1.327,1.103),(4.234,1.39,.121),(4.033,1.42,-.573),(3.856,1.41,-.924)],
'L4':[(.737,.822,.229),(.983,1.08,.57),(2.431,1.998,2.184),(2.739,2.337,2.404),(3.651,2.781,2.948),(4.097,3.057,2.965),(4.34,3.27,2.773)],
'R1':[(-1.018,-.816,-.244),(-1.319,-.941,-.262),(-2.249,-1.234,.168),(-2.461,-1.397,-.08),(-3.172,-1.579,-1.197),(-3.216,-1.711,-2.121),(-3.072,-1.812,-2.606)],
'R2':[(-1.263,-.41,-.118),(-1.48,-.29,-.061),(-2.231,.148,.718),(-2.513,.171,.639),(-3.474,.252,-.201),(-3.676,.107,-.895),(-3.656,-.028,-1.32)],
'R3':[(-1.213,.061,.058),(-1.342,.262,.188),(-2.916,.809,1.641),(-3.321,.996,1.583),(-4.315,1.278,.897),(-4.486,1.355,.181),(-4.414,1.36,-.263)],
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
    factor=[1.,.863,.91,.94][i]
    for j,name in enumerate(seg_ids):
        a=pts[j];b=pts[j+1];delta=b-a;L=clen(delta);t=unit(delta)
        ctrl=control(lab+'.'+str(j+1)+'   /   '+name,a,ctrl,size=.092 if j<5 else .057)
        artic[lab].append(ctrl)
        r0=arr([.196,.165,.153,.173,.157,.119,.082])[j]*factor
        r1=arr([.182,.144,.149,.141,.106,.073,.047])[j]*factor
        bend=unit(np.cross((0,-1,0),t))*([0.,-.02,.058,.038,.077,.037,.037][j])*s
        if j in (2,4):bend+=arr((0,-.027,0))
        if j==6:bend*=.48
        grid=tube(lab+'   /   '+name,[a-t*r0*.15,a+t*r0*.5,lerp(a,b,.38)+bend*.82,lerp(a,b,.66)+bend,b-t*r1*.52,b+t*r1*.16],[r0*.819,r0,r0*.87+r1*.24,r1*.73+r0*.30,r1,r1*.79],chitin if j not in [0,1,3] else plate,legs,ctrl,38 if j>1 else 32,32 if j>1 else 18,.923,.065)
        ball=oval('Hinge '+lab+'.'+str(j),a,(r0*.912,r0*.97,r0*.959),fold,legs,ctrl,32,22)
        # flared annulus at the end of each segment protects the membranous joint
        if j>0:
            cap=tube('Condyle '+lab+'.'+str(j),[a,a+t*r0*.27,a+t*r0*.43,a+t*r0*.68],[r0*.902,r0*1.03,r0*1.046,r0*.954],plate,legs,ctrl,38,13,.964,.063)
        groom(lab+' '+name,grid,ctrl,int((2150*L+392)*factor*(1.48 if i==0 else 1.)),.036+.834*r0,.00176,'leg',.438,None,.245)
        if 2<=j<=6:leg_hair_spines(lab+' '+name,grid,ctrl,r0,int(57*L+14))
    tarsal[lab]=ctrl
    fp=pts[-1];T=unit(fp-pts[-2])
    if lab=='L1':
        claw=fp+arr([[.016,.0,.043],[-.01,-.004,-.006],[-.006,-.011,-.063],[.027,-.014,-.118],[.077,-.015,-.153],[.121,-.011,-.143]])
        fronttouch=claw[3]+arr((.016,-.003,.011))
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
milk=paint('Airframe enamel',(.755,.775,.785),.293,1.49,.22,0,coatwt=.15,emission=(.038,.052,.07))
metal=paint('Aluminium   /   edges',(.37,.398,.42),.298,1.5,.65)
red=paint('Vertical stabilizer   /   vermilion',(.63,.0105,.008),.319,1.49,.12,0,coatwt=.2,emission=(.088,.004,.002))
smoke=paint('Cockpit and cabin glazing',(.008,.019,.03),.21,1.53,.2,0,coatwt=.35)
intake=paint('Nacelle   /   fan',(.012,.015,.019),.5)
silk=paint('Silk   /   taut cable',(.444,.498,.548),.286,1.49,.23,0,coatwt=.16,emission=(.145,.173,.19))
veil=paint('Silk   /   thinner branches',(.265,.31,.362),.379,1.53,.19,0,coatwt=.11,emission=(.041,.052,.076))
fine=paint('Silk   /   under tension',(.578,.626,.715),.316,1.47,.22,0,coatwt=.12,emission=(.143,.156,.169))
jet0=arr((-.314,-1.61,-3.147))
jet=control('JET   /   Red tail',jet0,None,plane,size=.15)
Jmat=np.array(Euler((.365,-.424,.638),'XYZ').to_matrix())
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
jm('Flight deck',(-.231,0,.0062),(.0135,.0217,.0074),smoke,32,18)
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
        jm('Window.%s.%02d'%(s,w),(x,s*.02452,.0028),(.0023,.00063,.00305),smoke,8,7)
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
    si=1 if k[0]=='L' else -1
    i=int(k[1])-1
    dest1=p+arr((si*(2.54+i*.15),1.77,2.21+i*.28))
    dest2=p+arr((si*(1.72-i*.14),3.42,-1.69+i*.21))
    if k=='R1':dest2=arr((.64,1.72,-4.41))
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
area('01   Aperture | edge',(7.4,7.9,6.42),(0,-.5,.1),1145,3.45,1.23,(.78,.889,1.),.89)
area('02   Bounce | wet silk',(-4.05,-3.5,1.86),(-.25,-.55,-.5),149,3.0,4.85,(.70,.814,1.),0)
area('03   Distant cool fill',(1.35,-5.78,3.15),(0,-1,0),280,6.,2.4,(.965,.878,.79),0)
area('04   Threads | rim',(3.24,-1.42,.359),(.42,-1.35,-.65),66,.84,3.21,(.91,.954,1.),0)
area('05   Blue reflected haze',(-.51,-1.51,-4.35),(0,0,-.86),60,4.8,3.8,(.45,.625,.78),0)
area('06   Eye line | high slit',(.0,-6.25,3.85),(0,-1,.13),49,5.1,.52,(.887,.927,1.),0)
# A single irregular opening reflected in the corneas, seen by glossy rays only.
card,nt,oo=mat('Day crack   /   Thin distant sky')
ce=n(nt,'ShaderNodeEmission',0,0)
ce.inputs['Color'].default_value=(.73,.856,1.,1);ce.inputs['Strength'].default_value=39.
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
hero=camera('A   /   乘客手动变焦',(0,-24.,.09),(-.016,-1.23,-1.235),242.,22.92,2.65)
full=camera('B   /   全身检查',(0,-24,.09),(-.28,-1.23,-.4),88.,23.,2.8)
side=camera('C   /   四分之三',(12.0,-17.9,5.9),(.28,.49,-.48),72,21.8,2.65)
sc.camera=hero
for ii,(pt,pw,wh,col) in enumerate([((3.44,-3.29,3.43),436,(3.55,.87),(.82,.91,1)),((-3.73,-3.69,.78),126,(1.75,.68),(.78,.839,.93)),((2.43,-1.78,-1.18),40,(.72,.64),(1,.915,.829))]):
    mo=area('Fiber bounce '+str(ii),pt,(0,-.88,-.24),pw,*wh,col,.8)
    mo.light_linking.receiver_collection=coat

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
    setsegment(spanlist[0],A,B,f,.017*(1-leg_pull))
    setsegment(spanlist[1],A,right,f,.013*(1-leg_pull))
    setsegment(spanlist[2],B,left,f,.038*(1-.78*tug))
    if f in (196,230,265,279,295):log('POSE',f,'claw',A.round(4),'latch',B.round(4))
    # Fixed eye point at the seat except for a small frame shake. No punch-in of a flat image.
    lens1=47.+42.7*focus1+1.96*(E(f,217,220)-E(f,220,224))
    hero.data.lens=lens1+152.*focus2
    keyed(hero.data,'lens',f)
    aim=lerp((-2.31,-1.23,-2.066),(-.184,-1.23,-.457),focus1)
    aim[0]-=.526*(E(f,210,218)-E(f,219,227))
    aim[2]+=.067*(E(f,215,220)-E(f,220,225))
    aim=lerp(aim,(-.006,-1.23,-1.213),focus2)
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
    hero.data.dof.focus_distance=22.96-.177*focus1-.081*focus2-6.4*(E(f,239,244)-E(f,244,253))
    hero.data.dof.aperture_fstop=3.8-2.79*(E(f,239,244)-E(f,244,253))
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
    shade=plus(plus(.043,beam),mult(mult(.285,den),fall))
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
    bs.inputs['Base Color'].default_value=(*albedo,1)
    bs.inputs['Specular IOR Level'].default_value=.283
    bs.inputs['Roughness'].default_value=.417
    bs.inputs['Sheen Weight'].default_value=.25
    p=n(t,'ShaderNodeNewGeometry',-1140,272)
    v=n(t,'ShaderNodeVectorMath',-910,345)
    v.operation='DOT_PRODUCT';v.inputs[1].default_value=(.992,0,-.52);lin(t,p,'Position',v,0)
    sub=n(t,'ShaderNodeMath',-682,370);sub.operation='SUBTRACT';sub.inputs[1].default_value=1.911
    lin(t,v,'Value',sub,0)
    av=n(t,'ShaderNodeMath',-496,370);av.operation='ABSOLUTE';lin(t,sub,0,av,0)
    mp=n(t,'ShaderNodeMapRange',-288,374);mp.inputs[1].default_value=.01;mp.inputs[2].default_value=4.75;mp.inputs[3].default_value=lum*2.62;mp.inputs[4].default_value=lum*.218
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
    P+=R(0,.0015,(nr,npnt,3))
    P+=.119*R(0,1,(nr,1,3))*np.sin(pi*u)**3*(h>.917)
    rad=w*silkrng.uniform(.22,1.49,(nr,1))*(.84+.3*np.sin((u[:,:,0]*3.1+h[:,:,0])*4.))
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
    target=arr([(1 if k[0]=='L' else -1)*11.4,6.7,a[2]+1.26])
    sheets('Root > '+k,anchors[k],target,(0,.04,-.44),.033,stray,16)
    sheets('Wall tie '+k,a,b,(.42,.15,-.26),.084,cob,65)
    sheets('Weblet '+k,b,target,(.13,-.49,-.54),.094,cob,67)
    for j in range(10):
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
for j in range(22):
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

def setup(w,samp):
    sc.render.resolution_x=w
    sc.render.resolution_y=round(w*16/9)
    sc.cycles.samples=samp
sc.frame_set(int(args.get('frame','276')))
setup(1080,56)
if 'save' in args:
    sc.render.filepath='//test/05_'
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
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'05_牵丝.blend'),compress=True)
    log('BLEND written')
if 'render' in args:
    setup(int(args.get('w','468')),int(args.get('s','8')))
    for key in args['render'].split(','):
        sc.camera={'A':hero,'B':full,'C':side}.get(key,hero)
        sc.render.filepath=str(ROOT/(args.get('name','dev')+'_'+key+'.png'))
        log('Render',sc.render.filepath)
        bpy.ops.render.render(write_still=True)
log('End',len(bpy.data.objects),'objects',sum(o.get('fiber_count',0) for o in coat.objects),'fibers')
