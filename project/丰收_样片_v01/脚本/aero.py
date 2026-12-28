"""Twinjet with an independent outboard wing flex zone, cabin mouldings and fan blades.
Nose points to -X; the exposed passenger side is -Y. Dimensions match the red reference."""
from lib import *
import silk as S
Jmat=rot((.315,-.368,.771))
jet0=arr((-.155,-1.565,-2.338))
jetroot=obj('JET   /   Red tail')
white=paint('Weather white · enamel',(.586,.63,.693),.336,1.49,.203,305.,.056,.153,.18)
snow=paint('White · sunlit wing',(.621,.66,.685),.32,1.45,.29,610.,.043,.22,.16)
steel=paint('Nickel · inlet lip',(.476,.526,.577),.247,1.46,.76,421.,.045,.176,.18)
matte=paint('Titanium · gunmetal',(.156,.178,.214),.338,1.45,.54,523.,.093,.41,.08)
rivet=paint('Panel gaps · smoked',(.076,.087,.113),.439,1.35,.351)
belly=paint('Belly · N6',(.236,.268,.324),.421,1.48,.16,527.,.05,.19,.06)
dark=paint('Rubber · gaskets',(.013,.014,.016),.57,1.43)
glass=paint('Double glazing · black',(.0035,.007,.012),.198,1.537,.293,480.,.019,.49,.23)
acrylic=paint('Pane · windshield',(.006,.018,.031),.152,1.53,.397,427.,.066,.51,.63)
blue=paint('Stabilizer · indigo',(.016,.055,.163),.295,1.51,.18,323.,.041,.19,.27,emission=(.0032,.007,.025))
red=material('Vertical stabilizer   /')
intake=paint('Inlet · carbon',(.022,.028,.036),.387,1.49,.18,710.,.074,.34,.11)
inset=paint('Inlet · blade',(.078,.091,.109),.286,1.55,.571,524.,.094,.225,.078)
flash=emit('白色端灯',(.829,.954,1.),2.66)
warm=paint('Occupied · cabin blind',(.185,.126,.073),.41,1.48,.116,685.,.131,.431,.321,emission=(.664,.367,.183))
def sphere(label,o,r,m,c,p,az=20,mer=13):
    return surface(label,ellgrid(o,r,az,mer),m,c,p)
def profile_x(name,path,ctr,m,c,p,ns=54,fill=False,flip=False):
    v=arr(path);th=np.linspace(0.,tau,ns,endpoint=False)[None,:]
    P=xyz(v[:,0,None],v[:,1,None]*np.cos(th),v[:,1,None]*np.sin(th))
    return surface(name,P+arr(ctr),m,c,p,fill,flip)
def turbofan(name,par,c,center,scale=1.,detail=1,painted=white):
    E=empty(name,c,par,center);E.scale=(scale,)*3
    profile=lambda name,v,m,back=False:profile_x(name,v,(0,0,0),m,c,E,116 if detail else 40,False,back)
    profile('Barrel',[(.004,.0178),(.006,.01806),(.010,.01841),(.018,.01848),(.025,.0183),(.036,.01736),(.048,.0155),(.0495,.015)],painted)
    profile('Rolled nacelle lip',[(.005,.01453),(.003,.01466),(.0015,.01494),(.00047,.01551),(.00001,.016145),(.00011,.01637),(.00036,.01674),(.00087,.01711),(.0018,.017416),(.004,.01783),(.0043,.01793)],steel)
    profile('Liner',[(.003,.01476),(.006,.01444),(.012,.01452),(.0216,.01445),(.022,.00001)],intake,True)
    profile('Nozzle',[(.047,.01546),(.049,.01537),(.05,.0144),(.0502,.0107),(.056,.00981),(.057,.0086),(.056,.0009)],matte)
    profile('Exhaust',[(.056,.00902),(.0562,.00896),(.0564,.00524),(.061,.00445),(.067,.00002)],intake)
    profile('Spinner',[(.0057,.00015),(.0062,.00117),(.0077,.00217),(.011,.00324),(.015,.00363),(.0186,.00387)],matte if detail else intake)
    if detail:
        profile('Inlet · seam',[(.0068,.01441),(.0071,.01441)],rivet,True)
        profile('Cowling · band',[(.0179,.01856),(.0182,.01856)],matte)
        profile('Cowling · panel',[(.034,.01762),(.03423,.01762)],matte)
        for jj in range(24):
            u,t=np.meshgrid(np.linspace(0,1,7),np.linspace(0,1,19))
            a=jj/24.*tau+.457*t-.203*t*t+u*(.286+.07*t)-.08*np.sin(t*5)
            r=.00319+.01131*t
            x=.0117+.0048*u+.0031*np.sin(t*2.46)+.000619*np.sin(u*pi)
            P=xyz(x,r*np.cos(a),r*np.sin(a))
            loft('Blisk',P,inset,c,E,True)
            loft('Polished blade edge',P[:,:2]+arr([-.00006,0,0]),steel,c,E)
        t=np.linspace(0,1,53);a=1.1+tau*t;r=.00017+.00245*t
        line=xyz(.00562+.00351*t*t,r*np.cos(a),r*np.sin(a))
        strands('Spiral',line[None],.000107,snow,c,E)
    return E
