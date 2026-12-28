"""Shrouded airframes. Proximal cloth is split over a row of actual windows.
Individual chrysalides hang from their own pivots and receive a delayed impulse."""
from lib import *
import silk as S
import aero as A
import vault as H
from kinetic import RXYZ
rough=paint('Matte silk · frost',(.407,.459,.527),.702,1.47,.06,281.3,.736,.778,.021,emission=(.012,.017,.024))
white=paint('High silk · iced',(.56,.605,.686),.58,1.42,.105,426.,.627,.631,.014,emission=(.024,.032,.041))
slate=paint('Wet tangle · below',(.198,.252,.308),.61,1.464,.133,192.,.847,.624,.018,emission=(.011,.017,.025))
shadow=paint('Filmy wrap · reduced',(.106,.141,.19),.73,1.436,.139,158,.693,.518,.014,emission=(.006,.011,.019))
ivory=paint('Caught thread · clear',(.59,.627,.698),.379,1.39,.16,emission=(.174,.193,.224))
envs={}
def prototype(key):
    if key in envs:return envs[key]
    # Origin is the suspension point. Local z is measured down from the web.
    g=np.random.default_rng(675+key)
    c=bpy.data.collections.new('Pods · template %02d'%key)
    freq=[.065,.069,.049,.063,.052,.068][key%6]
    length=g.uniform(.512,.723)
    tilt=g.uniform(-.064,.082)
    pend=g.uniform(.086,.375)
    def loom(u,v):
        z=-(pend+length*u)
        w=np.sin(pi*u)**.448
        r=freq*(w*.958+.16*np.exp(-((u-.39)/.155)**2)+.027)
        r=r*(1.+.055*np.sin(v*3.0+u*10.7)+.065*np.cos(v*5.-u*13.1)+.074*np.sin(v+u*27)+.052*np.sin(v*9.0-u*3.1))
        x=r*np.cos(v)+tilt*w*.172+.005*np.sin(u*9.8)*w
        y=.937*r*np.sin(v)+.007*np.cos(u*10.3)
        return xyz(x,y,z)
    u=np.linspace(.0001,.9999,27 if key<6 else 16)[:,None]
    v=np.linspace(0.,tau,24 if key<6 else 13,endpoint=False)[None,:]
    mat=[rough,slate,white,slate,rough,rough,slate,shadow,slate,rough,shadow,slate][key]
    ob=surface('包裹 · 茧',loom(u,v),mat,c,None,True,True)
    bank=S.FiberBank(63626+key,21 if key<6 else 13)
    u=bank.u[:,:,0]
    n=(143 if shot=="C" else 126) if key<6 else 26
    a=g.uniform(0,tau,(n,1));wx=g.normal(0,5.,(n,1))
    p=loom(u,a+wx*u+g.normal(0,.44,(n,1))*np.sin(13.*u+a))
    p[:,:,:2]*=1.04+g.uniform(.0,.125,(n,1,1))
    bank.add(p,g.uniform(*((.00064,.00186) if shot=="C" else (.00072,.001931)),(n,1))*(.61+.27*np.cos(7*u+a)),S.shade if key%3 else S.wash)
    top=loom(0.,.0);knot=top*.589
    if shot=='C':bank.cable([(0,0,0),knot,top],9 if key<6 else 3,.00248,.00284,S.wash,.0,.048)
    else:bank.cable([(0,0,0),knot,top],9 if key<6 else 3,.00346,.00297,S.wool,.0,.048)
    if key<6:
        for j in range(17):
            p=loom(float(g.uniform(.116,.41)),float(g.random()*tau))
            bank.cable([knot,(knot+p)*.5+g.normal(0,.004,3),p],4,.0014,.004,S.wash,.0019)
    if key in (0,3):
        rad=(-.035 if key==2 else .034)
        h=-pend-length*.344
        # A remnant of the aft surface. Most shapes have been completely folded in.
        tip=arr((.115,.013,h-.061))
        root=arr((.028,-.003,h))
        mesh('包裹 · 露翼',[root,root+arr((.0,.0,-.067)),tip+arr((.0,.0,-.017)),tip],[[0,1,2,3]],rough,c,None,False)
        for j in range(17):
            a=tip+arr((-.112*g.random(),0,.0));a[2]-=g.random()*.016
            y=loom(float(g.uniform(.092,.713)),g.uniform(-2.5,-.17))
            bank.cable([a,y],3,.00195,.004,slate,.004)
    bank.flush('Cocoon lashes',c=c)
    envs[key]=c
    return c
