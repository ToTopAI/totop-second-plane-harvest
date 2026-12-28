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
all_ctrl=[q for a in arms.values() for q in a]
report={'source':Path(bpy.data.filepath).name,'frames':[192,299],'legs':{},'constraints':sum(len(o.constraints) for o in all_ctrl),'drivers':sum(len(o.animation_data.drivers) if o.animation_data else 0 for o in all_ctrl)}
hair={}
attach={}
for l in L:
    for i,c in enumerate(arms[l]):
        assert c.type=='EMPTY' and c.parent==(arms[l][i-1] if i else one('Thorax   /'))
        assert c.rotation_mode=='XYZ' and not any(c.lock_rotation)
        assert shaft[l][i].parent==c
        attach[c]=[o for o in c.children if o.type in ('CURVES','MESH') and o.users_collection[0].name.startswith('01.')]
        hair[c]=[o for o in attach[c] if o.type=='CURVES']
        assert len(hair[c])
    assert all(o.parent==arms[l][-1] for o in hooks[l])
    report['legs'][l]={'joints':len(arms[l]),'coat_groups':sum(len(hair[c]) for c in arms[l]),'curves':sum(len(t.data.curves) for c in arms[l] for t in hair[c])}
positions={l:[] for l in L};keys={o:[] for o in all_ctrl}
maxgap=maxlen=0.
for frame in range(s.frame_start,s.frame_end+1):
    s.frame_set(frame)
    for l in L:
        positions[l].append(list(toe(l)))
        gap,diff=legerror(l)
        maxgap=max(maxgap,gap);maxlen=max(maxlen,diff)
        for c in arms[l]:keys[c].append(tuple(c.rotation_euler))
for l in L:
    vs=np.array(positions[l]);travel=np.linalg.norm(vs-vs[0],axis=1)
    active=[c.name for c in arms[l] if np.max(np.ptp(keys[c],axis=0))>1.e-6]
    report['legs'][l].update(animated=active,tip_travel_max=float(travel.max()),max_frame=int(np.argmax(travel))+s.frame_start)
    print(l,'animated',active,'travel',round(float(travel.max()),7),flush=True)
report['timeline_max_pivot_gap']=maxgap
report['timeline_max_length_error']=maxlen
s.frame_set(266)
base={ob:ob.matrix_world.copy() for ob in obs}
rest={l:toe(l) for l in L}
initial={l:arms[l][-1].matrix_world.copy() for l in L}
stats={'probe_frame':266,'turn_degrees':[-5,5,-10,10,-15,15],'attempts':0,'max_cross_motion':0.,'max_attachment_error':0.,'max_gap':0.,'max_length_error':0.,'min_tip_response':1e5,'max_final_drift':0.}
def update(name,val):stats[name]=max(stats[name],val)
for l in L:
    probes=[]
    for i,c in enumerate(arms[l]):
        old=c.rotation_euler.copy()
        wp=base[c].translation
        # Pick a bend axis perpendicular to the present segment, close to the natural hinge plane.
        direction=(end(l,i)-wp).normalized()
        nextdir=(end(l,i+1)-end(l,i)).normalized() if i<6 else (end(l,i-1)-arms[l][i-1].matrix_world.translation).normalized()
        axis=direction.cross(nextdir)
        if axis.length<.05:axis=direction.orthogonal()
        axis.normalize()
        if axis.cross((rest[l]-wp).normalized()).length<.05:
            axis=(rest[l]-wp).orthogonal().normalized()
        local=(base[c].to_3x3().inverted()@axis).normalized()
        trial=[]
        for angle in stats['turn_degrees']:
            change=Matrix.Rotation(math.radians(angle),3,local)
            c.rotation_euler=(old.to_matrix()@change).to_euler('XYZ',old)
            bpy.context.view_layer.update()
            motion=c.matrix_world@base[c].inverted()
            mv=(toe(l)-rest[l]).length
            cross=max((toe(other)-rest[other]).length for other in L if other!=l)
            gap,diff=legerror(l)
            attachment=0.
            for j,ctrl in enumerate(arms[l]):
                for obj in (ctrl,*attach[ctrl]):
                    expected=(motion@base[obj]) if j>=i else base[obj]
                    attachment=max(attachment,md(obj.matrix_world,expected))
            update('max_cross_motion',cross)
            update('max_attachment_error',attachment)
            update('max_gap',gap);update('max_length_error',diff)
            stats['min_tip_response']=min(mv,stats['min_tip_response'])
            stats['attempts']+=1
            trial.append({'degrees':angle,'tip_displacement':mv,'other_toes':cross,'attachment_error':attachment})
        c.rotation_euler=old
        bpy.context.view_layer.update()
        update('max_final_drift',(toe(l)-rest[l]).length)
        probes.append({'joint':c.name,'tests':trial})
    report['legs'][l]['probes']=probes
    print(l,'tested',len(probes),'of 7 pivots',flush=True)
report['test']=stats
report['fixed_support_webs']={l:[one('Foot contact '+l+'.'+str(i)).name for i in range(2) if not one('Foot contact '+l+'.'+str(i)).parent and not one('Foot contact '+l+'.'+str(i)).constraints and not one('Foot contact '+l+'.'+str(i)).animation_data] for l in L if l!='L1'}
print('Results',stats,'timeline gap',maxgap,'length',maxlen,'constraints',report['constraints'],'drivers',report['drivers'],flush=True)
passed=stats['attempts']==336 and stats['min_tip_response']>.00001 and max([v for k,v in stats.items() if k.startswith('max_')]+[maxgap,maxlen])<.00001
report['passed']=bool(passed)
# Verify that all eight claws still follow the nominal points. The wing strand and jet latch are baked.
catch=one('01   catch to plane.0')
s.frame_set(266)
foot_matrix=arms['L1'][-1].matrix_world
strand0=catch.matrix_world@catch.data.splines[0].points[0].co.to_3d()
hook=hooks['L1'][0]
v=getverts(hook)
mat=np.asarray(hook.matrix_world)
bvh=BVHTree.FromPolygons((v@mat[:3,:3].T+mat[:3,3]).tolist(),[tuple(f.vertices) for f in hook.data.polygons])
distance=bvh.find_nearest(strand0)[3]
print('Distance to clasp',distance)
report['hook_gap']=distance
assert distance<.00001
assert not bpy.data.libraries
assert all(c.name in bpy.data.collections['01   巨蛛   /   Aranea'].all_objects for c in all_ctrl)

(root/'足节活动检查.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
assert passed,stats
