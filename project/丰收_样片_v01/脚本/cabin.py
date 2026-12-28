from lib import *
import silk as S
### existing cabin elements are in actual depth, around 0.085 scene units from the lens.
def float_aim():
    hero.animation_data_clear();ff.animation_data_clear()
    if hasattr(ff.dof,'animation_data_clear'):ff.dof.animation_data_clear()
def noLights():
    for ob in CAM.objects:
        if ob.type=='LIGHT' and not ob.name.startswith(('Fuselage beacon','Cloud bounce on wet panels')):off(ob)
class Cabin:
    def __init__(self):
        self.wing=empty('机翼 · 独立颤振',env)
        self.rim=empty('密封条 · 内参',env)
        self.w=material('Wing box   /   wet')
        self.s=material('Wing box   /   brushed')
        self.flash=obj('Fuselage beacon')
        self.fill=obj('Cloud bounce on wet panels')
        self.flash.data.animation_data_clear()
        self.flash.parent=self.wing;self.fill.parent=self.wing
        self.stuck=[]
        for ob in WING.objects:
            if ob.name.startswith(('Port gasket','Window','Faint cabin')):ob.parent=self.rim
            else:ob.parent=self.wing
            if ob.name.startswith(('Snagged','Feathering')):self.stuck.append(ob)
        self.hub=arr((.093,-23.921,.048))
        self.location=arr((0,0,0))
        self.M=np.eye(3)
        # Flat dark trim outside the pressure seal catches stray wide-angle rays.
        seal=material('Window   /   seal')
        z=np.linspace(-15,15,201)
        x=(-3.419+.0135*z**2)*.085/22.77
        p=xyz(x,-24+.085,.09+z*.085/22.77)
        p2=p.copy();p2[:,0]=-.082;p2[:,1]+=.0009
        loft('舷窗 · 内框衬底',np.stack((p+arr((-.00167,.00031,0)),p2),1),seal,env,self.rim)
        # Seal at the opposite side only enters the most extreme view.
        q=xyz((4.23-.012*z*z)*.085/22.77,-24+.085,.09+z*.085/22.77)
        q2=q.copy();q2[:,0]=.082
        loft('舷窗 · 后缘',np.stack((q,q2),1),seal,env,self.rim)
        # true parallax; trim remains fixed to the airframe
    def daylight(self,sun):
        shader(self.w,'MIX_SHADER').inputs[0].default_value=.062+.779*sun
        shader(self.s,'MIX_SHADER').inputs[0].default_value=.091+.727*sun
        sw=shader(self.w)
        sw.inputs['Base Color'].default_value=(.15,.166,.202,1)
        self.fill.data.energy=.0055+.232*sun
    def beacon(self,f):
        self.flash.data.energy=.000156+.016*sum(bump(f,k-3,k,k+4)for k in range(16,630,31))
    def anchor(self,p):
        return arr(p)@self.M.T+self.location
    def shift(self,offset=(0.,0.,0.),angle=(0.,0.,0.),drop=(0.,0.,0.),slide=(0,0,0)):
        r=rot(angle);self.M=r
        off=arr(offset)+arr(drop)+self.hub-r@self.hub
        self.location=off
        self.wing.location=off;self.wing.rotation_euler=angle
        self.rim.location=arr(offset)+arr(slide)
def cloudlight(high=True,name='Aperture · volumetric clouds',depth=72.,rangex=7.,rangez=12.,texture='sky2100',plane=True):
    ima=cache/(texture+'.npy')
    A=np.load(ima);A[:,:,3]=1.
    h,w=A.shape[:2]
    im=bpy.data.images.new(name,width=w,height=h,alpha=True,float_buffer=True)
    im.colorspace_settings.name='Non-Color'
    im.pixels.foreach_set(A.astype('f').ravel());im.update()
    m,t,o=mat(name)
    nt=n(t,'ShaderNodeTexImage',-237,55);nt.image=im;nt.extension='EXTEND'
    lum=n(t,'ShaderNodeEmission',311,51)
    lin(t,nt,0,lum,0);lin(t,lum,0,o,0)
    if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
    P=[space(x,z,depth)for x,z in [(-rangex,-rangez),(rangex,-rangez),(rangex,rangez),(-rangex,rangez)]]
    card=mesh(name,P,[[0,1,2,3]],m,env,None,False)
    uv=card.data.uv_layers.new()
    for i,v in enumerate([(0,0),(1,0),(1,1),(0,1)]):uv.data[i].uv=v
    card.visible_diffuse=False;card.visible_shadow=False;card.visible_volume_scatter=False;card.visible_transmission=False
    return card,lum.inputs[1],m
def backing(name,vertices,ma,c=None,parent=None):
    return plain(mesh(name,vertices,[[0,1,2,3]],ma,c or env,parent,False))

def wingp(u,v,h=0):
    u,v=np.broadcast_arrays(np.array(u),np.array(v))
    x=-2.668+6.953*u+.865*v+.48*u*v+.262*np.exp(-24*v-42*u)
    z=-3.989-.772*u-(1.529+6.145*u)*v-.71*v*v-.199*np.exp(-17*v-32*u)-.084*np.exp(-23*v)
    # Dihedral and trailing edge. Re-project the loft onto an almost horizontal airfoil.
    alt=.0388+.0028*u-.00094*np.sin(v*3.141)**.66+.00062*np.exp(-83*v)
    d=(alt*22.77)/(.09-z)
    return xyz(x*d/22.77,-24+d,.09-alt+.0001+h*d/22.77)

def extend(cab):
    # The reference frame cropped the root of the real wing. Continue the same
    # airfoil and ribs out of view when the camera switches to the wide lens.
    def tile(lo,hi,ma,n):
        v,u=np.meshgrid(np.linspace(lo,hi,n),np.linspace(1.33995,3.57,83))
        loft('Extended panel',wingp(u,v),ma,env,cab.wing)
    tile(.049,1,cab.w,94)
    tile(0,.049,cab.s,23)
    mat=material('Wing box   /   joint')
    for u in [1.193,1.439,1.874,2.047,2.611]:
        rr=wingp(u,np.linspace(.054,.994,73),.0089)
        strands('Frame extension',rr[None],.000033,mat,env,cab.wing)
    for v in [.049,.129,.163,.343,.586,.617,.658,.871]:
        rr=wingp(np.linspace(1.208,2.983,102),v,.0089)
        strands('Seam extension',rr[None],.000039,mat,env,cab.wing)
