"""Old support stays in the gallery after R1 peels free. Three fraying
groups peel away in succession from the edge of the claw. The second
landing pulls on a continuous branching loop between the two supports."""
from lib import *
import silk as S
class SetDown:
    """There is no yarn glued to a toe moving through clear air."""
    def __init__(self,live):
        self.live=live
        self.old=obj('Grip · 拢丝')
        self.old.parent=None;self.old.matrix_parent_inverse=Matrix.Identity(4)
        self.origin=arr(live.brace.loc[:3])
    def set(self,f):
        a=self.live.A
        i=0 if f<=168 else 1
        k=f if i==0 else max(188,f)
        self.p=self.live.net.junc[i].knot
        R=a['layers'][k-150,0,-1,:3,:3]
        # The yarn bunches up as the two talons compress the incoming fork.
        scale=1. if not i else .051+.949*E(f,185,191)
        locrot(self.old,self.p-scale*(R@self.origin),R,scale)
    def proof(self,f):
        root=arr(self.old.matrix_world@V(self.origin))
        error=float(mag(root-self.p))
        assert error<1.e-5,(f,error)
        return dict(old_wrap=to_screen(root),junction_gap=error)
class Peel:
    def __init__(self,live):
        self.live=live
        self.old=obj('Grip · 拢丝')
        assert self.old.parent==live.brace.joints[-1]
        self.old.parent=None;self.old.matrix_parent_inverse=Matrix.Identity(4)
        self.origin=arr(live.brace.loc[:3])
        self.threads=[]
        for k,(snap,n,ra,width,ma) in enumerate([(353,5,.00238,.0122,S.wash),(355,4,.00293,.0075,S.gloss),(357,3,.00184,.0099,S.wash)]):
            self.threads.append((S.Bundle('脱钩 · %02d'%k,n,ra,width,61133+k,ma,35),snap))
        self.shared=S.Bundle('持续牵丝 · 过渡',9,.00291,.0182,83,S.wash,45)
        self.trunk=S.Bundle('持续牵丝 · 侧网',14,.00361,.0346,4865,S.gloss,62)
        self.bifurcate=S.Bundle('持续牵丝 · 侧网绒',11,.00153,.0675,531,S.wash,56)
        if 'gentle' in args:
            # The brace is seated in the lower bank, clear of the red jet.
            # A subdued scatter inside it leaves the actual loaded line readable.
            self.trunk.o.data.materials[0]=S.wash
            self.bifurcate.o.data.materials[0]=S.dusk
        self.radii=[]
        for cable in (self.shared,self.trunk,self.bifurcate):
            size=cable.o.data.attributes['radius'].data
            z=np.empty(len(size),dtype='f')
            size.foreach_get('value',z)
            if 'gentle' in args and cable is not self.shared:z*=.784
            self.radii.append((cable.o,size,z))
    def set(self,f):
        live=self.live
        v=live.A
        past,present=live.net.junc[1:]
        T=past.knot;U=present.knot
        digit=v['grip'][f-150,0]
        k=min(344,f)-150
        R=v['layers'][k,0,-1,:3,:3]
        opened=E(f,344,354)
        scale=1.-opened*arr([.334,.568,.443])
        off=T-R@(scale*self.origin)
        locrot(self.old,off,R,scale)
        for j,(line,fall) in enumerate(self.threads):
            line.o.hide_render=f<=344
            if f<=344:continue
            # A torn tip recoils from the last actual point of contact.
            # No part of its motion follows the digit after detachment.
            tip=v['grip'][min(f,fall)-150,0]
            r=E(f,fall,fall+4.+.37*j)
            q=spring(f,fall,.267,1.16)
            stub=T+arr([.061+.026*j,-.074,-.177+.033*j])
            end=lerp(tip,stub,r)+arr([-.049,.103,-.117])*q
            line.set(T,end,.008+.061*r,.91-.733*r,f,(),.022*r+.005)
        # Split the pressure wave between the old fork and an oblique brace.
        progress=.012+.988*E(f,300,311)
        for o,attr,radius in self.radii:
            attr.foreach_set('value',radius*progress);o.data.update_tag()
        pull=.66-.412*E(f,344,353)+.619*E(f,370,375)-.109*E(f,375,390)
        self.shared.set(T,U,.058*(1.-.85*pull),pull,f,[(344,8.,.114,.795),(370,-8.,.102,.675)],.0075)
        roof=arr([6.932,-2.813,-8.31 if 'gentle' in args else -2.328])
        self.trunk.set(U,roof,.14*(1.-.83*pull),pull,f,[(349,14.,.077,.698),(370,16.,.162,.792)],.0061)
        self.bifurcate.set(U,roof+arr([.02,.12,.48]),.181*(1.-.839*pull),pull,f,[(349,14.,.079,.697),(370,16.,.146,.78)],.0084)
    def proof(self,f):
        a,b=[k.knot for k in self.live.net.junc[1:]]
        root=arr(self.old.matrix_world@V(self.origin))
        v=self.shared.o.data.attributes['position'].data
        gap=max(mag(root-a),mag(arr(v[0].vector)-a),mag(arr(v[self.shared.q-1].vector)-b))
        for t in (self.trunk,self.bifurcate):
            gap=max(gap,mag(arr(t.o.data.attributes['position'].data[0].vector)-b))
        assert gap<1.e-5,(f,'loose joint',gap)
        record=dict(old_wrap=to_screen(root),junction_gap=float(gap))
        if 'gentle' in args:
            view=bpy.context.evaluated_depsgraph_get()
            camera=arr(hero.calc_matrix_camera(view,x=720,y=1280)@hero.matrix_world.inverted())
            def project(x):
                c=x@camera[:,:3].T+camera[:,3]
                return (.5+c[...,:2]/c[...,3:]*[.5,-.5])*[720,1280]
            line=project(np.linspace(self.live.p,self.live.h,11))
            distance=[]
            for s in [self.trunk,self.bifurcate]:
                a=np.empty((s.n,s.q,3),dtype='f')
                s.o.data.attributes['position'].data.foreach_get('vector',a.ravel())
                pix=project(a)
                rays=pix[:,1:,None,:]-pix[:,:-1,None,:]
                prop=line-pix[:,:-1,None,:]
                u=np.clip(np.sum(prop*rays,axis=-1,keepdims=True)/(1.e-12+np.sum(rays*rays,axis=-1,keepdims=True)),0.,1.)
                distance.append(mag(prop-u*rays).min(axis=(0,1)))
            record['crossing']=dict(red=line[0].round(2).tolist(),gap_px=float(np.min(distance)),side_px=float(np.min(arr(distance)[:,0])))
        return record
