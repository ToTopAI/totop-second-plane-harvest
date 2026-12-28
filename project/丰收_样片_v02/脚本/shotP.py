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
# Opening in the rear web. Foreground is kept clear. The operator follows
# the running thread from the newly struck wing to its active forefoot.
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
g=np.random.default_rng(3512)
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
    curtain.location=O+offset+arr((.022+.108*E(f,149,158),.139-.0045*E(f,149,157),.0087-.112*E(f,149,158)))
    curtain.rotation_euler=(.071-.023*(f-150),.343-.126*E(f,150,158),.066)
    exitlamp.data.energy=.00197*(1.-E(f,154,159))
    for ob in curtain.children:ob.hide_render=f>159
    lev.default_value=1.31+1.124*E(f,164,177)
    amount.default_value=1.-E(f,170,183)
    plane.hide_render=f>=186
    rim.data.energy=219.*(1.-E(f,171,188))
    x=ease(f,[(150,.611),(155,-.641),(161,-1.422),(166,-1.30),(175,-.48),(184,.017),(192,-.097)])
    x+=.167*spring(f,163,.148,.793)
    z=ease(f,[(150,2.69),(154,-3.43),(159,-6.38),(164,-6.429),(171,-5.397),(179,-2.36),(185,-1.04),(192,-1.228)])
    z+=-.278*spring(f,162,.198,1.079)+.061*spring(f,184,.287,1.161)
    roll=ease(f,[(150,.126),(157,-.056),(167,.033),(180,-.019),(192,-.005)])
    focus=math.exp(ease(f,[(150,-2.03),(156,-1.785),(163,-1.64),(167,-1.31),(173,.8),(179,3.028),(192,3.123)]))
    phone(f,x,z,1.+.117*(1.-E(f,164,179)),roll,.043*s,focus,26.99-23.24*(1.-E(f,167,182)))
    hero.location=O+offset
    sc.view_settings.exposure=baseEv+.541*bump(f,153,168,187)-3.27*(1.-E(f,150,159))
