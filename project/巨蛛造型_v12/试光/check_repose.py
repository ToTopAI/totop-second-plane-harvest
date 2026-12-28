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

s.frame_set(266)
from mathutils import Euler
# New local sockets are determined against the original distal leg positions.
# Only the inner two segments of each foreleg are repositioned.
s.frame_set(266)
angle=Euler((.247,.337,.342),'XYZ').to_matrix()
offset=Vector((-.183,-.083,.203))
def mirror(v):return Vector((-v.x,v.y,v.z))
def unit(x):return x.normalized()
def local(p):return angle.inverted()@(p-offset)
def glob(p):return angle@p+offset
pC1=local(arms['L1'][2].matrix_world.translation)
pC2=mirror(local(arms['R1'][2].matrix_world.translation))
# Intersect the two spheres of allowed trochanter positions so left and right retain equal lengths.
c=.5*(pC1+pC2)
a0,b0=arms['L1'][0]['rest_length'],arms['L1'][1]['rest_length']
r0=math.sqrt(b0**2-(pC1-c).length**2)
axis=unit(pC1-pC2)
side=unit(axis.cross(Vector((0.,0.,1.))))
nn=unit(side.cross(axis))
def solve(z,hint):
    h=(z-c.z)/nn.z
    v=math.sqrt(r0*r0-h*h)
    b=min([c+h*nn+t*v*side for t in (-1.,1.)],key=lambda k:(k-Vector((1.192,-1.1,-.154))).length)
    a=b+unit(Vector(hint)-b)*a0
    return a,b
def retarget(z=.18,hint=(.845,-.67,.300)):
    a,b=Vector((.916,-.526,.371)),Vector((0.,0.,0.))
    print('new sockets',list(a),list(b),flush=True)
    for l in ['L1','R1','L4']:
        chain=arms[l][1:] if l=='L4' else arms[l]
        prev=[t.matrix_world.translation.copy() for t in chain[:3]]
        A=glob(a if l=='L1' else mirror(a))
        target=glob(Vector((1.228,-1.042,.491) if l=='L1' else (-1.489,-.943,.338)))
        if l=='L4':
            A=prev[0]
            target=glob(Vector((1.515,1.217,.237)))
        a0,b0=chain[0]['rest_length'],chain[1]['rest_length']
        C=prev[2]
        line=C-A
        half=(line.length**2+a0*a0-b0*b0)/(2*line.length)
        pivot=A+line.normalized()*half
        per=target-pivot
        B=pivot+(per-per.project(line)).normalized()*math.sqrt(a0*a0-half*half)
        print('B',l,list(local(B)),flush=True)
        new=[A,B,C]
        for i,ctrl in enumerate(chain[:2]):
            p,q=prev[i:i+2]
            n,e=new[i:i+2]
            assert abs((q-p).length-(e-n).length)<.00001
            rot=(q-p).rotation_difference(e-n).to_matrix().to_4x4()
            delta=Matrix.Translation(n)@rot@Matrix.Translation(-p)
            if i==0 and l!='L4':
                v=unit(e-n)
                mat=Matrix.Identity(3)*.795+Matrix(tuple(tuple(.205*v[j]*v[k] for j in range(3)) for k in range(3)))
                delta=Matrix.Translation(n)@mat.to_4x4()@Matrix.Translation(-n)@delta
            children=list(ctrl.children)
            ctrl.location=n
            for child in children:
                child.matrix_parent_inverse=Matrix.Translation(-n)
                if child.type=='EMPTY':continue
                assert child.data.users==1 and child.location.length<.0001
                if child.type=='MESH':
                    child.data.transform(delta)
                    child.data.update()
                elif child.type=='CURVES':
                    pos=child.data.attributes['position'].data
                    coords=np.empty(len(pos)*3,dtype=np.float32)
                    pos.foreach_get('vector',coords)
                    P=np.asarray(delta)
                    value=coords.reshape(-1,3)@P[:3,:3].T+P[:3,3]
                    pos.foreach_set('vector',np.asarray(value,dtype=np.float32).ravel())
                    child.data.update_tag()
                else:raise RuntimeError(child.type)
            shaft[l][i+int(l=='L4')]['end_point']=list(e)
        bpy.context.view_layer.update()
        assert (chain[2].matrix_world.translation-prev[2]).length<1e-5
        print(l,'joint length and socket residuals',legerror(l),flush=True)
retarget(.178,(.925,-.533,.362))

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
entire=test_probes([-15.,15.])
report={'frame':266,'tracked_solids':len(role),'baseline':rest,'candidate_pairs':len(pairs),'rotations':entire,'rotation_hits':sum(bool(x) for x in entire.values())}
print('Collision probes',len(entire),'hits',report['rotation_hits'],flush=True)
frames={}
for f in [192,266,283,299]:
    s.frame_set(f)
    dynamic={o for o in role if md(o.matrix_world,transforms[o])>0.000001}
    frames[f]=crossings(dynamic,True)
report['frames']=frames
report['frame_hits']=sum(bool(x) for x in frames.values())
print('Frames',len(frames),'with hits',report['frame_hits'],flush=True)
(root/'前足大幅试验.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