def wing_surface(sign,dihedral=0.):
    U=np.array([0,.097,.263,.491,.747,.919,1.,1.021,1.034])
    X=np.array([-.072,-.055,-.026,.014,.047,.075,.094,.104,.113])
    W=np.array([.137,.119,.091,.067,.048,.030,.021,.014,.008])
    Z=np.array([-.008,-.007,-.006,-.001,.006,.014,.017,.024,.038])
    Y=np.array([0.,.023,.057,.103,.154,.191,.204,.209,.211])
    R=np.array([.0067,.0062,.0051,.0041,.00306,.00225,.0016,.00123,.0009])
    def pos(a,b,upper=True,lift=0):
        s=np.interp(a,U,W)
        x=np.interp(a,U,X)+s*b
        y=sign*(np.interp(a,U,Y))
        z=np.interp(a,U,Z)+dihedral*a
        al=np.interp(a,U,R)
        profile=.31*np.sin(b*pi)+(.177+(.741*(1.-b)+.292)*np.sqrt(np.maximum(0,1.-((b-.46)/.54)**2)))*(1 if upper else -.93)
        z=z+profile*al+lift
        return xyz(x,y,z)
    return pos
def make_wing(label,c,p,sign,color,marker,dihedral=.0,detail=True):
    # Piecewise swept, cambered wing with a flexible outer half.
    root=empty(label,c,p)
    pos=wing_surface(sign,dihedral)
    U=np.array([0,.097,.263,.491,.747,.919,1.,1.021,1.034])
    a=np.unique(np.r_[U,np.linspace(0,1.034,58)])
    b=np.linspace(0,1,28);v,z=np.meshgrid(a,np.r_[b,b[::-1]])
    P=pos(v,z);P[len(b):]=pos(v[len(b):],z[len(b):],False)
    surface('Wing section',P.transpose((1,0,2)),snow,c,root,True,sign<0)
    aa,bb=np.meshgrid(a,np.array([0.,.033,.069]));p0=pos(aa,bb,True,.000065)
    loft('Leading edge · nickel',p0,steel,c,root,sign<0)
    a0,b0=np.meshgrid(np.linspace(1.012,1.034,15),np.linspace(0,1,16))
    loft('Winglet decal',pos(a0,b0,True,.00005),color,c,root)
    loft('Winglet inner',pos(a0,b0,False,-.00005),color,c,root)
    if detail:
        lines=[]
        for b in (.141,.601,.717,.876,.963):lines.append(pos(np.linspace(.12,.989,37),b,True,.000058))
        for a in [.16,.233,.316,.393,.525,.633,.712,.799,.867,.909,.962]:lines.append(pos(a,np.linspace(.12 if a<.2 else .57,.99,37),True,.000102))
        strands('Spoiler and slat breaks',arr(lines),.000123,rivet,c,root)
        for a in [.25,.49,.72,.87]:
            x=pos(a,.84,False,-.00119)
            sphere('Flap track fairing',x,(.01821*(1-a*.552),.00196,.00227),white,c,root)
    sphere('Nav',pos(1.,.0),(.00164,.00123,.00121),marker,c,root)
    return root
