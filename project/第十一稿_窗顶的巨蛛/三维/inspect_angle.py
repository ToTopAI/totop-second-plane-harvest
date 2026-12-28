"""Check optical axis, visibility, angular framing and projected relative sizes."""
import math,bpy,json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from pathlib import Path
sc=bpy.context.scene
d={}
eyes=[o for o in sc.objects if o.type=='MESH' and o.name.startswith("Cornea")]
blade=next(o for o in sc.objects if o.type=='MESH' and o.name.startswith("Hook") and o.name.endswith(".R"))
body=next(o for o in sc.objects if o.type=='MESH' and o.name.startswith("Fuselage"))
hook=next(o for o in sc.objects if o.type=='MESH' and o.name=='L1   /   Main hook')
def project(o):
    xyz=[world_to_camera_view(sc,sc.camera, o.matrix_world @ v.co) for v in o.data.vertices]
    x=[p.x for p in xyz];y=[p.y for p in xyz]
    return [round(min(x),5),round(min(y),5),round(max(x),5),round(max(y),5)]
def diag(b):
    return math.hypot(b[2]-b[0],(b[3]-b[1])*16/9)
for f in [192,202,218,231,244,266,283,296,299]:
    sc.frame_set(f)
    c=sc.camera.location.copy()
    deps=bpy.context.evaluated_depsgraph_get()
    hits=[]
    for o in eyes:
        cent=o.matrix_world@(sum([Vector(v) for v in o.bound_box],Vector())/8)
        vect=(cent-c).normalized()
        loc0=c
        for j in range(14):
            hit,loc,norm,face,ob,m=sc.ray_cast(deps,loc0,vect,distance=(cent-loc0).length+.001)
            if not hit:break
            if ob.name.startswith("Cornea"):
                hits.append(ob.name);break
            if ob.name.startswith(("Beam scatter","Sliver of daylight","Motes")) or not ob.visible_camera or ob.type=='CURVES':
                loc0=loc+vect*.0001;continue
            break
    p=project(body);b=project(blade);h=project(hook)
    d[str(f)]={'visible_center_rays':len(set(hits)),'jet':p,'blade':b,'projected_ratio':round(diag(b)/diag(p),3),'hook':h}
    print(f,len(set(hits)),round(diag(b)/diag(p),3),p,h)
(Path(__file__).parent/'构图检查.json').write_text(json.dumps(d,indent=2),encoding='utf-8')
