"""Read a native rest pose, shafts, loaded grip, jaw pivots and sheet knots."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lib import *
import shotB as B
from clutch import Bake
from mathutils.bvhtree import BVHTree
cb=Bake(B)
labels=[s+str(k) for k in range(1,5) for s in 'RL']
parts=['Thorax   /','Abdomen   /']+[n+s for s in 'RL' for n in ['Chelicera.','Fang.','Palp.base.','Palp.tibia.','Palp.tarsus.']]
bone=[obj(l+'.%d '%i)for l in labels for i in range(1,8)]
frames=list(range(150,327))+[338,372,396,430,449]
rest=[];contact=[];extra=[];coords=[];jet=obj('JET   /')
def pin(t):
    if t=='L1':return arr(bone[13].matrix_world@(V(sc['front_contact'])-V(sc['foot_rest'])))
    if t=='R1':return B.brace.grip
    m=obj('Foot contact '+t+'.0')
    return arr([m.matrix_world@p.co for p in m.data.vertices[:9]]).mean(0)
def segment(o):
    return arr([o.matrix_world@v.co for v in o.data.vertices])
for f in frames:
    sc.frame_set(f);cb.pre();B.bearing(f);bpy.context.view_layer.update()
    rest.append(arr([o.matrix_world for o in bone]).reshape(8,7,4,4))
    contact.append(arr([pin(l)for l in labels]))
    extra.append(arr([obj(n).matrix_world for n in parts]))
    coords.append(arr(jet.matrix_world))
    if f==300:
        print('NATIVE',rest[-1][0,0].round(5),extra[-1][0].round(5))
        for i,l in enumerate(labels):
            pts=np.vstack([rest[-1][i,:,:3,3],contact[-1][i]])
            q=obj(l+'   /   Main hook')
            p=segment(q)
            bvh=BVHTree.FromPolygons(p,[list(t.vertices)for t in q.data.polygons])
            grip=bvh.find_nearest(V(pts[-1]))
            print('reach',l,pts[-1].round(4),'length',round(mag(np.diff(pts,axis=0)).sum(),3),'span',round(mag(pts[0]-pts[-1]),3),'nearest',round(grip[3],5))
        for o in [obj('Foot contact L2.0'),obj('Root > L2'),obj('Cross brace L2')]:
            if o.type=='CURVES':
                print(o.name,len(o.data.curves),len(o.data.points),arr(o.data.points[0].position).round(3),arr(o.data.points[-1].position).round(3))
            else:
                print(o.name,len(o.data.vertices),segment(o)[:9].mean(0).round(4),segment(o)[-11:-2].mean(0).round(4))
print('drift on head',np.abs(arr(extra)-extra[0]).max(),'jet',np.abs(arr(coords)-coords[0]).max(),'joint',np.abs(arr(rest)[:,1:]-rest[0][1:]).max())
np.savez(ROOT/'work/cache/native150.npz',labels=labels,bones=rest,hook=contact,parts=parts,head=extra,jet=coords,frames=frames,sling=arr(sc['sling_rest'])-arr(sc['jet_rest']))
