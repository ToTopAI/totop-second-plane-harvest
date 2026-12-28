"""Light continuity checks on physical cords of the 06 unit."""
from lib import *
import shotH as H
c=H.G.root.C.captive
p=H.live
def frame(f):
    H.frame(f)
    bpy.context.view_layer.update()
    if 'testbars' in args:
        if f<362:
            for tag,o,guide,j,u in H.G.solver.record:
                if tag not in ('Te','01'):o.hide_render=True
            for o in p.fans[1:3]:o.hide_render=True
        else:
            for lamp,en in c.lights:lamp.data.energy=0
    
    # Project geometry through the same camera, including the phone roll.
    d=bpy.context.evaluated_depsgraph_get()
    mat=arr(hero.calc_matrix_camera(d,x=720,y=1280)@hero.matrix_world.inverted())
    def proj(X):
        P=X@mat[:,:3].T+mat[:,3]
        return (.5+P[...,:2]/P[...,3:]*arr([.5,-.5]))*arr([720,1280])
    def project_text(x):return str(proj(arr(x)).round(1))
    L=[o for o in sc.objects if o.type=='LIGHT' and not o.hide_render and o.data.type=='AREA']
    def lamps(x):
        K=[]
        for o in L:
            A=arr(o.matrix_world.inverted())
            m=A[:3,:3]@x+A[:3,3]
            w=o.data.size*.5;h=o.data.size_y*.5 if o.data.shape=='RECTANGLE' else w
            if abs(m[0])<w*1.17 and abs(m[1])<h*1.17:
                K.append((o.name,round(float(m[2]),5),round(o.data.energy,3)))
        return sorted(K,key=lambda z:abs(z[1]))[:3]
    curve_hits=[]
    # Track a ray crossing the pale band on the lower left side of the red jet.
    xt,yt,angle= (316.,614.,-.253) if f==350 else (298.,459.,-.300)
    def check(o,V,st,en,n):
        if not len(st):return
        q=proj(V);v=q[en]-q[st]
        t=np.clip(((np.array([xt,yt])-q[st])*v).sum(-1)/np.maximum(1e-11,(v*v).sum(-1)),0,1)
        dist=mag(q[st]+t[:,None]*v-np.array([xt,yt]))
        k=dist.argmin()
        if dist[k]>6:return
        near=dist<5.
        right=(np.abs(angle*v[:,0]-v[:,1])<np.abs(v[:,0])*.054)
        best=dist+np.where(right,0,4.)
        j=best.argmin()
        a=V[st[j]];b=V[en[j]]
        X=a+(b-a)*t[j]
        mat0=o.active_material
        curve_hits.append(dict(name=o.name,surface=mat0.name if mat0 else '',edge=n[j].item(),total=int(near.sum()),slope=int((near&right).sum()),approach=float(dist[k]),D=float(np.linalg.norm(X-O)),point=X.round(4).tolist(),lamp=lamps(X),delta=(q[en[j]]-q[st[j]]).round(2).tolist()))
    for o in sc.objects:
        if o.hide_render or not o.visible_camera or o.type not in ['CURVE','CURVES','MESH']:continue
        if o.name.startswith(('Face velvet','Brows','Hair','Velvet','Pelt','毛发','Setae')):continue
        S=arr(o.matrix_world)
        corners=arr(o.bound_box)@S[:3,:3].T+S[:3,3]
        b=proj(corners)
        near=[xt,yt]>=np.min(b,0)-7
        if not near.all()or(np.array([xt,yt])>np.max(b,0)+7).any():continue
        if o.type=='CURVES':
            x=o.data;cnt=len(x.points)
            V=np.empty((cnt,3),'f')
            x.attributes['position'].data.foreach_get('vector',V.ravel())
            r=np.empty(len(x.curves)+1,'i');x.curve_offset_data.foreach_get('value',r)
            v=np.arange(cnt);v[r[1:]-1]=-1;st=v[v>=0]
            check(o,V@S[:3,:3].T+S[:3,3],st,st+1,np.searchsorted(r,st,side='right')-1)
        if o.type=='CURVE':
            for s in o.data.splines:
                if len(s.points)<2:continue
                x=arr([a.co[:3]for a in s.points])
                st=np.arange(len(x)-1)
                check(o,x@S[:3,:3].T+S[:3,3],st,st+1,st)
        if o.type=='MESH':
            x=o.data
            v=np.empty((len(x.vertices),3),'f');x.vertices.foreach_get('co',v.ravel())
            e=np.empty((len(x.edges),2),'i');x.edges.foreach_get('vertices',e.ravel())
            check(o,v@S[:3,:3].T+S[:3,3],e[:,0],e[:,1],np.arange(len(e)))
    log('Check',len(curve_hits))
    (ROOT/f'work/check/cross_{f}.json').write_text(json.dumps(curve_hits,ensure_ascii=False,indent=1),encoding='utf8')
def point(o,x):return arr(o.matrix_world@V(x))
