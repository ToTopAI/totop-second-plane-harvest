"""Inspect the linked collection and solid geometry in the two scenes without re-saving the .blend."""
import bpy,sys,math,json,itertools
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view as project
s=next(s for s in bpy.data.scenes if s.name.startswith('05 '))
other=next(s for s in bpy.data.scenes if s.name.startswith('12 '))
bpy.context.window.scene=s
s.frame_set(266)
D=Path(__file__).resolve().parents[1]
objects=list(s.objects)
def one(prefix):
    q=[o for o in objects if o.name.startswith(prefix)]
    assert len(q)==1,(prefix,len(q))
    return q[0]
def pts(o,mut=True):
    p=np.empty(len(o.data.vertices)*3,np.float32)
    o.data.vertices.foreach_get('co',p)
    p=p.reshape((-1,3))
    m=np.asarray(o.matrix_world)
    return (p@m[:3,:3].T + m[:3,3]) if mut else p
def newtree(o):
    return BVHTree.FromPolygons(pts(o).tolist(),[f.vertices[:] for f in o.data.polygons],all_triangles=False)
trees={}
def tree(o):
    if o.name not in trees:trees[o.name]=newtree(o)
    return trees[o.name]
segments=['Coxa','Trochanter','Femur','Patella','Tibia','Metatarsus','Tarsus','Main hook']
arms={}
for side in 'LR':
    for i in range(1,5):
        lab=side+str(i)
        arms[lab]=[one(lab+'   /   '+s) for s in segments]
thor=one('Prosoma ');abd=one('Opisthosoma ')
report={'frame':266,'articulation':{},'intersections':[],'ocular_sightlines':{}}
def check(a,b):
    if tree(a).overlap(tree(b)):
        report['intersections'].append([a.name,b.name])
        print('Cross',a.name,b.name)
for key,objs in arms.items():
    for idx,o in enumerate(objs):
        check(o,abd)
        if idx>=1:check(o,thor)
        for e in objs[idx+2:]:check(e,o)
    for other_key,others in arms.items():
        if key>=other_key:continue
        for i,o in enumerate(objs):
            for j,e in enumerate(others):
                if i+j==0:continue # coxal sockets share their base, within the carapace
                check(o,e)
for i in range(1,5):
    lens={}
    for a in 'LR':
        lab=a+str(i)
        pivots=[one(lab+'.'+str(j)+'  ').matrix_world.translation for j in range(1,8)]
        e=arms[lab][-2]
        # Exact tarsus length is at the socket centre, not the overhanging lip.
        last=e.matrix_world @ Vector(e['end_point'])
        d=[(x-y).length for x,y in zip(pivots[1:]+[last],pivots)]
        lens[lab]=d
    vals=np.array(list(lens.values()))
    err=float(np.max(abs(vals[0]-vals[1])))
    report['articulation'][i]={'lengths':lens,'difference':err}
    print('Pair',i,'error %.8f'%err)
camera=s.camera.matrix_world.translation
for co in [u for u in objects if u.name.startswith('Cornea')]:
    center=Vector(pts(co).mean(0))
    direction=(center-camera).normalized()
    a=tree(co).ray_cast(camera,direction)[3]
    blocks=[]
    for o in [thor]+[x for x in objects if x.name.startswith(('Orbital pad ','Limbus ','Meniscus ','Paturon   /'))]:
        r=tree(o).ray_cast(camera,direction)[3]
        if r and r<a:blocks.append(o.name)
    report['ocular_sightlines'][co.name]=dict(centre=list(project(s,s.camera,center)),blockers=blocks)
    if blocks:print('eye obscured',co.name,blocks)
assert all(arm in other.objects for arm in [o.name for lst in arms.values() for o in lst])
# Test the real contact in the front foot every frame using coordinates in the foot joint frame.
hook=one('L1   /   Main hook')
aux=one('L1   /   Paired hook')
root=one('L1.7 ');jet=one('JET   /')
touch=Vector(s['front_contact'])-Vector(s['foot_rest'])
u=root.matrix_world @ touch
anchors=[tree(ob).find_nearest(u)[3] for ob in [hook,aux,one('L1   /   Inner retaining spur')]]
report['grasp_clearance']=anchors
print('Touch to hooks',anchors)
flight=one('Fuselage   /')
tooths=[o for o in objects if o.name.startswith('Hook   /')]
solids=[hook,aux,one('L1   /   Inner retaining spur'),*tooths,one('L1   /   Tarsus')]
min_air=float('inf')
raw_xyz={o.name:pts(o,False) for o in solids}
for f in range(192,300):
    s.frame_set(f)
    fpos=jet.matrix_world.translation
    for obj in solids:
        m=np.asarray(obj.matrix_world)
        p=raw_xyz[obj.name]@m[:3,:3].T+m[:3,3]
        min_air=min(min_air,float(np.min(np.linalg.norm(p-np.asarray(fpos),axis=1))))
    assert not newtree(tooths[0]).overlap(newtree(tooths[1]))
report['minimum_distance_to_jet_centre']=min_air
report['airframe_radius']=float(np.max(np.linalg.norm(pts(flight)-np.asarray(jet.matrix_world.translation),axis=1)))
print('Jet radius and min separation',report['airframe_radius'],min_air)
# Actual dimensions in metres of the saved prop in its current pose.
s.frame_set(266)
metres=float(s.unit_settings.scale_length)
tips={}
for limb,bones in arms.items():
    tip=pts(bones[-1]).reshape((36,42,3))[-1].mean(0)
    tips[limb]=tip
pairs={k+'-'+j:float(np.linalg.norm(u-v)*metres) for k,u in tips.items() for j,v in tips.items() if k<j}
far=max(pairs,key=pairs.get)
size={}
for obj in objects:
    if obj.name.startswith('Cornea'):
        q=pts(obj).reshape(70,-1,3)
        rad=np.linalg.norm(q-np.mean(q,axis=1,keepdims=True),axis=-1)
        size[obj.name]=float(np.max(rad)*2*metres)
tube=pts(flight).reshape((72,50,3)).mean(1)
hull=float(np.linalg.norm(tube[-1]-tube[0])*metres)
report['scale_study']={'frame':266,'unit_metres':metres,'longest_toe_chord_m':pairs[far],'toes':far,
    'eye_diameters_m':size,'jet_fuselage_length_m':hull,'relative_span':pairs[far]/hull}
print('Scale study',report['scale_study'])
(D/'几何校验.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('Crossings',len(report['intersections']))
assert min_air>report['airframe_radius']
assert not report['intersections']
assert not any(r['blockers'] for r in report['ocular_sightlines'].values())
assert max(p['difference'] for p in report['articulation'].values())<1e-5
assert anchors[0]<1e-5
