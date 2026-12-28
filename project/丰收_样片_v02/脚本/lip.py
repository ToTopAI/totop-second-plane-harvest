"""Leading edge construction shared across the three lenses."""
from lib import *
from cabin import wingp
import silk as S
class Wing:
    def __init__(self,cab):
        parent=None if cab is None else cab.wing
        trim=None if cab is None else cab.rim
        g=np.random.default_rng(18319)
        seal=material('Window   /   seal')
        W=material('Wing box   /   brushed')
        W2=material('Wing box   /   joint')
        W3=material('Wing box   /   rivets')
        # Continue all four strips of the seal to the bottom of the opening.
        for sign in [1.,-1.]:
            t=sign*np.linspace(11.932,17.136,53)
            pp=xyz((-3.414+.0135*t*t)*.085/22.77,-24+.085,.09+t*.085/22.77)
            for tag,r,off in [('Port gasket',.000994,(0.,0.,0.)),('Window interior lining',.00073,(-.001319,.0006,0.)),('Window interior trim',.00092,(-.00246,0.,0.)),('Window rim edge',.0000985,(.000902,-.00045,0.))]:
                m=obj(tag).data.materials[0]
                strands('密封胶条 · 延伸',(pp+off)[None],r,m,env,trim)
            q=pp.copy();q[:,0]=-.089;q[:,1]+=.00121
            loft('窗框 · 里衬',np.stack((pp+arr((-.00114,.000362,0)),q),1),seal,env,trim)
        # Model the underside at the wingtip instead of exposing the boundary of a sheet.
        t=np.linspace(.0,1.,143)
        p=wingp(-.00589,t)
        u=np.linspace(0.,1.,19)[:,None]
        h=(.000632+.00286*np.sin(t*pi)**.722)*(.81+.19*smooth(t*14))
        corner=p+xyz(-.000057-.00032*np.sin(pi*u)+.00028*u*u,.0003*u*u,-h*u)
        loft('端肋 · 截面',corner,W2,env,parent)
        strands('端肋 · 金属密封条',corner[[0,2,16]],.000079,W,env,parent)
        for v in [.17,.286,.493,.621,.758]:
            d0=wingp(np.linspace(.006,.071,18),v,.0108)
            strands('Wingtip · lock',d0[None],.000024,W2,env,parent)
        t=np.arange(.04,.959,.031)
        v=wingp(.013,t,.012)
        strands('Wingtip · fastening',np.stack([v,v+arr([-.000018,.000021,.000047])],1),.000071,W3,env,parent)
        # Drag lays the snarled fibres over the upper surface. The web stays
        # attached to the same area of enamel that the long line contacts.
        self.cut=[];p0=arr(sc['wing_anchor'])
        u=np.linspace(0,1,33)
        for k in range(9):
            n0=[24,11,3,2,4,14,7,6,11][k]
            s0=g.uniform(.037,.147);s1=g.uniform(.37,1.22)
            vv=.063+u*g.uniform(.31,.92) if k<6 else .064+u*g.uniform(.03,.084)
            uu=.026+u**1.074*(s0 if k<6 else s1)
            path=wingp(uu+.0068*np.sin(12*u+k)*u,vv,.024+.021*np.sin(pi*u)**1.51)
            base=path+((1.-u)**6)[:,None]*(p0-path[0])
            rand=g.normal(0.,.0004,(n0,1,3))
            P=base[None]+rand*(.097+u[None,:,None]*.462)+.41*np.sin(27*u[None,:,None]+k)*rand
            rad=g.uniform(.0000039,.000018,(n0,1))*(1.06-.787*u[None])
            line=strands('Swept film · 机翼',P,rad,S.wash if k in (1,2,5,7) else S.gloss,env,parent)
            line.visible_shadow=False
            self.cut.append((line,P,k,rad))
    def show(self,f):
        for line,v,k,r in self.cut:
            if f>=180:
                if getattr(self,'done',False):continue
            elif f<=161:line.hide_render=True;continue
            t=f-161.6-.463*k
            line.hide_render=t<0
            if line.hide_render:continue
            u=np.linspace(0,1.,v.shape[1])
            pressure=smooth((t-5.25*u+.32)/2.76)
            rad=r*pressure[None]
            line.data.attributes['radius'].data.foreach_set('value',np.ascontiguousarray(rad,'f').ravel())
            if f<180:
                w=u*.00349*np.sin(k+u*8.4+.797*t)*(1.-pressure)
                S.writepos(line,v+xyz(w*.74,w,w*.27))
            else:S.writepos(line,v)
        self.done=f>=180
