"""Bind the full hero animation, weight-bearing web and the engaged haul line."""
from lib import *
import silk as S
def animclear(o):
    if o.animation_data:o.animation_data_clear()
def point(o,p):return arr(o.matrix_world@V(p))
class Skirt:
    """Re-route an original footpad into the local cross-braces without changing
    the fixed ends. Keep the loose knot in the web when the leg releases it."""
    def __init__(self,k,n):
        self.k=k;self.n=n;self.items=[]
        for o in list(sc.objects):
            if not o.name.startswith(('Root > '+n,'Foot contact '+n,n+' filament','Cross brace '+n)):continue
            if o.type=='MESH':
                P=o.data.vertices;v=np.empty(len(P)*3,'f');P.foreach_get('co',v)
                t=np.repeat(np.linspace(0.,1.,len(P)//9),9)
                near=1.-t
                if o.name.startswith('Cross'):
                    q=int(o.name[-3:]) if o.name[-3:].isdigit() else 0
                    u=sin(.11*(q+1));near=(1.-t)*(1.-u)+t*(1.-(1-u)*.939)
                attr='co'
            else:
                P=o.data.attributes['position'].data
                v=np.empty(len(P)*3,'f');P.foreach_get('vector',v)
                near=np.tile(np.linspace(1.,0.,len(P)//len(o.data.curves)),len(o.data.curves))
                attr='vector'
            self.items.append((o,P,attr,v.reshape(-1,3).copy(),near[:,None]))
    def set(self,d,f,release):
        for o,P,attr,v,n in self.items:
            Q=v+n*d
            if release:
                dt=np.maximum(0.,f-release-10.*(1.-n))
                Q=Q+(.044*np.exp(-.158*dt)*np.sin(.927*dt)*np.sin(pi*n))*arr([.51,0,1.])
            P.foreach_set(attr,np.ascontiguousarray(Q,'f').ravel())
            o.data.update_tag()
class Socket:
    def __init__(self,label,seeds,anchors,r,ma=S.gloss,bright=False,thick=1.):
        self.cords=[];self.label=label
        self.orig=arr(anchors);self.connect=[]
        g=np.random.default_rng(seeds)
        for i,p in enumerate(anchors):
            n=(21 if bright else 11) if i==0 else 11
            w=.043 if i==0 else .058
            for j in range(2 if bright or i==0 else 1):
                sz=r*(1. if i==0 else .73)*(1 if j==0 else .407)
                mat=ma if j==0 else (S.wash if i!=1 else S.shade)
                tie=S.Bundle(label+' | load %d.%d'%(i,j),n,sz*thick,w*(1. if j==0 else 2.64),seeds+121*i+17*j,mat,48)
                self.cords.append((tie,i,j,.043+.046*j+g.uniform(.0,.052)))
        for k in range(17 if bright else 5):
            u=g.uniform(.048,.69);v=u*g.uniform(.77,1.243)
            i=int(g.integers(len(anchors)));h=(i+1)%len(anchors)
            self.connect.append((S.Bundle(label+' | guard',2,g.uniform(.00054,.0023),.012,seeds+1758+k,S.wash,22),i,h,u,v,g.uniform(.04,.23)))
    def set(self,p,f,events,stress):
        D={}
        for h,i,j,dip in self.cords:
            a=h.set(p,self.orig[i],dip*(1.-stress*.72),stress,f,events)
            if not j:D[i]=a[0]
        for b,i,j,u,v,d in self.connect:
            b.set(S.points(D[i],u),S.points(D[j],v),d*(1.-stress*.401),stress,f)
        self.knot=arr(self.cords[0][0].o.data.attributes['position'].data[0].vector)
class Weave:
    def __init__(self,A):
        self.A=A
        self.lay={}
        self.refs={}
        self.old={}
        self.stops={int(i):(int(first),int(last),D)for i,first,last,*D in A['steps']}
        for i,nm in enumerate(A['labels']):
            if i in [0,1]:continue
            self.old[i]=Skirt(i,nm)
            if i not in self.stops: continue
            first,last,D=self.stops[i];side=1. if i%2 else -1.
            p=A['grip'][last-150,i]
            v=arr([side*5.3,2.446,-2.413]);w=arr([side*3.115,.761,2.596])
            if i==2:w=arr([-3.8,1.4,1.316])
            # The leading leg steps onto a line that is already in the picture.
            # The two upper braces climb into the previous canopy.
            anchors=[p+v,p+w,p+arr([side*3.39,.228,-4.72])]
            if i in (6,7):anchors=[p+v,p+arr([side*4.31,2.119,2.143])]
            self.lay[i]=Socket('进步 · '+nm,9271+67*i,anchors,.00371 if i<=3 else .00214,S.gloss if i<=3 else S.wash,i<=3)
        self.junc=[]
        self.junc.append(Socket('滞留 · 近测',57471,[[-6.9,-3.95,-4.389],[-5.3,-2.16,.71]],.003,S.wash))
        self.junc.append(Socket('收束 · 压弯',54741,[[-3.176,-4.63,-7.894],[-5.091,-3.186,-2.044],[-4.009,-2.044,1.809]],.00631,S.gloss,True))
        self.junc.append(Socket('下扑 · 接足',17342,[[-4.793,-7.517,-9.401],[-4.29,-7.314,-4.655]],.00468,S.gloss,True))
    def set(self,f):
        a=f-150;grip=self.A['grip'][a];pad=[]
        P=self.A['grip'][:,0]
        for i,target in self.old.items():
            hit=self.stops.get(i);dx=grip[i]-self.A['old'][a,i]
            if hit is None or f<=hit[0]:
                pad.append((i,grip[i],target))
                target.set(dx,f,None)
            else:target.set((E(f,hit[0],hit[0]+5)+.43*spring(f,hit[0],.161,.61))*arr([(-1.)**(i+1)*.056,.146,.176]),f,hit[0])
            if not hit:continue
            start,end,delta=hit
            p=self.A['grip'][max(end,f)-150,i]
            stress=.215+.751*E(f,end,end+5)-.081*E(f,end+6,end+17)
            self.lay[i].set(p,f,[(end,9.,.119 if i<=3 else .077,.744)],stress)
            if f>=end:pad.append((i,p,self.lay[i]))
        # The leading claw grasps three distinct pieces of the web over the shot.
        exits=[168,344,451];takes=[150,188,370]
        self.active=[]
        for j,knot in enumerate(self.junc):
            lo=takes[j];hi=exits[j]
            p=P[min(hi,max(lo,f))-150].copy()
            if f>hi:
                p+=arr([-.11,.126,.183])*(E(f,hi,hi+6)+.37*spring(f,hi,.147,.684))
            force=.21+.722*(E(f,lo,lo+5)-E(f,hi,hi+6))-.109*(E(f,lo+9,lo+15)-E(f,hi,hi+6))
            knot.set(p,f,[(lo,11.,.158,.69),(hi,9.,-.116,.681),(275,13.,.078,.729)] if j==1 else [(lo,11.,.14,.67),(hi,11.,-.121,.78)],force)
            if lo<=f<=hi:
                self.active.append(knot);pad.append((0,p,knot))
        self.pad=pad
class Performer:
    def __init__(self,core,solver):
        self.solver=solver;self.core=core;self.brace=core.brace
        bpy.context.view_layer.update()
        with np.load(ROOT/'work/cache/performance.npz')as fa:self.A={k:fa[k] for k in fa.files}
        self.objects=[obj(n+'.%d '%k) for n in self.A['labels'] for k in range(1,8)]
        self.head=[obj(n) for n in self.A['parts']]
        self.jet=obj('JET   /')
        self.actors=self.head+self.objects+[self.jet]
        self.parents=[self.actors.index(o.parent) if o.parent in self.actors else -1 for o in self.actors]
        self.inverse=arr([np.linalg.inv(arr(o.matrix_parent_inverse)) for o in self.actors])
        # All matrices are in metres of the authored rig. Retain the original
        # local relationship of the six silk fans, including their tail ramps.
        self.fans=[obj('梳丝 · '+str(k))for k in range(6)]
        self.sit=[point(o,(0.,0.,1.))for o in self.fans]
        self.under=[arr(self.jet.matrix_world.inverted()@V(x))for x in self.sit]
        self.sling=arr(sc['sling_rest'])-arr(sc['jet_rest'])
        self.loc=arr(sc['front_contact'])-arr(sc['foot_rest'])
        for o in self.actors+self.fans:
            animclear(o);o.rotation_mode='QUATERNION'
        self.net=Weave(self.A)
        self.red=obj('Last light   /')
        self.brightness=self.red.data.energy
        self.origin=arr(self.red.location)
        self.neck=arr([-.183,-.083,.203])
        self.diffusers=[(o,arr(o.location),o.data.energy)for o in CAM.all_objects if o.type=='LIGHT' and o.name.startswith(('Wet ridges','Grazing edge','Fang blade','Ocular slit','Narrow crest','Fiber bounce','Raking dusk','Web opening'))]
        self.start_glint=[(o,arr(o.location))for o in CAM.all_objects if o.type=='LIGHT' and o.name.startswith(('Eyespot','Cornea pin','Catchlight'))]
    def set(self,f):
        assert 150<=f<450
        A=self.A;a=f-150
        M=np.concatenate((A['palps'][a],A['layers'][a].reshape(56,4,4),A['jet'][a:a+1],np.eye(4)[None]))
        q=self.inverse@np.linalg.inv(M[self.parents])@M[:-1]
        for o,m in zip(self.actors,q):
            o.location=m[:3,3];o.rotation_quaternion=Matrix(m[:3,:3]).to_quaternion()
        self.brace.grip=A['grip'][a,0]
        self.net.set(f)
        self.h=A['grip'][a,1];self.p=A['sling'][a]
        self.M=M
        self.update_strands(f)
        for i,o in enumerate(self.fans):
            front=self.p if i==2 else self.h
            back=self.p if i==0 else self.sit[i] if i<3 else (M[-2]@np.r_[self.under[i],1.])[:3]
            r=V(back-front)
            w=.372+.045*cos(f*.109)*.72
            o.location=front;o.rotation_quaternion=r.to_track_quat('Z','Y');o.scale=(w,w,r.length)
        self.red.location=self.origin+self.p-arr([-.115,-1.562,-2.214])
        step=self.A['center'][a]-self.neck
        for o,xy in self.start_glint:o.location=xy+step
        # Broad reflected light spills over the next gallery of the nest.
        for o,xy,energy in self.diffusers:
            o.location=xy+step*(.73+.206*E(f,303,349))
            o.data.energy=energy*(.76+.24*E(f,168,193)+.56*E(f,318,354)-.14*E(f,387,415))
    def update_strands(self,f):
        for tag,o,guide,j,u in self.solver.record:
            p=o.data.splines[0].points
            source=arr([q.co[:3] for q in p[:len(u)]])
            if tag=='Te':
                end=self.h-arr(next(t[2].data.splines[0].points[-1].co[:3] for t in self.solver.record if t[0]=='Te' and t[3]==0))
                out=source+u[:,None]*end
                v=u/(.012+.988*u)
                gain=arr([sum(spring(f,h+16*(1.-x)**.42,.179,.857)*amp for h,amp in [(186.,.151),(212.,.13),(330.,.105),(370.,.228)])for x in v])
                out+=((.012+.988*u)*np.sin(pi*v)*gain)[:,None]*arr([.515,.0,1.])
            else:
                b=self.p if tag=='03' else self.h
                edge=self.p if tag=='01' else self.sit[1] if tag=='02' else self.sit[2]
                master=next(t[2] for t in self.solver.record if t[0]==tag and t[3]==0).data.splines[0].points
                out=source+(1.-u[:,None])*(b-arr(master[0].co[:3]))+u[:,None]*(edge-arr(master[-1].co[:3]))
                phase=arr([sum(spring(f,h+x*7,.196,.824)*amp for h,amp in [(187,.037),(210,.022),(333,.056),(370,.073)])for x in u])
                out+=(np.sin(pi*u)*phase)[:,None]*arr([.35,0.,.62 if tag!='01' else .103])
            for i,pt in enumerate(out):p[i].co=(*pt,1.)
            o.data.update_tag()
    def proof(self,f):
        a=f-150;A=self.A
        world=arr([arr(o.matrix_world) for o in self.actors])
        error=np.max(abs(self.M[:-1]-world))
        pin=self.brace.loc
        q=(np.array(self.brace.joints[-1].matrix_world)@pin)[:3]
        h=point(self.objects[13],self.loc);sling=point(self.jet,self.sling)
        allpins=[mag(q-A['grip'][a,0]),mag(h-self.h),mag(sling-self.p),mag(h-arr(self.fans[0].matrix_world.translation)),mag(sling-point(self.fans[0],(0,0,1)))]
        load=[]
        for i,p,k in self.net.pad:
            if hasattr(k,'knot'):v=k.knot
            else:
                o=obj('Foot contact '+A['labels'][i]+'.0')
                v=arr([o.matrix_world@q.co for q in o.data.vertices[:9]]).mean(0)
            allpins.append(mag(A['grip'][a,i]-v));load.append(str(A['labels'][i]))
        for tag,ob,guide,j,u in self.solver.record:
            if j or tag=='Te':continue
            qs=ob.data.splines[0].points
            allpins.append(mag((h if tag!='03' else sling)-arr(qs[0].co[:3])))
            if tag=='01':allpins.append(mag(sling-arr(qs[-1].co[:3])))
        assert max(max(allpins),error)<1.e-5,(f,error,allpins)
        return dict(pins=float(max(allpins)),hierarchy=float(error),support=load+['L1'],head=to_screen(self.A['center'][a]),thorax_xyz=self.A['center'][a].tolist(),fore=to_screen(q),grasp=to_screen(h),sling=to_screen(sling),toe=[to_screen(v)for v in A['grip'][a]])
