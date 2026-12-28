"""01–04A. A first-person view at true optical depths."""
from lib import *
import aero as A, cabin as C, silk as S
sleep_collection(BEAST,WEB,JET,SKY)
C.float_aim();C.noLights()
cab=C.Cabin()
if 'metal' in args:
    from daywing import Airfoil
    panels=Airfoil(cab)
for x in cab.stuck:off(x)
# Procedural cloud radiance was traced through 3D density at high angular resolution.
sky,skyval,m=C.cloudlight(rangex=5.191,rangez=8.97,texture='sea2184' if sc.render.resolution_x>390 else 'sky462')
skyval.default_value=.817
sc.view_settings.exposure=.04
ws=world((.473,.655,.941),.671)
sun=lamp('Warm key',(-5,3,9),(0,0,0),4.7,.089,0,(1.,.897,.763),1.,'SUN')
rim=lamp('Silver lining',(5.,5.,5.),(0.,-2.2,.01),655.,5.3,4.31,(.917,.961,1.))
kick=lamp('Sky bounce',(-6.,-13.,3.5),(-.41,-6.,0),328.,8.,7.,(.772,.891,1.))
jet,wing,bulb,window=A.plane('01 · 红尾机',models,tail=A.red,cabin=False)
g=np.random.default_rng(122)
model=A.fleet()
# A time-delayed stop against a spring. The bank angle and line tension
# overshoot after the fuselage stops, then oscillate at lower amplitude.
def drift(f):return (f-112)*.0375+.000036*(f-112)**2
def nose(f):
    x=ease(f,[(0,3.18),(23,1.175),(35,.522),(46,.213),(57,.117),(70,.296),(85,.481),(112,1.26),(131,1.941),(149,2.44)])
    z=ease(f,[(0,.724),(19,.646),(32,.652),(38,.33),(48,-.227),(59,-.319),(71,-.117),(85,-.163),(115,-.27),(149,-.53)])+.033*spring(f,52,.036,.228)
    d=ease(f,[(0,23.17),(29,20.94),(50,18.37),(79,17.91),(106,17.93),(149,19.583)])
    rot0=rot((.012+.314*E(f,33,63)+.12*spring(f,42,.034,.193),-.019-.426*E(f,33,48)+.18*spring(f,47,.058,.203)+.072*E(f,54,68),.39+.382*E(f,28,62)+.091*spring(f,52,.042,.237)))
    return space(x,z,d),rot0
# Two sets of filaments begin out of focus against the cloud line. The initial
# contact is below the wing; after the strike they bend around the wing roots.
ends=[];clutches=[]
for j in range(5):
    nn=[6,6,4,5,3][j]
    d=22+g.random()*5
    tip=[(2.69,3.49),(2.59,2.775),(3.7,4.8),(-1.85,-1.95),(-2.1,-1.97)][j]
    p=[(.004,-.008,.025),(.057,-.088,.006),(.021,.084,.003),(-.008,.012,-.021),(.013,.002,-.021)][j]
    ends.append((arr(p)+g.normal(0,[.012,.005,.0021],(nn,3)),space(*tip,d)+g.normal(0,.103,(nn,3))))
    clutches.append(S.Bundle('Catch · 翼根缠丝',nn,[.00081,.00061,.00059,.000337,.000241][j],.007,481+j,S.satin if j<2 else S.wash,33))
belt=S.FiberBank(137,31)
for l in range(22):
    a=np.linspace(-pi*.863,pi*1.6,23)+g.uniform(-1.,1.)
    u=np.linspace(0.,1.,23)
    x=g.uniform(-.061,.047)+g.uniform(-.03,.071)*u
    y=.02551*np.sin(a);z=.025678*np.cos(a)
    belt.cable(xyz(x,y,z),1,.00063,.00011,S.wool,.0)
