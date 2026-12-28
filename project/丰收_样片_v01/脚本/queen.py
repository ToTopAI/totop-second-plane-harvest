"""The nest's arch and the catch. Same cuticle, eyes, wet cornea and fang casting as 12.1.
The far chelicera flexes back under the prosoma. Its near mate is lit only at the end.
The load-bearing claw has a prescribed contact point solved back up a seven-link leg."""
from lib import *
import walker as W
import silk as S
from kinetic import swing,apply
class Arch:
    def __init__(self,quality=0):
        self.src=a=W.asset(quality);self.form=W.maps(quality)
        self.c=group('09 · 穹顶的眼窝',models)
        self.root=empty('颌与额甲',self.c)
        self.limb=empty('承重前足',self.c)
        self.scale=1.819
        self.base=arr((-.273,-3.152,4.023))
        self.initial=(.397,-.061,.023)
        self.parts={}
        for k in [0,1,2,3,4,5,6,7,8,9,10,11,12]:
            self.parts[k]=self.build(k,self.root if k<6 else self.limb)
        self.pins()
        self.teeth()
        self.set(590)
    def build(self,k,parent):
        a=self.src;c=self.c
        x=np.flatnonzero(a['groups']==k)
        if k<6:o=empty(['Eye bank · 天穹','Abdomen','Chelicera · far','Chelicera · near','Taster · R','Taster · L'][k],c,parent)
        else:o=empty('承重节 %02d'%(k-5),c,parent)
        take=a['groups'][a['faces'][:,0]]==k
        ix=np.zeros(len(a['verts']),dtype='i');ix[x]=np.arange(len(x))
        geom=mesharr(o.name+' · chitin',a['verts'][x],ix[a['faces'][take]],self.form,a['palette'][take],c)
        geom.parent=o
        if k==1:off(geom)
        sel=a['hairIDs']==k
        if sel.any() and k!=1:
            hair=curvearr(o.name+' · 防御毛',a['locks'][sel],a['radii'][sel]*.987,self.form,a['shades'][sel],c)
            hair.parent=o
        return o
    def teeth(self):
        # Trace the live mesh cross sections so every root is inside the
        # keratin; vary height and lean rather than making a row of spikes.
        a=self.src;g=np.random.default_rng(751)
        obj3=self.parts[3]
        pts=a['verts'][a['groups']==3]
        for j,z in enumerate(np.linspace(-1.131,-1.569,13)):
            p=pts[(abs(pts[:,2]-z)<.016)&(pts[:,1]<-.923)]
            if len(p)<4:continue
            p=p[p[:,0].argsort()[-max(4,len(p)//12):]].mean(0)
            l=g.uniform(.048,.073)*(1.-.285*j/13.)
            start=p+arr([-.038,.006,.009])
            path=[start,p,p+arr([.68*l,-.0184,.236*l]),p+arr([1.13*l,-.025,.828*l])]
            tube('Inner ridge · 留齿',path,[.022,.017,.0102,.00062],self.form[9],self.c,obj3,10,12,.746,.16)
        # silk caught on the tips and a few fine bristles outline the jaw
        bank=S.FiberBank(1932,29)
        for j in range(11):
            q=pts[(abs(pts[:,2]-g.uniform(-1.56,-1.22))<.02)&(pts[:,1]<-.93)]
            if not len(q):continue
            k=q[q[:,0].argsort()[-2]]
            end=k+arr((g.uniform(.23,.83),g.uniform(.07,.86),g.uniform(.657,1.26)))
            bank.cable(S.roots(k,end,.016),4,.000369,.00351,S.dusk,.019)
        bank.flush('Torn lines · 螯丝',obj3,self.c)
    def pins(self):
        j=self.src['J'][0]
        axis=unit(j[-1]-j[-2])
        U=unit(cr(axis,[0.,0.,1.]));V0=cr(axis,U)
        bank=S.FiberBank(9882,31);g=bank.g
        for k in range(15 if "fullweb" in args else 19):
            rho=g.uniform(.046,.067)
            alt='fullweb' in args
            a=np.linspace(0,tau,21)
            x=axis*(g.uniform(-.067,.016)+.012*np.sin(2*a+k)[:,None])
            p=j[-1]+x+rho*(np.sin(a)[:,None]*U+np.cos(a)[:,None]*V0)
            if alt:
                p+=.013*np.cos(2.*a+.35*k)[:,None]*V0+.015*sin(3.45*k)*U+.007*np.sin(3.8*a+.373*k)[:,None]*axis
                p+=.0191*np.sin(1.73*a+.45*k)[:,None]*axis
                bank.cable(p,4,.0011 if k%3==1 else .0014,.0034,S.wash if k%3==0 else S.shade,.00321)
                if k%2:
                    bank.cable([p[3],p[14]+axis*.034,p[11]-.0185*V0,p[7]],7,.00123,.00662,S.wool,.0017)
            else:bank.cable(p,4,.00163,.0031,S.wash if k%3 else S.wool,.002)
        bank.flush('Wrapped load point',self.parts[12],self.c)
    def solve_leg(self,O0,R,f,point,pull):
        k=self.src['J'][0]
        old=np.diff(k,axis=0);s=self.scale;l=mag(old)*s
        a=O0+s*(R@k[0])
        b=a+l[0]*unit(arr((.835,.26,.42)))
        c=b+l[1]*unit(arr((.763,.647,.14)))
        # The last two segments are the downward hook; as the claw closes
        # the extension is taken up by the high knee without length changes.
        u=unit(arr((-.391+.117*pull,-.077+.046*pull,-.907)))
        ankle=point-u*l[6]
        met=ankle+unit(arr((.379+.239*pull,-.183,.872)))*l[5]
        pat=unit(arr((.08,.95,.16)))*l[3]
        d=met-c-pat
        e=unit(d);pole=unit(arr((.78,0,.514))-e*np.dot(e,(.78,0,.514)))
        diag=mag(d);along=(l[2]**2-l[4]**2+diag*diag)/(2*diag)
        assert l[2]**2>along**2
        knee=c+along*e+pole*math.sqrt(l[2]**2-along**2)
        J=arr([a,b,c,knee,knee+pat,met,ankle,point])
        end=np.diff(J,axis=0)
        M=swing(unit(old),unit(end))
        # Bodily rotations do not compound down the leg.
        for i in range(7):
            locrot(self.parts[6+i],J[i]-s*(M[i]@k[i]),M[i],s)
        self.contact=point;self.J=J;self.M=M
        self.err=float(abs(mag(end)-l).max())
        assert self.err<1.e-5
    def set(self,f):
        w=E(f,472,510);brake=E(f,509,526)
        take=E(f,559,582)-.142*E(f,582,598)
        pulse=E(f,599,608)-.31*E(f,608,620)
        inhale=sin((f-509)*.055)
        amount=.38*w-.077*brake+.587*take+.16*pulse
        O0=self.base+arr((-.029*amount,.048*inhale,-.053*take+.018*inhale))
        R=rot(arr(self.initial)+arr((.014*inhale+.031*take,-.028*take,.021*amount)))
        self.R=R;self.center=O0
        locrot(self.root,O0,R,self.scale)
        base=self.src['axis']
        face=[(0,0,0),(.02*inhale,0,0),(1.958,-.561+.036*amount,-.318),(-.177+.006*inhale,.303-.041*take,.071+.029*inhale),(.892,-.429,-.092),(-.192,.462,.27)]
        for i in range(6):
            r=rot(face[i]);locrot(self.parts[i],base[i]-r@base[i],r,1.)
        hook=arr((1.594-.216*amount+.023*sin(f*.083),-.342+.105*inhale,.522+.491*amount+.051*spring(f,579,.096,.419)))
        self.solve_leg(O0,R,f,hook,amount)
        return hook
    def eye(self):return self.center+self.scale*(self.R@arr((.135,-1.217,.077)))
