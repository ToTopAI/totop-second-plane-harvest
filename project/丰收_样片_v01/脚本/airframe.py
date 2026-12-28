"""The small aircraft in the final view. The outer wing deforms first. The
wing box, nacelles and inner spar remain coincident with the fuselage."""
from lib import *
import aero as A
import silk as S
from on_glass import Smear
class WingFlex:
    def __init__(self,ob):
        self.layers=[]
        for q in ob.children_recursive:
            if q.type=='MESH':data=q.data.vertices;attr='co'
            elif q.type=='CURVES':data=q.data.attributes['position'].data;attr='vector'
            else:continue
            X=np.empty(len(data)*3,'f')
            data.foreach_get(attr,X)
            self.layers.append((q,X.reshape(-1,3).copy()))
    def pos(self,P):
        Q=np.asarray(P).copy()
        t=sq((-Q[...,1]-.092)/.12)
        Q[...,2]+=self.lift*t*t
        Q[...,0]+=self.drag*t*t
        Q[...,1]+=((2./3.)/.12)*(self.lift**2+self.drag**2)*t**3
        return Q
    def set(self,f):
        lock=E(f,454,475)-.37*E(f,475,493)
        catch=E(f,481,501)-.45*E(f,500,514)
        self.lift=.00267+.0124*lock+.0037*spring(f,470,.11,.876)+.0034*catch+.0029*E(f,565,580)
        self.drag=.0031+.0084*lock+.0017*spring(f,478,.13,.812)
        for ob,p in self.layers:writepos(ob,self.pos(p))
