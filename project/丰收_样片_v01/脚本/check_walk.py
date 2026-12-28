"""Read-only projected check of the actual walking contacts. No renders."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lib import *
import shotC as C
from kinetic import apply
sc.camera=hero
sc.render.resolution_x=720;sc.render.resolution_y=1280;sc.render.resolution_percentage=100
from bpy_extras.object_utils import world_to_camera_view as proj
def xy(a):
    v=proj(sc,hero,V(a))
    return [round(v.x,6),round(1.-v.y,6)]
obs=C.spiders[:3]
paths=[];frames=[];max_slip=0.;pin_r1=0.
legnames=['L1','R1','L2','R2','L3','R3','L4','R4']
for f in range(300,406):
    sc.frame_set(f);C.view(f);C.B.bearing(f);C.lashing(f)
    for s in obs:s.set(f)
    bpy.context.view_layer.update()
    lower=C.B.obj('L1.7 ').matrix_world@(V(sc['front_contact'])-V(sc['foot_rest']))
    a=C.B.brace.grip
    e=float(mag(arr(C.B.brace.ties[0][0].o.data.attributes['position'].data[0].vector)-a))
    pin_r1=max(pin_r1,e)
    frames.append(dict(f=f,grip=xy(a),pull=xy(lower)))
    for s in obs:
        k=s.k;g=s.anim;dock=s.dock
        sel=g.index[k]
        toes=apply(g.M[k,12::7],s.A['J'][:,-1])+g.T[k,12::7]
        attr=dock.o.data.attributes['position'].data
        n=dock.noise.shape[1]
        for i in range(8):
            j=sel[i]
            u=g.u[k,i];stance=bool(u==0.)
            # Query the real, rendered primary strand array, not a proxy spring.
            if not stance:j+=1
            ind=j+i*g.rest.shape[1]
            heads=np.nonzero(dock.a==ind)[0]
            v=int(heads[0])*n if len(heads) else int(np.nonzero(dock.b==ind)[0][0])*n+n-1
            p=arr(attr[v].vector)
            d=float(mag(p-toes[i]))
            if stance:max_slip=max(max_slip,d)
            before=xy(s.world(g.rest[i,j]))
            knot=xy(s.world(p))
            claw=xy(s.world(toes[i]))
            disp=(arr(knot)-arr(before))*[720,1280]
            paths.append(dict(f=f,id=s.seed,leg=legnames[i],toe=claw,node=knot,u=round(float(u),5),
                              support=stance,weight=round(float(g.w[k,i]),4),deflect_px=round(float(disp[1]),3),
                              slip_local=d,index=int(j)))
# Look for a leg with a visible flight phase followed by at least half a second of support.
possible=[]
def inside(q):return .043<q[0]<.957 and .084<q[1]<.931
for s in obs:
    for leg in legnames:
        tra=[z for z in paths if z['id']==s.seed and z['leg']==leg]
        for k in range(13,len(tra)-18):
            if tra[k-1]['support']or not tra[k]['support']:continue
            before=tra[k-10:k];after=tra[k:k+16];part=before+after
            if not all(inside(y['toe'])and inside(y['node'])for y in part):continue
            d=max(y['deflect_px']for y in after)
            travel=max(mag((arr(y['toe'])-arr(y['node']))*[720,1280])for y in before)
            possible.append(dict(f=tra[k]['f'],id=s.seed,leg=leg,deflect=round(float(d),2),travel=round(float(travel),2)))
possible.sort(key=lambda v:v['deflect'],reverse=True)
res=dict(axes='x,y normalized in 720 x 1280 projection. Deflection measured against unloaded knot projected into the identical live camera. No changes to any scene or pixels.',
  support_samples=sum(int(p['support'])for p in paths),max_thread_gap=max_slip,max_upper_gap=pin_r1,
  candidates=possible,upper=frames,walk=paths)
(ROOT/'review'/'walking_contacts.json').write_text(json.dumps(res,ensure_ascii=False,indent=1),encoding='utf8')
log('STEPS',res['support_samples'],'worst knot gap',max_slip,'worst brace gap',pin_r1)
log('Born in frame',possible[:6])
assert max_slip<1.e-5 and pin_r1<1.e-5
