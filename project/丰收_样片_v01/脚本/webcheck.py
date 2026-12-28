import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lib import *
import shotD as unit
def review(f):
    sc.frame_set(f)
    unit.frame(f)
    bpy.context.view_layer.update()
    cam=unit.hero
    wc=np.array(cam.matrix_world.inverted())
    shots=[]
    for q in sc.objects:
        if q.type!='CURVES' or q.hide_render or '防御毛' in q.name or not q.visible_camera:continue
        if len(q.data.curves)>42000:continue
        d=q.data
        if not d.attributes.get('radius'):continue
        count=len(d.points);n=len(d.curves)
        if count%n:continue
        T=np.empty(count*3,'f')
        d.attributes['position'].data.foreach_get('vector',T)
        v=T.reshape(n,-1,3)[:,[0,-1],:].reshape(-1,3)
        mat=wc@np.array(q.matrix_world)
        p=v@mat[:3,:3].T+mat[:3,3]
        z=-p[:,2]
        x=.5+p[:,0]/z/.295081967
        y=.5-p[:,1]/z/.524590164
        # Dark ends, identified from a native frame of the exterior.
        tar=[(.25,.132),(.522,.196),(.675,.335),(.792,.401),(.921,.544),(.479,.254),(.629,.563)]
        e=np.array([((x-h)**2+(y-j)**2*3.16)**.5 for h,j in tar])
        e[:,z<.01]=100.
        r=np.empty(count,'f');d.attributes['radius'].data.foreach_get('value',r)
        rr=r.reshape(n,-1)[:,[0,-1]].ravel()
        px=rr*np.linalg.norm(mat[:3,0])/z/.295*720*2.
        e[:,px<.085]=100.
        for i in range(len(tar)):
            idx=e[i].argmin()
            if e[i,idx]>.076:continue
            k=np.where(e[i]<.033)[0]
            shots.append((i,round(e[i,idx],3),q.name,int(len(k)),[round(float(w),3)for w in (x[idx],y[idx],z[idx],px[idx])]))
    for i in range(len(tar)):print('test',i,tar[i],sorted(q for q in shots if q[0]==i)[:3])
review(487)
