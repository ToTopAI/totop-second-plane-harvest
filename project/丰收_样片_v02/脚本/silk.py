"""Multi-scale tension structures for the nest. Curve coordinates are in metres/90.
Static flyaways are integrated into the same buffer as their mother strand.
Dynamic bundles are simulated as restrained strings with two Dirichlet endpoints."""
from lib import *
gloss=material('Silk   /   taut')
ivory=material('Silk   /   under')
wash=material('Silk   /   thinner')
shade=paint('Weathered web · backlit',(.161,.19,.216),.55,1.39,.09,emission=(.022,.029,.035))
wool=paint('Ice in silk · 雾凇',(.54,.585,.626),.52,1.38,.06,emission=(.064,.071,.082))
dusk=paint('Web in shade · underhang',(.062,.078,.098),.48,1.4,.065,emission=(.006,.009,.013))
satin=paint('Luminous threads · edge',(.62,.705,.811),.319,1.46,.16,emission=(.241,.272,.311))
def catpath(P,q):
    P=arr(P);t=np.linspace(0.,len(P)-1,q)
    i=np.minimum(t.astype(int),len(P)-2)
    a=P[np.maximum(i-1,0)];b=P[i];c=P[i+1];d=P[np.minimum(i+2,len(P)-1)]
    w=(t-i)[:,None]
    return b+.5*w*(c-a+w*(2*a-5*b+4*c-d+w*(3*b-3*c+d-a)))
def points(P,p):
    t=np.asarray(p).clip(0.,1.)*(len(P)-1)
    i=np.minimum(t.astype(int),len(P)-2)
    return P[i]+(P[i+1]-P[i])*(t-i)[...,None]
def along(path,q):
    if len(path)==2:return np.linspace(*path,q)
    return catpath(path,q)
def sagline(p0,p1,sag,steps):
    t=np.linspace(0,1,steps)
    return np.linspace(p0,p1,steps)+np.sin(pi*t[:,None])*arr(sag)
def roots(a,b,slack=.01):
    a,b=arr(a),arr(b);return [a,(a+b)/2+arr((0,0,-slack)),b]
