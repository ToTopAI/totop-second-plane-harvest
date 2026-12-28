import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lib import *
from bpy_extras.object_utils import world_to_camera_view as stc
import collections
sc.camera=hero
sc.render.resolution_percentage=100;sc.render.resolution_x=720;sc.render.resolution_y=1280
hero.data.clip_start=.004
if shot=='C':
    args['region']='top'
    import shotF as unit
    C=unit.C;B=C.B;cab=C.cab
elif shot=='P':
    import shotP as unit
    B=unit.B;cab=unit.cab
else:
    import shotB as unit
    B=unit;cab=None
T=[o for tag,o,j,u in B.strains if tag=='Te']
def world(o):
    return arr([tuple(o.matrix_world@V(p.co[:3]))for p in o.data.splines[0].points])
def scr(q):
    r=arr([tuple(stc(sc,hero,V(p))) for p in q])
    return np.stack([r[:,0]*720,(1-r[:,1])*1280,r[:,2]],1).round(3).tolist()
def brief(o):
    p=world(o);return scr(p)[::max(1,len(p)//3)]
log('web',collections.Counter([(o.name[:10],o.type) for o in WEB.objects]))
log('wing',collections.Counter([(o.name[:19],o.type) for o in WING.objects]))
log('TE',[(o.name,o.data.splines[0].type,o.data.bevel_depth,str(o.parent),str(o.data.animation_data)) for o in T])
for o in BEAST.all_objects:
    if o.type=='MESH' and o.name.startswith(('Hook','Retromargin')):
        v=arr([v.co[:]for v in o.data.vertices])
        log('FANG',o.name,len(v),str(o.parent),v.min(0),v.max(0),str(o.active_material),list(o.data.polygons[0].vertices),str(o.matrix_world).replace('\n',' '))
        if o.name.startswith('Hook'):
            R=v.reshape(-1,max(o.data.polygons[0].vertices)-1,3);z=R.mean(1)
            log('SLICES',o.name, np.hstack((z,np.linalg.norm(R-z[:,None],axis=2).max(1)[:,None]))[::8].round(3).tolist())
B0=[o for o in WEB.objects if o.type=='CURVES']
for o in B0:
    log('Other',o.name,len(o.data.curves),str(o.parent))

for f in map(int,args.get('seq','330,358,390').split(',')):
    sc.frame_set(f)
    p0=world(T[0])
    unit.frame(f)
    p1=world(T[0])
    bpy.context.view_layer.update()
    p2=world(T[0])
    log('frame',f,'deltas', (p1-p0)[0],(p2-p1)[0],'input',p0[0],'desired',cab.anchor(p0[0]) if cab else p0[0],'actual',p2[0])
    log('TE1',f,p2.round(5).tolist(),scr(p2))
    log('TE2',f,[(t.name[-2:],scr(world(t)[[0,-1]]),round(t.data.bevel_factor_start,4),t.hide_render)for t in T])
    if cab:
        log('Snag',f,[(o.name[:21],len(world(o)),scr(world(o)[[0,-1]])) for o in cab.stuck[:4]])
        if f==358:
            for o in WEB.objects:
                if o.type=='CURVE' and not o.hide_render:
                    ss=scr(world(o))
                    if not ss:continue
                    if any(abs(x-309)<30 and abs(y-439)<30 for x,y,z in ss):
                        log('FIND',o.name,ss[0],ss[-1])
        if f in (161,330):
            for o in cab.stuck[::3]:
                log('SNAGGED',o.name,len(world(o)),world(o)[0],scr(world(o))[:2],scr(world(o))[-1])
log('DONE')
