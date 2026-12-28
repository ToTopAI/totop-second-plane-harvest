import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lib import *
def wq(o,v):return np.array(o.matrix_world@V(v))
def describe():
    for q in sorted(sc.objects,key=lambda x:x.name):
        if 'R1' not in q.name:continue
        if q.type=='EMPTY':
            k=q.matrix_world
            print(q.name,'empty',np.round(k.translation,4),to_screen(k.translation),bool(q.animation_data))
        if 'Foot contact' in q.name or 'Root > R1' in q.name or 'Wall tie R1' in q.name or 'R1 filament' in q.name or 'R1   /   Main hook' in q.name:
            if q.type=='MESH':data=q.data.vertices;attr='co'
            elif q.type=='CURVES':data=q.data.attributes['position'].data;attr='vector'
            else:continue
            p=np.empty(len(data)*3,np.float32);data.foreach_get(attr,p)
            p=p.reshape(-1,3)
            L=(p@np.array(q.matrix_world)[:3,:3].T+q.matrix_world.translation)
            print(q.name,len(p),q.parent.name if q.parent else '-',np.round(L[0],3),np.round(L[-1],3),np.round(L.mean(0),3),q.users_collection[0].name)
            if 'Main hook' in q.name:print('HOOK',L.reshape((-1,42,3)).mean(1)[::6])
sc.frame_set(202);describe()
for f in [150,192,202,214,238,243,274,296,299]:
    sc.frame_set(f);p=obj('R1.7 ');r=obj('R1.1 ')
    print('POSE',f,np.round(r.matrix_world.translation,5),np.round(p.matrix_world.translation,5),to_screen(p.matrix_world.translation))
# Identify static open ends of the web in camera space
sc.frame_set(202)
for q in sc.objects:
    if q.type=='CURVES' and q.visible_camera and not q.hide_render and 'R1' not in q.name and (q.name.startswith('Root') or q.name.startswith('Wall tie') or q.name.startswith('Veil') or q.users_collection[0].name.startswith('04 ')):
        dd=q.data
        p=np.empty(len(dd.points)*3,np.float32)
        dd.attributes['position'].data.foreach_get('vector',p)
        p=p.reshape(-1,3)
        for v in [p[0],p[-1]]:
            a=to_screen(wq(q,v))
            if .19<a[0]<.32 and .402<a[1]<.499:print('END',q.name,a,q.users_collection[0].name,wq(q,v))
