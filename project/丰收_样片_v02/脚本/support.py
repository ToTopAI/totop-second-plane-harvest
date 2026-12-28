"""Support side of the 12.1 spider. Brace against a bifurcating cable.
The captured jet is in the opposite hook. Use the original rigid joints.
When the load is taken up, the shaft follows the elastic deflection of the web."""
from lib import *
import silk as S
class Brace:
    def __init__(self):
        self.joints=[obj('R1.%d '%j)for j in range(1,8)]
        self.rest=[np.array(q.matrix_world) for q in self.joints]
        self.axes=[np.array(q.matrix_parent_inverse)for q in self.joints]
        for q in list(sc.objects):
            if q.name.startswith(('Root > R1','Foot contact R1','R1 filament')):off(q)
        self.pos=arr((2.848,-3.992,1.785))
        self.loc=np.linalg.inv(self.rest[-1])@np.r_[self.pos,1.]
        self.ties=[]
        self.c=group('受力的对侧前足 · R1',models)
        self.quiet=paint('Wet back · silk',(.06,.102,.158),.418,1.43,.18,373.,.31,.53,.153,emission=(.0038,.008,.014))
        self.light=paint('Silvering · counter',(.6,.688,.775),.259,1.448,.165,emission=(.234,.267,.319))
        g=np.random.default_rng(3698)
        bank=S.FiberBank(792,29)
        for j in range(19):
            t=np.linspace(0,tau,34)
            f=g.uniform(.036,.091)
            v=self.pos+xyz(f*np.sin(t),.91*f*np.cos(t),.032*np.sin(3*t+j)+g.uniform(-.065,.067))
            p=(v-self.rest[-1][:3,3])@self.rest[-1][:3,:3]
            bank.cable(p,3,.00273,.00613,S.wash if j%4 else self.light,.003)
        bank.flush('Grip · 拢丝',self.joints[-1],self.c)
        self.cables=bank=S.FiberBank(648964,54)
        self.grip=self.mov(202)
        if 'newstance' in args:return
        self.nodes=[arr([3.011,-5.116,5.714]),arr([5.408,-2.219,3.993]),arr([4.588,-.572,.096]),arr([11.4,6.7,5.25]),arr([-.78,-4.77,5.42])]
        self.accent=lamp('R1 · edge',(-.187,-5.247,3.451),(1.09,-5.27,1.316),6.,.68,1.172,(.739,.868,1.),.62)
        self.accent.light_linking.receiver_collection=self.c
        for i,anchor in enumerate(self.nodes):
            K=[(43,.0161,.061,self.quiet),(32,.017,.103,S.gloss),(25,.008,.049,self.quiet),(21,.012,.074,S.wash),(16,.007,.047,S.shade)][i]
            for j in range(3 if i in (0,1,2) else 1):
                ct,r,w,m=K
                if j==1:ct=int(ct*.77);r*=.478;w*=1.47;m=self.light
                if j==2:ct=int(ct*.514);r*=.197;w*=2.91;m=S.wash
                line=S.Bundle('Fork · %d %d'%(i,j),ct,r*.49,w,9328+i*63+j,m,59,self.c)
                pi0=g.normal(0.,.016,(ct,3));pi1=g.normal(0.,w*1.68,(ct,3))
                pi0[0]=pi1[0]=0.
                self.ties.append((line,i,j,pi0,pi1))
        for i,j in [(0,1),(0,4),(1,2),(1,3)]:
            p=self.nodes[i];q=self.nodes[j]
            bank.veil(S.roots(p,q,.146),.062,.00283,56,S.shade,S.wash,.094)
        for j in range(8):
            q=arr((3.011,-5.116,5.714))+g.normal(0,.32,3)
            t=arr((4.588,-.572,.096))+g.normal(0,.41,3)
            bank.cable([q,(q+t)*.5+arr((-.614,.013,-.236)),t],5,.0027,.073,S.wash,.067)
        self.links=[]
        for i,j in [(0,1),(1,2),(0,4)]:
            for h in range(13):
                u=g.uniform(.113,.936)
                self.links.append((S.Bundle('Mantle · links',3,g.uniform(.00049,.00231),.014,8119+h+i*58,S.wash if h%3==1 else S.shade,32,self.c),i,j,u,u*g.uniform(.72,1.54),g.uniform(.061,.173)))
        bank.flush('Canopy · tension',c=self.c)
    def mov(self,f):
        # Alter rested angles in world axes, not child locations or segment lengths.
        # The load small enough that the supporting claw never leaves the joint.
        keys=E(f,159,184)-.29*E(f,185,197)+.24*spring(f,188,.143,.704)
        grab=(E(f,266,277)-.27*E(f,278,291))+.219*spring(f,281,.143,.719)+.24*E(f,305,326)
        react=.627*spring(f,293,.13,.537)+.24*spring(f,197,.14,.793)
        a=1.-keys;w=grab
        changes={2:(-.047*a+.011*w,-.086+.011*a,-.143-.011*w),
            4:(.062,-.014*a-.031+.026*w+.007*react,-.288-.021*a-.016*w),
            5:(.092+.021*a,.256+.013*w+.031*a,-.117+.037*a+.022*w),
            6:(.0,.424+.066*w,.194+.037*a)}
        current=[q.copy()for q in self.rest]
        for i,v in changes.items():
            R=rot(v);start=current[i][:3,3].copy()
            for j in range(i,len(current)):
                q=current[j];q[:3,:3]=R@q[:3,:3]
                q[:3,3]=start+R@(q[:3,3]-start)
        for i in range(2,7):
            q=self.joints[i]
            basis=np.linalg.inv(current[i-1]@self.axes[i])@current[i]
            q.rotation_euler=Matrix(basis[:3,:3]).to_euler('XYZ')
        return (current[-1]@self.loc)[:3]
    def step(self,f):
        a=self.mov(f)
        self.grip=a
        load=.578+.173*E(f,162,189)+.194*E(f,266,279)
        base={}
        for line,i,j,start,end in self.ties:
            Q=line.set(a+start,self.nodes[i]+end,(.02+.074*(1.-load))*(1.+j*.51),load,f,[(169,14,.038,.89),(198,11,.031,.97),(274,13,.067,.671),(296,11,.032,.931)])
            if j==0:base[i]=Q[0]
        for line,i,j,u,v,slack in self.links:
            line.set(S.points(base[i],u),S.points(base[j],v),slack,load,f,[(280,13,.042,.662)])
        self.accent.data.energy=2.+3.8*load
        if 'checkbrace' in args:
            bpy.context.view_layer.update()
            error=mag((np.array(self.joints[-1].matrix_world)@self.loc)[:3]-a)
            log('R1',f,'position',a.round(4),'gap',error,'project',to_screen(a))
            assert error<1.e-5
