"""08–09. One unbroken, physical pull through the galleries. Background
perspective, exposed glass stripes and specular reflections change in 3D."""
from lib import *
from airframe import BlueJet
from queen import Arch
import silk as S, vault as H,cabin as C
C.float_aim()
sleep_collection(BEAST,JET,SKY,WING,WEB)
for ob in CAM.objects:
    if ob.type=='LIGHT':off(ob)
ws=world((.321,.436,.613),.102)
sky=H.back((.042,10.84,.104),.526,.628,93.)
jet=BlueJet()
queen=Arch(0 if 'quick' not in args else 1)
r0=np.random.default_rng(1972)
# Relative camera and aperture. The exposure recovers after the close hull.
RANGE=15.47
def shotcam(f):
    d=math.exp(ease(f,[(450,-2.706),(455,-2.532),(461,-1.87),(469,-.876),(478,-.023),(487,.539),(500,.678),(516,.876),(527,1.369),(542,2.155),(557,2.656),(565,math.log(RANGE)),(623,math.log(RANGE))]))
    blend=E(f,454,482);settle=E(f,507,559)
    # The first two frames see only the bead and two living windows.
    center=jet.origin*(1.-blend)+jet.center*blend
    correction=arr((.0011,0.,0.))*(1.-blend)
    target=center+correction+arr((.013*blend,.0,.007*blend+.104*E(f,488,518)))
    target=lerp(target,(.0,.0,1.036),settle)
    D=unit(lerp(jet.R[:,1],arr((-.037,-.0+1.,-.181)),E(f,455,490)))
    D=unit(lerp(D,arr((.0,1.,-.014)),settle))
    eye=target-D*d
    # Modest movement around the trapped wing: no pan once in the lower gallery.
    angle=.008*E(f,450,470)-.044*E(f,472,494)+.036*E(f,506,565)
    fs=ease(f,[(450,1.54),(467,3.5),(493,11.6),(516,13.1),(562,14.),(623,14.)])
    aiming(hero,eye,D,1.,angle,d,fs)
    return d
def key(name,point,aim,energy,w,h,col,gloss=1.,link=None,kind='AREA'):
    light=lamp(name,point,aim,energy,w,h,col,gloss,kind)
    if link:light.light_linking.receiver_collection=link
    return light
qglow=key('Depth · rim',(.93,-3.17,3.97),(0.,-5.984,2.951),33.,1.27,1.01,(.664,.772,.89),.85,queen.c)
fill=key('Depth · glint',(.114,-7.91,3.788),(-.159,-5.69,3.),8.,1.064,.387,(.641,.762,.89),.91,queen.c)
top=key('Depth · glints strip',(1.737,-9.383,2.623),(-.364,-7.37,2.2),12.,1.131,.216,(.881,.931,1.),.94,queen.c)
mandible=key('Depth · inner enamel',(-.466,-5.38,.963),(-1.21,-5.962,1.027),11.,.91,.575,(.531,.731,.941),.71,queen.c)
arm=key('Depth · elbow',(.653,1.21,2.218),(1.895,-.436,1.75),61.,1.131,2.136,(.713,.874,1.),.704,queen.c)
beaconfill=key('Warm cabin rim',(.024,.445,.15),(0.,0.,0.),.296,.283,.361,(.743,.878,1.),.4,jet.c)
# An elliptical break in the overhead skylight reads on the aqueous cornea.
top.data.shape='ELLIPSE';top.data.size_y=.153
fill.data.shape='ELLIPSE';mandible.data.shape='ELLIPSE'
taper=key('High last light',(-.895,.013,1.065),(-.31,-.075,.05),6.1,.34,.164,(.917,.938,1.),.59,jet.c)
clawkey=key('Loaded claw · 逆光',(.857,-.201,1.31),(1.375,-.342,.739),1.82,.526,.344,(.796,.881,.966),.614,queen.c)
hookshade=key('Loaded claw · 过滤轮廓',(1.107,-1.372,1.09),(1.42,-.317,.867),3.76,.239,.427,(.588,.772,.938),.54,queen.c)
def galleries(f):pass
def frame(f):
    grip=queen.set(f)
    jet.set(f,grip)
    dist=shotcam(f)
    loc=queen.eye()
    top.location=loc+arr((2.731-1.794*E(f,555,593),-1.26,.342))
    look(top,loc)
    top.data.energy=.148+13.324*E(f,550,584)-5.26*E(f,584,613)
    fill.data.energy=.243+2.045*E(f,539,570)
    mandible.data.energy=.376+6.86*E(f,540,569)
    qglow.data.energy=9.75+33.046*E(f,533,560)
    sc.view_settings.exposure=.362-.661*(1.-E(f,452,477))
    hookshade.data.energy=.71+4.62*E(f,524,566)
    clawkey.data.energy=.616+3.84*E(f,538,567)
    taper.data.energy=.12+2.36*E(f,472,504)+6.1*E(f,514,552)
    galleries(f)
    if 'diag' in args:
        bpy.context.view_layer.update()
        log('D key',f,'camera d',round(dist,3),'body',to_screen(jet.center),'eye',to_screen(loc),'claw',to_screen(grip))


