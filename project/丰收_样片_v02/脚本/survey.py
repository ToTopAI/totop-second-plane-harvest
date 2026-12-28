import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lib import *
import shotB as B
import clutch
cb=clutch.Bake(B)
seen=set()
def marker(o):
    return o.name+"  · "+(o.parent.name if o.parent else "-")+" "+str(arr(o.matrix_world.translation).round(4))+" "+str(arr(o.matrix_world.to_scale()).round(5))+" "+("key" if o.animation_data else "-")
def print0(o):
    if o in seen:return
    seen.add(o);print(marker(o),o.type)
for f in (299,326,358,395,415,440):
    sc.frame_set(f);cb.pre();B.frame(f);bpy.context.view_layer.update()
    print('frame',f,'R1',B.brace.grip)
    if f==326:
        for o in [*BEAST.all_objects,*WEB.all_objects,*JET.all_objects]:
            if o.type=='EMPTY' or o.parent is None:print0(o)
        print('sc',[str(k)+' '+str(list(v) if type(v).__name__=='IDPropertyArray' else v)[:300]for k,v in sc.items() if k!='cycles'])
        for o in WEB.all_objects:
            if o.type=='CURVE' and o.name[-1] in '0 ':
                p=o.data.splines[0].points
                print('silk',o.name,'points',len(p),arr([o.matrix_world@q.co.to_3d()for q in (p[0],p[-1])]).round(4).ravel())
        for side in ['L','R']:
            for i in range(1,5):
                name=side+str(i)
                q=obj(name+'   /   Main hook')
                a=arr([q.matrix_world@v.co for v in q.data.vertices]).reshape(36,42,3).mean(1)
                print('hook',name,a[[0,10,19,35]].round(4).ravel())
        rest={o.name:arr(o.matrix_world)for o in list(BEAST.all_objects)+list(WEB.all_objects)+list(JET.all_objects)if o.type=='EMPTY' or o.animation_data}
    if f>326:
        print('moved',[(n,round(float(np.max(np.abs(arr(sc.objects[n].matrix_world)-r))),6))for n,r in rest.items() if np.max(np.abs(arr(sc.objects[n].matrix_world)-r))>1e-6][:30])