class Colony:
    def __init__(self,seed,root=None,gt='储藏层'):
        self.g=g=np.random.default_rng(seed);self.array=[]
        self.threads=S.FiberBank(seed,19)
        self.c=group(gt,models);self.root=root
    def bank(self,path,n,size=1.,var=.21,delay=0,wide=0.,detail=1,brightness=.5):
        g=self.g
        P=S.catpath(arr(path),81)
        # Strand sag is the common parent of this row. Its individual hangers
        # remain at constant material coordinates even during swaying.
        W=material('Matted silk')
        self.threads.cable(path,13 if detail else 5,.00314*size,.014*size,W if brightness<.57 else S.wash,.019*size)
        self.threads.cable(path,6,.00166*size,.03*size,S.wash if brightness>.7 else W,.039*size)
        if wide:
            H.arcs(self.threads,path,int(g.integers(10000)),5,.17,brightness,wide*size,1.03)
        seed=(np.arange(n)+g.uniform(.06,.936,n))/n
        for k,q in enumerate(seed):
            sc0=size*g.uniform(1.-var,1.+var)
            j=g.integers(0,6) if detail else g.integers(6,12)
            point=S.points(P,q)
            self.one(j,point,sc0,delay+q*3.8)
    def one(self,j,point,scale,delay=0):
        g=self.g
        o=instance('Silk · suspended',prototype(j),self.c,self.root)
        o.location=point;o.scale=(scale,)*3
        # Pivots coincide with the parent cable; small differences in hang
        # length and tension give different periods and settling times.
        pitch=g.uniform(-.139,.141);lean=g.normal(0.,.147)
        yaw=g.uniform(-2.14,2.14)
        self.array.append((o,pitch,lean,yaw,g.uniform(0,tau),g.uniform(.031,.074)/math.sqrt(scale),delay,g.uniform(.077,.187)))
        return o
    def build(self):
        q=self.threads.flush('Weight-bearing gallery',par=self.root,c=self.c)
        if q:q.visible_shadow=False
        log('Suspended pods',len(self.array))
    def motion(self,f,shock=591):
        for o,t,u,v,p,r,d,w in self.array:
            a=p+f*r
            z=f-shock-d
            wave=0. if z<=0 else w*sin(z*r*1.84)*exp(-z*.040)
            o.rotation_euler=(t+.027*sin(a)+wave*.271,u+.041*sin(a*.838)+wave,v+.064*cos(a*.338)-wave*.315)
