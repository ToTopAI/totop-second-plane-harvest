from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lib import *
import shotH as H
from collections import Counter
cab=H.G.cab
tip=H.G.solver.tip
sc.camera=hero
sc.render.resolution_percentage=100
sc.render.resolution_x=720
sc.render.resolution_y=1280
sc.frame_set(379)
H.frame(379)
bpy.context.view_layer.update()
print("RANGE",tip,cab.hub,cab.anchor(tip),to_screen(cab.anchor(tip)))
for delta in [[.00126,.0,.00472],[0,.0,.0044],[.001,.0017,.0045]]:
    print("MOVE",delta,to_screen(cab.anchor(tip+arr(delta))))
org=list(cab.wing.children)
print("CHILDREN",len(org),Counter(o.type for o in org))
J=Counter(x.data.name for x in org if x.data is not None)
print("Shared",len([x for x in J.values() if x>1]))
def scan(o):
    d=o.data
    if o.type=="CURVES":
        c=d.attributes['position'].data
        a=np.empty(3*len(c),'f');c.foreach_get('vector',a);a=a.reshape(-1,3)
    elif o.type=="MESH":
        a=np.empty(3*len(d.vertices),'f');d.vertices.foreach_get('co',a);a=a.reshape(-1,3)
    elif o.type=="CURVE":
        a=arr([p.co[:3]for spline in d.splines for p in spline.points])
    else:return None
    m=arr(o.matrix_local);P=a@m[:3,:3].T+m[:3,3]
    h=cab.hub;L=tip-h
    s=(P-h)@L/(L@L)
    return o.name[:38],o.type,len(P),round(float(s.min()),3),round(float(s.max()),3),round(float(m[0,3]),3),d.users
items=[scan(o) for o in org if o.type in ('CURVE','MESH','CURVES')]
print('size',sum(r[2] for r in items))
for item in items[:20]:print(item)
print('max',sorted(items,key=lambda a:a[4],reverse=True)[:4])
print('nonMesh',[(o.name,o.type)for o in org if o.type not in ('CURVE','CURVES','MESH')][:6])