def curve2d(a,b,n,shape=3.22):
    v=np.linspace(0,tau,n+1)
    def f(t):return np.sign(t)*np.abs(t)**(2./shape)
    return a*f(np.sin(v)),b*f(np.cos(v))
# fuselage external dimensions
CX=arr([-.263,-.2618,-.259,-.253,-.247,-.239,-.23,-.221,-.205,-.191,-.15,-.12,-.01,.113,.153,.178,.207,.236,.255,.262,.264])
CZ=arr([-.0055,-.0053,-.00475,-.0038,-.00335,-.00217,-.00112,0,0,0,0,0,0,.00016,.00241,.004,.0078,.0122,.015,.016,.0161])
CR=arr([.0001,.0042,.00847,.01263,.01569,.0192,.0219,.02352,.02426,.0246,.0248,.02487,.02487,.02479,.0228,.01991,.014991,.00951,.0051,.00243,.00011])
def panel(x,a,extra=0.):
    r=np.interp(x,CX,CR)+extra
    z=np.interp(x,CX,CZ)
    return xyz(x,r*np.sin(a),z+r*1.009*np.cos(a))

def occupied(g,ob,x0,z,idx):
    # Frosted double glazing. Illumination falls off into the recess. The
    # shade, the seat shells and the ceiling cove sit under a specular varnish.
    mat=paint('Double glazing · condensate',(.029,.033,.041),.202,1.463,.114,5263.,.053,.374,.671,emission=(.91,.43,.17))
    tree=mat.node_tree
    src=n(tree,'ShaderNodeAttribute',-232,583);src.attribute_name='Cove'
    lin(tree,src,'Color',shader(mat,'BSDF_PRINCIPLED'),'Emission Color')
    x,v=curve2d(1.,1.,80,2.701)
    r=np.linspace(.0001,.999,54)[:,None]
    x=x[:-1][None,:]*r;v=v[:-1][None,:]*r
    P=panel(x0+x*.002039,-z+v*.002627/.0248,.000287+.000053*(1.-r*r))
    q=surface('Cabin · lit recess',P,mat,g,ob,False,False)
    top=.51 if idx==12 else .402
    def seat(xc,h):
        return smooth((v-h+.138*((x-xc)/.56)**6+.104)/.227)
    f=seat((.048 if idx%2 else -.193),-.114 if idx%2 else -.233)*seat(.874,-.193)
    shade=1.-.27*smooth((v-top)/.116)
    rim=(.126+.874*(1.-smooth((r-.635)/.352)))
    t=(.041+(.727+.325*v-.064*x)*f)*shade
    t+=.231*np.exp(-((v+.698-.074*x)/.092)**2)
    t+=1.598*np.exp(-((v-top+.036*x)/.071)**2)
    t+=.049*np.exp(-((r-.871)/.049)**2)
    e=arr([.979,.467,.152]) if idx%2==0 else arr([.678,.293,.11])
    rgb=(t*rim)[:,:,None]*e+arr([.021,.018,.012])
    rgba=np.concatenate([rgb,np.ones_like(rgb[:,:,:1])],2).astype('f')
    col=q.data.color_attributes.new(name='Cove',type='FLOAT_COLOR',domain='POINT')
    col.data.foreach_set('color',rgba.ravel())
    for rad,ma,R in [(1.049,steel,.000041),(.927,matte,.000076),(.854,dark,.000061)]:
        u,w=curve2d(.00223*rad,.002879*rad,52,2.68)
        strands('Recess seal',panel(x0+u,-z+w/.0248,.000353)[None],R,ma,g,ob)
    for d in [-.00314,.00314]:
        for h in np.linspace(.969,1.98,35):
            p=panel(x0+d,-h,.000039)
            sphere('Skin · rivet',p,(.000054,.000031,.000057),matte,g,ob,7,5)

