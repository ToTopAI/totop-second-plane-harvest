"""Render an inspection orbit from the actual linked asset, on a fixed pose.
Blender 5.2 background script. Arguments: dry (only test framing), refresh, steps=48.
"""
import bpy,math,sys,json
from pathlib import Path
import numpy as np
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
args={q.split('=')[0]:q.split('=',1)[-1] for q in argv}
out=Path(__file__).resolve().parents[1]/'环视'
out.mkdir(exist_ok=True)
studio=next(s for s in bpy.data.scenes if s.name.startswith('12 '))
bpy.context.window.scene=studio
studio.frame_set(266)
cam=next(o for o in studio.objects if o.name.startswith('D '))
studio.camera=cam
studio.cycles.device='CPU'
try:
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='OPTIX'
    pref.get_devices()
    for dev in pref.devices:dev.use=dev.type=='OPTIX'
    if any(dev.use for dev in pref.devices) and 'cpu' not in args: studio.cycles.device='GPU'
except Exception as exc: print(exc)
rnd=studio.render
rnd.image_settings.file_format='JPEG'
rnd.image_settings.quality=94
rnd.image_settings.color_mode='RGB'
rnd.resolution_x=1150
rnd.resolution_y=874
rnd.resolution_percentage=100
rnd.use_persistent_data=True
studio.cycles.samples=int(args.get('samples',28))
studio.cycles.use_adaptive_sampling=True
studio.cycles.adaptive_threshold=.018
count=int(args.get('steps',48))
target=Vector((0.,.236,-.153))
tilt=math.radians(9)
def seteye(index):
    theta=math.radians(-11.+index*360/count)
    cam.location=target+23.22*Vector((math.sin(theta)*math.cos(tilt),-math.cos(theta)*math.cos(tilt),math.sin(tilt)))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
# Check a common focal length against all viewing directions. Sample hair tips and solids.
samp=[]
for ob in studio.objects:
    if ob.type=='MESH':
        d=ob.data.vertices
        v=np.empty(len(d)*3,dtype=np.float32)
        d.foreach_get('co',v);v=v.reshape(-1,3)[::max(1,len(d)//510)]
    elif ob.type=='CURVES':
        d=ob.data.attributes['position'].data
        v=np.empty(len(d)*3,dtype=np.float32)
        d.foreach_get('vector',v);v=v.reshape(-1,3)[::-max(1,len(d)//260)]
    else: continue
    mat=np.asarray(ob.matrix_world)
    samp.append(v@mat[:3,:3].T + mat[:3,3])
xyz=np.concatenate(samp)
aspect=rnd.resolution_y/rnd.resolution_x
margins=[]
for i in range(count):
    seteye(i)
    inv=np.asarray(cam.matrix_world.inverted())
    t=xyz@inv[:3,:3].T + inv[:3,3]
    assert (t[:,2]<0).all()
    outer=np.maximum(abs(t[:,0]),abs(t[:,1])/aspect)/(-t[:,2])
    margins.append(float(outer.max())/cam.data.sensor_width)
chosen=min(46.8,.451/max(margins))
cam.data.lens=chosen
summary={'source':Path(bpy.data.filepath).name,'views':count,'pose':266,'tilt':9,
         'lens':chosen,'first_yaw':-11,'step':360/count,'size':[rnd.resolution_x,rnd.resolution_y],
         'total_probe_vertices':len(xyz),'min_edge_margin':.5-chosen*max(margins),'device':studio.cycles.device}
print('Orbit preflight',summary,flush=True)
assert summary['min_edge_margin']>.043
if 'dry' not in args:
    (out/'机位.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
    # Populate the cardinal angles first so they can be inspected before intermediate views.
    for k in [0,2,1,3]:
        for i in range(k,count,4):
            path=out/('%02d.jpg'%i)
            if path.is_file() and 'refresh' not in args:continue
            seteye(i)
            rnd.filepath=str(path)
            bpy.ops.render.render(write_still=True,scene=studio.name)
            print('Saved view',i,round((i*360/count-11)%360,1),flush=True)
    assert all((out/('%02d.jpg'%i)).is_file() for i in range(count))
    print('All views saved.',count,flush=True)
