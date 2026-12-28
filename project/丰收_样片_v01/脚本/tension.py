"""Primary mooring strands in 06. Reinforce the existing load paths.
The rig, solve, camera and lighting are unchanged. Each vertex ends on the
exact same knot as the thinner fibers (an explicit condition at both ends)."""
from lib import *
import silk as S
class BearingLine:
    def __init__(self,actor,selection,tag):
        self.sp=actor
        self.dock=D=actor.dock
        self.seq=gait=actor.anim
        self.points_per=41
        # Select only the primary member of an existing bundle, and follow
        # that member out of frame into the same set of wall braces.
        base=np.stack([D.a,D.b],axis=-1)
        _,I=np.unique(base,axis=0,return_index=True)
        N=gait.rest.shape[1]
        paths=[]
        for i in I:
            a,b=D.a[i],D.b[i]
            x=a//N;y=b//N
            if x not in selection:continue
            if x==y:
                paths.append((i,selection[x]))
            elif b<0:
                outer=(a%N in (int(gait.index[:,x].min()),int(gait.index[:,x].max())+1))
                paths.append((i,selection[x]*(.871 if outer else .447)))
            elif (a+b+tag)%4==0:
                paths.append((i,selection[x]*.351))
        self.id=ind=np.array([a for a,b in paths],int)
        self.w=w=np.array([b for a,b in paths])
        self.a=a=D.a[ind];self.b=b=D.b[ind]
        nlines=len(ind)
        g=np.random.default_rng(2590+tag)
        self.coef=g.uniform(.57,1.13,nlines)
        self.coat=[]
        self.u=u=np.linspace(0.,1.,self.points_per)[None,:,None]
        self.h=(np.sin(pi*u).clip(0.,1.))**.92
        self.h[:,[0,-1]]=0.
        self.orig=np.concatenate([gait.rest.reshape((-1,3)),D.static],axis=0)
        s=self.orig[a];e=self.orig[b];axis=unit(e-s)
        span=mag(e-s)
        self.x=unit(np.cross(axis,[0.,0.,1.]))[:,None,:]
        self.z=unit(np.cross(self.x[:,0,:],axis))[:,None,:]
        # Unladen section retains the underlying carrier's rest shape.
        self.belly=D.noise[ind,D.noise.shape[1]//2,2][:,None,None]
        self.prime=arr([.0,.0,1.])[None,None,:]
        self.phase=g.uniform(0.,tau,(nlines,1,1))
        self.distance=self.u*span[:,None,None]
        self.n=nlines
        self.mass=np.minimum(1.,span*.49)
        self.k1=paint('Wet core · shaded side',(.133,.167,.19),.439,1.469,.09,coatwt=.14,emission=(.008,.014,.018))
        self.k2=paint('Wet core · rim',(.39,.445,.506),.341,1.478,.058,coatwt=.151,emission=(.079,.101,.138))
        for j,(ma,rad,mult,wind)in enumerate([(self.k1,.0145,2,.009),(self.k2,.009,2,.018),(S.wash,.0039,4,.094),(S.wool,.0028,3,.046)]):
            tone=[];drift=[];r=[]
            for i in range(mult):
                phi=self.phase+g.uniform(-1.,1.,(nlines,1,1))*.53+tau*i/mult+j*1.833
                freq=g.uniform(.67,1.32,(nlines,1,1))
                order=self.distance*(4.8 if j<2 else 1.64)*freq+phi
                loop=self.x*np.cos(order)+self.z*np.sin(order)
                ecc=g.uniform(.72,1.31,(nlines,1,1))
                drift.append(self.h*loop*wind*ecc)
                width=self.coef*w*g.uniform(.82,1.17,nlines)
                spread=.9+.18*np.sin(order*2)+.133*np.cos(order*5.87)
                ri=(width*rad)[:,None]*spread[:,:,0]
                rooted=(b<0)[:,None]
                ri*=1.-rooted*.79*u[:,:,0]**1.63
                r.append(ri)
            r=np.concatenate(r,axis=0)
            ob=strands('Primary tension · %d.%d'%(tag,j),np.zeros((nlines*mult,self.points_per,3)),r,ma,actor.g,actor.node)
            ob.visible_shadow=False
            self.coat.append((ob,np.array(drift),r.ravel().astype('f')))
        self.step(300)
    def step(self,f):
        g=self.seq;k=g.local(f);d=self.dock;u=self.u
        P=np.concatenate([g.rope[k].reshape(-1,3),d.static],axis=0)
        x=P[self.a,None,:];y=P[self.b,None,:]
        Z=np.r_[g.sag[k].ravel(),np.zeros(len(d.static))]
        V=np.r_[g.velocity[k].ravel(),np.zeros(len(d.static))]
        load=np.clip((Z[self.a]+Z[self.b])*2.74,0,1)[:,None,None]
        pull=V[self.a,None,None]*(1.-u)+V[self.b,None,None]*u
        # A subtle nonuniform travelling wave follows the impulse along each
        # affected branch. The half-wave envelope vanishes exactly at the pins.
        k0=np.abs(V[self.a])[:,None,None];k1=np.abs(V[self.b])[:,None,None]
        tt=np.where(k0>=k1,u,1.-u)
        wave=np.sin(tt*9.2-.87*f+self.phase)*pull*.72
        rows=x*(1.-u)+y*u+self.h*(self.belly*(1.-.64*load)+pull*1.11+wave)*self.prime
        read=E(f,305,329)*(1.-E(f,390,405))
        for ob,drift,rad in self.coat:
            o=rows[None,:,:,:]+drift*(1.-.611*load[None,:,:,:])
            assert mag(o[:,:,0]-x[:,0]).max()<1.e-7 and mag(o[:,:,-1]-y[:,0]).max()<1.e-7
            ob.data.attributes['radius'].data.foreach_set('value',rad*(.001+.999*read))
            writepos(ob,o.reshape(-1,self.points_per,3))
class Carriers:
    def __init__(self,actors):
        self.lines=[BearingLine(actors[0],{0:1.19,1:.71,2:.51},0),
                    BearingLine(actors[1],{1:1.03,0:.73,3:.69},1)]
    def set(self,f):
        for o in self.lines:o.step(f)
