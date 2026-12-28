"""Light continuity checks on physical cords of the 06 unit."""
from lib import *
import shotH as H
c=H.G.root.C.captive
p=H.live
def frame(f):
    H.frame(f)
    bpy.context.view_layer.update()
    if 'testbars' in args:
        if f<362:
            for tag,o,guide,j,u in H.G.solver.record:
                if tag not in ('Te','01'):o.hide_render=True
            for o in p.fans[1:3]:o.hide_render=True
        else:
            for lamp,en in c.lights:lamp.data.energy=0
    if 'lightprobe' not in args:return
    # Project geometry through the same camera, including the phone roll.
    d=bpy.context.evaluated_depsgraph_get()
    mat=arr(hero.calc_matrix_camera(d,x=720,y=1280)@hero.matrix_world.inverted())
    def proj(X):
        P=X@mat[:,:3].T+mat[:,3]
        return (.5+P[...,:2]/P[...,3:]*arr([.5,-.5]))*arr([720,1280])
    def project_text(x):return str(proj(arr(x)).round(1))
    for k,o in enumerate(p.fans):
        log(k,o.name,o.type,project_text([point(o,(0,0,0)),point(o,(0,0,1))]),[m.name for m in o.data.materials])
    log('key',project_text(p.p),project_text(p.h))
    grab=[]
    for tag,o,guide,j,u in H.G.solver.record:
        if j>0:continue
        X=arr([pt.co[:3] for pt in o.data.splines[0].points])
        log(tag,o.name,[m.name for m in o.data.materials],o.data.bevel_depth,'radius',np.round([z.radius for z in list(o.data.splines[0].points)[:4]],4),project_text(X[[0,len(X)//2,-1]]))
    test=[[315,614],[332,610],[385,599],[292,622]] if f<=360 else [[478,681],[478,668],[509,672],[510,659],[301,458],[310,457],[344,444],[510,688]]
    L=[o for o in sc.objects if o.type=='LIGHT' and not o.hide_render and o.data.type=='AREA']
    def lamps(x):
        K=[]
        for o in L:
            A=arr(o.matrix_world.inverted())
            m=A[:3,:3]@x+A[:3,3]
            w=o.data.size*.5;h=o.data.size_y*.5 if o.data.shape=='RECTANGLE' else w
            if abs(m[0])<w*1.17 and abs(m[1])<h*1.17:
                K.append((o.name,round(float(m[2]),5),round(o.data.energy,3)))
        return sorted(K,key=lambda z:abs(z[1]))[:3]
    P=c.sling
    S=arr(P.matrix_world)
    v=np.empty((len(P.data.points),3),'f')
    P.data.attributes['position'].data.foreach_get('vector',v.ravel())
    X=v.reshape(c.fixedSling.shape)@S[:3,:3].T+S[:3,3]
    u=proj(X)
    for xy in test:
        ds=u[:,1:]-u[:,:-1]
        q=np.clip(np.sum((xy-u[:,:-1])*ds,axis=-1,keepdims=True)/(1e-12+np.sum(ds*ds,axis=-1,keepdims=True)),0,1)
        err=mag(u[:,:-1]+q*ds-xy)
        a,b=np.unravel_index(err.argmin(),err.shape)
        hit=lerp(X[a,b],X[a,b+1],q[a,b])
        log('Sling',xy,a,b,'err',round(err[a,b],2),hit.round(3),'lamps',lamps(hit))
    for point0 in (p.p,p.h):
        log('Key lights',point0.round(2),lamps(point0))
    log('Web',[(o.name,o.type,len(o.data.materials)if hasattr(o.data,'materials')else 0) for o in WEB.all_objects if not o.hide_render and not o.name.startswith(('01','02','03','Te','梳丝'))][:38])
def point(o,x):return arr(o.matrix_world@V(x))
