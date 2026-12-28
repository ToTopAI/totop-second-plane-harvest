"""Apply the pull to the wing geometry in its own coordinate system.
The tip displacement is the first bending response of a damped member to
the actual take-up velocity, delayed six to seven frames by the long line.
The same field drives paint, wing edge, adhesive strip and guide anchor.
"""
from lib import *
def motion(G):
    raw=np.gradient(G,axis=0)@arr([.33,.083,.908])
    fkeys=np.arange(150,450)
    value=0.;speed=0.;result={}
    for frame in range(371,401):
        # Eight solver substeps per source frame. The delay accounts for the
        # visible slack being taken up first. This is an art-directed mode.
        for t in np.arange(0.,1.,.125):
            s=frame+t-7.
            drive=np.interp(s,fkeys,raw) if 365<=s<=378 else 0.
            speed+=((.565**2)*(drive-value)-.18*.565*2*speed)*.125
            value+=.125*speed
        result[frame]=value*(1.-E(frame,392.,400.))
    strength=max(result.values())
    return {k:v/strength for k,v in result.items() if abs(v)>1.e-6}
class Flex:
    def __init__(self,cab,solver,live,edge):
        self.cab=cab
        self.edge=edge
        self.static=cab.anchor
        self.start=arr(cab.hub)
        self.tip=arr(solver.tip)
        self.span=self.tip-self.start
        self.axis=self.span/(self.span@self.span)
        self.gain=motion(live.A['grip'][:,1])
        self.amp=arr([.00126,.000711,.00549])
        self.level=0.
        self.changing=False
        self.bound=False
        self.buff=[]
        self.closest=1.
        self.probe=None
        cab.anchor=self.anchor
    def weight(self,p):
        s=np.clip((arr(p)-self.start)@self.axis,0.,1.07)
        return s*s*(1.5-.5*s)
    def anchor(self,p):
        return self.static(arr(p)+self.weight(p)*self.amp*self.level)
    def prepare(self,f):
        self.level=self.gain.get(f,0.)
    def bind(self):
        # Capture once, after all generators have written their undeformed rest
        # coordinates. Each update below is absolute and order-independent.
        def stash(ob,buf,field,width):
            if not len(buf):return
            data=np.empty((len(buf),width),'f');buf.foreach_get(field,data.ravel())
            m=arr(ob.matrix_local)
            p=data[:,:3]@m[:3,:3].T+m[:3,3]
            v=self.weight(p)[...,None]*(np.linalg.inv(m[:3,:3])@self.amp)
            self.buff.append((ob,buf,field,data.copy(),v))
            if ob.name.startswith('Swept film'):
                i=int(mag(p-self.tip).argmin())
                e=float(mag(p[i]-self.tip))
                if e<self.closest:
                    self.probe=(ob,buf,i,m,p[i],field)
                    self.closest=e
        for o in list(self.cab.wing.children):
            if o.type=='MESH':
                stash(o,o.data.vertices,'co',3)
            elif o.type=='CURVES':
                stash(o,o.data.attributes['position'].data,'vector',3)
            elif o.type=='CURVE':
                for spline in o.data.splines:stash(o,spline.points,'co',4)
        assert self.buff and self.probe and self.closest<.00003,(self.closest,len(self.buff))
        self.bound=True
    def set(self):
        if self.level==0. and not self.changing:return
        if not self.bound:self.bind()
        self.changing=self.level!=0.
        for o,buf,field,p,v in self.buff:
            q=p.copy()
            q[:,:3]+=self.level*v
            buf.foreach_set(field,q.ravel())
            if o.type=='MESH':o.data.update()
            else:o.data.update_tag()
    def proof(self):
        movement=0.;gap=0.
        if self.bound:
            ob,buf,j,m,p,field=self.probe
            actual=arr(ob.matrix_world@V(getattr(buf[j],field)[:3]))
            expected=self.anchor(p)
            gap=float(mag(actual-expected))
            assert gap<7.e-6,('adhesive slip',gap)
        a=arr(to_screen(self.anchor(self.tip)))[:2];r=arr(to_screen(self.static(self.tip)))[:2]
        delta=(a-r)*arr([720.,1280.])
        return dict(pressure=float(self.level),tip_bend=delta.tolist(),enamel_error=gap)
