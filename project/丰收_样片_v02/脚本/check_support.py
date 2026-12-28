"""Reads a live, evaluated rig. No render and no scene file writes."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lib import *
from mathutils.bvhtree import BVHTree
import shotB as B
names=['Coxa','Trochanter','Femur','Patella','Tibia','Metatarsus','Tarsus']
legs=[x+str(i)for i in range(1,5)for x in 'RL']
rods={l:[obj(l+'   /   '+t) for t in names]for l in legs}
control={l:[obj(l+'.%d '%t)for t in range(1,8)]for l in legs}
rest=np.array([a['rest_length'] for a in control['R1']])
def vec(o):return arr(o.matrix_world.translation)
def point(o):return arr(o.matrix_world@V(o['end_point']))
def detail(o):
    v=np.empty(len(o.data.vertices)*3,'f');o.data.vertices.foreach_get('co',v)
    m=np.array(o.matrix_world)
    return v.reshape(-1,3)@m[:3,:3].T+m[:3,3]
def tree(q):
    return BVHTree.FromPolygons(detail(q),[tuple(p.vertices) for p in q.data.polygons])
support=B.brace
other=[q for l in legs if l!='R1' for q in rods[l]]
bound={a:detail(a) for a in other}
static={};faults=[];gaps=[];samples=[];checks=0
for frame in range(150,406):
    sc.frame_set(frame);support.step(frame)
    bpy.context.view_layer.update()
    p=[vec(q) for q in control['R1']]+[point(rods['R1'][-1])]
    length_error=abs(mag(np.diff(p,axis=0))-rest).max()
    joint_error=mag(arr(p[1:])-arr([point(q) for q in rods['R1']])).max()
    hookgap=mag((np.array(support.joints[-1].matrix_world)@support.loc)[:3]-support.grip)
    a=arr(support.ties[0][0].o.data.attributes['position'].data[0].vector)
    strandslip=mag(a-support.grip)
    a=arr(p)
    samples.append([frame,length_error,joint_error,hookgap,strandslip,*support.grip])
    if frame in [154,177,185,197,217,245,271,277,289,296,310,328,358,395]:
        # Check all non-neighbour shafts after moving the overhanging leg.
        for k,i in enumerate(rods['R1'][2:],2):
            v=detail(i)
            lo=v.min(0);hi=v.max(0)
            t=None
            for j in other+rods['R1'][:k-1]:
                v1=detail(j)
                if np.any(v1.min(0)>hi) or np.any(v1.max(0)<lo):continue
                if t is None:t=tree(i)
                b=tree(j)
                checks+=1
                if t.overlap(b):faults.append([frame,i.name,j.name])
x=np.array(samples)
R={'frames':len(x),'units':'one local unit = 90 m','max_length':x[:,1].max(),'max_joint':x[:,2].max(),'max_hook_gap':x[:,3].max(),'max_slip':x[:,4].max(),'max_distal_speed_per_frame':float(mag(np.diff(x[:,5:],axis=0)).max()),'pairwise_BVH_tests':checks,'nonadjacent_overlaps':faults}
log('RESULT',R)
p=ROOT/'review'/'R1_pin_and_rebound.json'
R['data']=samples
p.write_text(json.dumps(R,ensure_ascii=False,indent=1),encoding='utf-8')
assert x[:,1:5].max()<1e-5 and not faults
