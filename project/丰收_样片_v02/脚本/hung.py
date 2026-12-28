"""An intact narrowbody captured between two galleries of the web.
Winding families conform to an airframe, an exposed nacelle, and the swept
wings. Loose shed fibres are frayed away at breaks in the membrane. No cards.
"""
from lib import *
import silk as S, aero as A
from suspension import path
def mottled(name,color,alt,density,grain=163.,opacity=.81):
    m=paint(name,color,.61,1.42,.03,grain,.427,.417,.06,emission=tuple(arr(color)*.038))
    t=m.node_tree;bs=shader(m)
    mat_out=shader(m,'OUTPUT_MATERIAL')
    uv=n(t,'ShaderNodeTexCoord',-1230,-433)
    noise=n(t,'ShaderNodeTexNoise',-981,-433)
    noise.inputs['Scale'].default_value=density;noise.inputs['Detail'].default_value=4.1
    noise.inputs['Roughness'].default_value=.612;noise.inputs['Distortion'].default_value=.147
    lin(t,uv,'Object',noise,'Vector')
    dr=n(t,'ShaderNodeMapRange',-723,-473)
    dr.inputs[1].default_value=.34;dr.inputs[2].default_value=.657
    dr.inputs[3].default_value=0.;dr.inputs[4].default_value=opacity
    lin(t,noise,'Fac',dr,0)
    old=bs.inputs['Base Color']
    col=n(t,'ShaderNodeMixRGB',-293,-526)
    col.inputs[1].default_value=(*color,1);col.inputs[2].default_value=(*alt,1)
    lin(t,dr,0,col,0);lin(t,col,0,bs,'Base Color')
    tr=n(t,'ShaderNodeBsdfTransparent',147,-674);mix=n(t,'ShaderNodeMixShader',632,-292)
    lin(t,dr,0,mix,0);lin(t,tr,0,mix,1);lin(t,bs,0,mix,2);lin(t,mix,0,mat_out,'Surface')
    return m