strap=belt.flush('Sling · 翼根短丝',jet)
def view(f):
    zoom=1.+3.382*E(f,41,53)+2.54*E(f,54,64)-.259*E(f,64,69)-4.268*E(f,83,91)-1.395*E(f,90,100)
    roll=ease(f,[(0,.016),(15,-.013),(33,-.008),(48,-.042),(58,.038),(79,.0),(92,-.044),(112,-.023),(129,.043),(141,-.039),(149,.156)])
    x=ease(f,[(0,.118),(16,.014),(36,.007),(44,.409),(53,.442),(61,.159),(70,.29),(82,.241),(91,-.112),(101,-.197),(115,.152),(129,.371),(137,.247),(144,.59),(149,.64)])
    z=ease(f,[(0,.328),(17,-.841),(27,-.824),(38,-.431),(50,-.069),(56,-.077),(64,-.218),(73,-.105),(81,-.131),(95,-.24),(110,-.387),(130,-.58),(137,.087),(145,1.716),(149,4.13)])
    j=ease(f,[(0,.034),(35,.026),(47,.018),(56,.011),(82,.0081),(94,.045),(121,.042),(135,.066),(149,.113)])
    z+=.162*spring(f,136,.094,.96)
    x+=.062*spring(f,135,.094,1.18)
    focus=ease(f,[(0,31.),(40,30.),(46,5.81),(50,12.),(57,18.55),(84,18.),(105,12.),(132,8.),(138,1.49),(143,.248),(149,.27)])
    fs=ease(f,[(0,22.),(40,22.),(46,3.76),(55,9.3),(79,11.),(94,21.2),(125,22.5),(135,13.),(142,9.),(149,5.)])
    if "metal" in args:fs=fs*(1.+1.277*(1.-E(f,39,46))+.884*E(f,90,99)*(1.-E(f,129,136)))
    phone(f,x,z,zoom,roll,j,focus,fs)
def animate(f):
    loc,r=nose(f)
    locrot(jet,loc,r)
    bulb.default_value=.189+3.9*sum(bump(f,k-2,k,k+2)for k in (9,39,69,99,129))
    tension=E(f,39,57)-.251*E(f,59,66)+.13*E(f,70,81)
    lid=E(f,32,39)
    strap.hide_render=f<36
    for j,(w,(start,finish)) in enumerate(zip(clutches,ends)):
        w.o.hide_render=f<30
        if f<45 or hasattr(w,'gauge'):
            if not hasattr(w,'gauge'):
                w.gauge=np.empty(w.n*w.q,np.float32)
                w.o.data.attributes['radius'].data.foreach_get('value',w.gauge)
            w.o.data.attributes['radius'].data.foreach_set('value',w.gauge*max(.005,E(f,30,41)))
        free=start@r.T+loc
        free=free*lid+(loc+arr((-.046*(39-f),.0,.015)))*(1.-lid)
        t=finish+arr((drift(f)-drift(58),0.,.04*sin(f*.091)))
        w.set(free,t,.192*(1.-tension),tension,f,[(41.,11.,.062,.886),(55.,12.,.021,.638)],.018)
    win=E(f,91,139)
    sky.location=arr((-1.071+.0112*f,0.,1.39+.0007*f))
    ws.inputs[1].default_value=.79-.472*win
    skyval.default_value=.822+.179*win
    sun.data.energy=4.866-3.849*win
    cab.daylight(1.-.899*E(f,99,131))
    cab.beacon(f)
    if "metal" in args:panels.animate(f)
    cab.shift(angle=(.000531*sin(f*.193),.000589*cos(f*.231),0.))
    # The edge of the canopy casts a real moving rectangular shadow on the panel.
    shadeplate.location=arr((.000921*(f-116),0.,0.))
    sc.view_settings.exposure=.04+.233*win-3.151*E(f,140,149)
    view(f)
shadeplate=box('Moving cloud · wing shadow',(-.18,-23.864,.077),(-.013,-23.682,.0771),A.dark,env)
shadeplate.visible_camera=False;shadeplate.visible_glossy=False;shadeplate.visible_diffuse=False
def surroundings(f):
    if 'garden' in globals():garden.update(f)
def frame(f):
    animate(f)
    surroundings(f)


