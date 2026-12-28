"""04B. Re-emerge below a low shelf after losing the exterior. Same seat, same jet."""
from lib import *
import silk as S,cabin as C
import shotB as B
C.float_aim()
cab=C.Cabin()
wing0=cab.fill.location.copy()
baseEv=sc.view_settings.exposure
bkg=obj('Distant mist')
baseMat=getmat(bkg)
B.wisps.hide_render=True
# Sky is seen through a small irregular hole in the overhead canopy. A drift
# of unlit foreground silk occludes the face until the cam is nearly below it.
def aperture():
    plane,lev,m=C.cloudlight(depth=34.,rangex=3.88,rangez=6.9,texture='sky462')
    plane.location=(4.397,0.,1.311)
    plane.visible_glossy=False
    t=m.node_tree;o=shader(m,'OUTPUT_MATERIAL');lum=shader(m,'EMISSION')
    geom=n(t,'ShaderNodeTexCoord',-1200,540)
    sep=n(t,'ShaderNodeSeparateXYZ',-960,480);lin(t,geom,'UV',sep,0)
    def op(sym,a,b):
        z=n(t,'ShaderNodeMath',-770,230);z.operation=sym
        for j,x in enumerate((a,b)):
            if isinstance(x,(int,float)):z.inputs[j].default_value=x
            else:t.links.new(x,z.inputs[j])
        return z.outputs[0]
    x=op('SUBTRACT',sep.outputs[0],.46)
    y=op('SUBTRACT',sep.outputs[1],.49)
    ell=op('SUBTRACT',x,op('MULTIPLY',y,.776))
    q=op('ADD',op('MULTIPLY',ell,ell),op('MULTIPLY',op('MULTIPLY',y,y),3.13))
    no=n(t,'ShaderNodeTexNoise',-920,340);lin(t,geom,'UV',no,'Vector')
    no.inputs['Scale'].default_value=13.5;no.inputs['Detail'].default_value=6.;no.inputs['Roughness'].default_value=.68
    q=op('ADD',q,op('MULTIPLY',no.outputs[0],.089))
    rem=n(t,'ShaderNodeMapRange',10,149);t.links.new(q,rem.inputs[0])
    rem.inputs[1].default_value=.223;rem.inputs[2].default_value=.069
    tr=n(t,'ShaderNodeBsdfTransparent',183,321)
    val=n(t,'ShaderNodeValue',331,606)
    mix=n(t,'ShaderNodeMixShader',540,54)
    t.links.new(op('MULTIPLY',rem.outputs[0],val.outputs[0]),mix.inputs[0]);lin(t,tr,0,mix,1);lin(t,lum,0,mix,2);lin(t,mix,0,o,0)
    return plane,lev,val.outputs[0]
plane,lev,amount=aperture()
shelf=empty('Shutter · 近场暗网',env)
g=np.random.default_rng(3512)
# Camera travels left relative to the nest. The lower edge of the lid recedes
# as we pass the torn rim; several layers move at different parallax rates.
Vb=paint('Dark canopy',(.006,.009,.012),.68,1.45,.15,33.61,.391,.851,.18,emission=(.003,.006,.008))
vf=paint('Dark strands',(.052,.066,.083),.47,1.43,.16,emission=(.017,.022,.031))
loose=paint('Selvedge thread',(.217,.261,.329),.418,1.46,.17,emission=(.084,.098,.109))
def lid():
    bank=S.FiberBank(1063,31)
    for j in range(2):
        d=(5.1,5.86)[j]
        pts=[space(x,z,d)-O for x,z in [(-18,-2.9),(-5.4,-2.746),(-3.11,-2.083),(-2.031,-1.524),(.13,-.945),(1.27,-.037),(2.87,1.346),(3.86,3.681),(8.,8.524),(15.,22.)]]
        head=S.catpath(pts,161)
        u=np.linspace(.0,1,161)[None,:];v=np.linspace(.0,1.,31)[:,None]
        mx=head[None]+xyz(-v*2.75,.113*np.sin(u*23+v*6)+.03*np.cos(u*57+v*18),v*3.36-.052*j+.037*np.sin(u*46+v*7))
        mx+=g.normal(0,.007,mx.shape)
        q=loft('挡光 · 丝棚腹面',mx,Vb,env,shelf);q.visible_shadow=False
        for k in range(17):
            p=mx[k%6,::6].copy()
            p[:,1]-=.313+g.uniform(0.,.325)
            p[:,2]+=.0127*k
            p[:,0]+=.014*k
            bank.cable(p,28,.000671,.029,loose if k%4==0 else vf,.049)
        for l in range(6):
            p=mx[l,::7]
            bank.veil(p,.018+.0031*l,.00073,110 if l<3 else 52,loose if l==0 else vf,S.dusk,.031)
        for i in range(12):
            a0=g.uniform(.211,.684);a1=min(.87,a0+g.uniform(.118,.281))
            p=S.points(mx[0],np.linspace(a0,a1,11))
            p[:,2]-=np.sin(np.linspace(0,pi,len(p)))*g.uniform(.026,.117)
            bank.cable(p,16,.000536,.008,vf if i%3 else loose,.024)
        for i in range(9):
            x=g.uniform(-1,3.44)
            p=[space(x+u,z,d)-O for u,z in [(1.9,6.),(-.221,.51),(-1.79,-1.17),(-3.73,-2.084),(-9.,-2.411)]]
            bank.cable(p,17,.00039,.0043,loose,.023)
    ob=bank.flush('Shed · 下缘飞丝',shelf)
    ob.visible_shadow=False
