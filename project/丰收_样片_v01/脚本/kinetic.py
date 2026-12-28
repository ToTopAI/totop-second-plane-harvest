"""Fixed-length spider inverse kinematics and compliant multi-anchor web.
No external physics engines needed. All arrays expressed in the local web
coordinates of each walker; each support belongs to a specific silk junction."""
import numpy as np, math,json
from pathlib import Path
pi=np.pi
Z=np.array([0.,0.,1.])
X=np.array([1.,0.,0.])
A8=np.arange(8)
SIGN=np.array([1.,-1.]*4)
def mag(a):return np.linalg.norm(a,axis=-1)
def unit(a):return a/np.maximum(1.e-10,mag(a)[...,None])
def smooth(a):
    t=np.clip(a,0,1);return t*t*(3.-2.*t)
def xyz(x,y,z):return np.stack(np.broadcast_arrays(x,y,z),-1)
def skew(V):
    x,y,z=np.moveaxis(V,-1,0);q=x*0.
    return np.stack([xyz(q,-z,y),xyz(z,q,-x),xyz(-y,x,q)],-2)
def swing(a,b):
    k=skew(np.cross(a,b))
    return np.eye(3)+k+(k@k)/np.maximum(1.e-9,1.+np.sum(a*b,axis=-1))[...,None,None]
def RXYZ(x,y,z):
    s,c,a,b,u,v=np.sin(x),np.cos(x),np.sin(y),np.cos(y),np.sin(z),np.cos(z)
    return np.stack([xyz(v*b,v*a*s-u*c,v*a*c+u*s),xyz(u*b,u*a*s+v*c,u*a*c-v*s),xyz(-a,b*s,b*c)],-2)
