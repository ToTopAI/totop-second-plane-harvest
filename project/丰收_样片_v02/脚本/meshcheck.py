import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lib import *
from mathutils.bvhtree import BVHTree
args['newstance']='1'
import shotB as B
from clutch import Barbs,Bake
barbs=Barbs()
geometry=Bake(B)
from perform import Performer
live=Performer(B,geometry)
B.bearing=live.set
extras={o:t for t,o,j in barbs.items}
from itertools import combinations
sc.camera=hero
sc.render.resolution_x=720
sc.render.resolution_y=1280
sc.render.resolution_percentage=100
S=B.brace
bones=['Coxa','Trochanter','Femur','Patella','Tibia','Metatarsus','Tarsus']
legs=[x+str(i)for i in range(1,5)for x in 'RL']
segments={};rods={};ctrl={}
for side in legs:
    rods[side]=[obj(side+'   /   '+z)for z in bones]
    ctrl[side]=[obj(side+'.%d '%k)for k in range(1,8)]
    for k,m in enumerate(rods[side]):
        segments[m]=(side,k)
        segments[obj('Hinge '+side+'.'+str(k))]=(side,k)
        if k:segments[obj('Condyle '+side+' '+str(k))]=(side,k)
    for name in ['Main hook','Paired hook']+(['Inner retaining spur']if side=='L1'else[]):
        segments[obj(side+'   /   '+name)]=(side,7)
for o in list(sc.objects):
    if o.type=='MESH' and o.name.startswith(('Prosoma ','Opisthosoma ','Cornea   /','Limbus ','Orbital pad ','Paturon   /','Hook   /','Palp L.','Palp R.','Palpal claw')):
        segments[o]=('',-1)
for item in extras:segments[item]=('ridges',-1)
def probe(a,b):
    sa,i=segments[a];sb,j=segments[b]
    if 'ridges' in (sa,sb):
        t,other=(a,b) if a in extras else (b,a)
        if other==extras[t]:return False
        if other in extras and extras[t]==extras[other]:return False
        return True
    if not sa and not sb:return False
    if sa and sb and sa!=sb and i==0 and j==0:return False
    if sa==sb:return abs(i-j)>=2
    if (sa and i==0 and b.name.startswith('Prosoma '))or(sb and j==0 and a.name.startswith('Prosoma ')):return False
    return True
names=list(segments)
pairs=np.array([(i,j)for i,j in combinations(range(len(names)),2) if probe(names[i],names[j])],int)
A,Bi=pairs.T
def geom(o):
    a=np.empty(3*len(o.data.vertices),'f')
    o.data.vertices.foreach_get('co',a)
    return a.reshape((-1,3)).astype(float)
points=[geom(o)for o in names]
localbox=np.stack([np.stack([p.min(0),p.max(0)])for p in points])
center=.5*(localbox[:,1]+localbox[:,0])
half=.5*(localbox[:,1]-localbox[:,0])
face_table={}
def tree(i,m):
    if i not in face_table:face_table[i]=[tuple(f.vertices)for f in names[i].data.polygons]
    a=points[i]@m[:3,:3].T+m[:3,3]
    return BVHTree.FromPolygons(a.tolist(),face_table[i])
rest=arr([x['rest_length']for x in ctrl['R1']])
def ppos(o):return arr(o.matrix_world.translation)
def curvepos(o,k):return arr(o.matrix_world@o.data.splines[0].points[k].co.to_3d())
def att(ob,key,basis):
    return arr(ob.matrix_world@(V(sc[key])-V(sc[basis])))
obL=ctrl['L1'][-1]
jet=obj('JET   /')
c1=obj('01   catch to plane.0');c2=obj('02   catch to wall.0')
c3=obj('03   plane to valley.0');c4=obj('Tension to our wing 00')
fan=obj('梳丝 · 0')
restWing=arr(sc['wing_anchor'])
base_lens=None;start=None
outer=0;inner=0;faults=[];newframes=[];bounds=[];peak=0.
# Rigid transforms that repeat across consecutive samples are reused.
cache={}
socket_contacts={}
compact='jointprobe' in args
from collections import Counter
badpairs=Counter()
sequence=range(150,450,int(args.get('step','1')))
for f in sequence:
    sc.frame_set(f)
    geometry.pre()
    if 192<=f<300:B.frame(f)
    else:B.bearing(f)
    bpy.context.view_layer.update()
    proof=live.proof(f)
    mats=arr([arr(o.matrix_world)for o in names])
    C=np.einsum('ijk,ik->ij',mats[:,:3,:3],center)+mats[:,:3,3]
    H=np.einsum('ijk,ik->ij',abs(mats[:,:3,:3]),half)
    candidates=(abs(C[A]-C[Bi])-(H[A]+H[Bi])).max(1)<=1.e-7
    fine={}
    for i,j in pairs[candidates]:
        outer+=1
        for k in (i,j):
            if k not in fine:
                p=points[k]@mats[k,:3,:3].T+mats[k,:3,3]
                fine[k]=(p.min(0),p.max(0))
        if np.any(fine[i][0]>fine[j][1])or np.any(fine[j][0]>fine[i][1]):continue
        inner+=1
        for k in (i,j):
            if k not in cache or not np.array_equal(cache[k][0],mats[k]):cache[k]=(mats[k].copy(),tree(k,mats[k]))
        hit=cache[i][1].overlap(cache[j][1])
        if hit:
            a,b=names[i],names[j]
            # The proximal cuticle and the teeth share an attachment.
            # Record its location separately, including the outermost
            # cross-section that comes into contact with the same socket.
            if b in extras and a.name.startswith('Paturon') and a.name[-1]==extras[b].name[-1]:
                facet=[q for p,q in hit]
                rings=[q//14 if q<210 else (0 if q==210 else 15) for q in facet]
                x=socket_contacts.setdefault(b.name,dict(first=f,last=f,min_ring=15,max_ring=0,count=0))
                x['last']=f;x['count']+=1
                x['min_ring']=min(x['min_ring'],min(rings))
                x['max_ring']=max(x['max_ring'],max(rings))
            else:
                badpairs[(a.name,b.name)]+=1
                faults.append([f,a.name,b.name,len(hit)])
    ll=[];jj=[]
    for l in legs:
        P=arr([ppos(t)for t in ctrl[l]])
        Q=arr([arr(z.matrix_world@V(z['end_point']))for z in rods[l]])
        R=abs(mag(Q-P)-arr([x['rest_length']for x in ctrl[l]])).max()
        joint=mag(Q[:-1]-P[1:]).max()
        ll.append(R);jj.append(joint)
    bounds.append([f,max(ll),max(jj),proof['pins'],proof['hierarchy'],len(proof['support'])])
    if len(bounds)%10==1:log('CHECK',f,len(faults),'Faults',faults[-1:] if faults else '-')
q=arr(bounds)
report=dict(surfaces=len(names),samples=len(q),pairs=len(pairs)*len(q),bounds_tests=outer,narrow=inner,special=socket_contacts,
    faults=faults,max_length_error=q[:,1].max(),max_gap=q[:,2].max(),max_slip=q[:,3].max(),max_pose_drift=q[:,4].max(),min_support=int(q[:,5].min()),bounds=bounds)
(ROOT/'review'/(args.get('name','contact_v2')+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=1),'utf8')
log('Contact',q[:,1:5].max(0),'Support',report['min_support'],'Faults',len(faults))
log('Other',badpairs)
assert not faults and np.max(q[:,1:5])<1e-5
