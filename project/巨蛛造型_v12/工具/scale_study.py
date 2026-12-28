"""A physical size reference for the arachnid and the red tail jet.
Changes are in memory, no re-save. Applies a rigid rotation and translation to the jet only.
Blender 5.2 arguments: draft, mode=pair / single / skew. No changes to the original shot.
"""
import bpy,math,sys,json
from pathlib import Path
import numpy as np
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
args={q.split('=')[0]:q.split('=',1)[-1] for q in argv}
out=Path(__file__).resolve().parents[1]/('试光' if 'draft' in args else '实渲')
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

from mathutils import Matrix,Euler
root=next(s for s in bpy.data.scenes if s.name.startswith('05 '))
flight=next(c for c in root.collection.children if c.name.startswith('03 '))
studio.collection.children.link(flight)
jet=next(ob for ob in flight.objects if ob.name.startswith('JET   /'))
jet.animation_data_clear()
studio.collection.objects.link(next(o for o in root.objects if o.name.startswith('Cloud vault')))
rnd=studio.render
rnd.image_settings.file_format='PNG'
rnd.image_settings.color_mode='RGB'
rnd.resolution_x=750 if 'draft' in args else 1600
rnd.resolution_y=round(rnd.resolution_x*.76)
rnd.resolution_percentage=100
rnd.use_persistent_data=True
studio.cycles.samples=15 if 'draft' in args else 88
studio.cycles.use_adaptive_sampling=True
studio.cycles.adaptive_threshold=.021 if 'draft' in args else .01
cam.data.type='ORTHO'
cam.data.sensor_fit='HORIZONTAL'
cam.data.dof.use_dof=False
# Derive the viewing axis from the actual corneal poles.
def cornea(side):
    o=next(x for x in studio.objects if x.name=='Cornea   /   '+side+'.1')
    v=np.empty(len(o.data.vertices)*3,np.float32)
    o.data.vertices.foreach_get('co',v)
    rings=v.reshape((70,-1,3)).mean(1)
    fr=o.matrix_world@Vector(rings[-1])
    bk=o.matrix_world@Vector(rings[0])
    return (fr+bk)*.5,(fr-bk).normalized()
l,la=cornea('L');r,ra=cornea('R')
cen=(l+r)*.5
# Axes of the source jet: [-x] nose, [+z] fin, [y] span.
orient=Euler((.315,-.368,.771),'XYZ').to_matrix().inverted()
axes=Matrix(((1.,0.,0.),(0.,0.,1.),(0.,-1.,0.)))
def rad(d):return math.radians(d)
for lamp in studio.objects:
    if lamp.type=='LIGHT':
        lamp.visible_glossy=lamp.name.startswith("棚 · 顶")
        lamp.data.energy*=.38
        if lamp.name.startswith('棚 · 暖'):lamp.data.energy*=.56
d=bpy.data.lights.new('Measurement key','AREA');d.shape='DISK';d.energy=28.;d.size=1.9
fill=bpy.data.objects.new('Reflected overcast light',d)
studio.collection.objects.link(fill)
fill.visible_glossy=False
beast=next(g for g in studio.collection.children if g.name.startswith('01 '))
fill.light_linking.receiver_collection=beast
d.energy=23.
def eyelight(label,p,c,color,strength,size,refl=True):
    lt=bpy.data.lights.new(label,'AREA')
    lt.shape='DISK';lt.size=size;lt.energy=strength;lt.color=color
    ob=bpy.data.objects.new(label,lt)
    studio.collection.objects.link(ob)
    ob.light_linking.receiver_collection=c
    ob.visible_glossy=refl
    ob.location=cen+Vector(p)
    ob.rotation_euler=(cen-ob.location).to_track_quat('-Z','Y').to_euler()
    return ob
eyelight('Soft',(-.32,-.81,.41),beast,(.712,.818,1.),1.2,.045)
eyelight('Fur grazed by the storm',(-2.06,-1.687,1.36),beast,(.726,.898,1.),57.,.721,False)
eyelight('Aircraft rim',(1.97,1.241,1.781),flight,(.86,.94,1.),53.,1.84)
eyelight('Oblique strip',(1.52,-1.649,.91),beast,(.655,.791,1.),41.,.703,False)
studio.view_settings.exposure=.02

fill.location=cen+Vector((.36,-2.6,1.33))
fill.rotation_euler=(cen-fill.location).to_track_quat('-Z','Y').to_euler()
modes=args.get('mode','pair,single,skew' if 'draft' in args else 'skew').split(',')
for lamp in studio.objects:
    if lamp.type=='LIGHT':
        if lamp.name.startswith('Reflected') or lamp.name.startswith('Fur') or lamp.name.startswith('Oblique'):
            lamp.data.transmission_factor=.13
for mode in modes:
    if mode=='pair':
        ref=cen;normal=(la+ra).normalized()
        settings=[1.552,.107,.0,-.261,-.026,27.,8.,-10.]
    elif mode=='single':
        ref=r;normal=ra
        settings=[1.26,.091,-.061,-.23,-.019,18.,-11.,-14.]
    elif mode=='skew':
        ref=cen;normal=(ra*.7+la*.3).normalized()
        settings=[1.556,.094,.048,-.267,-.127,24.,-5.,16.]
    width,y,x,y2,x2,bank,heading,roll=settings
    right=(l-r).normalized()
    up=normal.cross(right).normalized()
    right=up.cross(normal).normalized()
    mat=Matrix((right,up,normal)).transposed()@Matrix.Rotation(rad(roll),3,'Z')
    right,up,normal=mat.col[0].copy(),mat.col[1].copy(),mat.col[2].copy()
    focus=ref-up*y+right*x
    cam.data.ortho_scale=width
    cam.matrix_world=Matrix.Translation(focus+normal*1.41)@mat.to_4x4()
    jetmatrix=mat@Matrix.Rotation(rad(heading),3,'Z')@Matrix.Rotation(rad(bank),3,'X')@axes@orient
    jet.matrix_world=Matrix.Translation(focus+right*x2+up*y2+normal*.594)@jetmatrix.to_4x4()
    bpy.context.view_layer.update()
    assert abs(jet.matrix_world.to_3x3().determinant()-1)<.00001
    assert max(abs(j-1) for j in jet.scale)<1e-5
    print('Scale',mode,jet.scale[:],cam.location[:],flush=True)
    rnd.filepath=str(out/('比例定稿_'+mode+'.png' if 'draft' in args else '捕网蛛_scale.png'))
    bpy.ops.render.render(write_still=True,scene=studio.name)