lid()
# A second hair-covered plane below the camera is the trailing edge of the
# engine blockage and provides a physical wipe between the two spaces.
# The receding barrel of the intercepted aircraft. A curved and
# riveted leading edge remains visible during the fast upward recovery.
shutmat=paint('Engine shadow · belly',(.019,.036,.064),.448,1.44,.23,857.,.068,.317,.094,emission=(.003,.006,.009))
rimdark=paint('Passing · dark edge',(.007,.01,.013),.44,1.47,.43,emission=(.008,.013,.018))
abrasion=paint('Passing · filament',(.071,.093,.121),.41,1.47,.42,emission=(.032,.043,.067))
curtain=empty('04B · 机腹尾段',env)
def rolloff():
    def shape(u,theta,d=0.):
        r=.0327-.00734*smooth((u-.016)/.111)
        return xyz(u,(r+d)*np.sin(theta),(r+d)*np.cos(theta)+.0091*smooth((u-.026)/.097))
    P=shape(np.linspace(-.167,.18,79)[:,None],np.linspace(0,tau,91,endpoint=False)[None,:])
    sh=surface('Curved skin',P,shutmat,env,curtain,True,True)
    plain(sh)
    bank=S.FiberBank(7195,37);g=bank.g
    for u in [-.085,-.062,-.028,.009,.024,.0392,.081]:
        t=np.linspace(-pi,.05,54)
        bank.cable(shape(u,t,.000081),1,.000074,.000009,rimdark,.0)
        bank.cable(shape(u+.00033,t,.000071),1,.000036,.000006,abrasion,.0)
    t=np.linspace(0.,1.,48)
    for k in range(11):
        angle=-3.93+t*g.uniform(5.181,6.849)
        u=g.uniform(-.049,.119)+g.uniform(-.136,.106)*t
        bank.cable(shape(u,angle,.00024+.00072*np.sin(4.51*t+k)**2),g.integers(2,6),g.uniform(.000023,.000097),.000431,abrasion,.00013)
    a=bank.flush('Receding ties',curtain,env);plain(a)
    shine=lamp('Receding · cold rim',(-.061,.026,.051),(.012,-.02,.0),.0012,.116,.018,(.536,.697,.866),.626)
    shine.parent=curtain
    return shine
exitlamp=rolloff()
rim=lamp('Open sky · first kick',(2.,1.1,.48),(0,-2.,-.59),23.,2.15,2.14,(.542,.737,.91),.29)
def frame(f):
    B.bearing(f)
    # In the reference shot a loaded line runs all the way to our wing. The
    # landing of its first local strands precedes the long tension wave.
    s=1.-E(f,153,191)
    item=ease(f,[(150,2.163),(157,1.861),(172,1.097),(181,.56),(191,.0)])
    offset=arr((item,-.074*s,.082*s-.0071*spring(f,152,.192,.971)))
    ang=(.0021*spring(f,162,.181,1.244),.012*spring(f,162,.16,.973),0.)
    cab.shift(offset,ang)
    cab.beacon(f)
    cab.fill.location=wing0
    cab.daylight(.041*s)
    for j,ob in enumerate(cab.stuck):
        level=E(f,160+(j%8),165+(j%8))
        ob.hide_render=level<.02
        ob.data.bevel_factor_end=max(.001,level)
    for tag,ob,j,us in B.strains:
        if tag=='Te':
            ob.hide_render=f<165+(j%4)
            ob.data.bevel_factor_start=(1.-E(f,165+(j%4),171+(j%4)))*.941
    B.strain(f,offset)
    e=E(f,177,191)
    shelf.location=O+offset+arr((-.095-.00427*(f-150)+.83*e,.0,-.029+.032*sin(f*.147)+2.69*e))
    curtain.location=O+offset+arr((.022+.108*E(f,149,158),.139-.0045*E(f,149,157),.0087-.112*E(f,149,158)))
    curtain.rotation_euler=(.071-.023*(f-150),.343-.126*E(f,150,158),.066)
    exitlamp.data.energy=.00197*(1.-E(f,154,159))
    for ob in curtain.children:ob.hide_render=f>159
    lev.default_value=1.31+1.124*E(f,164,177)
    amount.default_value=1.-E(f,170,183)
    plane.hide_render=f>=186
    rim.data.energy=219.*(1.-E(f,171,188))
    x=ease(f,[(150,.611),(156,.29),(165,-.011),(177,-.284),(185,-.159),(192,-.097)])
    z=ease(f,[(150,2.69),(154,-.81),(160,-1.442),(174,-1.41),(181,-1.656),(192,-1.228)])
    roll=ease(f,[(150,.126),(157,-.056),(167,.033),(180,-.019),(192,-.005)])
    phone(f,x,z,1.+.097*(1.-E(f,151,162)),roll,.049*s,22.7-22.421*(1.-E(f,151,158)),27.-21.25*(1.-E(f,152,160)))
    hero.location=O+offset
    sc.view_settings.exposure=baseEv+.541*bump(f,153,168,187)-3.27*(1.-E(f,150,159))
