"""Read-only examination. Run on the V12 file through Blender in background. No file saves."""
from pathlib import Path
import bpy,numpy as np,math,json
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
s=next(x for x in bpy.data.scenes if x.name.startswith('12 '))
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
from mathutils import Euler
from bpy_extras.object_utils import world_to_camera_view
s.frame_set(266)
cam=one('F   /')
s.camera=cam
M=Euler((.247,.337,.342),'XYZ').to_matrix()
up=M@Vector((0.,0.,1.))
target=Vector((-.022,.50,.33))
cam.location=Vector((.49,-2.34,25.94))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=44.9
s.render.resolution_x=1100;s.render.resolution_y=836;s.render.resolution_percentage=100
s.render.use_persistent_data=True;s.render.image_settings.file_format='JPEG'
s.render.image_settings.color_mode='RGB';s.render.image_settings.quality=96
s.cycles.samples=26;s.cycles.adaptive_threshold=.017;s.cycles.device='CPU'
try:
    p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.get_devices()
    for d in p.devices:d.use=d.type=='OPTIX'
    if any(d.use for d in p.devices):s.cycles.device='GPU'
except: pass
bpy.context.view_layer.update()
out=root/'单足测试'
out.mkdir(exist_ok=True)
def project(pt):
    q=world_to_camera_view(s,cam,pt)
    return Vector((q.x,1.-q.y))
def axis_at(l,i):
    wp=arms[l][i].matrix_world.translation
    direction=(end(l,i)-wp).normalized()
    nextdir=(end(l,i+1)-end(l,i)).normalized()
    axis=direction.cross(nextdir)
    if axis.length<.05:axis=direction.orthogonal()
    axis.normalize()
    if axis.cross((toe(l)-wp).normalized()).length<.05:axis=(toe(l)-wp).orthogonal().normalized()
    return (arms[l][i].matrix_world.to_3x3().inverted()@axis).normalized()
def render(n):
    s.render.filepath=str(out/(n+'.jpg'))
    bpy.ops.render.render(write_still=True,scene=s.name)
def probe(l,j,angle):
    c=arms[l][j]
    old=c.rotation_euler.copy()
    assert c.animation_data is None
    change=Matrix.Rotation(math.radians(angle),3,axis_at(l,j))
    c.rotation_euler=(old.to_matrix()@change).to_euler('XYZ',old)
    bpy.context.view_layer.update()
    return c,old
def undo(c,old):
    c.rotation_euler=old
    bpy.context.view_layer.update()
def marks(l):
    return [project(x.matrix_world.translation) for x in arms[l]]+[project(toe(l))]
ref={l:toe(l) for l in L}
pts={l:marks(l) for l in L}
data={}
for l in L:
    other=[a.lerp(b,t/9.) for k,points in pts.items() if l!=k for a,b in zip(points,points[1:]) for t in range(10)]
    options=[]
    for j in [2,1,0,3]:
        for angle in [-15,15,-10,10]:
            c,old=probe(l,j,angle)
            pos=toe(l);points=marks(l)
            lift=up.dot(pos-ref[l])
            pad=min(min(v.x,v.y,1-v.x,1-v.y) for v in points[1:])
            toedge=min((v-points[-1]).length for v in other)
            tohead=(points[-1]-Vector((.50,.478))).length
            shift=(points[-1]-pts[l][-1]).length
            if pad>.060 and lift>.003:
                score=shift+.024*min(1.,lift/.55)+1.02*min(.114,toedge)-.61*max(.142-tohead,0)-max(.094-pad,0)+[0.,.008,.017,.011][j]
                options.append((score,j,angle,list(points[-1]),lift,shift))
            undo(c,old)
    assert options,l
    score,j,ang,pos,h,shift=max(options)
    data[l]=dict(joint=j+1,angle=ang,before=list(pts[l][-1]),after=pos,body_z=h,change=shift)
    print(l,'joint',j+1,ang,'shift',round(shift,4),'lift',round(h,4),flush=True)
(out/'poses.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
render('rest')
for l in L:
    c,old=probe(l,data[l]['joint']-1,data[l]['angle'])
    render(l)
    err=(project(toe(l))-Vector(data[l]['after'])).length
    assert err<.0001,(l,err)
    assert max((toe(k)-ref[k]).length for k in L if k!=l)<1.e-5
    undo(c,old)
print('8 independent poses and rest frame rendered',flush=True)
