"""Sun-facing skin for the passenger's own wing. All seams, fasteners,
edge strips, drain marks and inspection covers are in the wing frame."""
from lib import *
from cabin import wingp
def cast(label,c,rough=.45,metal=.34):
    m=paint(label,c,rough,1.458,metal,1753,.156,.399,.127)
    tree=m.node_tree; bs=shader(m)
    uv=n(tree,'ShaderNodeTexCoord',-1101,142)
    bend=n(tree,'ShaderNodeTexNoise',-743,526)
    bend.inputs['Scale'].default_value=64.7
    bend.inputs['Detail'].default_value=5.3
    bend.inputs['Roughness'].default_value=.56
    lin(tree,uv,'Object',bend,'Vector')
    bu=n(tree,'ShaderNodeBump',-57,665)
    bu.inputs['Strength'].default_value=.086;bu.inputs['Distance'].default_value=.0013
    inp=bs.inputs['Normal'].links[0].from_node
    lin(tree,inp,0,bu,'Normal')
    lin(tree,bend,'Fac',bu,'Height')
    lin(tree,bu,0,bs,'Normal')
    return m
class Airfoil:
    def __init__(self,cab):
        self.cab=cab
        self.key=cast('Dull aluminium · spotted',(.106,.121,.146),.428,.46)
        self.leading=cast('Brushed aluminium · edge',(.084,.103,.117),.27,.746)
        self.inset=cast('Service panels · dull',(.091,.101,.136),.398,.41)
        self.tab=cast('Slats · strip',(.131,.142,.164),.451,.304)
        self.stain=paint('Panel · run',(.082,.088,.109),.545,1.44,.28,993,.039,.43,.181)
        self.rivet=paint('Tungsten · skin',(.039,.047,.054),.319,1.47,.631,1675.,.095,.27,.113)
        self.joint=paint('Seam in shade',(.038,.041,.055),.541,1.48,.24)
        for ob in WING.objects:
            if ob.name.startswith('Wing   /   upper'):ob.data.materials[0]=self.key
            elif ob.name.startswith(('Wing   /   lead','End cap')):ob.data.materials[0]=self.leading
            elif ob.name.startswith(('Rib','Lap seam')):
                ob.data.materials[0]=self.joint
                ob.data.bevel_depth*=.591
            elif ob.name.startswith('Rivet row'):ob.data.materials[0]=self.rivet
        g=np.random.default_rng(6570)
        # Flap tracks, a second leading-edge band, and slight differences in
        # the finish across the inspection plates. No flat screen decal layer.
        P=cab.wing
        for i,(u0,u1,v0,v1,m) in enumerate([
            (.002,.981,.0498,.0563,self.leading),(.0,.382,.128,.166,self.tab),
            (.383,.711,.345,.581,self.inset),(.17,.381,.352,.593,self.tab),
            (.011,.979,.609,.616,self.leading),(.081,.622,.661,.87,self.inset),
            (.38,.922,.062,.129,self.tab),(.539,.876,.164,.344,self.tab)]):
            u,v=np.meshgrid(np.linspace(u0,u1,41),np.linspace(v0,v1,16))
            loft('Plated surface %02d'%i,wingp(u,v,.00541),m,WING,P,True)
        holes=[];circles=[];det=[]
        def bolts(u,v):
            k=wingp(u,v,.0091)
            holes.append(np.stack([k,k+arr((0,.000014,.000017))],1))
        for u in [.021,.167,.383,.664,.913]:
            for a in [-1,1]:
                v=np.linspace(.063,.911,49)
                bolts(u+a*.00469,v)
                if a<0:
                    rr=wingp(u-.00207,np.linspace(.054,.968,61),.0091)
                    strands('Raised lip',rr[None],.000014,self.leading,WING,P)
        for v in [.062,.119,.179,.336,.354,.613,.671,.86]:
            bolts(np.linspace(.004,.947,99),v+.006)
        # Routed access covers seen at an angle on the upper surface.
        for u0,v0,r0,r1 in [(.211,.244,.018,.033),(.613,.249,.0171,.028),(.824,.249,.015,.024),(.523,.477,.019,.033)]:
            az=np.linspace(0,tau,44)
            circles.append(wingp(u0+r0*np.cos(az),v0+r1*np.sin(az),.0131))
            az=az[::4];bolts(u0+.8*r0*np.cos(az),v0+.75*r1*np.sin(az))
            det.append(wingp(np.linspace(u0-.0035,u0+.0035,7),v0,.013))
        strands('Fastener holes',np.concatenate(holes),.000082,self.rivet,WING,P)
        strands('Circular access panels',arr(circles),.000022,self.joint,WING,P)
        strands('Quarter-turn slots',arr(det),.000054,self.rivet,WING,P)
        # Small fluid streaks downstream of the joints.
        smears=[]
        rng=np.random.default_rng(9162117)
        for j in range(161):
            q=rng.choice([.049,.127,.169,.341,.617,.861])
            u0=rng.uniform(.0,.981);t=np.linspace(0.,1.,9)
            smears.append(wingp(u0+.0021*t,q+t*rng.uniform(.008,.093),.00861))
        strands('Drainage traces',arr(smears),rng.uniform(.000014,.000051,(len(smears),1))*(1.-.88*t),self.stain,WING,P)
        self.sliver=lamp('Day · sloped reflection',(-.0423,-23.438,.171),(-.004,-23.836,.051),.142,.061,.145,(.989,.879,.712),.965)
        self.sliver.data.shape='ELLIPSE';self.sliver.light_linking.receiver_collection=WING
        self.flat=lamp('Day · luminous sky',(.049,-23.65,.125),(.013,-23.835,.051),.053,.283,.221,(.648,.821,1.),.788)
        self.flat.light_linking.receiver_collection=WING
    def animate(self,f):
        k=1.-E(f,102,123)
        self.sliver.data.energy=.007+.312*k
        self.sliver.location.x=-.056+.018*E(f,0,107)
        self.flat.data.energy=.006+.062*k
        self.cab.fill.data.energy=.003+.031*k
        self.cab.flash.data.energy*=.31+.46*(1.-k)
