"""Cable guide where a second, wrapped aircraft drifts past the swept wing.
A taut strand uses two tangents and a short arc around the moving cross
section of the passenger barrel. Preserve fibre spread and endpoint motion.
"""
from lib import *
class ContactArc:
    def __init__(self,solver,body):
        self.solver=solver;self.body=body
        self.wires=[];self.proof={}
        self.radii=arr([.0024,.0141,.0205,.0248,.028,.031,.031,.032,.034,.039,.047,.050,.047,.045,.036,.024,.012,.002])
        self.xyz0=arr([-.308,-.291,-.274,-.258,-.235,-.21,-.18,-.12,-.06,-.019,.035,.091,.164,.225,.291,.318,.399,.606])
        for tag,o,guide,j,us in solver.record:
            if tag!='Te':continue
            pts=o.data.splines[0].points
            r=arr([p.radius for p in pts])
            self.wires.append((j,o,us,r))
    def motion(self,f):
        # All shot motion has been evaluated. The spacer at the closest
        # cross section accounts for the thick winding and loose guard hairs.
        axis=arr(self.body.rotation_quaternion.to_matrix())[:,0]
        org=arr(self.body.location)
        gaps=[];pressure=[]
        for j,o,us,r in self.wires:
            pts=o.data.splines[0].points
            v=arr([q.co[:3]for q in pts[:9]])
            t0=unit(v[-1]-v[0]);T=unit(t0-axis*np.dot(t0,axis))
            N=unit(cr(T,axis))
            if N[0]<0:N=-N
            # Signed cross section and tangencies. The web lies to the right
            # of the near cocoon. It cannot pass through the aircraft hull.
            x0,x1=(v[[0,-1]]-org)@T
            z0,z1=(v[[0,-1]]-org)@N
            closest=-x0/(x1-x0)
            s=float((lerp(v[0],v[-1],closest)-org)@axis)
            radius=float(np.interp(s,self.xyz0,self.radii))*1.122+.00581
            # Knot spacing is densified only near the moving contact.
            u0=closest
            du=.057/(x1-x0)
            extra=u0+du*np.linspace(-1.,1.,17)
            uc=np.sort(np.concatenate([us,np.clip(extra,.00001,.99999)]))
            v2=np.column_stack([np.interp(uc,us,v[:,k])for k in range(3)])
            x=(v2-org)@T
            h=(v2-org)@N
            if f>=388 and 0<closest<1 and min(z0,z1)<radius:
                a=math.atan2(x0,z0)+math.acos(radius/math.hypot(x0,z0))
                b=math.atan2(x1,z1)-math.acos(radius/math.hypot(x1,z1))
                lo=radius*math.sin(a);hi=radius*math.sin(b)
                sa=radius*math.cos(a);sb=radius*math.cos(b)
                height=np.where(x<lo,z0+(x-x0)*(sa-z0)/(lo-x0),
                       np.where(x>hi,z1+(x1-x)*(sb-z1)/(x1-hi),np.sqrt(np.maximum(0.,radius*radius-x*x))))
                push=np.maximum(0.,height-h)
                push[0]=push[-1]=0.
                v2+=N[None,:]*push[:,None]
                pressure.append(max(push))
            else:pressure.append(0.)
            if len(pts)==9:pts.add(len(uc)-9)
            assert len(pts)==len(uc)
            pts.foreach_set('co',np.ascontiguousarray(np.column_stack([v2,np.ones(len(uc))]),dtype='f').ravel())
            pts.foreach_set('radius',np.ascontiguousarray(np.interp(uc,us,r),dtype='f'))
            o.data.update_tag()
            local=mag(np.stack([(v2-org)@T,(v2-org)@N],axis=1))
            gaps.append(float(min(local)-np.interp(s,self.xyz0,self.radii)))
        self.proof=dict(deflection=float(max(pressure)),clearance=min(gaps))
        if f>380:log('Cross-section',f,[round(x,6)for x in self.proof.values()])
        assert min(gaps)>.0, str(f)+' '+str(gaps)