class FiberBank:
    def __init__(self,seed=391,N=19):
        self.p=[];self.r=[];self.ma=[];self.mid=[];self.N=N;self.g=np.random.default_rng(seed)
        self.u=np.linspace(0,1,N)[None,:,None]
        self.h=np.sin(self.u*pi)
    def add(self,v,r,m):
        if m not in self.ma:self.ma.append(m)
        k=len(v);self.p.append(np.asarray(v,dtype='f'))
        self.r.append(np.array(np.broadcast_to(r,(k,self.N)),dtype='f'))
        self.mid.append(np.full(k,self.ma.index(m),'i'))
    def cable(self,path,count=8,r=.002,w=.021,ma=wash,slack=.018,taper=.25,kink=.1,knots=False):
        # random excursions pinned at the endpoints, varying at many frequencies
        g=self.g;u=self.u;h=self.h
        center=along(arr(path),self.N)
        noise=g.normal(0.,w,(count,1,3));a=g.uniform(0.,tau,(count,1,1))
        # Fine fibres split, twist back to the core and are caught in small knots at the ends.
        P=center+noise*(.2+.8*h if not knots else h)*(.763+.26*np.sin(u*5.16+a))
        P+=g.normal(0,w*.34,(count,1,3))*np.sin(u*15.+a)*h
        P+=g.normal(0,w*kink,(count,1,3))*np.sin(u*37.-a)*h
        P[:,:,2]-=g.exponential(slack,(count,1))*h[:,:,0]**1.4
        P[0]=center
        rr=g.uniform(.21,.92,(count,1))*r
        rr[0,0]=r*1.28
        rr=rr*(.84+.203*np.sin(14*u+a))[:,:,0]*(1-taper*h[:,:,0])
        self.add(P,rr,ma)
        return center
    def link(self,A,B,n=15,r=.00095,s=.027,m=wash,sel=(0,1,0,1),cut=.0):
        g=self.g
        u=g.random(n);a=sel[0]+(sel[1]-sel[0])*u;b=sel[2]+(sel[3]-sel[2])*u
        start=points(A,a);end=points(B,b+g.normal(0,.052,n))
        P=start[:,None,:]*(1.-self.u)+end[:,None,:]*self.u
        P[:,:,2]-=(g.exponential(s,(n,1))+.041*mag(end-start)[:,None])*self.h[:,:,0]
        P+=g.normal(0,s*.27,(n,1,3))*np.sin(2*pi*self.u)
        if cut:
            extent=g.uniform(.22,.94,(n,1,1))
            P=start[:,None,:]+(P-start[:,None,:])*extent
        self.add(P,r*g.uniform(.4,1.1,(n,1))*(1.-(.86 if cut else .27)*self.u[:,:,0]),m)
    def veil(self,path,width=.14,r=.0019,count=146,ma=wash,ma2=None,slack=.1):
        # Loosely laminated strands. The edge is shredded and gathers into tails.
        g=self.g;u=self.u
        p=arr(path);ch=len(p);size=8
        dist=width*arr([.69,.57,1.])
        v=g.normal(0.,1.,(size,ch,3))*dist
        v[:,0]*=.35;v[:,-1]*=.52
        cl=[self.cable(p+vv,max(1,count//size),r,width*.32,ma if ma2 is None or j%3 else ma2,slack*.287,taper=.419,kink=.18) for j,vv in enumerate(v)]
        for i in range(6):self.link(cl[i],cl[i+1],count//6,r*.66,slack,ma)
        self.cable(p,count//4,r*.91,width*.214,ma,slack*.131,.13,.12)
        return self.cable(p,2,r*.72,width*.15,ma,slack*.23)
    def flush(self,name='Suspension field',par=None,c=None):
        if not self.p:return None
        ob=curvearr(name,np.concatenate(self.p),np.concatenate(self.r),self.ma,np.concatenate(self.mid),c or env)
        ob.parent=par;self.p.clear();self.r.clear();self.mid.clear()
        return ob
class Bundle:
    """Multiport cable with interpolated end sockets and incoming/outgoing wavefronts."""
    def __init__(self,name,count,radius,width,seed,ma=gloss,N=21,c=None,par=None):
        self.n=count;self.name=name;self.q=N
        u=self.u=np.linspace(0,1,N)[None,:,None];h=self.h=np.sin(pi*u)
        g=np.random.default_rng(seed)
        x=g.normal(0.,1.,(count,1,3));a=g.uniform(0.,tau,(count,1,1))
        self.delta=width*(x*(.7+.21*np.sin(u*5.6+a))+g.normal(0.,.22,(count,1,3))*np.sin(17*u+a)+g.normal(0,.063,(count,1,3))*np.sin(37*u-a))*h
        self.delta[:,:,2]-=g.exponential(width*.6,(count,1))*h[:,:,0]
        self.delta[0]=0.
        rad=g.uniform(.24,1.,(count,1))*radius*(.84+.18*np.cos(14*u+a))[:,:,0];rad[0,:]=radius*1.38
        self.o=strands(name,np.broadcast_to(x,(count,N,3)),rad,ma,c or cables,par)
    def set(self,A,B,sag=.0,load=.0,f=0.,impulses=(),wave=0.,sagdir=None):
        a,b=arr(A),arr(B)
        if a.ndim==2:a=a[:,None,:]
        if b.ndim==2:b=b[:,None,:]
        u=self.u;h=self.h
        P=a*(1.-u)+b*u+self.delta*(1.-load*.66)
        if sagdir is not None:P+=arr(sagdir)*h
        else:P[:,:,2]-=sag*h[:,:,0]
        if wave:
            P+=wave*h*np.sin(f*.41-8*u)*arr((.55,.24,1.))
        for trigger,duration,amp,fq in impulses:
            dt=f-trigger-duration*(u if duration>0. else u-1.)
            z=np.sin(np.maximum(0.,dt)*fq)*np.exp(-.139*np.maximum(0.,dt))*h*amp
            P+=z*arr((.45,.09,1.))
        writepos(self.o,P)
        return P