def plane(label,c,parent=None,tail=blue,detail=1,cabin=True):
    g=group(label+' · 客舱与引擎',c)
    ob=empty(label,g,parent)
    x=np.unique(np.r_[CX,np.linspace(-.263,.264,154)])
    t=np.linspace(0,tau,106,endpoint=False)
    P=panel(x[:,None],t[None,:])
    surface('Pressure hull',P,white,g,ob,True,True)
    def patch(name,ma,x0,x1,a0,a1,h=.00011,steps=21):
        A,B=np.meshgrid(np.linspace(x0,x1,steps),np.linspace(a0,a1,12))
        loft(name,panel(A,B,h),ma,g,ob)
    patch('Belly',belly,-.226,.201,2.163,4.12,.000124,174)
    beacon=emit(label+' · anti-collision',(1.,.014,.002),3.)
    bulb=shader(beacon,'EMISSION').inputs[1]
    def fairing(name,pts,m,offset):
        top=arr(pts)+arr(offset);bot=arr(pts)-arr(offset)
        k=len(top)
        faces=[list(range(k)),list(range(k,k*2))[::-1]]+[[i,k+i,k+(i+1)%k,(i+1)%k] for i in range(k)]
        p=mesh(name,np.r_[top,bot],faces,m,g,ob,False)
        bev=p.modifiers.new('Bead','BEVEL');bev.width=.000434;bev.segments=3
        return p
    windows=np.r_[np.linspace(-.184,-.163,4),np.linspace(-.145,-.032,16),np.linspace(-.016,.128,20)]
    lightids=[12,13]
    # Window axes are aligned with the same patch used in the exterior match cut.
    for s in [-1,1]:
        patch('Cheat line',tail,-.206,.193,1.823*s,1.846*s,.000159,134)
        patch('Cheat line · pin',matte,-.206,.193,1.856*s,1.865*s,.000169,134)
        rims=[];rr=[];labels=[]
        z=1.454
        for ii,x0 in enumerate(windows):
            dx,dz=curve2d(.00223,.002879,26,2.704)
            # Belts and double glazing follow actual barrel curvature.
            q=panel(x0+dx,s*(z+dz/.0248),.000246)
            rims+=[q,panel(x0+dx*.858,s*(z+dz*.858/.0248),.000179)]
            labels.append((ii,x0,q))
            rr+=[.000287,.000149]
        strands('Round mouldings',arr(rims[::2]),.000255,steel,g,ob)
        strands('Rubber gasket',arr(rims[1::2]),.000195,dark,g,ob)
        # Shared mesh with true curved faces and a different emission only in two windows.
        pv=[];pf=[];ix=[]
        for i,x0,q in labels:
            k=len(pv)
            pv.extend(q[:-1]);pv.append(panel(x0,z*s,.000218))
            pf.extend([[k+l,k+(l+1)%26,k+26]for l in range(26)])
            ix.extend([int(i in lightids and s<0 and cabin and shot!="D")]*26)
            if i in lightids and s<0 and cabin:
                if shot=="D":
                    occupied(g,ob,x0,z,i);continue
                dx,da=curve2d(.001879,.00252,32,2.68)
                shade=panel(x0+dx,s*(z+da/.0248),.000278)
                strands('Cabin trim',shade[None],.000071,snow,g,ob)
                patch('Shade · edge',matte,x0-.00179,x0+.00179,(z-.046)*s,(z-.041)*s,.000316)
                patch('Glazing · skyline',acrylic,x0-.00171,x0+.00171,(z+.034)*s,(z+.041)*s,.000297)
        m=mesh('Window glass',pv,pf,glass,g,ob)
        m.data.materials.append(warm);m.data.polygons.foreach_set('material_index',np.asarray(ix,dtype='i'))
        if detail:
            doors=[]
            for at in [-.197,-.15395,-.024,.137]:
                xx,az=curve2d(.00474,.01044,40,6.)
                doors.append(panel(at+xx,s*(1.526+az/.0247),.000192))
                patch('Door latch',steel,at-.0021,at+.0021,s*1.653,s*1.693,.000228)
                patch('Door handle',rivet,at-.0012,at+.0012,s*1.661,s*1.679,.000283)
            strands('Passenger exits',np.array(doors),.000148,rivet,g,ob)
            bands=[panel(x,np.linspace(0,3.12,41)*s,.000029) for x in [-.246,-.212,-.205,-.157,-.131,-.109,-.082,-.052,-.029,.022,.056,.083,.122,.163,.196,.215]]
            strands('Frame seams',arr(bands),.000042,matte,g,ob)
        # Four slanted flight-deck panes on each side
        for j,(x0,x1,a0,a1) in enumerate([(-.247,-.242,.049,.605),(-.242,-.235,.631,.964),(-.234,-.227,.971,1.165),(-.226,-.219,1.18,1.278)]):
            A,B=np.meshgrid(np.linspace(0,1,9),np.linspace(0,1,13))
            az=a0+(a1-a0)*B
            xx=x0+(x1-x0)*B+A*(.0075-.00117*j)
            # upper edge rakes back; the outer two panels rise toward the rear
            xx+=.00231*np.sin(B*.83)*(.3-.17*A)
            az=az+.039*A*np.cos(j*.4)
            wind=panel(xx,s*az,.000383)
            loft('Forward glazing',wind,acrylic,g,ob)
            rim=np.concatenate([wind[:,0],wind[-1,1:],wind[-2::-1,-1],wind[0,-2::-1]])
            strands('Glazing · tungsten',rim[None],.000193,steel,g,ob)
        # tailplane and pylon
        fairing('Horizontal stabilizer',[(.162,.0,.008),(.236,.079*s,.0155),(.256,.079*s,.0158),(.223,.0,.0105)],white,(0,0,.001369))
        fairing('Pylon',[(-.058,.079*s,-.012),(-.047,.079*s,.002),(.019,.079*s,-.0009),(.011,.079*s,-.009)],steel,(0,.0028,0))
        turbofan('Engine',ob,g,(-.068,.079*s,-.021),1.,detail,snow)
        if s<0:tip=make_wing('Outer starboard',g,ob,s,tail,beacon,detail=detail)
        else:make_wing('Outer port',g,ob,s,tail,flash,detail=detail)
    fairing('Blue stabilizer',[(.119,0,.021),(.161,0,.032),(.218,0,.098),(.244,0,.098),(.241,0,.0169),(.186,0,.018)],tail,(0,.00172,0))
    fairing('Tail stripe',[(.206,0,.082),(.22,0,.091),(.243,0,.09),(.243,0,.086),(.22,0,.088)],white,(0,.001802,0))
    sphere('Fuselage light',(.0179,0,.0256),(.00206,.00168,.00133),beacon,g,ob)
    sphere('Tail tip',(.239,0,.0981),(.0037,.00127,.00071),steel,g,ob)
    sphere('Radar',(.092,0,.02463),(.0109,.00417,.00198),white,g,ob)
    for x in (-.059,.12):
        fairing('VHF mast',[(x,0,.0231),(x+.0021,0,.02847),(x+.00321,0,.02847),(x+.00321,0,.024)],white,(0,.000245,0))
    return ob,tip,bulb,panel(windows[12],-1.454,.00017)
# Merge the reference geometry for smaller background aircraft. No detail replacement close up.
def fleet():
    verts=[];faces=[];mats=[];ix=[]
    for o in JET.objects:
        if o.type!='MESH':continue
        d=o.data;v=np.empty(len(d.vertices)*3,np.float32);d.vertices.foreach_get('co',v)
        p=(v.reshape((-1,3))-jet0)@Jmat;v0=len(verts)
        verts.extend(p.tolist())
        m=d.materials[0]
        if m not in mats:mats.append(m)
        for pl in d.polygons:
            faces.append([int(j+v0)for j in pl.vertices]);ix.append(mats.index(m))
    ob=mesh('Fleet master',verts,faces,None,env)
    for m in mats:ob.data.materials.append(m)
    ob.data.polygons.foreach_set('material_index',np.array(ix,'i'));off(ob)
    return ob.data
def fleetcopy(label,model,c,parent,loc,angles,scale=1):
    ob=addob(bpy.data.objects.new(label,model),c,parent)
    locrot(ob,loc,rot(angles),scale)
    return ob
