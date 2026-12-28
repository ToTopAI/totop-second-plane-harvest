"""Bind the photographed 12.1 mesh and its actual hair roots to the gait solver."""
from lib import *
import silk as silk
from kinetic import Stepper,apply
library={}
def asset(q):
    if q not in library:
        with np.load(cache/('spider%d.npz'%q)) as D:library[q]={k:D[k] for k in D}
    return library[q]
def maps(q):
    return [bpy.data.materials[str(k)] for k in asset(q)['mats']]
def pieces(x,ix):
    a=np.r_[0,np.flatnonzero(np.diff(ix)!=0)+1,len(ix)]
    return [(slice(j,k),ix[j])for j,k in zip(a[:-1],a[1:])]
def articulated(P,pieces,M,T):
    out=np.empty_like(P)
    for sl,i in pieces:
        out[sl].reshape(-1,3)[:]=P[sl].reshape(-1,3)@M[i].T+T[i]
    return out
def inst(ob,par,c):
    dup=ob.copy();dup.parent=par;c.objects.link(dup);return dup
class Dock:
    """A topological patch of tensioned silk. Every step has its own persistent
    knot. Attached wires react to the same displacement and its time derivative."""
    def __init__(self,gait,c,par,quality=1,material=None,bright=1):
        self.gait=gait
        g=np.random.default_rng(24+gait.seed)
        rest=gait.rest;N=rest.shape[1]
        # Use the actual steps and extend a little beyond the framing.
        anchors=[];pieces=[]
        def static(a):
            anchors.append(a);return -len(anchors)
        def bond(a,b,thick=1.,slack=.076):pieces.append((a,b,thick,slack))
        # Successive landings are linked through irregular fan struts. Each
        # iridescent strand continues beyond the foot to a radial stabilizer.
        active=[]
        for i in range(8):
            lo=int(gait.index[:,i].min());hi=int(gait.index[:,i].max())+1
            k=np.arange(lo,hi+1)+i*N
            sg=1 if i%2==0 else -1
            active.extend(list(k))
            rim=sg*g.uniform(8.3,14.7)
            for x,y in zip(k[:-1],k[1:]):bond(x,y,g.uniform(.71,1.3),g.uniform(.026,.095))
            for x,j in [(k[0],1.),(k[-1],-1.)]:
                p=rest.reshape((-1,3))[x];bias=g.uniform(-.19,.35)
                idx=static([rim*(.8 if i in [2,3,4,5] else .47)+bias,p[1]+j*g.uniform(6,11),p[2]+g.uniform(-1.3,1.7)])
                bond(x,idx,1.31,g.uniform(.21,.52))
            for x in k[::2 if quality<3 else 3]:
                p=rest.reshape((-1,3))[x]
                idx=static([rim,p[1]+g.uniform(-3.46,3.46),p[2]+g.uniform(-.23,2.75)])
                bond(x,idx,g.uniform(.79,1.36),g.uniform(.22,.44))
        # A less regular broken network ties both sides together; keep the
        # clearance directly below the swept mouthparts free.
        R=rest.reshape((-1,3))
        done=set((i,j)for i,j,_,_ in pieces)
        for x in active:
            d=mag(R[active]-R[x])
            order=np.argsort(d+g.uniform(0,.72,len(d)))
            links=0
            for j in order:
                y=active[j]
                if x//N==y//N or (x,y) in done or (y,x) in done:continue
                if d[j]>.46 and d[j]<5.35:
                    bond(x,y,g.uniform(.47,.89),g.uniform(.09,.22))
                    done.add((x,y));links+=1
                if links>=1+(quality==0):break
        for s in (1,-1):
            left=[j for j in active if j//N%2==1];right=[j for j in active if j//N%2==0]
            a=max(left,key=lambda x:R[x,1]*s);b=max(right,key=lambda x:R[x,1]*s)
            bond(a,b,.74,.451)
        self.static=np.array(anchors)[::-1]
        mult=(7,5,3,2)[quality]
        edges=np.repeat(arr(pieces),mult,axis=0)
        self.a=edges[:,0].astype(int);self.b=edges[:,1].astype(int)
        count=len(edges);q=(13,11,8,6)[quality]
        u=self.u=np.linspace(0,1,q)[None,:,None]
        self.h=np.sin(pi*u)
        phase=g.uniform(0,6.28,(count,1,1))
        self.noise=g.normal(0,.037,(count,1,3))*self.h*(.64+.44*np.cos(5.2*u+phase))
        self.noise[:,:,2]-=(edges[:,3]+g.exponential(.047,count))[:,None]*self.h[:,:,0]
        self.noise[::mult,:,0:2]=0.
        self.noise[::mult,:,2]=-edges[::mult,3,None]*self.h[:,:,0]
        side=(self.b<0)
        self.noise[side,:,2]-=self.h[:,:,0]*edges[side,3,None]*.92
        self.noise[side,:,0]-=.039*np.sin(2*pi*self.u[:,:,0])
        self.R=edges[:,2,None]*[.0064,.0095,.0131,.0175][quality]*g.uniform(.29,.817,(count,1))
        self.R[::mult]*=1.34
        points=self.positions(gait.local(gait.begin))
        self.R=self.R*(1.-.81*self.u[:,:,0]**1.49*side[:,None])
        self.o=strands('接足与幅丝 · '+str(gait.seed),points,self.R*bright,material or silk.wash,c,par)
        self.o.visible_shadow=False
    def positions(self,k):
        P=np.concatenate([self.gait.rope[k].reshape(-1,3),self.static],axis=0)
        V=np.r_[self.gait.velocity[k].ravel(),np.zeros(len(self.static))]
        D=np.r_[self.gait.sag[k].ravel(),np.zeros(len(self.static))]
        s=self.a;d=self.b
        A=P[s,None,:];B=P[d,None,:]
        load=np.clip((D[s]+D[d])*2.74,0.,1.)[:,None,None]
        pull=(V[s,None,None]*(1.-self.u)+V[d,None,None]*self.u)
        p=A*(1.-self.u)+B*self.u+self.noise*(1.-.64*load)
        p[:,:,2]+=(self.h*pull*1.121)[:,:,0]
        return p
    def set(self,k):writepos(self.o,self.positions(k))
class Spider:
    def __init__(self,label,pos,angles,scale,seed,begin,end,period=68.,stride=2.28,quality=1,links=True,webma=None,light=1.,**options):
        self.label=label
        self.g=group(label,models)
        self.node=empty(label+' · 行走基准',self.g)
        self.pos=arr(pos);self.out=rot(angles);self.ss=scale;self.seed=seed
        self.place(pos,self.out,scale)
        A=self.A=asset(quality);M=maps(quality)
        self.anim=Stepper(A['J'],A['axis'],seed,begin,end,period,stride,**options)
        self.mesh=mesharr('12.1 · 甲片与关节',A['verts'],A['faces'],M,A['palette'],self.g)
        self.mesh.parent=self.node
        self.p=pieces(A['verts'],A['groups'])
        self.fur=None
        if quality<3:
            self.locks=A['locks'][:,:1]+(A['locks']-A['locks'][:,:1])*[1.31,1.24,1.16][quality]
            self.fur=curvearr('12.1 · 毫毛',self.locks,A['radii']*(1.43 if quality<2 else 1.24),M,A['shades'],self.g)
            self.fur.parent=self.node
            self.h=pieces(A['locks'],A['hairIDs'])
        self.dock=Dock(self.anim,self.g,self.node,quality,webma,light) if links else None
        self.seen=[]
        self.set(begin)
    def place(self,pos,angle,scale):
        locrot(self.node,pos,angle,scale)
    def world(self,P):
        return self.pos+np.asarray(P)@self.out.T*self.ss
    def copy(self,name,pos,angles,scale):
        p=empty(name,self.g)
        locrot(p,pos,rot(angles),scale)
        inst(self.mesh,p,self.g)
        if self.fur:inst(self.fur,p,self.g)
        if self.dock:inst(self.dock.o,p,self.g)
        self.seen.append(p)
        return p
    def set(self,f):
        A=self.A;g=self.anim;k=g.local(f);M=g.M[k];T=g.T[k]
        self.k=k
        writepos(self.mesh,articulated(A['verts'],self.p,M,T))
        if self.fur:writepos(self.fur,articulated(self.locks,self.h,M,T))
        if self.dock:self.dock.set(k)
    def point(self,i,ix=-1):return self.world(self.anim.J[self.k,i,ix])
def proof(group,program):
    report=[]
    for s in group:
        seq=s.anim
        assert seq.support>=3 and seq.legerror<.000001 and seq.slip<.00001
        valid=seq.u==0.
        kv=np.arange(len(seq.w))[:,None];jv=np.arange(8)
        a=seq.rope[kv,jv,seq.index]
        bind=s.A['J'][:,-1]
        toes=apply(seq.M[:,12::7],bind)+seq.T[:,12::7]
        gap=float(mag(toes-a)[valid].max())
        assert gap<.0001
        report.append(dict(label=s.label,instances=len(s.seen)+1,actual_rig_error=gap,begin=seq.begin,end=seq.end,**seq.stats))
    (ROOT/'review'/('gait_'+program+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
    log('Physical tests | walkers:',sum(x['instances'] for x in report),'fixed',max(x['actual_rig_error'] for x in report))