class CaptiveJet:
    """A slow turn reveals the separated edges of a slit over the windows.
    Nearby fibres, strobe, windows and torn skin rotate as one rigid system."""
    def __init__(self):
        self.c=group('07 · 白茧内部',models)
        self.group=empty('07 · 转回窗面',self.c)
        self.plane,tip,self.light,_=A.plane('沉降 · 初始',self.c,self.group,tail=A.belly,detail=1,cabin=False)
        self.g=np.random.default_rng(329176)
        # The outboard panels have folded aft under the fibre shroud. At the
        # split only the cabin barrel and its window mouldings are exposed.
        for part in self.plane.children:
            if part.name.startswith('Engine'):
                side=np.sign(part.location[1])
                part.location=(.042,.0123*side,-.009)
            if part.name.startswith(('Pylon','Horizontal stabilizer','VHF mast','Blue stabilizer','Tail stripe','Tail tip')):off(part)
            if part.name.startswith('Outer '):
                side=-1. if 'starboard' in part.name else 1.
                part.rotation_euler=(.033*side,-.024,-1.142*side)
                part.location=(.053,side*.001,-.004)
                for child in part.children_recursive:child.hide_render=True
        self.lace()
        self.illum=lamp('07 · 丝茧轮廓',O+arr((.132,.613,-.139)),O+arr((0,.451,-.19)),1.643,.297,.169,(.637,.805,1.))
        self.illum.light_linking.receiver_collection=self.c
        self.scrape=lamp('Glancing thread light',O+arr((.131,.301,-.168)),O+arr((-.044,.533,-.116)),.161,.038,.217,(.867,.927,1.),.78)
        self.scrape.light_linking.receiver_collection=self.c
        self.fill=lamp('07 · 窗框残光',O+arr((-.218,.389,-.054)),O+arr((-.046,.421,-.233)),.282,.188,.261,(.486,.661,.947))
        self.fill.light_linking.receiver_collection=self.c
        self.flashmat=emit('07 · SOS',(1.,.017,.0013),.11)
        self.diode=shader(self.flashmat,'EMISSION').inputs[1]
        A.sphere('Diode',(-.0949,-.0351,.0119),(.001142,.001111,.00114),self.flashmat,self.c,self.group)
        self.beam=lamp('Shrouded · short pulse',(-.095,-.0372,.01281),(-.004,-.04,.025),.0001,.015,.035,(1.,.018,.001),1.,'POINT',self.c)
        self.beam.data.shadow_soft_size=.003
        self.beam.parent=self.group
        self.beam.light_linking.receiver_collection=self.c
    def lace(self):
        g=self.g
        xg=arr([-.308,-.291,-.274,-.258,-.235,-.21,-.18,-.12,-.06,-.019,.035,.091,.164,.225,.291,.318,.399,.606])
        rg=arr([.0024,.0141,.0205,.0248,.028,.031,.031,.032,.034,.039,.047,.050,.047,.045,.036,.024,.012,.002])
        def wrap(x,a,extra=0.):
            r=np.interp(x,xg,rg)
            r=r*(1+.049*np.sin(a*4+x*69)+.057*np.cos(a*2.+x*168)+.031*np.sin(x*281-a*6)+.017*np.cos(x*371+a*14))
            r+=extra
            yy=np.sin(a)*r+.00072*np.cos(x*31)
            zz=np.cos(a)*r+.011*smooth((x-.109)/.141)
            return xyz(x,yy,zz)
        def edge(x,s):
            # Fluttering split with long ridges of wound fibre on the edges.
            u=smooth((x+.211)/.033)*smooth((.018-x)/.047)
            return -1.459+s*(.079+.346*u+.046*np.sin(x*66.+s*1.246)+.023*np.sin(x*117.+s*.923))
        xx=np.linspace(-.304,.582,279)[:,None]
        a=edge(xx,1);b=tau+edge(xx,-1)
        q=np.linspace(0,1,106)[None,:]
        P=wrap(xx,a+(b-a)*q)
        matte=paint('Undercoat · submerged plane',(.029,.048,.072),.67,1.35,.167,167.,.733,.88,.14,emission=(.002,.004,.006))
        loft('Matted silk · bound aircraft',P,matte,self.c,self.group,flip=True)
        bright=paint('Bright thread · halo',(.42,.473,.523),.321,1.47,.31,emission=(.151,.18,.206))
        mid=paint('Reflected thread · half',(.248,.309,.379),.46,1.31,.12,emission=(.044,.052,.063))
        dark=paint('Flooded thread · wet',(.088,.103,.13),.36,1.41,.141,emission=(.015,.019,.023))
        bank=S.FiberBank(281904,51)
        for k in range(3):
            N=[491,301,103][k]
            x0=g.uniform(-.321,-.225,(N,1));x1=g.uniform(.237,.535,(N,1))
            x=x0+(x1-x0)*bank.u[:,:,0]
            t=bank.u[:,:,0]
            aa=g.uniform(-.314,1.3,(N,1))+g.normal(0,.414,(N,1))*t
            aa=.5-.5*np.cos(pi*aa)
            al=edge(x,1);ar=tau+edge(x,-1)
            angle=al+(ar-al)*aa
            angle+=g.normal(0,.021,(N,1))*np.sin(24*t+aa)
            strand=wrap(x,angle,g.uniform(.00044,.0047,(N,1)))
            bank.add(strand,g.uniform(.000027,.000128,(N,1)),[dark,mid,bright][k])
        for j in (-1,1):
            for k in range(24):
                x=np.linspace(g.uniform(-.284,-.157),g.uniform(.033,.181),30)
                v=edge(x,j)+j*g.uniform(-.099,.171)+.065*np.sin(x*56+k)
                rr=g.uniform(.00018,.00261)
                p=wrap(x,v,rr);bank.cable(p,5,.000123,.00136,bright if k%3==0 else mid,.00061)
        # Transverse grazes and loose helical ends partly obscure a few windows.
        for j in range(71):
            s=g.uniform(-.11,.196)
            u=np.linspace(0,1,31)
            x=s-u*g.uniform(.03,.17)
            v=-2.54+u*3.7
            if j>18:x=np.minimum(x,-.213) if j%3 else np.maximum(x,-.022)
            bank.cable(wrap(x,v,.000717),g.integers(1,4),.000067,.00021,S.wash,.00015)
        for k in range(34):
            u=np.linspace(0,1,45)
            rad=g.uniform(.000638,.0031)
            # Long strays peel away in taut bridges over darker underwool.
            x0=g.uniform(-.301,-.194);x1=g.uniform(-.057,.189);s=g.choice((-1,1))
            x=x0*(1-u)+x1*u
            an=-1.459+s*(g.uniform(.39,1.84)+u*g.uniform(-.25,1.67))
            a=wrap(x,an,.0021+g.uniform(.0027,.0161)*np.sin(u*pi))
            bank.cable(a,g.integers(3,10),g.uniform(.000047,.000125),rad,bright if k%3 else mid,.001421)
        for k in range(36):
            u=np.linspace(0.,1.,28)
            s=(-1 if k%2 else 1)
            a_start=-1.462+s*g.uniform(.641,2.811)
            a_final=-1.462+s*g.uniform(.4,1.64)
            aa=a_start+(a_final-a_start)*u+.14*np.sin(u*8+g.uniform(0,6.3))
            xx=g.uniform(-.303,-.224)+u*g.uniform(.339,.594)
            px=wrap(xx,aa,g.uniform(.002,.0061))
            bank.cable(px,g.integers(2,12),g.uniform(.000041,.000122),.001012,mid if k%3==0 else dark,.00055)
        # Wind draws fibre bands away from the cabin over both wings.
        for sign in (-1,1):
            for k in range(8):
                top=wrap(g.uniform(.093,.417),sign*g.uniform(.71,2.06),.00031)
                p=arr([.089+.027*g.random(),sign*g.uniform(.031,.046),.019+.011*g.random()])
                front=wrap(g.uniform(-.166,-.019),sign*g.uniform(.721,2.14),.00093)
                line=[front,(front+p)*.54,p,(top+p)*.47,top]
                bank.veil(line,.00311,.000082,33,mid,dark,.00141)
        # Long crossing ribbons, with the ends visibly anchored behind the slit.
        for j in range(84):
            u=np.linspace(0,1,29)
            x0=float(g.uniform(-.321,.109))
            d=float(g.uniform(.072,.186))
            if -.203<x0<-.028 and j%7:
                x0=-.31+g.uniform(.0,.033)
                d=g.uniform(.035,.068)
            if x0<-.2 and j%4:d=min(d,-.162-x0)
            x=x0+d*u
            a=-3.811+g.uniform(-.14,.77)+3.995*u+.221*np.sin(u*6.34+j)
            angle=wrap(x,a,.00351+.00214*np.sin(4.2*u+j))
            bank.cable(angle,3 if j%3 else 11,.000105 if j%3 else .000147,.000784,bright if j%4==0 else mid,.000538)
        for j in range(13):
            p=wrap(g.uniform(-.311,-.243),g.uniform(-3.,1.12),.0017)
            span=g.uniform(.016,.077)
            tip=p+arr((-span,g.normal(0,.007),g.normal(0,.0128)))
            bank.cable([p,lerp(p,tip,.56)+g.normal(0,.00186,3),tip],3,.000066,.00075,mid,.00071,.691)
        for j in range(18):
            p=wrap(g.uniform(-.252,.082),g.uniform(-3.,-.3),.005)
            r=g.uniform(.00018,.0007)
            A.sphere('Dew bead',p,(r*1.47,r,r),A.steel,self.c,self.group,8,6)
        bank.flush('07 · 裂口与裹丝',self.group,self.c)
    def motion(self,f):
        # The aircraft is suspended vertically; the forward cabin comes into
        # view only after its tether swings past us and checks.
        x=ease(f,[(300,-1.721),(367,-.509),(385,-.191),(398,-.075),(412,-.046),(424,-.038),(450,-.029)])
        d=ease(f,[(320,.61),(392,.557),(413,.533),(450,.541)])
        z=ease(f,[(301,-.141),(379,-.172),(394,-.142),(413,-.08),(433,-.034),(449,-.036)])
        twist=ease(f,[(370,-1.747),(390,-1.35),(403,-.674),(418,-.162),(429,-.127),(449,-.191)])
        r=rot((-.25,0.,.0))@rot((0.,-1.841+.119*E(f,401,438),0.))@rot((twist,0,0))
        locrot(self.group,O+arr((x,d,z)),r)
        pulse=bump(f,409,412,416)+.18*bump(f,416,418,420)
        self.light.default_value=.17+pulse*28.
        self.diode.default_value=.198+pulse*62.
        self.beam.data.energy=.00001+pulse*.00463
        self.illum.data.energy=1.361*E(f,365,392)
        self.fill.data.energy=.0137*E(f,365,397)
        self.scrape.data.energy=.467*E(f,365,404)
