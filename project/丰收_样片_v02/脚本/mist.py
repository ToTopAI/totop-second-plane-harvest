"""A straggling silk veil slapped onto the cold outer ply of the window.
Shared geometry in reversed port coordinates for inside and outside.
Long runs have unequal envelopes and sub-filaments. Patches of dew form
only along some of them. There is no repeated pattern of glue pads.
"""
from lib import *
import silk as S
def edgeglass(name,tone,pale,alpha,eta):
    m,t,output=mat(name)
    spec=n(t,'ShaderNodeBsdfPrincipled',23,76)
    spec.inputs['Base Color'].default_value=(*tone,1)
    spec.inputs['Roughness'].default_value=.208
    spec.inputs['IOR'].default_value=eta
    spec.inputs['Coat Weight'].default_value=.311
    spec.inputs['Coat Roughness'].default_value=.173
    spec.inputs['Transmission Weight'].default_value=.21
    spec.inputs['Emission Color'].default_value=(*pale,1)
    spec.inputs['Emission Strength'].default_value=.149
    fres=n(t,'ShaderNodeFresnel',-233,-111);fres.inputs[0].default_value=eta
    mul=n(t,'ShaderNodeMath',33,-164);mul.operation='MULTIPLY_ADD'
    mul.inputs[1].default_value=1.-alpha;mul.inputs[2].default_value=alpha
    lin(t,fres,0,mul,0)
    transparent=n(t,'ShaderNodeBsdfTransparent',82,367)
    mix=n(t,'ShaderNodeMixShader',410,156)
    lin(t,mul,0,mix,0);lin(t,transparent,0,mix,1);lin(t,spec,0,mix,2);lin(t,mix,0,output,'Surface')
    return m
