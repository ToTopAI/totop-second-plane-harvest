"""06–07. Rapid pullback, living web, descent along the hull under a split cocoon."""
from lib import *
import shotB as B
import cabin as C, silk as S, vault as H
from walker import Spider,proof
C.float_aim()
sc.frame_set(299)
B.wisps.hide_render=True
cab=C.Cabin()
C.extend(cab)
shot0=sc.view_settings.exposure
rng=np.random.default_rng(99531)
spiders=[]
lamps=[]
W,L,F,K,U=H.palette()
def startspider(title,x,z,d,span,angles,seed,period,quality=2,center=356,speed=1.,bright=.64,webma=None):
    # Anchor the centre of the thorax at the compositional sample time.
    pos=space(x,z,d);ss=span/10.63*d/23.
    m=Spider(title,pos,angles,ss,seed,300,449,period,2.29,quality,True,webma or W,bright,walk=speed)
    m.pos=pos-m.out@m.anim.thorax[m.anim.local(center)]*ss
    m.place(m.pos,m.out,ss)
    spiders.append(m)
    return m
def swarm():
    # Left and right walkers have opposite preferred directions. One limb travels
    # below the leading edge, but the field behind the other is kept open.
    a=startspider('01 · 翼尖下方',-3.717,-8.481,10.16,9.168,(.234,-.087,.713),130,53,0,358,.938,.779,W)
    b=startspider('02 · 右岸',6.017,-6.276,14.87,7.08,(.333,-.109,-.879),872,56,0,365,.896,.934,W)
    c=startspider('03 · 斜越亮口',1.397,-6.634,26.95,4.141,(.128,.056,.577),537,63,1,359,.942,.75)
    d=startspider('04 · 崖底',3.513,-11.765,21.31,4.32,(.25,-.183,-.743),3204,77,1,384,.886,.631)
    e=startspider('05 · 冠丝',4.51,-.957,31.22,3.17,(.211,.167,-.921),744,59,1,346,.862,.62)
    # Farther animals are placed in staggered rows clipped by the banks and
    # glimpsed through the centre rift.
    info=[(-2.69,-4.7,26.65,3.33,.66),(3.69,-4.17,34.95,2.214,-1.054),(-.63,-9.02,29.61,2.921,1.03),
        (1.977,-8.246,34.58,1.875,-.65),(5.311,-10.162,28.41,3.73,-.787),(.605,-12.934,32.12,2.43,.52),
        (3.911,-14.34,28.5,2.84,-.391),(-3.185,-13.352,25.86,3.16,.972),(5.75,-17.61,26.9,3.43,-.881),
        (-1.356,-16.184,28.21,2.11,1.183),(1.492,-15.283,38.371,1.55,-1.011),(-3.415,-19.176,30.61,3.117,.24)]
    for j,(x,z,d,span,yaw)in enumerate(info):
        a=startspider('后壁 · %02d'%j,x,z,d,span,(rng.uniform(.12,.43),rng.uniform(-.33,.365),yaw),7227+j,rng.uniform(51,83),2,367,rng.uniform(.74,1.),.404)
        for n in range(2):
            # Smaller silhouettes at the limit of the depth, with varied yaw.
            px,pz=[(-6.44+rng.uniform(-1.,12.83),rng.uniform(-22.4,-16.83)),(rng.uniform(-2.747,6.62),rng.uniform(-18.94,-4.05))][n]
            depth=rng.uniform(34.42,40.19)
            a.copy('洞壁 · 远支点',space(px,pz,depth),(rng.uniform(.079,.541),rng.uniform(-.3,.3),rng.uniform(-1.27,1.1)),depth/23*rng.uniform(.079,.151))
    proof(spiders,'C')
def lights():
    global lower,blend
    lower=H.back((1.17,17.94,-15.63),1.61,.634,96.)
    # Feather the lower bank into the original upper sky at optical depth,
    # preserving the exact 299→300 match.
    ma=getmat(lower);t=ma.node_tree;out=shader(ma,'OUTPUT_MATERIAL');em=shader(ma,'EMISSION')
    ge=n(t,'ShaderNodeNewGeometry',2012,-1547);sep=n(t,'ShaderNodeSeparateXYZ',2280,-1547);lin(t,ge,'Position',sep,'Vector')
    mr=n(t,'ShaderNodeMapRange',2570,-1561);lin(t,sep,'Z',mr,0)
    mr.inputs[1].default_value=-4.67;mr.inputs[2].default_value=-12.13
    tr=n(t,'ShaderNodeBsdfTransparent',2720,-370);mix=n(t,'ShaderNodeMixShader',2970,156)
    lin(t,mr,0,mix,0);lin(t,tr,0,mix,1);lin(t,em,0,mix,2);lin(t,mix,0,out,0)
    # Receding cool rim light with diffuse haze. Illumination progressively
    # opens into the wide view. The original face lighting remains unaltered.
    def add(name,p,q,e,w,h,tone,kind='AREA',link=None):
        a=lamp(name,p,q,e,w,h,tone,.752,kind)
        if link:a.light_linking.receiver_collection=link
        lamps.append((a,e))
    add('Cool break · front left',(.72,-11.76,-1.996),(-1.91,-13.84,-3.519),254.,1.61,1.08,(.635,.806,1.))
    add('Blue edge · right',(.526,-7.12,-2.53),(3.916,-8.44,-4.4),516.,1.12,2.474,(.692,.847,1.))
    add('Middle cave',(.712,8.63,-4.021),(1.23,2.77,-8.322),412.,4.47,2.26,(.647,.789,.942))
    add('Silk bounce',(.52,-18.,-5.642),(1.09,-11.,-4.2),121.,4.312,1.32,(.639,.814,.953))
    add('Bottom break',(4.175,13.18,-13.74),(1.96,6.34,-15.73),773.,3.753,3.2,(.613,.77,.923))
    add('Abyss rim',(.632,4.11,-14.164),(1.016,-5.4,-11.46),251.,3.21,3.53,(.685,.859,.978))
    add('Shaded floor',(-6.131,-6.13,-11.7),(-1,-1,-10.46),228.,1.075,3.33,(.394,.589,.821))
    # Soft distance cueing outside the close-up's original scattering domain.
    if 'dry' not in args:H.fog((-16.,-1.741,-39.),(16.,15.66,-4.941),.011,(.63,.718,.782),.28)
