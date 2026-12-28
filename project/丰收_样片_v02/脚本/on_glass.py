"""Three wet strikes on the curved port. The contact points lock in aircraft
space; wind can move only the slack and the unglued end. Coordinates across
the pane are reused on the outward view, with a reversed transverse axis."""
from lib import *
import silk as S
def lacquer(label,tone,lum):
    return paint(label,tone,.259,1.415,.204,emission=lum,coatwt=.47)
class Smear:
    def __init__(self,parent,plane='in'):
        self.inside=plane=='in';self.c=group('玻璃湿丝 '+plane,models)
        self.o=empty('撕拉 · 玻璃接点',self.c,parent)
        self.g=g=np.random.default_rng(87101)
        self.unit=.085/22.77
        self.cold=lacquer('Silvering · wet fibre',(.622,.704,.816),(.184,.241,.321))
        self.wet=lacquer('Wet end · blue',(.281,.373,.442),(.057,.069,.092))
        self.hi=lacquer('Edge · clear',(.792,.847,.905),(.376,.416,.498))
        self.paths=[]
        self.pads=[]
        self.rest=[]
        self.rigid=[]
        rows=[
            ([(-5.72,5.83),(-2.01,1.643),(.61,-.76),(2.23,-1.645),(5.26,-3.766)],.042,434),
            ([(-5.77,-4.821),(-2.01,1.643),(-1.51,4.02),(-1.27,7.61)],.019,436),
            ([(-4.87,2.482),(.61,-.76),(2.94,-4.218),(3.999,-7.482)],.051,438),
            ([(-6.81,6.22),(-1.51,4.02),(1.32,2.83),(4.52,1.34)],.071,439),
            ([(-4.39,-1.86),(.61,-.76),(1.32,2.83),(2.187,7.23)],.0251,441),
            ([(-6.442,7.1),(-2.01,1.643),(-2.39,-1.662),(-1.187,-7.23)],.031,443),
            ([(-5.81,7.54),(-1.51,4.02),(.61,-.76),(2.49,-4.32),(3.77,-7.02)],.329,445)]
        self.pts={}
        for j,(points,w,hit) in enumerate(rows):
            for point in points:
                if point not in self.pts:self.pts[point]=hit
            # the last span is lifted off the pane; the remainder is pinched down
            K=len(points)
            for h in range(K-1):
                a=points[h];b=points[h+1]
                tip=int(h==K-2)
                count=19 if w<.05 else (64 if w<.1 else 151)
                bundle=S.Bundle('Wetted fibres',count,w*.027,w*1.312,961+8*j+h,self.hi if j in (0,) else (self.cold if j%3 and j!=4 else self.wet),38,self.c,self.o)
                bundle.o.visible_shadow=False
                self.paths.append((bundle,a,b,w,hit,tip,g.uniform(0,tau),j))
        for (x,z),hit in self.pts.items():
            if abs(x)>3.2 or abs(z)>5.64:continue
            p=arr((x,0.,z));pad=empty('Wet junction',self.c,self.o,p)
            self.pads.append((pad,hit,p))
            for j in range(17):
                r=g.uniform(.009,.032) if j else .086
                loc=g.normal(0,(.094,.0,.063),3) if j else arr((.0,0.,0.))
                ob=surface('微滴',ellgrid(loc,(r*1.39,r*.417,r*.89),14,11),self.wet if j else self.cold,self.c,pad)
                ob.visible_shadow=False
            bank=S.FiberBank(g.integers(6152),17)
            for k in range(53):
                u=np.linspace(-1.,1.,19)
                t=g.uniform(.0,6.28)
                sz=g.uniform(.027,.104)
                rr=sz*(.923-.69*u**2)
                p=xyz(u*sz*1.94+rr*np.cos(u*7.74+t),.416*rr*np.sin(u*17.31+t),-.715*u*sz*1.94+rr*np.sin(u*4.23+t))
                bank.cable(p,1,.00376,.00673,self.wet if k%2 else self.cold,.0011)
            bank.flush('Wet film · pad',pad,self.c)
        if not self.inside:
            # A small portion of the same fibre patch is visible from outside.
            ob=self.o
            ob.scale=(.00149,-.00149,.00149)
    def motion(self,f):
        if self.inside:
            self.o.location=O+arr((0,.08574,0))
            self.o.scale=(self.unit,)*3
        def pin(a,h):
            v=(1.-E(f,h-3,h)) if self.inside else 0.
            return arr((a[0]+v*7.148,v*2.83,a[1]+.848*v))
        for o,h,p in self.pads:
            s=E(f,h-1,h+1) if self.inside else 1.
            o.scale=(s,)*3
        for b,A,B,w,h,tip,q,j in self.paths:
            b.o.hide_render=self.inside and f<h-3
            if b.o.hide_render:continue
            a=pin(A,h);end=pin(B,h)
            if tip:end=end+arr((.406*sin(.64*f+q),.796+.337*cos(.63*f+q),.379*cos(.52*f+q)))
            if not self.inside:end[1]=min(end[1],.11)
            ripple=.327*spring(f,h,.162,.983)
            b.set(a,end,.071+.058*cos(q)+ripple,.29,f,[(h,1.449,.463,.847)],wave=(.023+.209*tip)*cos(q+.3))