class BlueJet:
    def __init__(self):
        self.c=group('08 · 蓝尾机的迫降',models)
        self.obj,self.tip,self.bulb,self.window=A.plane('08 · 蓝尾机',self.c,tail=A.blue,cabin=True)
        self.flex=WingFlex(self.tip)
        self.smear=Smear(self.obj,'out')
        self.smear.o.location=self.window+arr([.0,-.00057,.0])
        self.g=g=np.random.default_rng(564313)
        self.nav=lamp('Beacon · reflected',(.018,0,.0281),(.0,0.,.02),.001,.01,.01,(1.,.027,.001),1.,'POINT',self.c)
        self.nav.parent=self.obj;self.nav.data.shadow_soft_size=.00241
        self.nav.light_linking.receiver_collection=self.c
        self.near=lamp('Skin scrape · cockpit',(-.213,-.287,.124),(-.054,-.021,.0),.259,.413,.081,(.797,.868,.961),.513,c=self.c)
        self.near.data.energy=.182;self.near.parent=self.obj;self.near.light_linking.receiver_collection=self.c
        self.accent=lamp('Fuselage · cloud',(-.111,.236,.31),(.0,.0,.0),.911,.226,.073,(.827,.903,1.),.72,c=self.c)
        self.accent.parent=self.obj;self.accent.light_linking.receiver_collection=self.c
        self.surface=A.wing_surface(-1)
        self.far=A.wing_surface(1)
        self.loop()
        self.signal=S.Bundle('Decisive tensile line · 承重亮丝',29,.00153,.0176,15411,S.satin,50)
        self.twist=S.Bundle('Anchor · 承重暗丝',13,.00111,.0069,7215,S.dusk,50)
        self.core=S.Bundle('Loaded strand · 交错',11,.00137,.00484,7213,S.wool,51)
        self.wires=[]
        for j,(target,area,width,radius,count,mat) in enumerate([
            ('foot','wing',.012,.000923,23,S.ivory),('foot','body',.019,.00096,13,S.gloss),
            ('foot','tail',.031,.00058,16,S.wash),('foot','wing',.078,.00053,13,S.shade),
            ('left','far',.044,.00069,15,S.wash),('left','nose',.037,.00081,9,S.wash),
            ('back','wing',.018,.00116,14,S.gloss),('back','body',.071,.000746,13,S.shade),
            ('below','nose',.016,.00072,7,S.shade),('below','body',.027,.000627,6,S.wash)]):
            thread=S.Bundle('Bridle · '+area+' / '+target,count,radius,width,6717+j,mat,34)
            if area=='wing':
                v=g.uniform(.53,.984,count)
                loc=self.surface(v,g.uniform(.143,.893,count),True,.000196)
            elif area=='far':loc=self.far(g.uniform(.698,.978,count),g.uniform(.119,.816,count),True,.000142)
            elif area=='tail':loc=A.panel(g.uniform(.153,.198,count),g.uniform(-.663,-.089,count),.000317)
            elif area=='nose':loc=A.panel(g.uniform(-.223,-.134,count),g.uniform(-3.19,-2.172,count),.000318)
            else:
                x=g.normal(.043, .037,count)
                loc=A.panel(x,g.uniform(-1.347,.481,count),.00061)
            self.wires.append((thread,loc,target,area,g.normal(0,.012 if target=='foot' else .052,(count,3)),j))
        self.worldanchors=dict(left=arr((-2.419,.806,.822)),back=arr((2.26,.651,1.37)),below=arr((-.931,.663,-1.639)))
        # Underslung cradle closing against the lower fuselage and spreading to
        # a far spar. Span endpoints and the low point are recomputed every frame.
        self.belly=[]
        for i in range(3):
            self.belly.append(S.Bundle('Slung belly · 船底兜网',39,.000558,.016,4368+i,S.wash if i else S.gloss,39))
    def loop(self):
        g=self.g
        bank=S.FiberBank(9618432,36)
        q=np.linspace(0.,1.,34)
        # Stable pitch-space coordinates on the main cylinder.
        for j in range(54):
            x=g.uniform(-.043,.133)+q*g.uniform(-.103,.071)
            a=-3.395+q*g.uniform(4.673,7.02)
            p=A.panel(x,a+g.uniform(-.37,.37),g.uniform(.00056,.00233))
            bank.cable(p,3,.000218,.000651,S.wash if j%3 else S.wool,.00043)
        for j in range(16):
            x=self.window[0]+(q-.5)*g.uniform(.031,.089)
            a=-1.454+(q-.5)*g.uniform(.879,1.832)+g.uniform(-.273,.281)
            bank.cable(A.panel(x,a,g.uniform(.00053,.00131)),2,.000042,.000296,S.wash if j%4 else S.wool,.000214)
        for i in range(7):
            p=A.panel(g.uniform(-.09,.144),-1.127,.000817)
            wing=self.surface(.888,.616,True,.00013)
            bank.cable(S.roots(p,wing,.0013),8,.000213,.00081,S.wash,.001)
        bank.flush('Stuck · fuselage',self.obj,self.c)
        # Outer wing loops use the same flexible coordinates as the wing.
        bank=S.FiberBank(3734,36)
        for j in range(38):
            r=g.uniform(.114,.191)
            front=-.069+.779*r
            back=.054+.282*r
            b=(front+back)*.5
            t=tau*q
            dy=g.uniform(-.017,.016)*np.sin(t+g.uniform(0,tau))
            h=.165*(r-.104)+.0066*np.cos(t)
            pts=xyz(b+.524*(back-front)*np.sin(t),-r+dy,h)
            bank.cable(pts,3,.000172,.000887,S.gloss if j%3 else S.wash,.00053)
        bank.flush('Loaded wing · bound',self.tip,self.c)
        self.flex=WingFlex(self.tip)
    def set(self,f,claw):
        self.flex.set(f)
        self.smear.motion(f)
        drag=E(f,464,486)
        up=E(f,482,511)-.16*E(f,511,524)
        pulse=E(f,568,588)-.146*E(f,588,600)+.11*E(f,601,616)
        v=.588*up+.412*pulse
        roll=-.009-.136*drag+.217*E(f,485,505)+.069*spring(f,477,.052,.413)-.014*pulse
        pitch=-.098-.357*E(f,473,500)+.162*E(f,500,515)-.085*E(f,527,557)+.033*spring(f,493,.03,.276)
        yaw=.492+.417*E(f,459,498)-.043*E(f,498,542)+.078*sin((f-481)*.073)
        self.R=rot((roll,pitch,yaw))
        self.center=arr((-.061+.063*v+.031*sin(.081*f+.12),.032*cos(.098*f),-.129-.138*drag+.304*up+.237*pulse+.016*spring(f,502,.042,.356)))
        locrot(self.obj,self.center,self.R,1.)
        self.origin=self.center+self.R@self.window
        bright=sum(bump(f,k-2.5,k,k+3.3) for k in [456,487,518,549,580,611,620])
        self.near.data.energy=.064+.243*E(f,456,481)+.297*E(f,514,549)
        self.accent.data.energy=.136+.763*E(f,461,478)+2.145*E(f,509,553)
        self.bulb.default_value=.182+bright*287.
        self.nav.data.energy=.000003+bright*(.00541+.01684*E(f,513,548))
        self.pulse=bright
        # Load begins at the grasping claw. The two lags to wing and fuselage
        # and the vertical reaction of the cabin follow in succession.
        for line,loc,target,area,dyn,j in self.wires:
            if area=='wing':loc=self.flex.pos(loc)
            end=loc@self.R.T+self.center
            a=claw if target=='foot' else self.worldanchors[target]
            if target=='foot':
                tension=E(f,453+j,475+j)-.27*E(f,475,485)+.224*E(f,495,509)+.058*pulse
                slack=(.036 if j!=3 else .128)+(.13 if area!='tail' else .177)*(1.-tension)
                line.set(a+dyn,end,slack,tension,f,[(457,16,.028,.789),(489,14.,.017,.698),(561,18.,.036,.673)],.004)
            else:
                line.set(a+dyn,end,.127+.159*(1-v),.3+.49*v,f,[(477,-12.,.042,.729),(502,-14.,.032,.624),(582,-16.,.07,.479)],.004)
        # A run from the left bank is scooped up underneath and guided toward the claw.
        p0=self.worldanchors['left']
        contact0=self.center+self.R@A.panel(-.153,-pi,.00027)
        contact1=self.center+self.R@A.panel(.073,-pi,.00027)
        # The knot and the wing don't just overlap on screen. They are the
        # two pins of the same cable. A thin unlit edge makes the load read
        # against the scattering in the chasm, even on a phone display.
        site=self.center+self.R@self.flex.pos(self.surface(.838,.437,True,.000081))
        ten=.262+.684*E(f,455,476)-.145*E(f,477,487)+.177*E(f,494,511)+.027*pulse
        wob=.036+.074*(1.-ten)
        self.site=site
        for spline,frac,side in [(self.signal,1.,-.004),(self.twist,.98,-.013),(self.core,1.051,.008)]:
            field=spline.set(claw,site,wob*frac,ten,f,[(457,15,.034,.799),(488,16,.014,.751),(560,19,.042,.673)],.0011)
            field[:,:,2]+=side*spline.h[:,:,0]
            writepos(spline.o,field)
        self.belly[0].set(p0,contact0,.364-.18*v,.27+.6*v,f,[(488,-18,.081,.546),(582,-17.,.069,.776)])
        self.belly[1].set(contact0,contact1,.0034,.693*v,f)
        self.belly[2].set(contact1,claw,.237-.161*v,.591*v,f,[(463,-16,.063,.581),(567,-13,.046,.711)])
