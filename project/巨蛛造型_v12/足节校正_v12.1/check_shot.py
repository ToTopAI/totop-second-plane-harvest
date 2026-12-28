"""Read-only check of the saved study. Run with Blender 5.2 in background."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene
D=Path(__file__).resolve().parent
objs=list(s.objects)
def one(prefix):
    v=[o for o in objs if o.name.startswith(prefix)]
    assert len(v)==1,(prefix,[o.name for o in v[:8]])
    return v[0]
def cam(o):
    return tuple(round(x,5) for x in world_to_camera_view(s,s.camera,Vector(o)))
def wc(o,k):
    return o.matrix_world @ o.data.splines[0].points[k].co.to_3d()
def att(ob,pt,rest):
    return ob.matrix_world @ (Vector(s[pt])-Vector(s[rest]))
assert s.frame_start==192 and s.frame_end==299 and s.render.fps==24
assert s.camera.name.startswith('A ')
assert len([o for o in objs if o.name.startswith('Cornea')])==8
assert len([o for o in objs if o.name.startswith('Hook   /')])==2
legs={}
for a in 'LR':
    for i in range(1,5):
        prefix=a+str(i)+'.'
        joints=[o for o in objs if o.name.startswith(prefix) and o.type=='EMPTY']
        assert len(joints)==7,[o.name for o in joints]
        legs[prefix[:2]]=len(joints)
o=one('L1.7 ');jet=one('JET   /');c1=one('01   catch to plane.0')
c2=one('02   catch to wall.0');c3=one('03   plane to valley.0');c4=one('Tension to our wing 00')
s.frame_set(192)
fan=one('梳丝 · 0')
camera0=s.camera.location.copy()
l0=s.camera.data.lens
angles=[]
report={'scene':s.name,'frames':[192,299],'fps':s.render.fps,'step_leg_joints':legs,
 'eyes':8,'fangs':2,'objects':len(objs),'native_coat_strands':sum(o.get('fiber_count',0) for o in objs if o.type=='CURVES' and '01.5' in o.users_collection[0].name),'checkpoints':{}}
bad=[]
maxerr=0
maxtravel=0
for f in range(192,300):
    s.frame_set(f)
    a=att(o,'front_contact','foot_rest');b=att(jet,'sling_rest','jet_rest')
    err=max((p-q).length for p,q in [(a,wc(c1,0)),(b,wc(c1,-1)),(a,wc(c2,0)),(b,wc(c3,0)),(a,wc(c4,-1)),(Vector(s['wing_anchor']),wc(c4,0))])
    # Check the start and end of the attached flyaway strands as well as the tension curves.
    err=max(err, (fan.matrix_world.translation-a).length,
            (fan.matrix_world@Vector((0.,0.,1.))-b).length)
    maxerr=max(err,maxerr)
    maxtravel=max(maxtravel,(s.camera.location-camera0).length)
    ratio=s.camera.data.lens/l0
    xy=cam(b);uvw=cam(a)
    if not(0<xy[0]<1 and 0<xy[1]<1 and 0<uvw[0]<1 and 0<uvw[1]<1):bad.append(f)
    if f in [192,200,202,222,231,242,246,252,266,268,272,278,283,294,299]:
        report['checkpoints'][f]={'magnification':round(ratio,3),'foot_xyz':list(a),'jet_sling_xyz':list(b),'foot_in_frame':uvw,'sling_in_frame':xy,'front_wing':cam(s['wing_anchor']),'endpoint_error':err}
assert maxerr<1e-5 and maxtravel<1e-5 and not bad,(maxerr,maxtravel,bad)
assert not bpy.data.libraries
assert len(bpy.data.scenes)==2
assert o.name in bpy.data.collections['01   巨蛛   /   Aranea'].all_objects
assert not [im for im in bpy.data.images if im.source=='FILE' and im.filepath and not im.packed_file]
report.update({'max_endpoint_error_scene_units':maxerr,'max_camera_travel':maxtravel,'outside':bad,'external_images':0,'checked':108})
(D/'舷窗动作校验.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
print('QA OK',report['checked'],maxerr,maxtravel,report['native_coat_strands'],len(objs))
if 'proof' in sys.argv:
    pref=bpy.context.preferences.addons['cycles'].preferences
    try:
        pref.compute_device_type='OPTIX'
        pref.get_devices()
        for d in pref.devices: d.use=d.type=='OPTIX'
        s.cycles.device='GPU' if any(d.use for d in pref.devices) else 'CPU'
    except Exception:s.cycles.device='CPU'
    s.render.use_persistent_data=True
    s.render.resolution_x=720;s.render.resolution_y=1280
    s.cycles.samples=32
    for x in (202,266):
        s.frame_set(x)
        s.render.filepath=str(D/('舷窗_'+str(x)+'.png'))
        bpy.ops.render.render(write_still=True,scene=s.name)
