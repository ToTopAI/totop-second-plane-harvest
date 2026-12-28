"""Build a separate corrected file from the original V12 using Blender 5.2."""
from pathlib import Path
import bpy,numpy as np,math,json
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
s=next(x for x in bpy.data.scenes if x.name.startswith('05 '))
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

s.frame_set(266)
from mathutils import Euler
# New local sockets are determined against the original distal leg positions.
# Only the inner two segments of each foreleg are repositioned.
s.frame_set(266)
angle=Euler((.247,.337,.342),'XYZ').to_matrix()
offset=Vector((-.183,-.083,.203))
def mirror(v):return Vector((-v.x,v.y,v.z))
def unit(x):return x.normalized()
def local(p):return angle.inverted()@(p-offset)
def glob(p):return angle@p+offset
def retarget():
    a=Vector((.916,-.526,.371))
    print('new sockets',list(a),flush=True)
    for l in ['L1','R1','L4']:
        chain=arms[l][1:] if l=='L4' else arms[l]
        prev=[t.matrix_world.translation.copy() for t in chain[:3]]
        A=glob(a if l=='L1' else mirror(a))
        target=glob(Vector((1.228,-1.042,.491) if l=='L1' else (-1.489,-.943,.338)))
        if l=='L4':
            A=prev[0]
            target=glob(Vector((1.515,1.217,.237)))
        a0,b0=chain[0]['rest_length'],chain[1]['rest_length']
        C=prev[2]
        line=C-A
        half=(line.length**2+a0*a0-b0*b0)/(2*line.length)
        pivot=A+line.normalized()*half
        per=target-pivot
        B=pivot+(per-per.project(line)).normalized()*math.sqrt(a0*a0-half*half)
        print('B',l,list(local(B)),flush=True)
        new=[A,B,C]
        for i,ctrl in enumerate(chain[:2]):
            p,q=prev[i:i+2]
            n,e=new[i:i+2]
            assert abs((q-p).length-(e-n).length)<.00001
            rot=(q-p).rotation_difference(e-n).to_matrix().to_4x4()
            delta=Matrix.Translation(n)@rot@Matrix.Translation(-p)
            if i==0 and l!='L4':
                v=unit(e-n)
                mat=Matrix.Identity(3)*.795+Matrix(tuple(tuple(.205*v[j]*v[k] for j in range(3)) for k in range(3)))
                delta=Matrix.Translation(n)@mat.to_4x4()@Matrix.Translation(-n)@delta
            children=list(ctrl.children)
            ctrl.location=n
            for child in children:
                child.matrix_parent_inverse=Matrix.Translation(-n)
                if child.type=='EMPTY':continue
                assert child.data.users==1 and child.location.length<.0001
                if child.type=='MESH':
                    child.data.transform(delta)
                    child.data.update()
                elif child.type=='CURVES':
                    pos=child.data.attributes['position'].data
                    coords=np.empty(len(pos)*3,dtype=np.float32)
                    pos.foreach_get('vector',coords)
                    P=np.asarray(delta)
                    value=coords.reshape(-1,3)@P[:3,:3].T+P[:3,3]
                    pos.foreach_set('vector',np.asarray(value,dtype=np.float32).ravel())
                    child.data.update_tag()
                else:raise RuntimeError(child.type)
            shaft[l][i+int(l=='L4')]['end_point']=list(e)
        bpy.context.view_layer.update()
        assert (chain[2].matrix_world.translation-prev[2]).length<1e-5
        print(l,'joint length and socket residuals',legerror(l),flush=True)
retarget()
s.frame_set(266)
s.name='05  /  捕网蛛 · V12.1   /   乘客视角'
s['revision']='V12.1   /   L1, R1, L4 pivot clearance'
for asset in bpy.data.collections:
    if asset.name.startswith('01   巨蛛') and asset.asset_data:
        for t in asset.asset_data.tags:
            if t.name=='V12':t.name='V12.1'
for block in bpy.data.texts:
    if block.name.startswith('00'):
        notice=block.as_string().replace('v12','v12.1').replace('造型和镜头由同目录下的 make_spider.py 构建。','造型和镜头由上一层的 make_spider.py 构建。再对原版运行当前目录内的 fit_clearance.py 可重建关节校正版。')
        block.clear()
        block.write(notice+'\nV12.1 保留收丝动作和爪尖轨迹，调整两侧前足根部及左后腿第二节。七条支撑腿的蛛丝为固定支点。单独转动足节不会自动重算蛛丝。\n')
out=root/'05_捕网蛛_v12.1.blend'
assert Path(bpy.data.filepath).name=='05_捕网蛛_v12.blend'
assert not out.exists() and out.resolve()!=Path(bpy.data.filepath).resolve()
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,copy=True)
print('Saved corrected copy',out,flush=True)
