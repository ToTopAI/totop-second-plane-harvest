"""Chamber layers viewed first from the hull and finally between the chelicerae."""
from lib import *
import silk as S,vault as H,cocoon as CP
from walker import Spider,proof
W,L,G,SH,U=H.palette()
def lineof(x,z,y): # projective blocking at the end of the 3D camera move
    q=15.47+y
    return arr(((x-.5)*q*.2952,y,1.252+q*((.5-z)*.5246-.014)))
def length(fraction,y):return fraction*(15.47+y)*.2952
class Gallery:
    def __init__(self):
        self.g=np.random.default_rng(954471)
        self.walkers=[];self.lights=[]
        self.gr=group('网厅与雾',models)
        self.floor=CP.Colony(83567,gt='09 · 巢底悬挂层')
        self.swarm()
        self.hangers()
        self.ceiling()
        self.lightcanyon()
    def beast(self,x,z,y,span,theta,pitch,roll,level,seed,period=71.,speed=1.):
        pos=lineof(x,z,y)
        ss=length(span,y)/10.65
        B=Spider('巢底 · 目击 '+str(seed),pos,(pitch,roll,theta),ss,seed,450,623,period,2.28,level,True,L if level<2 else W,.604 if level else .851,walk=speed)
        B.pos=pos-B.out@B.anim.thorax[B.anim.local(563)]*ss
        B.place(B.pos,B.out,ss)
        self.walkers.append(B)
        return B
    def swarm(self):
        g=self.g
        # front ledges keep the centre of the airliner readable while the distant
        # cluster above it can only be resolved once the camera leaves the wing
        self.beast(.028,.496,.551,.474,.978,.285,-.256,1,152,77,.731)
        self.beast(.896,.649,1.71,.391,-.741,.316,.103,1,372,71,.817)
        self.beast(.348,.432,2.55,.314,.34,.216,.097,1,774,64,.762)
        self.beast(.717,.386,4.725,.329,-.633,.308,.21,1,864,62,.837)
        self.beast(.132,.688,2.824,.356,.894,.235,-.281,1,744,59,.796)
        self.beast(.608,.523,5.512,.202,-.387,.218,.197,1,717,63,.795)
        self.beast(.371,.527,7.295,.239,.817,.202,.306,1,951,75,.726)
        specs=[(.435,.352,6.671,.204,-.381),(.536,.439,7.182,.173,.911),(.229,.367,4.132,.223,.81),
          (.941,.421,1.256,.321,-.708),(.152,.577,3.857,.24,.126),(.739,.559,3.168,.169,-.57),
          (.305,.631,7.534,.198,.997),(.045,.814,2.14,.362,.721),(.974,.827,2.531,.391,-.619),
          (.556,.306,7.979,.292,.56),(.834,.464,7.727,.177,-1.004),(.877,.261,6.272,.257,-.591)]
        for i,(x,z,y,w,th) in enumerate(specs):
            a=self.beast(x,z,y,w,th,g.uniform(.091,.464),g.uniform(-.32,.25),2,3581+i,g.uniform(46.,92.),g.uniform(.651,.912))
            for k in range(2):
                y=g.uniform(8.306,9.717)
                x=g.uniform(.042,.949)
                z=g.uniform(.34,.573) if k==0 else g.uniform(.154,.369)
                p=lineof(x,z,y)
                a.copy('Serrated horizon',p,(g.uniform(.0,.473),g.uniform(-.34,.21),g.uniform(-1.27,1.41)),length(g.uniform(.054,.121),y)/10.67)
        proof(self.walkers,'D')
    def hangers(self):
        c=self.floor;g=c.g
        spans=[];near=[]
        # Rows climb toward the sides of the frame. In the centre they arc
        # down around a deep shaft rather than terminating at a floor plane.
        for s in (-1.,1.):
            for row in range(10):
                y=g.uniform(.828,8.74)
                d=(15.47+y)/15.47
                zh=.645+.0373*row+g.uniform(-.021,.039)
                hi=g.uniform(.191,.338)*(.58 if row<4 else 1.)
                x=.5+s*g.uniform(.007,.187)
                arch=[(.5+s*.831,zh-hi),(.5+s*.49,zh-.0471),(.5+s*.362,zh+.031),(.5+s*.272,zh+.069),(x,zh+.06+g.uniform(.013,.061))]
                path=arr([lineof(a,b,y+g.uniform(-.5,.97))for a,b in arch])
                spans.append(path.copy())
                scale=(.749 if y<4.46 else .639)*g.uniform(.63,1.18)
                c.bank(path,int(g.integers(8,17)),scale,.372,row*.771+1.614*y,.73 if row%4==0 else 0, row<7,.467)
        # Two curtains hanging within the pullback. Varying lengths give a
        # high parallax foreground. No part crosses the centre camera path.
        for j,(x,z,y,scl) in enumerate([(.077,.784,-4.742,1.417),(.866,.831,-5.921,1.41),(.178,.809,-2.31,.915),(.738,.883,-2.1,.935),
            (.921,.701,-2.693,1.37),(.239,.712,.863,.946),(.073,.936,-3.166,1.562),(.819,.759,-1.794,1.03)]):
            p=lineof(x,z,y)
            c.one(j%6,p,scl,4.17+j*.67)
            s=np.sign(x-.5)
            q=p+arr((s*.844,.412,.731));r=p+arr((-s*.672,.77,.013))
            near.extend([q,r])
            c.threads.cable([q,(p+q)*.5-arr((0,.0,.054)),p],13,.00293,.013,L,.016)
            c.threads.cable([r,(p+r)*.5-arr((0,.0,.071)),p],8,.00169,.007,W,.022)
        for j in range(7):
            y=5.57+j*.542
            z=.691+.044*j+.016*sin(j*3.811)
            path=[lineof(v,z+.077*sin(v*pi+.364*j)+.03*sin(v*8.314+j*1.31),y+g.uniform(-.233,.39))for v in [.132,.31,.49,.614,.746,.915]]
            spans.append(arr(path))
            c.bank(path,int(g.integers(10,16)),.547,.34,j+14.,.086,0,.4)
        # Long bridle, short bridle, dense tangles. Preserve the common
        # pivot and give older catches a longer drop beneath the high ties.
        rng=np.random.default_rng(78623)
        heights=rng.uniform(.751,1.335,len(c.array))
        for i,(ob,t,u,v,ph,rate,delay,amp) in enumerate(c.array):
            width=rng.uniform(.837,1.234)
            ob.scale=(ob.scale.x*width,ob.scale.y*width,ob.scale.z*heights[i])
            c.array[i]=(ob,t,u+rng.uniform(-.141,.14),v,ph,rate/math.sqrt(heights[i]),delay+rng.uniform(-3.07,5.64),amp*1.37)
        if 'fullweb' in args:
            self.lash_ends(c,spans,near)
        c.build()
    def lash_ends(self,c,spans,near):
        # Slender bridle ties from the cut ends of each sag. The coarse core
        # forks into two thinner parts, so there is no visible squared-off stub.
        g=np.random.default_rng(704625)
        fil=S.FiberBank(8025,25)
        all_ends=np.array([p[-1]for p in spans]+[p[0] for p in spans[20:]]+near)
        def ender(p,q,weight,hi):
            u=np.linspace(0.,1.,12)[:,None]
            d=g.normal(0,[.045,.09,.14])
            d[2]-=.08
            r=np.sin(pi*u)
            cl=p+u*(q-p)+r*d
            aa=fil.cable(cl,8,.00132*weight,.0118*weight,S.wash if hi else W,.0136,kink=.19,knots=True)
            bb=fil.cable(cl+(.2*r+.041)*g.normal(0,.146,(1,3)),5,.000956*weight,.026*weight,SH,.0161,.32,knots=True)
            fil.link(aa,bb,11,.00073*weight,.013,SH if hi else W)
            return aa
        for j,p in enumerate(all_ends):
            candidates=[(x,np.linalg.norm(x-p)) for x in all_ends]
            nearest=sorted([(dist,z)for z,(pt,dist) in enumerate(candidates)if .34<dist<3.91],key=lambda x:x[0])
            side=1 if p[0]>0 else -1
            if nearest:
                d,k=nearest[0]
                q=all_ends[k]
                a=ender(p,q,1.16,False)
                if j%3 and len(nearest)>2:
                    b=ender(p,all_ends[nearest[2][1]],.87,False)
                    fil.link(a,b,5,.000714,.076,W,(0,.316,0,.371))
            if j<34:
                q=p+arr((-side*g.uniform(.41,1.18),g.uniform(.72,1.92),g.uniform(.14,.831)))
                if q[2]>-.565:q[2]=-.565
                a=ender(p,q,1.43 if j%2 else 1.06,True)
                b=ender(q,q+arr((-side*5.66,3.91,.263)),.667,False)
                c0=p+arr((-side*.415,.128,.112))
                fil.cable([p,(p+c0)*.5+arr((.012,.017,-.042)),c0,q],5,.00119,.026,W,.029)
                fil.link(a,b,5,.0011,.051,W,(.784,1,.0,.134))
        # The closest hanks are frayed along the edges; the farther ones are
        # intentionally allowed to dissolve into a faint haze.
        for j in range(5):
            s=-1. if j%2 else 1.
            z=g.uniform(.758,1.139)
            h=g.uniform(.063,.204)
            y=g.uniform(-4.84,4.79)
            path=[lineof(.5+s*x,z-h*(2.*x)**2+g.normal(0,.027),y+g.normal(0,.492)) for x in [.82,.69,.49,.447,.393,.285,.216,.106]]
            w=g.uniform(.625,1.25)
            p=fil.cable(path,12,.001388*w,.0184*w,W if j%3 else L,.059)
            q=fil.cable(arr(path)+g.normal(0,.073,(8,3)),11,.001471*w,.0291*w,SH,.114)
            fil.link(p,q,27,.000921,.063,W)
            t=all_ends[np.linalg.norm(all_ends-path[-1],axis=-1).argmin()]
            ender(path[-1],t,.704,False)
        qt=fil.flush('Weight ladders · 茧束支线',c=c.c)
        qt.visible_shadow=False
    def ceiling(self):
        g=self.g
        bank=S.FiberBank(43122,32)
        sag=[]
        # Loaded hammocks sag across the space, disappearing into two vertical
        # masses of short cross strands and the distant catches below.
        for j,(x,z,y,w,r)in enumerate([(.431,.297,6.3,.092,.58),(.509,.39,3.912,.184,1.23),(.563,.476,4.964,.093,.78),
          (.57,.574,6.87,.219,.71),(.403,.613,2.241,.136,.778),(.51,.693,2.396,.225,1.05),(.597,.782,5.616,.246,.91),
          (.465,.799,3.22,.249,.79),(.511,.885,4.741,.277,.83),(.526,.988,4.211,.116,.66)]):
            pp=[(-.33,z-w*2.1),(.061,z-w*.727),(x-.168,z-w*.092),(x,z),(x+.209,z-w*.192),(1.06,z-w*1.37),(1.243,z-w*2.69)]
            p=arr([lineof(a,b,y+g.uniform(-1.017,1.431))for a,b in pp])
            p+=g.normal(0,[.04,.064,.04],p.shape)
            path=H.arcs(bank,p,127+j,6,.26,.929 if j in (1,4) else .614,.416*r,.803)
            if sag and j%3:H.tracery(bank,sag[-1],path,8166+j,.243)
            sag.append(path)
        for side in (-1,1):
            for j in range(19):
                y=g.uniform(.804,8.81)
                x=.5+side*g.uniform(.319,.682)
                z=g.uniform(.347,.937)
                pts=[(x+.181*side,z-1.),(x+.307*side,z-.422),(x+.04*side,z-.074),(x-.026*side,z+.19),(x+.185*side,z+.529)]
                path=arr([lineof(a,b,y+g.uniform(-.762,1.736))for a,b in pts])
                H.arcs(bank,path,213+j,4,.42,.77 if j%3==0 else .52,g.uniform(.18,.43),.631)
        rng=np.random.default_rng(2041)
        for s in self.walkers[:8]:
            for m,p in enumerate(s.world(s.dock.static)[::2]):
                sign=1 if p[0]>s.pos[0] else -1.
                q=p+arr([sign*g.uniform(.66,2.93),g.uniform(.51,2.133),g.uniform(-.745,1.673)])
                bank.cable(S.roots(p,q,.069),6,.00109,.0131,W,.036)
                # Back tie keeps a glacé highlight from ending mid-air as the
                # lens slips past the static anchor. It opens opposite the foot.
                if len(sag) and (m%2==1 or s is self.walkers[0]):
                    route=sag[(m+4)%len(sag)]
                    vp=S.points(route,float(np.clip(.46-.34*sign+.03*cos(2*m),.02,.98)))
                    bank.cable(S.roots(p,vp,.19),3,.001078,.0129,SH,.012,knots=True)
                # Complete the load path to the ledges and a darker cross-tie.
                side=np.sign(q[0])
                for k in range(2):
                    t=q+arr([side*rng.uniform(3.1,4.74),rng.uniform(.71,2.96),rng.uniform(-.184,1.985)+.462*k])
                    bank.cable(S.roots(q,t,.17),4,.00108,.023,W,.018)
        for j in range(9):
            x=.201 if j%2==0 else .774
            w=.96 if j<5 else .487
            q=.123+.118*j
            V=[(.5+(x-.5)*2.18,q-.143),(.5+(x-.5)*1.57,q+.034),(.5+(x-.5)*1.16,q+.046),(.5+(x-.5)*.631,q+.016)]
            coords=arr([lineof(u,v,rng.uniform(3.56,6.24)) for u,v in V])
            bank.veil(coords,.021*w,.00134,49,L,W,.022)
            bank.cable(S.roots(coords[-1],coords[-1]+arr((-np.sign(x-.5)*3.57,3.17,.729)),.17),6,.00085,.023,W,.013)
        # Deflecting catches in front of the camera, framing the dark edges.
        for i,path in enumerate([
            [(-.14,.643),(.086,.783),(.265,.939),(.441,1.08),(.895,1.17)],
            [(1.19,.597),(.94,.73),(.878,.901),(.651,1.023),(.51,1.203)],
            [(-.18,.617),(-.01,.861),(.351,.978),(.618,1.17),(1.12,1.36)]]):
            pts=arr([lineof(x,z,-5.2+g.uniform(-.429,1.37))for x,z in path])
            H.arcs(bank,pts,7712+i,6,.191,.63,.512,.837)
        a=bank.flush('Walls · arched silk',None,self.gr)
        a.visible_shadow=False
    def lightcanyon(self):
        def light(label,p,pt,e,w,h,t):
            q=lamp(label,p,pt,e,w,h,t,.68)
            self.lights.append((q,e))
        light('Slit right · 落光',(2.286,5.653,3.899),(-.253,2.129,.39),94.,1.03,.431,(.68,.839,1.))
        light('Slit left · 霜面',(-1.761,2.838,1.726),(-1.973,1.093,.381),31.,.933,.787,(.636,.763,.974))
        light('Sky behind the layers',(.138,9.027,2.345),(-.317,6.31,1.51),124.,1.913,1.25,(.643,.798,.944))
        light('Chitin edge · cool',(.839,3.02,1.137),(1.51,.889,.313),21.,1.067,1.331,(.631,.774,.891))
        light('Floor glow',(.227,2.373,-2.43),(.796,.382,-1.177),12.,2.,.718,(.417,.614,.751))
        light('Near silk glint',(-.819,-2.829,-.914),(-1.1,-3.871,-2.215),4.83,1.417,.106,(.622,.713,.881))
        for i,(p,q,e) in enumerate([
            ((.857,-.368,.391),(-.462,2.184,-1.733),62.),
            ((-.585,-1.783,-.234),(-1.323,-4.253,-1.26),26.),
            ((2.576,.296,-1.763),(.616,3.516,-1.91),56.),
            ((-.431,7.112,-1.234),(.04,5.483,-1.161),46.),
            ((1.726,-4.948,-.132),(1.243,-5.617,-1.324),11.),
            ((-.571,4.772,-.267),(-1.274,2.17,-.972),13.)]):
            source=lamp('Larder glint %d'%i,p,q,e,.411,.973,(.664,.819,.969),.62)
            source.light_linking.receiver_collection=self.floor.c
        if 'dry' not in args:
            H.fog((-6.31,1.218,-4.974),(6.33,10.25,6.87),.0141,(.684,.773,.889),.222)
            if 'nobeam' not in args:H.shafts()
    def set(self,f):
        for s in self.walkers:s.set(f)
        self.floor.motion(f,581)
