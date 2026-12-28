"""The aircraft drives through an existing strand of the web.
At 162 the first taut fibre catches the leading edge. Material downstream
stays off the metal until a contact front runs over it. The far end of the
incoming line remains on the live left claw throughout the shot.
"""
from lib import *
class Snag:
    def __init__(self,cab,solver):
        self.cab=cab
        self.solver=solver
        self.tails=[]
        for j,o in enumerate(cab.stuck):
            ps=o.data.splines[0].points
            q=arr([v.co[:3] for v in ps])
            self.tails.append((o,q,j%15))
    @staticmethod
    def arrival(j):
        onset=161.84+(j%4)*.843+(j%3)*.196
        return onset
    def wind(self,f,j):
        d=min(10.,max(0.,self.arrival(j)-f))
        return arr((-.00278*d-.000522*d**1.735,.0013*d,.00177*d))
    def set(self,f):
        for tag,ob,guide,j,us in self.solver.record:
            if tag!='Te':continue
            pts=ob.data.splines[0].points
            ob.hide_render=f<153
            ob.data.bevel_factor_start=0.
            roll=self.wind(f,j)
            hit=self.arrival(j)
            base=self.cab.anchor(guide.data.splines[0].points[0].co[:3])
            delta=base+roll-arr(pts[0].co[:3])
            # Sag in the loose leader, propagating kink from impact and a
            # short recoil. Keep the two contact coordinates exact.
            for i,u in enumerate(us):
                v=u/(.012+.988*u)
                dt=f-hit-3.5*v
                ww=(.012+.988*u)*sin(pi*v)
                sag=(1.-E(dt,-.5,3.4))*(.159+.023*sin(j*4.))
                spring0=.199*spring(dt,0.,.395,1.179)
                dx=(.084*(1.-E(f,164,173))*sin(4.67*v+.255*j+.589*f)+.282*spring0)*ww
                dz=(spring0-sag)*ww
                pts[i].co=(*(arr(pts[i].co[:3])+delta*(1.-u)+arr((dx,0.,dz))),1.)
        for j,(o,p,k) in enumerate(self.tails):
            hit=self.arrival(k)
            o.hide_render=f<156
            o.data.bevel_factor_end=1.
            ps=o.data.splines[0].points
            if f>=179:
                if f==179 or not getattr(self,'rest',False):
                    q=np.column_stack([p,np.ones(len(p))]).astype('f')
                    ps.foreach_set('co',q.ravel())
                    o.data.update_tag()
                continue
            flight=f-hit
            s=np.linspace(0.,1.,len(p))
            tip=p[0]
            r=p-tip
            far=o.name.startswith('Feathering')
            d=self.wind(f,k)
            # Tip area catches first. The rest keeps moving and flutters for
            # several exposures before the drag lays it down on the surface.
            front=flight-(3.18 if far else 2.67)*s
            amt=1.-smooth((front+.71)/3.18)
            slack=(1.-smooth((front+5.)/1.7))
            bias=-.15+.24*cos(j*1.367)
            lag=np.exp(-.41*np.maximum(front,0.))*np.sin(1.62*np.maximum(front,0.)+j*.13)*s*(1.-E(f,170,178))
            glide=s*(.68+.32*s)
            if far:
                a=.37+.08*cos(j*.47)
                L=mag(r)
                ray=xyz(-.41*L+.00053*np.sin(7.9*s+j)*s,-.67*L,-a*L)
                # Keep these flyers on the upwind side until dragged toward
                # the pressure face. Small transverse wave in the free ends.
                flying=ray-r
            else:
                flying=xyz(-r[:,0]-.011*glide-.001*s*np.cos(j*.878),.017*glide,-.0049*glide)
            air=xyz(-.0022*glide+.00091*s*np.cos(s*7.+j+.41*f),0.,s*(.0029+.0013*np.sin(j+s*1.85+.49*f)))
            pos=p+d+flying*amt[:,None]+air*(amt+lag*.34)[:,None]+xyz(.00062*lag,0.,.00059*lag)
            q=np.column_stack([pos,np.ones(len(p))]).astype('f')
            ps.foreach_set('co',q.ravel())
            o.data.update_tag()
        self.rest=f>=179