def web():
    g=np.random.default_rng(87273)
    f=S.FiberBank(83829,34)
    edges=[]
    # Narrow passages in front of and behind the walkers. Every end is led
    # into the nest or frays; the structure is gravity-biased, never a flat grid.
    for j,(z,height,d,wid)in enumerate([(-4.09,1.48,26.,.82),(-6.73,1.014,27.91,1.19),(-9.27,2.123,31.,.83),(-10.7,1.7,20.4,1.04),(-12.215,2.61,24.65,.86),(-14.1,2.03,25.12,.94),(-16.62,2.04,28.124,.77),(-19.72,2.7,21.281,1.12),(-22.391,2.78,23.92,1.313)]):
        x=g.uniform(-.211,2.421)
        a=[(-12.,z+3.141),(-4.09,z+height*.41),(x-2,z-.07),(x,z-height*.46),(x+3.01,z-.124),(6.378,z+height*.423),(11.48,z+2.41)]
        a=arr([space(ri,zi,d+g.uniform(-2.1,2.31))for ri,zi in a])
        a+=g.normal(0,.212,a.shape)
        edge=H.arcs(f,a,38+j,7,.61,.65 if j%2 else 1.04,wid*d/23.,1.06)
        if j:H.tracery(f,edges[-1],edge,729+j)
        edges.append(edge)
    for sign in (-1,1):
        for j in range(14):
            d=g.uniform(9.815,32.6);x=1.92+sign*g.uniform(3.57,7.19)
            z=g.uniform(-14.3,.292)
            points=[(x+sign*5.75,z+8.17),(x+.45*sign,z+4.78),(x,z+.636),(x-.73*sign,z-4.3),(x+sign*3.64,z-9.824),(x+sign*5.67,z-21.43)]
            p=arr([space(px,pz,d+g.uniform(-1.819,1.06))for px,pz in points])
            H.arcs(f,p,3725+j,4,.48,.67 if j%4 else 1.03,g.uniform(.29,.864)*d/23,.697)
    for s in spiders[:5]:
        for p in s.world(s.dock.static)[::2]:
            sign=1 if p[0]>s.pos[0] else -1.
            q=p+np.array([sign*g.uniform(2.3,7.5),g.uniform(-1.021,4.785),g.uniform(-2.1,4.924)])
            f.cable(S.roots(p,q,.371),7,.00219,.059,W,.109)
    ob=f.flush('Drapery · 重力丝',None)
    ob.visible_shadow=False
