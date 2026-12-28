import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lib import *
log('cam',hero.name,sc.camera.name,tuple(hero.location),hero.rotation_mode,ff.lens,ff.sensor_width,ff.sensor_fit,ff.clip_start,ff.clip_end,ff.shift_x,ff.shift_y,ff.dof.aperture_fstop,ff.dof.use_dof)
log('settings',sc.render.engine,sc.cycles.samples,sc.cycles.use_adaptive_sampling,sc.cycles.max_bounces,sc.cycles.volume_bounces,sc.cycles.transparent_max_bounces,sc.render.use_motion_blur,sc.render.use_compositing,sc.view_settings.view_transform,sc.view_settings.look,sc.view_settings.exposure,sc.render.filter_size)
for c in [JET,WEB,SKY,CAM,WING]:
    log(c.name,len(c.objects),list(set(o.name.split('.')[0] for o in c.objects))[:60])
for name in ('JET   /','01   catch','Tension to our','Wing   /   upper','Fuselage   /','Faint cabin light','01   Aperture'):
    ob=obj(name);log(name, ob.name,ob.type,tuple(round(x,5)for x in ob.location),ob.parent,ob.rotation_mode)
    if ob.type=='CURVE':log('profile', [tuple(round(x,5) for x in p.co[:3])for p in ob.data.splines[0].points])
    if ob.type=='MESH':log('pnt',tuple(ob.data.vertices[0].co))
for f in [192,240,299]:
    sc.frame_set(f)
    log('views',f,tuple(hero.rotation_euler),list(hero.matrix_world@V((0,0,-22.77))))
    log('jet',f,tuple(obj('JET   /').location))
log(bpy.app.version_string)