def apply(r,x):return (r@x[...,None])[...,0]
def legdist(P,Q):return mag(P-Q)
class Stepper:
    def __init__(self,J,axes,seed,begin,end,period=62.,stride=2.3,tempo=1.,start=.0,walk=1.,slope=.0,extra=.0):
        self.seed=seed
        g=np.random.default_rng(seed)
        self.begin=begin;self.end=end;self.period=period
        sub=5
        self.frame=np.arange(begin-32,end+1,1./sub)
        t=(self.frame-begin)/period
        phase=g.random()*2*pi
        d=(t-(end-begin)*.5/period)*tempo
        # Do not assume a perfect metronome. During a stance the body can
        # slow, check the line and restart; the foot target does not change.
        prog=d+.051*np.sin(d*2*pi+phase)+.035*np.sin(4.3*d+phase*.6)
        if walk<1.:
            prog=walk*prog+(1.-walk)*start
        bodyY=-stride*prog
        offsets=np.array([.0,.47,.59,.068,.116,.647,.559,.015])+g.uniform(-.031,.031,8)
        offsets+=g.uniform(-.5,.5)
        # Train of slightly overlapping tetrapods. The first pair probe.
        duty=np.array([.647,.671,.679,.704,.686,.703,.662,.653])+g.uniform(-.014,.014,8)
        steps=prog[:,None]-offsets
        index=np.floor(steps).astype(int);step=steps-index
        u=np.clip((step-duty)/(1.-duty),0,1)
        self.duty=duty
        self.edge0=i0=int(index.min())-1
        i1=int(index.max())+2
        col=np.arange(i0,i1+1)
        self.cols=col
        index-=i0
        positions=np.array([[3.34,-5.21],[3.34,-5.21],[5.04,-1.94],[5.04,-1.94],[5.16,1.64],[5.16,1.64],[3.97,5.16],[3.97,5.16]])
        px=positions[:,0,None]*SIGN[:,None]+g.uniform(-.179,.179,(8,len(col)))
        py=positions[:,1,None]-(col[None,:]+offsets[:,None]+duty[:,None]*.493)*stride+g.uniform(-.095,.095,(8,len(col)))
        # primary nodes are arranged along separate strands with unequal height and bias
        pz=-1.978+g.uniform(-.187,.214,(8,len(col)))+np.sin(px*1.92+py*.42)*.115+px*slope
        rest=xyz(px,py,pz)
        self.rest=rest
        load=np.zeros((len(t),8,len(col)))
        land=smooth((step+.009)/.086)*(1-smooth((step-duty+.109)/.109))
        w=land*(1.+.229*np.exp(-((step-.077)/.051)**2))*(1.+.157*np.cos(step*pi*2.+phase))
        w*=5/np.maximum(.1,w.sum(1,keepdims=True))
        w*=np.array([.91,.94,1.14,1.16,1.077,1.097,.87,.87])[None,:]
        fi=np.arange(len(t))[:,None]
        load[fi,A8,index]=w
        sag=np.zeros_like(load)
        vel=np.zeros_like(load[0])
        stepsec=1./(sub*24.)
        strength=g.uniform(.188,.295,load[0].shape)
        omega=g.uniform(16.,21.,load[0].shape)
        damping=g.uniform(.35,.47,load[0].shape)
        # Fixed outer boundaries. Each node pulls both neighbours with a short propagation time.
        for k in range(1,len(t)):
            v=sag[k-1]
            edge=np.zeros_like(v);edge[:,1:]+=v[:,:-1];edge[:,:-1]+=v[:,1:]
            acc=omega**2*(strength*load[k]-v+.272*(edge-2*v))-2*damping*omega*vel
            vel+=stepsec*acc
            sag[k]=v+stepsec*vel
        rope=rest[None,:,:,:]-sag[:,:,:,None]*Z
        foot0=rope[fi,A8,index];foot1=rope[fi,A8,index+1]
        # The return stroke is outwards, slightly ahead, probes vertically and comes down fast.
        ease=smooth((u-.042)/.838)
        lift=(np.sin(pi*u)**1.52)*(1.03+.269*np.sin(u*2*pi))
        legH=np.array([.872,.838,.611,.654,.653,.617,.745,.727])+g.uniform(-.093,.087,8)
        grab=xyz(.259*SIGN,-.143+u*.057,legH)*lift[...,None]
        toe=foot0*(1.-ease[...,None])+foot1*ease[...,None]+grab
        # Spine follows the force centroid slightly after the support changes.
        total=np.sum(w,1)
        bias=(np.sum(w*SIGN[None,:],1)/total)
        heaviness=(w[:,:4].sum(1)-w[:,4:].sum(1))/total
        lag=int(sub*2.27)
        def delay(v):return v[np.maximum(np.arange(len(v))-lag,0)]
        loadz=delay(sag.sum((1,2)))
        bob=pi*2.*(prog+phase)
        thorax=xyz(.109*delay(bias)+.037*np.sin(bob),bodyY+.034*np.sin(2*bob),.016-.115*(loadz-1.12)+.044*np.cos(2*bob-.89)+extra)
        body=RXYZ(.06*delay(heaviness)+.027*np.sin(bob+.6),.058*delay(bias)+.022*np.cos(bob+.5),.044*np.sin(bob-.74)+.035*bias)
        # Keep only exact integer samples for the render.
        sel=np.round((np.arange(begin,end+1)-begin+32)*sub).astype(int)
        self.sag=sag[sel];self.velocity=np.gradient(self.sag,axis=0)
        self.rope=rope[sel];self.w=w[sel];self.u=u[sel];self.index=index[sel]
        self.legs=toe[sel];self.thorax=thorax[sel]
        self.turn=body[sel];self.tempo=prog[sel];self.bob=bob[sel]
        self.gait(J,axes)
    def gait(self,J,axes):
        F=len(self.thorax)
        # Articulated body sockets are carried by the prosoma.
        MAT=np.broadcast_to(self.turn[:,None],(F,62,3,3)).copy()
        T=np.broadcast_to(self.thorax[:,None],(F,62,3)).copy()
        a=self.bob;dz=np.sin(a*.42+self.seed);db=np.sin(a*.79+.71)
        def joint(i,x,y,z):
            MAT[:,i]=self.turn@RXYZ(x,y,z)
            T[:,i]+=(self.turn-MAT[:,i])@axes[i]
        joint(1,.038*dz-.021*db,-.029*db,.09*np.cos(a-.4))
        for i,s in enumerate([1,-1]):
            joint(i+2,.04*dz,s*(.032*db+.016),s*.029*np.sin(a*.55+s))
            joint(i+4,.088*np.cos(a+.17*i),s*(-.145+.086*dz),s*(.085*np.cos(a+.657*s)))
        old=np.diff(J,axis=1)
        L=mag(old).T
        start=self.thorax[:,None]+apply(self.turn[:,None],J[:,0])
        rest=int(F/2)
        target=self.legs
        base=unit((target-start)*np.array([1.,1.,0.]))
        outward=unit(xyz(SIGN*np.array([.64,.64,1,1,1,1,.57,.57]),np.repeat([-1,-.31,.36,1.],2),.0))
        U=unit(.62*base+.38*outward)
        # Two proximal segments fan out from the body, then the rigid femur/tibia
        # pair closes a triangle whose bend pole is always above the anchor plane.
        def by(r,d):return (r[...,None] if hasattr(r,'ndim') else r)*d
        b=start+by(L[0],unit(U+Z*np.array([.064,.064,.032,.032,.082,.082,.08,.08])[:,None]))
        c=b+by(L[1],unit(.79*U+.34*Z+.16*base))
        flight=np.sin(pi*self.u)
        # Metatarsus descends ahead of the leg, tarsus points inward after contact.
        ankle=target-by(L[6],unit(by(.15-.29*flight,base)-Z))
        met=ankle-by(L[5],unit(by(.661-.205*flight,base)-Z))
        cap=by(L[3],unit(.92*base+.08*U-by(.19+.18*flight,Z)))
        D=met-c-cap
        dist=mag(D);direct=unit(D)
        pole=Z-np.sum(Z*direct,-1,keepdims=True)*direct
        bend=unit(pole+.125*np.cross(direct,Z)*SIGN[:,None])
        run=(L[2]**2-L[4]**2+dist**2)/(2.*dist)
        reach=L[2]**2-run**2
        self.ikmargin=float(reach.min())
        if reach.min()<-.00001:
            raise ValueError(('unreachable',self.seed,self.ikmargin,np.unravel_index(reach.argmin(),reach.shape)))
        knee=c+by(run,direct)+by(np.sqrt(np.maximum(0,reach)),bend)
        legs=np.stack([start,b,c,knee,knee+cap,met,ankle,target],axis=2)
        self.J=legs
        new=unit(np.diff(legs,axis=2))
        # Rotate the source segment into a neutral pose once, then use small
        # incremental rotations. This avoids a roll flip on the folded upper leg.
        neutral=new[rest]
        bind=swing(unit(old),neutral)
        out=swing(neutral,new)@bind
        bindp=J[:,:7,:]
        translation=legs[:,:,:7]-apply(out,bindp)
        MAT[:,6:]=out.reshape(F,-1,3,3);T[:,6:]=translation.reshape(F,-1,3)
        self.M=MAT.astype('f');self.T=T.astype('f')
        self.legerror=float(abs(mag(np.diff(legs,axis=2))-mag(old)).max())
        self.turnerror=float(mag(np.diff(new,axis=0)).max())
        self.check()
    def check(self):
        n=len(self.w)
        a=np.arange(n)[:,None]
        fixed=(self.u==0.)
        self.slip=float(mag(self.J[:,:,-1]-self.rope[a,A8,self.index])[fixed].max())
        self.support=int((self.w>.075).sum(1).min())
        self.stats=dict(seed=self.seed,min_support=self.support,max_depress=float(self.sag.max()),recover=float(self.sag.min()),lock_err=self.slip,bone_err=self.legerror,step_error=self.turnerror,margin=self.ikmargin,landings=int(((self.u[:-1]>0.)&(self.u[1:]==0.)).sum()))
    def local(self,f):return min(max(int(f)-self.begin,0),len(self.M)-1)
if __name__=='__main__':
    path=Path(__file__).resolve().parents[1]
    data=np.load(path/'work/cache/spider2.npz')
    J,axis=data['J'],data['axis']
    stats=[];bad=[]
    for i in range(40):
        try:
            a=Stepper(J,axis,i,300,450,46+i,2.38,1.1)
            stats.append(a.stats)
        except ValueError as e:bad.append(e.args)
    for k in stats[0].keys() if stats else []:print(k, min(x[k]for x in stats),max(x[k]for x in stats))
    print('invalid',len(bad),bad[:3])