def view(f):
    r=ease(f,[(299,2.515),(303,2.285),(312,1.015),(320,.808),(332,.603),(350,.542),(366,.536),(391,.569),(402,.711),(417,.747),(434,.789),(449,.83)])
    x=ease(f,[(299,.058),(303,.322),(311,.041),(321,.825),(336,1.14),(351,1.226),(372,1.37),(390,1.409),(404,1.424),(420,.865),(433,.141),(449,.298)])
    z=ease(f,[(299,-1.113),(303,-1.403),(307,-1.357),(321,-2.812),(337,-4.534),(351,-5.373),(373,-6.3),(391,-8.163),(406,-10.666),(426,-13.82),(436,-13.604),(449,-13.956)])
    roll=ease(f,[(299,.025),(307,.082),(318,-.042),(335,-.017),(359,.026),(388,.012),(404,-.053),(426,.014),(449,-.036)])
    strength=.015+.063*E(f,301,308)-.024*E(f,319,330)+.015*E(f,375,388)
    x+=.081*spring(f,303,.159,.858)
    z+=.219*spring(f,300,.18,.911)+.123*spring(f,379,.107,.647)
    focus=math.exp(ease(f,[(299,3.122),(324,3.044),(353,2.638),(382,2.492),(398,.931),(404,-.593),(420,-.646),(434,-.688),(441,-2.543),(449,-2.646)]))
    fs=ease(f,[(299,6.91),(310,15.),(328,18.),(382,13.),(406,8.),(432,7.),(442,1.17),(449,1.24)])
    focus=focus*(1.-E(f,438,441))+E(f,438,441)*.08578*r
    u0=E(f,320,353)*(1.-E(f,382,402))
    focus=lerp(focus,19.26,u0)
    fs+=5.*u0
    if 'newstance' in args:
        p=E(f,387,404)*(1.-E(f,434,441))
        focus=lerp(focus,ease(f,[(385,2.19),(400,1.419),(410,1.254),(423,1.14),(440,1.091)]),p)
        fs+=2.7*p+5.25*E(f,435,442)
    phone(f,x,z,r,roll,strength,focus,fs)
    # The aircraft tips starboard as the camera tries to stay level.
    bank=ease(f,[(299,0.),(309,-.016),(322,-.105),(339,-.227),(362,-.302),(383,-.359),(399,-.419),(426,-.594),(449,-.638)])
    ang=(bank+.006*spring(f,306,.114,.936),.031*E(f,316,375),-.046*E(f,309,391))
    R=rot(ang)
    h=cab.hub-O
    cab.shift(angle=ang,drop=R@h-h)
    # Move closer to the pressure window when going to the ultra-wide lens.
    fR=rot((math.atan2(z,22.77),0.,-math.atan2(x,22.77)))
    depth=min(r,1.)
    cab.rim.rotation_euler=Matrix(fR).to_euler()
    cab.rim.location=O-fR@O+fR@arr((-.00046,.085*(depth-1.),0.))
    cab.beacon(f)
    return (x,z,r)
def lashing(f):
    # The distal knot stays on the original right-front claw. Wing flex is
    # carried back to the same web as lateral motion and a decaying wave.
    for tag,ob,j,nodes in B.strains:
        if tag!='Te':continue
        pts=ob.data.splines[0].points
        p=arr(pts[0].co[:3])
        d=cab.anchor(p)-p
        for i,u in enumerate(nodes):
            v=u/(.012+.988*u)
            w=.029*sin(f*.247-4.*v)*sin(pi*v)*(.012+.988*u)
            pts[i].co=(*(arr(pts[i].co[:3])+d*(1.-u)+arr((0,0,w))),1.)
swarm();lights();web()
cold=lamp('反射 · 暴风前缘',(-1.397,-6.679,1.174),(.327,-2.48,-1.239),0.,2.385,.913,(.74,.84,1.),.721)
cold.light_linking.receiver_collection=BEAST
fadein=[]
if args.get('region')=='top' and 'oldbrace' not in args:
    seen=set()
    for ob0 in list(sc.objects):
        if ob0.type!='CURVES' or ob0.data.name in seen or not ob0.name.startswith(('Drapery ·','接足与幅丝 ·')):continue
        a0=ob0.data.attributes['radius'].data
        ri=np.empty(len(a0),'f');a0.foreach_get('value',ri)
        fadein.append((ob0,a0,ri));seen.add(ob0.data.name)
def fine_filaments(f):
    # They become visible from the backing shadow as the focus pulls
    # through the foreground lashing. The feet never lose their connections.
    for a,v,r in fadein:
        v.foreach_set('value',r*(.009+.991*E(f,299.6,307.)))
        a.data.update_tag()
def additional(f,pose):pass
def frame(f):
    pose=view(f)
    B.bearing(f)
    fine_filaments(f)
    lashing(f)
    for sp in spiders:sp.set(f)
    for lamp,lum in lamps:lamp.data.energy=lum*E(f,303,325)
    cold.data.energy=37.15*E(f,312,342)*(1.-.329*E(f,373,396))
    sc.view_settings.exposure=shot0+.042*E(f,311,367)
    additional(f,pose)


import cocoon as CP
field=CP.Colony(13731)
for j in range(11):
    g=field.g;z=-12.07-1.029*j+g.uniform(-.42,.38)
    for sg in (-1,1):
        d=g.uniform(13.2,31.17)
        x=g.uniform(.31,2.369) if sg<0 else g.uniform(1.833,3.313)
        a=[(x+sg*8.76,z+3.),(x+sg*4.77,z+1.33),(x+sg*2.635,z+.541),(x+sg*.41,z)]
        curve=[space(px,pz,d+g.uniform(-1.31,2.311))for px,pz in a]
        field.bank(curve,int(g.integers(7,15)),g.uniform(.933,1.616),.416,j*1.718,.51 if j%3==0 else .0,j<7)
field.build()
if 'newstance' in args:
    from hung import Prison
    captive=Prison()
else:captive=CP.CaptiveJet()
def additional(f,pose):
    field.motion(f,363)
    captive.motion(f)


from mist import Smear
mulberry=Smear(cab.rim)
visible_area=additional
def additional(f,pose):
    visible_area(f,pose)
    mulberry.motion(f)
    if 'diag' in args:
        log('F',f,'focus',ff.dof.focus_distance,'plane',list(captive.group.location))
