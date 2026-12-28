# -*- coding: utf-8 -*-
# Deterministic per-frame offline renderer. No motion transfer or synthesized frames.
import sys,importlib,gc,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lib import *
def selection(s):
    seq=[]
    for ss in s.split(','):
        if ':' not in ss:seq.append(int(ss))
        else:seq.extend(range(*[int(q)for q in ss.split(':')]))
    return seq
sc.camera=hero
sc.render.use_persistent_data='nopersist' not in args
sc.render.use_file_extension=True
sc.render.use_compositing=False;sc.render.use_sequencer=False
sc.render.film_transparent=False;sc.render.resolution_percentage=100
sc.render.engine='CYCLES';sc.render.use_motion_blur=False
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.render.image_settings.compression=13
sc.render.image_settings.color_depth=args.get('depth','8')
sc.render.fps=24
w=int(args.get('w','270'));h=int(w*16/9)
sc.render.resolution_x=w;sc.render.resolution_y=h
cy=sc.cycles;cy.samples=int(args.get('s','4'));cy.use_denoising=True
cy.denoiser='OPENIMAGEDENOISE'
cy.denoising_input_passes='RGB_ALBEDO_NORMAL'
cy.use_animated_seed=False;cy.seed=23
cy.use_adaptive_sampling=cy.samples>8
cy.adaptive_threshold=float(args.get('noise','.025'))
cy.adaptive_min_samples=int(args.get('min','5'))
cy.max_bounces=int(args.get('bounces','4'))
cy.diffuse_bounces=1;cy.glossy_bounces=2;cy.transmission_bounces=3
cy.transparent_max_bounces=6;cy.volume_bounces=1
cy.sample_clamp_indirect=4.
if 'cpu' in args:cy.device='CPU'
else:
    pr=bpy.context.preferences.addons['cycles'].preferences
    backend='CUDA' if 'cuda' in args else 'OPTIX'
    pr.compute_device_type=backend;pr.get_devices()
    for d in pr.devices:
        d.use=(d.type==backend)
        if d.use:log('Using',d.name,d.type)
    assert any(d.use and d.type==backend for d in pr.devices)
    cy.device='GPU'
    if hasattr(cy,'denoising_use_gpu'):cy.denoising_use_gpu='gpudenoise' in args
hero.data.clip_start=.004
sc.view_settings.exposure=float(args.get('ev','.41'))
tag=args.get('name','f')
out=ROOT/'work'/('frames' if tag=='f' else 'test')
out.mkdir(exist_ok=True,parents=True)
frames=selection(args.get('frames','266'))
# The 06 retake includes the counter-brace at the top AND two support
# cables below the wing corridor, so the ledge job now needs full frames.
whole_gallery=shot=='C' and tag=='ledge' and args.get('region')=='top'
unit=importlib.import_module('shotF' if whole_gallery else 'shot'+shot)
if whole_gallery:log('Full-frame 06: upper support plus side moorings')
bpy.context.view_layer.update()
log('STAGE',sc.camera,tuple(sc.camera.location),'objects',len(sc.objects),'at',w,h)
gc.collect()
for k,f in enumerate(frames):
    path=out/((tag+('_' if tag!='f' else ''))+('%04d.png'%f))
    if path.exists() and 'overwrite' not in args:continue
    tt=time.time()
    if 'region' in args and not whole_gallery:
        rd=sc.render
        rd.use_border=rd.use_crop_to_border=True
        side=args['region']
        rd.border_min_x=0.;rd.border_max_x=1.
        if side=='top':
            rd.border_max_y=1.
            rd.border_min_y=0. if f<311 else (.505 if f<321 else (.519 if f<381 else .625))
        elif side=='wing':
            rd.border_min_y=0.
            rd.border_max_y=.38
    # Preview only, native-resolution detail cut out by Cycles.
    if 'bbox' in args:
        assert tag not in ('awake','f','arc_check')
        x0,y0,x1,y1=map(int,args['bbox'].split(','))
        assert 0<=x0<x1<=w and 0<=y0<y1<=h
        rd=sc.render
        rd.use_border=rd.use_crop_to_border=True
        rd.border_min_x=x0/w;rd.border_max_x=x1/w
        rd.border_min_y=1.-y1/h;rd.border_max_y=1.-y0/h
    sc.frame_set(f)
    unit.frame(f)
    bpy.context.view_layer.update()
    if 'trace' in args and hasattr(unit,'audit'):unit.audit(f)
    if 'save' in args and not k:
        bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'场景'/('镜头'+shot+'.blend')),copy=True,compress=True)
    if 'nopic' in args:continue
    tmp=path.with_name('tmp'+path.name)
    sc.render.filepath=str(tmp)
    bpy.ops.render.render(write_still=True,scene=sc.name)
    tmp.replace(path)
    log('RENDERED',f,'%d/%d'%(k+1,len(frames)),'%.2fs'%(time.time()-tt))
    # Give this laptop some airflow between hot frames. No system-level
    # settings are changed. The finished frame is already on disk.
    if 'pace' in args and 'cpu' not in args and k+1<len(frames):
        import subprocess
        try:
            heat=subprocess.check_output(['nvidia-smi','--query-gpu=temperature.gpu','--format=csv,noheader,nounits'],timeout=3,stderr=subprocess.DEVNULL)
            warm=max(map(int,heat.split()))
            if warm>=82:time.sleep(min(8.,.68*(warm-81)))
        except (OSError,ValueError,subprocess.SubprocessError):time.sleep(1.)
log('RENDER COMPLETE')