class Debris:
    def __init__(self):
        self.main=empty('Cavern mouth · moving frame',env)
        self.g=np.random.default_rng(64512)
        self.fleet=[]
        self.planes()
        self.arch()
        self.engine()
    def planes(self):
        # Backlit and nearly lost in the high haze. This plane is the first
        # one which should be noticed on a second viewing of the zoom.
        faint=model.copy();self.haze=[]
        for kk,ma in enumerate(faint.materials):
            mat=ma.copy();t=mat.node_tree;out=shader(mat,'OUTPUT_MATERIAL');surf=out.inputs[0].links[0].from_node
            em=n(t,'ShaderNodeEmission',210,370);em.inputs[0].default_value=(.132,.253,.416,1)
            mix=n(t,'ShaderNodeMixShader',397,220);mix.inputs[0].default_value=.79
            self.haze.append(mix.inputs[0])
            lin(t,surf,0,mix,1);lin(t,em,0,mix,2);lin(t,mix,0,out,0)
            if hasattr(mat.cycles,'emission_sampling'):mat.cycles.emission_sampling='NONE'
            faint.materials[kk]=mat
        self.faint=A.fleetcopy('Upper left · 远机',faint,models,None,space(-.04,.479,57),(.71,-1.429,.253))
        # Near and distant parked aircraft. Keep a clear blue slot at right.
        slots=[(-1.32,2.15,6.91,1.08,-1.31,.021),(-1.961,-.771,9.675,.447,-.638,.272),(.073,.652,10.4,-.66,-1.132,.74),
             (-2.665,1.062,8.823,.0,-.246,-.428),(.972,2.761,12.27,1.81,-.532,.748),(-2.46,-2.095,7.672,.547,-.191,-.384),
             (-.448,-1.379,11.83,.891,-.872,.428),(1.833,1.511,13.69,-.618,-1.18,.384)]
        slots+=[(-1.167,-2.662,6.71,.418,-.294,.511),(1.049,-1.49,9.12,-.586,-.953,-.46),(-.98,-.314,5.219,.23,-1.274,.456),(-2.53,1.122,5.71,-.711,-.23,-.47),
                (.362,1.912,5.177,.68,-1.263,.613),(-2.512,-1.601,6.379,-.67,-.991,.073),(-.203,-2.047,13.416,-.817,-.476,-.732),
                (-1.046,1.517,8.33,1.64,-.682,.314),(.037,-.62,9.726,1.124,-.474,-.628),(-.574,2.79,9.819,.713,-1.125,.348),
                (1.638,.014,11.26,.844,-.777,.271),(2.48,1.622,10.1,.0,-.779,.018)]
        for k in range(45):
            z=self.g.uniform(-3.24,5.37)
            x=self.g.uniform(-5.91,max(-.88,-2.+(z+3)*.543))
            if min([np.hypot(x-ai,z-bi)for ai,bi,*_ in slots])<.691:continue
            slots.append((x,z,self.g.uniform(14.3,21.41),*self.g.uniform([-1.,-1.71,-1.01],[1.06,-.05,1.04])))
        variants=[]
        for shade in (A.blue,A.belly,A.snow,paint('Fleet · charcoal',(.051,.081,.116),.311,1.46,.154),paint('Fleet · bottle green',(.028,.172,.175),.36,1.43,.172),paint('Fleet · sunbleached',(.512,.174,.0351),.391,1.44,.14)):
            variant=model.copy()
            for k,ma in enumerate(variant.materials):
                if ma==A.red:variant.materials[k]=shade
            variants.append(variant)
        for j,(x,z,d,aa,bb,cc) in enumerate(slots):
            pos=space(x,z,d)
            ob=A.fleetcopy('悬机 %02d'%j,variants[(j*5+3)%len(variants)],models,self.main,pos,(aa,bb,cc))
            r=rot((aa,bb,cc))
            top=space(x+self.g.uniform(-1.6,1.33),z+self.g.uniform(3.13,6.19),d+self.g.uniform(1.88,4.67))
            attach=[]
            for k,l in enumerate([[-.019,-.051,.014],[.094,.012,.023],[.038,.069,.011]]):
                off=self.g.normal(0,.24,3)
                wire=S.Bundle('Suspended load',8 if j<7 else 4,.00149 if j<7 else .00127,.014,531+j*3+k,S.wash,13,env,self.main)
                attach.append((arr(l),wire,top+off))
            self.fleet.append((ob,pos,r,attach))
        log('Hanging planes',len(slots))
    def arch(self):
        g=self.g
        chalk=paint('Bright fibre',(.44,.46,.49),.42,1.41,.093,emission=(.421,.426,.443))
        pearl=paint('White spun · sun',(.51,.53,.56),.37,1.46,.12,emission=(.815,.791,.764))
        self.archlamp=lamp('Sliver · broken sunlight',(1.48,-21.83,1.981),(.306,-16.67,-.206),119,1.193,.49,(1.,.905,.78))
        self.archlamp.light_linking.receiver_collection=env
        self.fleetlamp=lamp('Shadow bounce',(-.54,-22.,2.77),(0.,-14.32,-.79),157.,4.51,2.65,(.817,.913,1.))
        self.fleetlamp.light_linking.receiver_collection=models
        # The cavern has a ragged overhanging roof and a steep wall made from
        # layered drags of silk rather than a circular opening in a billboard.
        bank=S.FiberBank(5651,26)
        def path(v,d):
            return np.array([space(x,z,d+g.uniform(-.241,.241)) for x,z in v])
        paths=[
        [(-5.7,-5.743),(-3.77,-3.245),(-2.636,-2.111),(-2.14,-.645),(-2.18,.89),(-1.182,2.746),(.297,3.16),(2.7,4.146),(4.5,6.4)],
        [(-5.387,3.51),(-2.79,1.971),(-1.166,1.677),(.616,2.215),(2.16,3.579),(4.69,4.116),(7.1,4.6)],
        [(-6.8,-.63),(-4.6,-1.87),(-2.251,-2.613),(-.9,-2.81),(.456,-2.04),(1.828,-.6),(2.55,1.51),(4.1,7.14)],
        [(-6.48,.634),(-3.63,.103),(-2.27,.043),(-1.427,.681),(-.379,1.92),(.58,3.1),(1.374,6.63)],
        [(-6.6,-4.551),(-3.71,-3.747),(-2.33,-3.138),(-.777,-2.139),(.37,-.129),(1.62,2.367),(3.06,5.29)],
        [(-3.97,7.),(-1.19,3.578),(.31,2.74),(2.171,2.93),(4.18,3.74),(6.72,6.42)],
        [(-4.72,-3.91),(-4.37,-2.11),(-3.291,.046),(-2.13,1.334),(-.079,2.92),(3.,4.87)],
        [(-6.21,5.7),(-4.791,3.664),(-2.531,1.59),(.172,.944),(1.211,1.152),(3.639,2.803),(5.776,4.9)]]
        prev=None
        for j in range(24):
            d=g.uniform(5.14,11.731)
            spec=paths[j%len(paths)]
            offset=g.uniform(-.78,.84) if j>=8 else 0
            data=arr([(x+offset,z+.15*offset)for x,z in spec])
            a=path(data,d)
            a+=g.normal(0,.074,a.shape)
            q=j%8
            typ=q in (0,1,6,5)
            width=(.058 if typ else .014)*g.uniform(.86,1.7)*d/9.
            line=bank.veil(a,width,.00131*d/10.,125 if typ else 28,chalk if typ else S.gloss,S.wash,.028)
            if prev is not None and j%3:bank.link(prev,line,17,.00073,.117,chalk,sel=(.06,.682,.26,.873))
            prev=line
        # Fibrous sheet surface, cut unevenly at the arch. Dusty translucent
        # strands and dark occluded layers are offset in depth.
        canopy=paint('Mat · spindrift',(.112,.132,.178),.73,1.34,.059,14.721,.54,.62,.01)
        saw=paint('Mat · spun fibre',(.246,.285,.338),.673,1.42,.153,13.824,.49,.67)
        half,_=opacity(saw,.46)
        for k in range(3):
            d=[11.88,9.37,6.14][k]
            edge=[(-4.29,-7.2),(-3.29,-3.451),(-3.056,-1.543),(-2.672,.712),(-1.712,1.239),(-.39,2.983),(1.264,3.828),(2.622,4.13),(4.392,5.423),(5.317,8.81)]
            a=np.array([space(x+(-.131 if k==1 else -.36),z,d)for x,z in edge])+g.normal(0,.097,(len(edge),3))
            center=S.catpath(a,149)[None,:,:]
            base=np.linspace(0.,1.,47)[:,None]
            zz=np.linspace(0.,1.,149)[None,:]
            P=center+xyz(-7.36*base,.396*np.sin(zz*17+base*8)+.087*np.sin(76*zz-16*base)+base*.247,base*5.71)
            P+=g.normal(0,.0167,P.shape)
            ribbon=loft('Canopy · corrugated',P,canopy if k==0 else half,env,self.main)
            for h in (0,1,2,3,4):
                a0=P[h,::14]
                bank.veil(a0,.081,.00138,142,S.shade if h>1 else chalk,S.wash,.059)
        # near high-speed filament bundles with long thready gaps
        for j in range(9):
            z=g.uniform(.2,6.38);d=g.uniform(1.74,4.47)
            x=g.uniform(-6.21,1.87)
            p=path([(x-2.71,-6.5),(x-.77,z-4.765),(x,z-.65),(x-1.13,z+1.73),(x+1.84,8.4)],d)
            bank.cable(p,6,.000253,.013,chalk,.014)
        for k in range(19):
            d=g.uniform(4.46,7.82)
            x=g.uniform(-3.95,.758);x2=g.uniform(.84,3.79);z=g.uniform(-.192,3.616)
            pa=path([(-6,z+2.),(x-1.68,z+.19),(x,z-.63),(x+.794,z-.294),(x2,z+2.67),(x2+1.991,7.74)],d)
            bank.cable(pa,17,.000762,.022,pearl,.036)
            if k%2==0:
                pend=pa[2]+arr([g.uniform(-1.23,.8),g.uniform(-.45,.19),-g.uniform(.32,1.92)])
                bank.cable(S.roots(pa[2],pend,.16),8,.000629,.011,chalk,.016)
        ob=bank.flush('洞口 · 多层垂丝',self.main)
        # Soft dimming in the recess, before the last white edge.
        ob.visible_shadow=False
    def engine(self):
        self.spinlight=lamp('Fan bounce',O+arr((-.057,.134,.059)),O+arr((0,.223,.011)),.118,.059,.012,(.761,.906,1.))
        self.spinlight.light_linking.receiver_collection=models
        self.passby=empty('擦窗 · 另一架的机腹',models)
        self.turbine=A.turbofan('近场风扇 · 贴窗',self.passby,models,(0,0,0),1,1,A.belly)
        # The near pylon and belly are above and behind the inlet.
        A.profile_x('Nose and belly',[(-.205,.002),(-.201,.009),(-.178,.019),(-.13,.0245),(-.08,.025),(.207,.025),(.25,.0247),(.273,.0246),(.319,.018),(.341,.012)],(.009,.079,.022),A.belly,models,self.passby,88,True)
        A.make_wing('近翼',models,self.passby,-1,A.white,A.glass,detail=True)
        arm=obj('近翼')
        arm.location=(.067,.079,.021)
        A.sphere('近场吊架',(.037,0,.0165),(.029,.0043,.0098),A.white,models,self.passby)
        g=np.random.default_rng(1345)
        fog=S.FiberBank(4372,35)
        for k in range(74):
            a=g.uniform(0.,tau)
            t=np.linspace(0.,1.,26)
            beta=a+.929*np.sin(t*1.3)+.087*np.sin(6*t)+t*g.uniform(-2.6,2.72)
            x=t*g.uniform(.024,.055)+g.uniform(.0004,.005)
            r=.0185+.00024*np.sin(3.*a+t*8)+.00041*np.cos(a*2+t*16)
            P=xyz(x,np.cos(beta)*r,np.sin(beta)*r)
            P[-2:]+=g.normal(0.,.00019,(2,3))
            fog.cable(P,5,.000061,.000316,S.wash,.00043)
        for k in range(22):
            a=g.uniform(0,tau)
            start=arr((g.uniform(.0014,.0141),.01796*cos(a),.01796*sin(a)))
            tip=start+arr((g.uniform(-.064,.074),g.uniform(-.152,.158),g.uniform(.068,.164)))
            fog.cable(S.roots(start,tip,g.uniform(.0027,.021)),6,.000032,.000639,S.wool,.00064)
        for k in range(13):
            t=np.linspace(.0,pi*.774,14)
            x=g.uniform(-.18,.197)
            a=xyz(np.cos(t)*.02+x,.079+.0258*np.cos(t),.022-.0256*np.sin(t))
            fog.cable(a,8,.000069,.00061,S.wash,.00052)
        fog.flush('静止吊舱 · 断絮',self.passby)
    def update(self,f):
        dx=drift(f)-.0144*max(0.,94-f)
        self.main.location=(dx,0.,-.121+.00325*(f-112))
        self.faint.location=space(-.04+.024*(f-68)/6.,.477,57.)
        self.faint.hide_render=f<37
        for q in self.haze:q.default_value=.959-.25*E(f,37,53)
        self.spinlight.data.energy=.118*E(f,126,135)
        for j,(o,p,r,z) in enumerate(self.fleet):
            pos=p+arr([.024*sin(f*.077+j),.0,.028*sin(f*.11+j*.913)])
            rt=rot((.016*sin(.153*f+j),.045*cos(.094*f+j*.756),.073*cos(.069*f+j)))@r
            locrot(o,pos,rt)
            for off,w,top in z:w.set(rt@off+pos,top,.041,.36,f,(),.006)
        k=f-139
        x=-.0063+.0117*k+.00022*k*k if f>117 else -.994
        z=.0168-.00166*k-.000223*k*k+.229*(1.-E(f,122,138))
        self.passby.location=O+arr((x,.215-.00279*k,z))
        self.passby.rotation_euler=(.13-.028*E(f,134,149),.177,1.007+.086*E(f,128,146))
garden=Debris()
