"""The relative track past a bound airliner. Units match aero.py.
The captive jet rocks on the sling and is never billboarded to the camera."""
import numpy as np
from math import cos,sin,pi
def R(a,b,c):
    sa,ca=sin(a),cos(a);sb,cb=sin(b),cos(b);sc,cc=sin(c),cos(c)
    return np.array([[cb*cc,sa*sb*cc-ca*sc,ca*sb*cc+sa*sc],[cb*sc,sa*sb*sc+ca*cc,ca*sb*sc-sa*cc],[-sb,sa*cb,ca*cb]])
def e(t,a,b):
    x=min(1.,max(0.,(t-a)/(b-a)));return x*x*(3.-2.*x)
def path(f):
    t=f-414
    u=t/24.
    # The passenger aircraft is dropping. A pitched, slung airframe rises
    # from behind its near wing, with a heavily damped check on the bridle.
    x=.087-.073*u+.072*max(0.,-u-.1)**1.7
    z=-.694+.245*u-.183*min(0.,u)**2-.155*max(.0,u)**2+.057*e(f,380,405)*(1.-e(f,405,422))
    d=1.291-.178*u+.071*u*u
    pulse=max(0.,t+3.)
    echo=np.exp(-.086*pulse)*sin(.249*pulse)
    sway=e(f,375,421)-.26*e(f,421,449)
    M=R(-.508,0.,0.)@R(.512-.541*e(f,393.,427.)+.061*echo,-.68+.128*sway+.026*echo,.491+.31*sway+.019*echo)
    at=np.array([x,d,z+.014*echo])
    return at*.882,M
if __name__=='__main__':
    import pathlib
    root=pathlib.Path(__file__).resolve().parents[1];data=np.load(root/'work/cache/frustum.npz'); rig=np.load(root/'work/cache/performance.npz')
    O=np.array([0,-24,.09])
    model=np.array([[-.262,0.,-.005],[-.14,0.,.0],[0,0,0],[.231,0,.093],[.111,-.211,.024],[.111,.211,.024],[-.068,-.079,-.021],[-.068,.079,-.021]])
    for f in [355,370,381,390,395,400,405,411,416,421,427,433,439,446]:
        P=data['matrix'][f-300]
        tip=data['tip'][f-300];far=rig['grip'][f-150,1];org,M=path(f)
        pt=model@M.T+org+O
        q=(np.vstack([pt,tip,far])@P[:,:3].T)+P[:,3];q=q[:,:2]/q[:,3:]*np.array([.5,-.5])+.5
        h=q[-2:];direction=h[1]-h[0];w=np.linalg.norm(direction)
        orn=np.array([-direction[1],direction[0]])/w
        gap=((q[:-2]-h[0])@orn)
        print(f,'Pass',q[[0,2,3,4,5]].round(2).ravel(),'wire',h.ravel().round(2),'gap',gap.round(2))