class Smear:
    def __init__(self,parent,plane='in'):
        self.inside=plane=='in'
        self.o=empty('玻璃上残存的丝 · '+plane,models,parent)
        self.c=group('开裂的湿丝和冷凝 · '+plane,models)
        self.g=g=np.random.default_rng(615183)
        self.unit=.085/22.77
        self.film=edgeglass('薄丝膜',(.261,.338,.387),(.218,.267,.308),.49,1.493)
        self.drops=edgeglass('凝珠',(.038,.062,.083),(.038,.071,.086),.637,1.338)
        self.verge=paint('斜光 · 细丝',(.284,.343,.378),.293,1.46,.28,emission=(.076,.089,.096))
        self.edge=paint('斜光 · 受拉',(.486,.577,.629),.35,1.395,.244,emission=(.162,.201,.221))
        self.dark=paint('玻璃 · 夹缝',(.071,.093,.106),.38,1.44,.306,emission=(.009,.013,.016))
        self.hi=paint('附着水珠 · 月光',(.39,.486,.529),.26,1.4,.27,emission=(.394,.468,.521))
        self.geo=[];self.patches=[]
        self.placed=False
        self.lights=[]
        if self.inside:
            for k,(at,area,color,pw) in enumerate([((.0143,.0829,.016),(.0073,.00141),(.863,.933,1.),.00073),
                   ((-.014,.0851,.0044),(.00288,.0062),(.98,.74,.539),.000224)]):
                l=lamp('玻璃外 · 斜向纤维光',O+arr(at),O+arr((.0,.08588,.0)),.0,*area,color,.871)
                l.parent=parent
                l.light_linking.receiver_collection=self.c
                self.lights.append((l,pw))
        # Width, core radius and consolidation vary along a single line.
        # A second, softer group comes to rest above it, toward the lens edge.
        sections=[
           (434.,[(-5.2,4.14),(-3.29,3.251),(-1.574,1.936),(-.26,1.242),(1.442,.471),(3.547,-.773),(5.3,-1.42)],.211,.00612,67,.4),
           (435.,[(-4.73,5.492),(-3.61,4.069),(-2.337,3.007),(-1.574,1.936),(-.528,.188),(.283,-1.239),(.819,-2.172),(2.846,-5.041),(4.118,-7.49)],.042,.00418,21,.16),
           (435.8,[(-6.45,3.11),(-3.29,3.251),(-2.337,3.007),(-1.17,2.974),(1.357,3.354),(4.98,4.862)],.141,.00361,29,.35),
           (436.6,[(-4.38,-3.119),(-2.203,-1.55),(-.528,.188),(-.26,1.242),(.428,3.365),(.533,6.157)],.023,.00291,9,.12),
           (435.4,[(-4.12,7.71),(-3.08,4.893),(-2.337,3.007),(-2.118,2.105),(-2.193,.631),(-2.203,-1.55),(-2.812,-4.51),(-3.481,-8.08)],.288,.00496,75,.55),
           (437.2,[(-4.475,-6.843),(-2.09,-4.967),(-.311,-3.21),(.795,-2.216),(1.71,-1.042),(2.784,-.303),(4.262,.319)],.127,.00473,32,.33),
           (438.4,[(-3.945,-3.74),(-1.92,-3.438),(-.311,-3.21),(.218,-3.728),(1.365,-5.591),(1.992,-7.618)],.0403,.00376,16,.28),
           (439.2,[(-4.547,1.951),(-2.118,2.105),(-1.574,1.936),(-1.17,2.974),(-1.653,5.486),(-1.58,8.224)],.054,.00236,15,.14),
           (439.7,[(2.74,7.132),(2.68,4.129),(2.48,2.195),(1.442,.471),(1.71,-1.042),(3.21,-1.641),(4.928,-1.513)],.025,.00187,11,.11),
           (440.4,[(-5.822,5.248),(-3.08,4.893),(-1.653,5.486),(-.251,5.12),(1.357,3.354),(2.48,2.195),(4.2,.947)],.305,.00381,43,.17)]
        bank=[]
        for j,(hit,pts,width,rad,count,bend) in enumerate(sections):
            steps=(len(pts)-1)*21+1
            path0=arr([[x,.021+.0011*j,z]for x,z in pts])
            base=S.catpath(path0,steps)
            run=np.linspace(0.,1.,steps)
            phase=np.linspace(.0,len(pts)-1.,steps)
            # Some ends have stuck hard. Others stand proud of the glass.
            r=np.sin(phase*pi)**2
            med=.59+.313*np.sin(7*phase*.311+j)+.106*np.sin(9*phase*.61-j)
            base[:,1]+=bend*r*med
            base[:,2]-=r*(.02+.014*np.cos(17*run))
            d=unit(np.gradient(base,axis=0))
            t=unit(cr(d,arr([0.,1.,0.])))
            u=run[None,:,None];b=r[None,:,None]
            fibre=np.concatenate([g.normal(0.,.23,(count,1,1)),g.uniform(.07,.233,(count,1,1)),g.normal(0.,.291,(count,1,1))],axis=-1)
            w0=g.uniform(0,tau,(count,1,1))
            shape=(.29+.21*np.sin(26.77*u+w0)+.45*np.sin(14.96*u+j)**2+.49*b)*width
            shift=g.normal(0.,.74,(count,1,1))
            P=base+shape*(fibre+t*shift*.59)+shape*g.normal(0.,.19,(count,1,3))*np.sin(77.4*u+w0)
            P+=t*(.032*width+.0021)*np.sin(181*u+w0*2.)+t*.0019*np.sin(457*u+w0)
            P[0]=base
            if count>10:
                P[1]=base+.006*t*(1.+.56*np.cos(67*u[0]+j))
                P[2]=base-.0054*t+.00151*np.cos(35*u[0]+j)
            P[:,:,1]=np.maximum(.0031,P[:,:,1])
            radii=rad*g.uniform(.153,.747,(count,1))*(.75+.28*np.cos(35*run+w0[:,:,0])+.17*np.sin(87*run+.751*j))
            radii[0]=rad*(.82+.26*np.sin(17.23*phase+j)+.19*np.cos(7.*phase))
            mats=[self.verge,self.edge,self.film,self.dark]
            matid=g.choice(4,(count,),p=[.36,.107,.36,.173]);matid[0]=0 if j%2 else 1
            ob=curvearr('剥落边缘 · %02d'%j,P,radii,mats,matid,self.c);ob.parent=self.o
            ob.visible_shadow=False
            self.geo.append((ob,P,hit,j))
            # Localized ragged ends caught between real mother threads.
            cork=S.FiberBank(2910+j,22)
            for k in range(74 if count>32 else 22):
                lo=g.uniform(.051,.918);span=g.uniform(.009,.083)
                a=S.points(P[g.integers(count)],lo)
                b0=S.points(P[g.integers(count)],lo+span*.77)
                side=g.choice([-1.,1.]);sz=g.exponential(.048)
                if k%4==0:b0=b0+arr([sz*side,sz*1.77,-sz])
                elbow=lerp(a,b0,.41)+arr([sz*.43,.49*sz,.67*sz])*side
                cork.cable([a,elbow,b0],g.integers(1,4),rad*g.uniform(.21,.59),.004,self.verge if k%5 else self.edge,g.uniform(.0,.027),.47)
            obj=cork.flush('黏丝上的断绒',self.o,self.c)
            self.geo.append((obj,arr([a.vector for a in obj.data.attributes['position'].data]).reshape(-1,22,3),hit,j))
            obj.visible_shadow=False
            for k in range(12 if j in [0,1,4,5] else 5):
                p=g.uniform(.096,.912)
                for r0 in range(int(g.integers(2,6))):
                    l=p+g.normal(0.,.009)
                    pt=S.points(P[0 if r0==0 else int(g.integers(count))],l)
                    size=(g.uniform(.013,.035) if not r0 else g.uniform(.0036,.0134))
                    bank.append((pt,size,S.points(d,l),hit,j))
        self.beads(bank)
        if not self.inside:self.o.scale=(-.00149,-.00149,.00149)
    def beads(self,bank):
        # Small wet core / dark meniscus / sky reflection. Group the beads in
        # a common mesh per impact time rather than one object per glint.
        for j in range(10):
            faces=[];positions=[];materialid=[];idx=0
            for p,r,tan,hit,k in bank:
                if k!=j:continue
                for center,shape,m in [(p,[1.41,.763,.931],0),(p+arr([-.29,-.58,.43])*r,[.47,.31,.236],1),(p+arr([.31,.13,-.55])*r,[.83,.153,.344],2)]:
                    Q=ellgrid((0.,0.,0.),arr(shape)*r,11,7)
                    c,s=tan[0],tan[2]
                    Q=Q@arr([[c,0.,s],[0.,1.,0.],[-s,0.,c]])+center
                    n0,n1=Q.shape[:2]
                    ix,iy=np.indices((n0-1,n1))
                    a=ix*n1+iy;b=ix*n1+(iy+1)%n1
                    quads=idx+np.stack([a,b,b+n1,a+n1],axis=-1).reshape(-1,4)
                    faces.append(quads);positions.append(Q.reshape((-1,3)))
                    materialid.append(np.full(len(quads),m,int));idx+=n0*n1
            xyz0=np.concatenate(positions)
            o=mesharr('水珠 · 黏附 %02d'%j,xyz0,np.concatenate(faces),[self.drops,self.hi,self.dark],np.concatenate(materialid),self.c)
            o.parent=self.o;o.visible_shadow=False
            self.geo.append((o,xyz0,self.geo[2*j][2],j))
    def motion(self,f):
        if self.inside:
            self.o.location=O+arr((0,.08571,0));self.o.scale=(self.unit,)*3
            for light,power in self.lights:light.data.energy=power*E(f,428,436)
        elif self.placed:return
        self.fixed=0;self.slip=0.
        for obj,base,hit,j in self.geo:
            if self.inside and f<hit-5.7:obj.hide_render=True;continue
            obj.hide_render=False
            if not self.inside:
                q=base.copy()
                q[...,1]=np.minimum(q[...,1],.27)
                writepos(obj,q);continue
            # Shock travels across the outer ply. Once each point has adhered
            # it stays where it landed. Only the free, lifted portions flutter.
            phase=f-hit+.19*base[...,2]-.223*base[...,0]
            air=smooth(-phase/4.5)
            slack=np.clip((base[...,1]-.016)*4.,0.,1.)
            vib=slack*np.exp(-.39*np.maximum(0.,phase))*np.sin(np.maximum(0.,phase)*1.376-.162*j)
            offset=xyz(air*(5.83+.096*j)-.103*vib,air*(2.86+.014*j)+.131*vib,-air*(9.617-.152*j)+.11*vib)
            P=base+offset
            P[...,1]=np.maximum(.00038,P[...,1])
            writepos(obj,P)
            if obj.type=='CURVES' and 'trace' in args:
                lock=(phase>=0.) & (base[...,1]<=.016)
                if np.any(lock):
                    xyz0=np.empty(P.shape,dtype=np.float32)
                    obj.data.attributes['position'].data.foreach_get('vector',xyz0.ravel())
                    ref=base[lock].copy()
                    ref[:,1]=np.maximum(.00038,ref[:,1])
                    self.fixed+=int(lock.sum())
                    self.slip=max(self.slip,float(mag(xyz0[lock]-ref).max()))
                    assert self.slip<2e-6,(f,j,'slip',self.slip)
        self.placed=True
