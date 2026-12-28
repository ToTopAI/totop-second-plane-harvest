"""Check the live cable against the suspended airplane and its wings.
In this blocking the loaded strand is *in front of* the other plane where
their projections overlap. A false tangent would yank the wire sideways.
"""
from lib import *
class ContactArc:
    def __init__(self,solver,body):
        self.body=body;self.proof={};self.wires=[]
        for tag,o,g,j,us in solver.record:
            if tag!='Te':continue
            pts=o.data.splines[0].points
            r=arr([p.radius for p in pts]);u=np.sort(np.r_[us,np.linspace(.023,.148,17)])
            self.wires.append((j,o,us,u,np.interp(u,us,r)))
        # Conservative axis-aligned bounds in the captive jet's local space.
        self.boxes=arr([[[-.268,-.038,-.037],[.269,.038,.047]],
              [[-.078,-.219,-.044],[.126,.219,.05]],
              [[.135,-.089,-.004],[.263,.089,.038]],
              [[.105,-.011,.013],[.253,.011,.105]]])
    def motion(self,f):
        B=arr(self.body.rotation_quaternion.to_matrix());p=arr(self.body.location)
        gap=[]
        for j,o,us,u,rad in self.wires:
            pts=o.data.splines[0].points
            v=arr([t.co[:3]for t in pts[:9]])
            x=np.stack([np.interp(u,us,s)for s in v.T],axis=1)
            if len(pts)<len(u):pts.add(len(u)-len(pts))
            pts.foreach_set('co',np.ascontiguousarray(np.column_stack([x,np.ones(len(x))]),'f').ravel())
            pts.foreach_set('radius',np.ascontiguousarray(rad,'f'))
            o.data.update_tag()
            # Test 25 segments against four padded boxes. An interval lower
            # bound guarantees a positive gap throughout, not only at samples.
            h=(x-p)@B
            L=self.boxes[:,0,None,:];H=self.boxes[:,1,None,:]
            left=np.minimum(h[1:],h[:-1]);right=np.maximum(h[1:],h[:-1])
            dist=mag(np.maximum(np.maximum(L-right,left-H),0.))
            if dist.min()<=.00099:
                for idx,k in np.argwhere(dist<=.00099):
                    a=h[k];b=h[k+1];length=mag(a-b);P=np.linspace(a,b,192)
                    dist[idx,k]=min(mag(np.maximum(np.maximum(L[idx]-P,P-H[idx]),0.)))-length/382
            gap.append(float(dist.min()))
        self.proof=dict(deflection=0.,clearance=min(gap))
        assert min(gap)>.00056,(f,min(gap))