class Prison:
    def __init__(self):
        self.c=group('07 · 吊在云穴里的客机',models);self.g=g=np.random.default_rng(329172)
        self.group=empty('束缚 · 吊索枢轴',self.c)
        self.tail=paint('Dulled ochre · 尾翼',(.317,.129,.013),.308,1.49,.24,308.,.167,.229,.183)
        self.plane,tip,self.light,_=A.plane('失联 · 机组',self.c,self.group,tail=self.tail,detail=1,cabin=False)
        self.gauze=mottled('纤维叠膜',(.157,.222,.266),(.503,.568,.621),161.,1093.,.911)
        self.fine=paint('霜丝 · 向光',(.614,.74,.793),.393,1.421,.172,emission=(.047,.058,.07))
        self.middle=paint('霜丝 · 背光',(.327,.401,.451),.57,1.432,.184,emission=(.026,.032,.043))
        self.worn=paint('霜丝 · 抽丝',(.105,.156,.18),.393,1.427,.09,emission=(.009,.013,.018))
        # The glazing and wingtip lights are on this airframe only.
        seat=paint('机舱 · 微弱余光',(.16,.109,.057),.36,1.44,.119,emission=(.237,.169,.091))
        shade=paint('机舱 · 遮光板',(.083,.099,.105),.46,1.41,.116)
        for o in self.plane.children_recursive:
            if o.name.startswith('Window glass'):
                o.data.materials.append(seat);o.data.materials.append(shade)
                for j in range(40):
                    mat=2 if j in (2,3,8,13,21,27,28,38) else (3 if j in (0,11,16,23,31) else 0)
                    for f in o.data.polygons[j*26:j*26+26]:f.material_index=mat
            elif o.name.startswith('Nav'):o.hide_render=True
        self.bank=S.FiberBank(97547,49)
        self.hull_detail()
        self.fuselage()
        self.outboards()
        self.suspension()
        grouped=sum(len(a)for a in self.bank.p)
        self.bank.flush('茧层 · 近侧纤维',self.group,self.c)
        self.lights=[]
        def light(nm,origin,aim,en,w,h,col=(.718,.852,.947),gloss=.69):
            l=lamp(nm,origin,aim,en,w,h,col,gloss,c=self.c)
            l.light_linking.receiver_collection=self.c;l.parent=self.group
            self.lights.append((l,en))
        light('机身顶侧 · 冷边',(.207,.132,.336),(.009,-.014,.002),1.417,.304,.144,(.669,.83,1.))
        light('蒙皮擦光',(-.253,-.143,.211),(-.112,-.016,-.008),.318,.117,.272,(.812,.863,.921))
        light('网后散射',(.05,-.267,-.083),(-.014,-.024,.0),.173,.381,.257,(.531,.719,.913))
        light('近翼反光',(-.401,.06,-.061),(-.12,.1,-.021),.19,.27,.072,(.711,.812,.931))
        if self.long:
            # Hull practicals physically cross the suspension. Keep them on
            # the airframe and use a distant, broad skylight for the sling.
            for nm,pos,power,w,h,col in [
              ('绞丝 · 天光',(.68,.47,1.514),7.2,1.472,1.13,(.664,.797,1.)),
              ('绞丝 · 雾中反光',(-1.32,-1.197,.861),2.37,1.394,.736,(.77,.875,1.))]:
                l=lamp(nm,pos,(.01,.0,.015),power,w,h,col,.56,c=self.slingGroup)
                l.light_linking.receiver_collection=self.slingGroup;l.parent=self.group
                self.lights.append((l,power))
        self.flash=lamp('断续航灯',(.0179,-.0021,.032),(.076,.031,.0),.00001,.009,.017,(1.,.052,.014),.87,'POINT',self.c)
        self.flash.data.shadow_soft_size=.0033
        self.flash.parent=self.group
        log('Held airframe: strands',grouped)
    def hull_detail(self):
        stripe=paint('失联 · 机身色带',(.094,.031,.006),.287,1.411,.317,523.,.106,.18,.153)
        body=paint('机身 · 户外白漆',(.419,.462,.486),.45,1.421,.183,173.,.138,.411,.139)
        grey=paint('蒙皮 · 金属发暗',(.206,.236,.254),.431,1.431,.304,532.,.193,.328,.116)
        for o in self.plane.children_recursive:
            if o.type=='MESH' and o.name.startswith('Pressure hull'):o.data.materials[0]=body
        def panels(q,v,s,tone,dist=.00023):
            p,h=np.meshgrid(q,v)
            loft('琥珀 · 装饰涂层',A.panel(p,s*h,dist),tone,self.c,self.group)
        for s in (-1,1):
            x=np.linspace(-.217,.222,118)
            panels(x,[1.69,1.756,1.812],s,stripe)
            panels(x,[1.837,1.867],s,grey)
            panels(x,[1.198,1.219],s,stripe)
            px,da=A.curve2d(.004141,.00918,41,4.94)
            q=A.panel(-.1969+px,s*(1.513+da/.0247),.000317)
            strands('客舱门 · 第二层',q[None],.000109,grey,self.c,self.group)
            # Window-side grime streaks and a body-coloured radome seal.
            g=np.random.default_rng(331110+int(s))
            for j in range(13):
                xx=g.uniform(-.191,-.081)
                points=A.panel(np.linspace(xx,xx+g.uniform(.002,.036),14),s*g.uniform(1.88,2.41),.000279)
                strands('冲刷痕',points[None],.000041,grey,self.c,self.group)
            points=A.panel(-.248,np.linspace(.007,pi,53)*s,.000278)
            strands('机头接缝',points[None],.000172,A.rivet,self.c,self.group)
            # The head end has three small ports and a trim panel, no letters.
            for x0 in (-.2155,-.2137,-.2125):
                panels(np.array([x0,x0+.00062]),[1.191,1.315],s,grey)
            inlet=arr([-.068,s*.079,-.021])
            x=np.linspace(0,1,23)
            radius=.01833+np.cos(x*pi)*.000019
            A.profile_x('引擎色环',np.c_[.011+.003*x,radius],inlet,stripe,self.c,self.group,83)
            for j in (0,1,2):
                d=g.uniform(.27,.87)
                u=np.linspace(.13,.96,29)
                curve=A.wing_surface(s)(u,d,True,.000148)
                strands('机翼 · 细接缝',curve[None],.000074,grey,self.c,self.group)
    def fuselage(self):
        g=self.g;B=self.bank
        # Interleaved bands, not a solid tube with a slit. Radial profile is
        # sampled from the physical pressure barrel. Narrow ragged voids expose
        # sections of the cheatline, windows and the cockpit glazing.
        def drape(x,a,h=0.):
            fuzz=.00082*np.sin(5*a+176*x)+.00045*np.cos(11*a+231*x)
            p=.00198+.00221*np.exp(-((x+.087)/.029)**2)+.00596*np.exp(-((x-.041)/.112)**2)
            P=A.panel(x,a,h+p+fuzz)
            return P
        def belt(t,q,x0,x1,w,turn,skew,th):
            theta=turn+tau*(t-.523)+.21*np.sin(6.2*t+x0*73)+q*.155
            center=x0+(x1-x0)*t+skew*np.sin(theta-.62)+.00374*np.sin(3*theta+21*x0)
            width=w*(.79+.21*np.sin(3*theta+skew*141)+.126*np.sin(8*theta+x0*117))
            x=center+width*q+.00031*np.sin(t*119.3+q*3.01)
            return drape(x,theta,th+q*.00037)
        family=[(-.213,-.181,.004,-.42,.003),(-.155,-.142,.0042,.38,.014),
            (-.117,-.121,.0038,1.2,-.003),(-.104,-.065,.0042,-.37,.0093),
            (-.102,-.023,.021,.277,.023),(-.052,-.118,.014,1.78,.019),
            (-.086,.015,.016,-.76,.03),(-.042,.081,.029,.474,.023),(.052,-.013,.011,.89,-.022),
            (.022,.129,.028,.61,-.021),(.137,.051,.024,1.627,.022),(.188,.092,.022,-.732,.021),
            (.19,.131,.014,.28,.012),(.118,.194,.011,.53,.015)]
        for j,(x0,x1,w,a,b) in enumerate(family):
            u,v=np.meshgrid(np.linspace(0,1,103),np.linspace(-1.,1.,13))
            lift=g.uniform(.00026,.00183)
            if j not in [0,1,2,3,5,8,12]:
                P=belt(u,v,x0,x1,w,a,b,lift)
                loft('半透绒膜 · %02d'%j,P,self.gauze,self.c,self.group)
            u=np.linspace(0,1,49)[None,:]
            for multiplier,ct,mat in [(1.,96,self.middle),(.72,47,self.fine),(.741,29,self.worn)]:
                if j<4:ct=ct//3
                v=g.normal(.0,.778,(ct,1))+.073*np.sin(13*u+g.uniform(0.,6.3,(ct,1)))+.024*np.sin(51*u+j)
                z=belt(u,v,x0,x1,w,a,b,lift+g.normal(.00022,.00051,(ct,1)))
                width=g.uniform(.000027,.000142,(ct,1))*(.793+.229*np.sin(45*u+j))*multiplier
                B.add(z,width,mat)
            # Lofted frays and snared tendrils pulled tighter than the winding below.
            for k in range(6):
                x=g.uniform(-1.4,1.41)
                u0=g.uniform(.0,.54)
                t=np.linspace(u0,min(1.,u0+g.uniform(.17,.45)),33)
                v=x+.28*np.cos(t*4.8+j+k)
                points=belt(t,v,x0,x1,w,a,b,lift+g.uniform(.00037,.00244))
                B.cable(points,g.integers(2,6),.000189,.00068,self.fine if k in (1,5) else self.middle,.00043)
        # Thin longitudinal threads over the gaps. A small veil remains over
        # the radome rather than sealing the identifying cockpit in a white bag.
        for j in range(86):
            t=np.linspace(0,1,52)
            x0=g.uniform(-.26,-.201) if j<7 else g.uniform(-.138,-.031)
            x=x0+(g.uniform(.107,.232)-x0)*t
            a=g.uniform(-pi,pi)+g.uniform(-.76,.66)*t+.043*np.sin(12.2*t+j)
            p=drape(x,a,.00042+g.uniform(.0003,.003)*np.sin(pi*t))
            B.cable(p,3 if j%8 else 9,.000133,.000671,self.worn if j%5==0 else self.middle,.000297)
        # Fan winding under asymmetric tension from the cockpit toward the
        # heavier nest at the root of the outboard wing. The gaps are uneven.
        for j in range(11):
            a=g.uniform(-.22,-.113); t=np.linspace(0,1,41)
            start=A.panel(a,g.uniform(-.96,.42),.00116)
            last=A.panel(g.uniform(-.092,.005),g.uniform(-2.41,-1.317),.0043)
            off=arr([.0,-g.uniform(.01,.027),g.uniform(.012,.027)])
            middle=(start+last)*.5+off
            from_pt=start*.746+middle*.254+off*.33
            end=middle*.44+last*.56+off*.23
            B.cable([start,from_pt,middle,end,last],int(g.integers(2,7)),.000183,.00081,
                    self.fine if j%3==0 else self.middle,.00092,.49)
        for a,b in [(-.141,-.173),(-.109,-.074),(-.196,-.205),(.10,.04),(.153,.102),(.198,.144)]:
            t=np.linspace(0.,1.,56)
            P=drape(a+(b-a)*t,-3.344+5.916*t,.0023+g.uniform(.0,.00261))
            B.cable(P,13,.000248,.000751,self.fine,.00028,.217)
        # Part of the wrap slips aft around the tapered fin and trails diagonally.
        ink=np.random.default_rng(447191)
        if 'selvedge' in args:
            for s in [-1.,1.]:
                gap=np.array([[[.233,s*.001748,.026],[.2369,s*.001753,.0963]],
                              [[.23332,s*.001749,.026],[.23721,s*.001753,.0963]]])
                loft('方向舵 · 缝',gap,A.rivet,self.c,self.group)
                for z in (.03215,.0581,.069,.086):
                    x=np.interp(z,[.026,.0963],[.233,.2369])
                    points=np.array([[x-.00073,s*.001784,z],[x+.00104,s*.001784,z]])
                    strands('舵面 · 铰链',points[None],.00021,A.steel,self.c,self.group)
        first=len(B.p)
        for j in range(19):
            u=g.random();a=drape(.139+.077*u,-.76,.0029)
            p=arr((.214+.02*u,-.002,.0984))
            q=drape(.073+.17*u,1.712,.0014)
            if 'selvedge' not in args:
                B.cable([a,lerp(a,p,.73)+[-.001,-.005,.001],p,p+[.001,.004,-.001],q],5,.000136,.00131,self.middle if j%3 else self.fine,.00043)
                continue
            # Three load points and a few loosened fibres. Follow the actual
            # leading/trailing profiles of the vertical stabiliser.
            k=0 if j<6 else 1 if j<12 else 2 if j<16 else 3
            h=ink.normal([.051,.079,.092,.036][k],[.0032,.0041,.00175,.0034][k])
            x=np.interp(h,[.032,.098],[.161,.218])
            p=arr([x-.00028,-.00217,h]);Q=arr([x-.00052,.00215,h])
            aft=ink.normal([.033,.060,.028,.091][k],.0044)
            t=np.interp(aft,[.0169,.098],[.241,.244])+.00082
            root=A.panel(ink.uniform(.12,.184),ink.uniform(-1.34,-.74),.004)
            top=arr([t,-.00247,aft]);u=arr([t,.00247,aft])
            heel=A.panel(ink.uniform(.169,.213),ink.uniform(.19,1.12),.004)
            if k!=2:
                P=[root,lerp(root,p,.711)+[-.0021,-.0034,.004],p,
                   p+[.00076,-.0007,.0013],lerp(p,top,.396)+[0,-.0025,.0017],
                   top,u,lerp(u,Q,.53)+[0,.003,.002],Q,heel]
            else:
                t0=ink.uniform(.22,.24)
                P=[root,lerp(root,p,.521)+[-.0007,-.0015,.0067],p,[t0,-.0024,.0992],
                   [t0,.003,.0996],lerp(Q,heel,.37)+[.007,.01,.004],heel]
            B.cable(P,5,.000117 if k<2 else .000085,.00143,self.middle if j%4 else self.worn,.00054,.32,.226)
        if 'selvedge' in args:
            # Carry local crossing threads into the contact wedge, never
            # floating off in front of the camera.
            paths=[a[0] for a in B.p[first:]]
            tips=S.FiberBank(94487,B.N)
            for a,b in [(0,3),(2,10),(0,8),(5,11),(4,15),(6,12),(10,14),(3,17),(12,14)]:
                tips.link(paths[a],paths[b],7,.000097,.00118,self.middle,(.122,.55,.196,.58))
            for p,r,m in zip(tips.p,tips.r,tips.mid):
                B.add(p,r,tips.ma[int(m[0])])
    def outboards(self):
        g=self.g;B=self.bank
        for side in (-1.,1.):
            wing=A.wing_surface(side)
            def station(x,a,h):
                q=-.019 if side<0 else -.022
                y=side*.079+np.sin(a)*h
                z=q+np.cos(a)*h
                return xyz(x,y,z)
            for j in range(38):
                t=np.linspace(.0,1.,54)
                x=g.uniform(-.064,-.03)+.016*np.sin(6.84*t+j)
                pt=station(x,7.65*t+g.random()*3.1,.0198+g.uniform(.0005,.0028))
                B.cable(pt,5,.000119,.00044,self.middle if j%4 else self.fine,.000262)
            for j in range(32):
                # Across the wing root and outboard, following the real aerofoil.
                start=g.uniform(.15,.997);slope=g.uniform(-.227,.141)
                t=np.linspace(0,1,55);u=np.clip(start+slope*t,.105,1.02)
                top=wing(u,t,True,g.uniform(.00081,.003))
                bot=wing(u[::-1],t[::-1],False,-g.uniform(.00122,.0041))
                P=np.concatenate([top,bot,top[:1]])
                B.cable(P,g.integers(4,14),.00017,.00112,self.middle if j%3 else self.fine,.00061)
            for j in range(34):
                start=g.uniform(-.144,-.023)
                x0=A.panel(start,side*g.uniform(.141,1.21),.0056)
                t=g.uniform(.27,1.02)
                x1=wing(t,g.uniform(0.,.26),True,.0029)
                x2=wing(t-.027,g.uniform(.76,.99),False,-.00207)
                x3=A.panel(g.uniform(.08,.203),side*g.uniform(1.217,2.15),.004)
                P=[x0,lerp(x0,x1,.43)+arr((.0,.0,.004)),x1,x2,lerp(x2,x3,.48)+arr((.0,.0,.00071)),x3]
                B.cable(P,g.integers(3,11),.000147,.00149,self.middle if j%3 else self.fine,.00136)
            # Wing to engine ligatures. The inlet is partly open and reads
            # as a large turbofan instead of a featureless white blob.
            for j in range(27):
                a=wing(g.uniform(.39,.915),g.uniform(.016,.83),True,.00351)
                b=station(g.uniform(-.069,-.025),g.uniform(2.24,4.57)*side,.02176)
                q=A.panel(g.uniform(-.128,-.026),side*2.45,.004)
                B.cable([a,(a+b)*.5+[0,.0012,-.0027],b,(b+q)*.5+[0,.0,-.0033],q],5,.000134,.00118,self.middle if j%3 else self.fine,.00038)
    def suspension(self):
        g=self.g;B=S.FiberBank(92843,self.bank.N);B.g=self.bank.g
        self.shares=[]
        self.long='gentle' in args
        self.ends=[]
        W=A.wing_surface
        for k,(p,q,u,v) in enumerate([
            ((.191,.0,.065),(.62,-.26,.499),.014,.128),
            ((.092,.197,.021),(.637,.464,.351),.01,.126),
            ((.09,-.201,.021),(.371,-.734,.381),.008,.087),
            ((-.118,.022,.006),(-.39,.35,.456),.005,.061),
            ((-.118,-.014,.026),(-.317,-.589,.112),.007,.062),
            ((-.058,-.081,-.033),(-.327,-.569,-.48),.005,.076),
            ((.073,.027,-.013),(.321,.292,-.518),.0031,.078),
            ((.047,.01,.033),(.353,-.046,.613),.012,.108)]):
            # Leading and trailing galleries. The diverging tributaries
            # pull on different zones of the wing, tail and cargo belt.
            p=arr(p);q=arr(q);d=unit(q-p)
            A0=[];at=len(B.p)
            for j in range(10):
                if k in [1,2]:a=W(1 if k==1 else -1)(g.uniform(.636,1.028),g.random(),True,.002)
                elif k==0:a=arr([.223+g.uniform(-.025,.013),g.uniform(-.0025,.0025),g.uniform(.058,.097)])
                elif k==5:a=p+g.normal(0.,.003,3)
                else:a=A.panel(p[0]+g.uniform(-.043,.033),np.arctan2(p[1],p[2])+g.normal(0.,.391),.0039)
                b=q+g.normal(0.,v,3)
                c=p+d*g.uniform(.061,.145)+g.normal(0.,u*.71,3)
                cord0=B.cable([a,lerp(a,c,.314)+g.normal(0.,u*.284,3),c,lerp(c,b,.21),b],
                            g.integers(13,24),g.uniform(.000116,.00034),u*.31,self.fine if j in [0,4,8] else self.middle,u*.256,.63)
                if self.long:
                    self.ends.append((sum(len(g0) for g0 in B.p[:-1]),len(B.p[-1])))
                    # Outside the branch a veil opens up into finer ribbons.
                    B.r[-1]*=(1.-.73*smooth((np.linspace(0.,1.,B.N)-.69)/.31))[None,:]
                A0.append(cord0)
            for j in range(9):B.link(A0[j],A0[j+1],12,.000173,u*.53,self.middle,(.0,.387,.04,.36))
            verts=np.concatenate(B.p[at:]).astype(float)
            # A single spatial field is used for the primary, its strays and
            # every crossing. Positions that coincide stay together under load.
            distance=(verts-p)@d
            u0=np.clip((distance-.052)/(mag(q-p)-.128),0.,1.)
            self.shares.append(u0[...,None]**1.086)
        self.fixedSling=np.concatenate(B.p).astype(float)
        self.pull=np.concatenate(self.shares)
        self.footpoint,self.lock=path(412)
        self.slingGroup=group('07 · 穿过洞顶光区的吊丝',models) if self.long else self.c
        if self.long:
            # Let the outer load-bearing fibres continue through the local
            # suspension points, then disappear by loss of optical width.
            rng=np.random.default_rng(31299)
            rows=np.concatenate([np.arange(i,i+min(n,5)) for i,n in self.ends])
            self.keys=rows
            start=self.fixedSling[rows,-1]
            axis=unit(start-self.fixedSling[rows,-8])
            n=len(rows)
            t=self.eq=np.linspace(0.,1.,33)[None,:,None]
            radius=np.concatenate(B.r)[rows,-1][:,None]
            self.branch=(axis*rng.uniform(.46,.945,(n,1)))[:,None]*t
            self.branch+=rng.normal(0.,.0231,(n,1,3))*np.sin(pi*t)
            self.branch+=rng.normal(0.,.0047,(n,1,3))*np.sin(t*6.5)*np.sin(pi*t)
            self.branch[:,:,2]-=rng.uniform(.004,.019,(n,1))*np.sin(pi*t[:,:,0])
            self.special=strands('通向上层的残丝',start[:,None]+self.branch,
                  radius*(1.-.994*smooth(t[:,:,0]**.81)),self.middle,self.slingGroup,self.group)
        self.sling=B.flush('挂丝 · 主吊索',self.group,self.slingGroup)
        B=self.bank
        # Isolated curls and tatters cling to strands that have torn free.
        for j in range(58):
            p=A.panel(g.uniform(-.219,.203),g.uniform(-3.141,3.141),.005)
            ds=unit(p*[.09,.61,.813]+arr([.0,.0,-.017]))
            L=g.uniform(.013,.067)
            tip=p+ds*L
            B.cable([p,p+ds*L*.4,tip+g.normal(.0,.0041,3),tip+g.normal(.0,.0051,3)],2,.000116,.00064,self.middle,.00081,.61)
    def motion(self,f):
        p,R=path(f)
        locrot(self.group,O+p,R)
        # Hold the upper fibres in the gallery's axes as the airframe banks
        # around its own long axis. The load reaches the side lines later.
        if 354<=f:
            H=self.fixedSling;w=self.pull
            crossing=np.clip(p-self.footpoint,-.52,.52)
            relative=(H@self.lock.T-.143*crossing)@R-H
            delay=np.maximum(0.,f-411.-w*7.741)
            sway=np.sin(w*pi)*np.exp(-delay*.184)*np.sin(delay*.743)
            Q=H+w*relative+.00317*sway*arr([-.83,.312,-.471])
            writepos(self.sling,Q)
            if self.long:
                start=Q[self.keys,-1:]
                far=(self.branch@self.lock.T)@R + start
                writepos(self.special,far)
                assert mag(far[:,0]-start[:,0]).max()<1.e-7
            if 'trace' in args:
                read=np.empty(Q.shape,dtype=np.float32)
                self.sling.data.attributes['position'].data.foreach_get('vector',read.ravel())
                self.knot_error=float(mag(read[w[:,:,0]==0]-H[w[:,:,0]==0]).max())
                assert self.knot_error<2.e-6,(f,self.knot_error)
            else:self.knot_error=0.
        else:self.knot_error=0.
        pulse=bump(f,409,411.72,415.91)
        self.light.default_value=.012+pulse*12.
        self.flash.data.energy=.000003+pulse*.00164
        for l,e in self.lights:l.data.energy=e*E(f,373,389)
        if self.long:
            self.sling.hide_render=self.special.hide_render=f<354
        for o in self.c.all_objects:
            if o.type in ('CURVES','MESH') and not o.name.startswith('Nav'):o.hide_render=f<354