if 'bare' not in args:
    from gallery import Gallery
    gallery=Gallery()
    def galleries(f):gallery.set(f)


# A geometry audit is evaluated independently of every render and is used
# for the lens response. It reads true anchor positions after evaluation.
samples=[]
def audit(f):
    q=jet;c=queen
    # Actual geometry of 3 bundles; both values from the written curve buffers.
    err=0.
    for line in (q.signal,q.twist,q.core):
        seg=line.o.data.attributes['position'].data
        for l in range(line.n):
            err=max(err,mag(arr(seg[l*line.q].vector)-c.contact),mag(arr(seg[(l+1)*line.q-1].vector)-q.site))
    actualFoot=arr(c.parts[12].matrix_world@V(c.src['J'][0,-1]))
    hookgap=mag(actualFoot-c.contact)
    assert max(err,c.err,hookgap)<.00001
    nose,tail=map(lambda v:to_screen(q.center+q.R@arr(v)),[(-.263,0.,-.0055),(.262,0.,.017)])
    camera=arr(hero.location)
    camlocal=q.R.T@(camera-q.center)
    # Conservative clearance against engine nacelle, station, wing and barrel.
    clearanceN=mag(np.maximum(np.abs(camlocal-arr([-.035,-.079,-.021]))-[.037,.019,.019],0.))
    clearanceB=mag(np.maximum(np.abs(camlocal)-[.265,.0251,.026],0.))
    clearanceW=mag(np.maximum(np.abs(camlocal-arr([.09,-.131,.015]))-[.046,.083,.042],0.))
    data={
      'f':f,'camera':camera.tolist(),'jet_center':q.center.tolist(),'wing_lift':q.flex.lift,
      'wing_load':to_screen(q.site),'claw':to_screen(c.contact),'at_foot':c.contact.tolist(),
      'aircraft_span':[nose[0],tail[0],tail[0]-nose[0]],'silk_pin_error':float(err),
      'tarsus_gap':float(hookgap),'bone_error':float(c.err),
      'clearance':float(min(clearanceN,clearanceB,clearanceW)),
      'beacon':to_screen(q.center+q.R@arr([.0179,0.,.0256])),'flash':q.pulse,
      'eye':to_screen(c.eye())}
    samples.append(data)
    if f==623:
        p=ROOT/'review'/'loads_D.json'
        payload={'count':len(samples),'worst_pin':max(q['silk_pin_error'] for q in samples),
            'worst_joint':max(q['bone_error'] for q in samples),'worst_claw':max(q['tarsus_gap'] for q in samples),
            'min_clearance':min(q['clearance'] for q in samples),
            'stop_error':float(np.max(np.abs(np.diff([q['camera'] for q in samples if q['f']>=565],axis=0)))),
            'width':samples[-1]['aircraft_span'][2],'data':samples}
        log('Anchor proof',{k:v for k,v in payload.items()if k!='data'})
        p.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
