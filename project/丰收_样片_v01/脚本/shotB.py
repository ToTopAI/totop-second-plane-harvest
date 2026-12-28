"""Full-detail 12.1 and secondary motion down the two load paths.
The original rig and keys stay intact. Only the interior samples of the
animated strands get a displacement, so the live endpoints stay locked."""
from lib import *
sc.frame_set(192)
if 'oldbrace' not in args:
    from support import Brace
    brace=Brace()
def bearing(f):
    if 'oldbrace' not in args:brace.step(f)
winglamp=obj('Fuselage beacon').data
winglamp.animation_data_clear()
refx=arr((-.150597,-1.56318,-2.338))
strains=[]
for ob in WEB.objects:
    if ob.type!='CURVE':continue
    tag=ob.name[:2]
    if tag not in ('01','02','03','Te'):continue
    pts=ob.data.splines[0].points
    if tag=='Te':
        j=int(ob.name[-2:])
        us=np.array([0,.0034,.008,.015,.033,.084,.24,.56,1.])
        for k,p in enumerate(pts):
            p.radius=(.00838*(1.-us[k])+us[k])*(1.54 if j<3 else 1.)
    else:
        us=np.linspace(0.,1.,len(pts));j=int(ob.name[-1])
    strains.append((tag,ob,j,us))
def strain(f,offset=arr((0,0,0))):
    loaded=E(f,267,278)-.28*E(f,279,287)
    for tag,ob,j,us in strains:
        pts=ob.data.splines[0].points
        for k,u in enumerate(us):
            p=pts[k]
            if tag=='Te':
                # material coordinate after perspective correction
                x=u/(.012+.988*u)
                pulse=.158*spring(f,268+(1-x)**.43*25,.138,.807)+.052*spring(f,197+(1-x)*9,.17,.787)
                w=(.010+(1-loaded)*.023)*sin(4.1*x+.18*f+.09*j)
                z=(pulse+w)*sin(x*pi)*(.012+.988*u)
                d=arr((.47*z,0,z))+offset*(1-u)
            else:
                if k in (0,len(us)-1):continue
                t0={'01':270,'02':269,'03':274}[tag];dist={'01':4.1,'02':10.,'03':9.5}[tag]
                w0=sin(pi*u)
                stretch={'01':1.,'02':3.,'03':3.7}[tag]
                z=w0*stretch*(.018*spring(f,t0+u*dist,.188,.893)+.0081*spring(f,200+u*dist,.188,.827) - (1.-loaded)*.006*(.57+.44*cos(f*.157+u*5+j*.3)))
                d=arr((.57*z,0,z))
            p.co=(*(arr(p.co[:3])+d),1.)
# A slack near strand passing through the shallow plane of focus on the second zoom.
rng=np.random.default_rng(5918)
q=np.linspace(-.37,1.61,105)
s0=np.stack([xyz(lerp(-2.5,2.5,q),0.,-.18-.46*np.sin(pi*q)+1.59*q-.12*k+.011*np.sin(q*22+k)) for k in range(2)])
w=[]
for i in range(21):
    strength=rng.uniform(.002,.057)
    w.append(s0[int(i>12)]+rng.normal(0,strength,3)+np.sin(q*17+rng.uniform(0,tau))[:,None]*rng.normal(0,strength*.36,3))
wisps=strands('Flight line · 失焦',arr(w)*(1.28/22.77),rng.uniform(.000029,.000157,(21,1))*smooth((1.61-q)/.845)*smooth((q+.37)/.76),material('Silk   /   taut'),cables,None)
plain(wisps)
def frame(f):
    bearing(f)
    # shot motion is evaluated after all original keyframes
    lamp=.00013+.015*sum(bump(f,k-3,k,k+4)for k in (171,202,233,264,295,326))
    winglamp.energy=lamp
    wisps.location=O+arr(((f-244)*.00863-.00000564*max(0,238-f)**3,1.28,-.076+.0008*(f-244)))
    wisps.hide_render=f<194 or f>297
    if f>=192:
        strain(f)
