"""Read-only examination. Run on the V12 file through Blender in background. No file saves."""
from pathlib import Path
import bpy,numpy as np,math,json
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
s=next(x for x in bpy.data.scenes if x.name.startswith('05 '))
bpy.context.window.scene=s
root=Path(__file__).resolve().parent
obs=list(s.objects)
def one(name):
    items=[x for x in obs if x.name.startswith(name)]
    assert len(items)==1,(name,[x.name for x in items][:4])
    return items[0]
L=[a+str(j) for j in range(1,5) for a in 'LR']
segments=['Coxa','Trochanter','Femur','Patella','Tibia','Metatarsus','Tarsus']
arms={l:[one(l+'.'+str(j)+' ') for j in range(1,8)] for l in L}
shaft={l:[one(l+'   /   '+j) for j in segments] for l in L}
hooks={l:[one(l+'   /   '+h) for h in ('Main hook','Paired hook')] for l in L}
def getverts(o):
    v=np.empty(len(o.data.vertices)*3,np.float32)
    o.data.vertices.foreach_get('co',v)
    return v.reshape((-1,3))
tip={l:Vector(getverts(hooks[l][0])[-42:].mean(0)) for l in L}
def toe(l):
    return hooks[l][0].matrix_world @ tip[l]
def end(l,i):
    bone=shaft[l][i]
    return bone.matrix_world @ Vector(bone['end_point'])
def md(a,b):
    return max(abs(r) for row in (a-b) for r in row)
def legerror(l):
    return max((end(l,i)-arms[l][i+1].matrix_world.translation).length for i in range(6)),max(abs((end(l,i)-arms[l][i].matrix_world.translation).length-ctrl['rest_length']) for i,ctrl in enumerate(arms[l]))
role={}
for limb in L:
    nodes=shaft[limb]+hooks[limb]+([one('L1   /   Inner retaining spur')] if limb=='L1' else [])
    for k,o in enumerate(nodes):role[o]=(limb,min(k,7))
    for k in range(7):role[one('Hinge '+limb+'.'+str(k))]=(limb,k)
    for k in range(1,7):role[one('Condyle '+limb+' '+str(k))]=(limb,k)
head=one('Prosoma ');abd=one('Opisthosoma ')
for o in obs:
    if o in (head,abd) or (o.type=='MESH' and o.name.startswith(('Cornea   /','Limbus ','Orbital pad ','Paturon   /','Hook   /','Palp L.','Palp R.','Palpal claw'))):
        role[o]=('',-1)
geom={}
for o in role:
    geom[o]=(getverts(o),[tuple(f.vertices) for f in o.data.polygons])
def state(o):
    m=np.asarray(o.matrix_world)
    v=geom[o][0]@m[:3,:3].T+m[:3,3]
    return [v.min(0),v.max(0),v,None]
def tree(o,snap):
    if snap[3] is None:
        snap[3]=BVHTree.FromPolygons(snap[2].tolist(),geom[o][1],all_triangles=False)
    return snap[3]
base={o:state(o) for o in role}
transforms={o:o.matrix_world.copy() for o in role}
pairs=[]
for a,(l,i) in role.items():
    if not l: continue
    for b,(m,j) in role.items():
        if m==l:
            if j<i+2:continue
        elif m:
            if m<l or (i+j==0 and l[1]!='1' and m[1]!='1'):continue
        elif i==0 and b==head: continue
        pairs.append((a,b))
def crossings(moved,allpairs=False):
    updated={o:state(o) for o in moved}
    issues=[]
    for a,b in pairs:
        if not (allpairs or a in moved or b in moved):continue
        if not allpairs and (a in moved and b in moved): continue
        sa=updated.get(a,base[a]);sb=updated.get(b,base[b])
        if (sa[0]>sb[1]).any() or (sb[0]>sa[1]).any():continue
        n=len(tree(a,sa).overlap(tree(b,sb)))
        if n:issues.append((a.name,b.name,n))
    return issues
def test_probes(angles):
    results={}
    for l in L:
        for i,c in enumerate(arms[l]):
            old=c.rotation_euler.copy()
            wp=c.matrix_world.translation
            direction=(end(l,i)-wp).normalized()
            nextdir=(end(l,i+1)-end(l,i)).normalized() if i<6 else (end(l,i-1)-arms[l][i-1].matrix_world.translation).normalized()
            axis=direction.cross(nextdir)
            if axis.length<.05:axis=direction.orthogonal()
            axis.normalize()
            if axis.cross((toe(l)-wp).normalized()).length<.05:
                axis=(toe(l)-wp).orthogonal().normalized()
            local=(c.matrix_world.to_3x3().inverted()@axis).normalized()
            subset={item for item,(limb,idx) in role.items() if limb==l and idx>=i}
            for angle in angles:
                change=Matrix.Rotation(math.radians(angle),3,local)
                c.rotation_euler=(old.to_matrix()@change).to_euler('XYZ',old)
                bpy.context.view_layer.update()
                results[l+'.'+str(i+1)+'@'+str(angle)]=crossings(subset)
            c.rotation_euler=old
            bpy.context.view_layer.update()
        print(l,'issues',[(k,v) for k,v in results.items() if k.startswith(l) and v][:4],flush=True)
    return results
rest=crossings(set(),True)
print('BASE',len(role),len(pairs),rest,flush=True)
entire=test_probes([-5.,5.,-10.,10.,-15.,15.])
report={'frame':266,'tracked_solids':len(role),'baseline':rest,'candidate_pairs':len(pairs),'rotations':entire,'rotation_hits':sum(bool(x) for x in entire.values())}
print('Collision probes',len(entire),'hits',report['rotation_hits'],flush=True)
frames={}
for f in range(192,300):
    s.frame_set(f)
    dynamic={o for o in role if md(o.matrix_world,transforms[o])>0.000001}
    frames[f]=crossings(dynamic,True)
report['frames']=frames
report['frame_hits']=sum(bool(x) for x in frames.values())
print('Frames',len(frames),'with hits',report['frame_hits'],flush=True)
(root/'足节穿插检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')

assert not rest and report['rotation_hits']==report['frame_hits']==0
