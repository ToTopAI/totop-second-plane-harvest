"""Extract the 12.1 spider's original vertex, joint, hair and material data for the colony. No re-saving."""
from pathlib import Path
import bpy,sys,math,re,hashlib
import numpy as np
from mathutils import Vector,Euler
ROOT=Path(__file__).resolve().parents[1]
folder=ROOT/'work'/'cache';folder.mkdir(parents=True,exist_ok=True)
S=bpy.context.scene
S.frame_set(266)
rot=np.array(Euler((.247,.337,.342),'XYZ').to_matrix())
offset=np.array([-.183,-.083,.203])
limbs=('L1','R1','L2','R2','L3','R3','L4','R4')
collection=next(c for c in S.collection.children if c.name.startswith('01 '))
def one(prefix):
    v=[o for o in collection.all_objects if o.name.startswith(prefix)]
    assert len(v)==1,(prefix,len(v))
    return v[0]
def world(o,x):
    W=np.asarray(o.matrix_world)
    return ((x@W[:3,:3].T+W[:3,3])-offset)@rot
def coords(o):
    if o.type=='MESH':a=o.data.vertices;prop='co'
    else:a=o.data.attributes['position'].data;prop='vector'
    v=np.empty(len(a)*3,dtype='f')
    a.foreach_get(prop,v)
    return world(o,v.reshape(-1,3))
def position(o):return (np.array(o.matrix_world.translation)-offset)@rot
J=[]
for k in limbs:
    c=[one(k+'.'+str(i)+' ') for i in range(1,8)]
    H=one(k+'   /   Main hook')
    claw=coords(H).reshape((36,42,3)).mean(1)
    foot=claw[19] if k!='L1' else claw[16]
    J.append([position(o) for o in c]+[foot])
J=np.asarray(J)
def group_id(o):
    n=o.parent.name
    if n.startswith('Abdomen'):return 1
    if n.startswith(('Chelicera','Fang.')):return 2+int(n.split('.')[1][0]=='R')
    if n.startswith('Palp.'):return 4+int(n.split('.')[-1][0]=='R')
    if n[:2] in limbs and n[2]=='.':return 6+7*limbs.index(n[:2])+int(n[3])-1
    return 0
print('Joints',J.round(3).tolist()[:2],flush=True)
print('Native layer',[(c.name,len(c.objects)) for c in collection.children],flush=True)
print('Direct collection',[(c.name,len(c.objects)) for c in S.collection.children],flush=True)
print('Asset detail',[(o.name,o.type) for o in collection.all_objects if o.type=='EMPTY'][:19],flush=True)
def arraygrid(o):
    N=len(o.data.vertices)
    face=list(o.data.polygons[0].vertices)
    if len(face)!=4:return None
    w=max(face)-1
    if w<3 or N%w:return None
    return N//w,w,face[0]!=0,len(o.data.polygons)>(N-w)
mats=[]
atlas=[]
for o in collection.all_objects:
    if o.type!='MESH' or o.name.startswith(('Guard setae','Palp guards','Retromargin','Condyle','L1   /   Catch comb')):continue
    shape=arraygrid(o)
    if shape is None: print('unstructured',o.name);continue
    gid=group_id(o)
    ma=o.data.materials[0].name
    if ma not in mats:mats.append(ma)
    atlas.append((o.name,gid,mats.index(ma),shape,coords(o)))
fur=[]
for o in collection.all_objects:
    if o.type!='CURVES': continue
    gid=group_id(o)
    nc=len(o.data.curves); P=coords(o).reshape((nc,-1,3))
    radius=np.empty(len(o.data.attributes['radius'].data),dtype='f')
    o.data.attributes['radius'].data.foreach_get('value',radius)
    mat=o.data.materials[0].name
    if mat not in mats:mats.append(mat)
    fur.append((o.name,gid,mats.index(mat),P,radius.reshape((nc,-1))))
print('Mesh counts',len(atlas),len(fur),mats,flush=True)
A=np.asarray([position(one(x)) for x in ('Thorax   /','Abdomen   /','Chelicera.L','Chelicera.R','Palp.base.L','Palp.base.R')])
signature=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
for q in range(4):
    rnd=np.random.default_rng(161222)
    verts=[];vgrp=[];faces=[];fmat=[];npts=0;lock=[];fr=[];fc=[];fg=[]
    for label,gid,mat,(h,w,flip,closed),org in atlas:
        if q>=2 and label.startswith(('Limbus','Meniscus','Tapetum','Fang socket','Spinneret','Palp joint','Palpal claw')):continue
        if q>=3 and label.startswith(('Orbital pad','Hinge ','Pedicel','Ventral','Palp ','Cornea')):continue
        if q>=2 and ('Paired hook' in label or 'retaining' in label):continue
        if gid<2:
            nx,ny=[(142,90),(61,40),(33,20),(16,10)][q]
        elif gid<6:nx,ny=[(40,26),(20,14),(10,9),(7,5)][q]
        else:nx,ny=[(30,23),(15,11),(9,7),(6,5)][q]
        if label.startswith('Hinge '):nx=max(6,nx//2);ny=max(5,ny//2)
        if label.startswith(('Cornea','Orbital pad','Meniscus','Limbus','Tapetum')):
            nx,ny=[(51,29),(23,13),(10,6),(7,4)][q]
        nx=min(w,nx);ny=min(h,ny)
        V=org.reshape((h,w,3))[np.linspace(0,h-1,ny).round().astype(int)][:,np.linspace(0,w,nx,endpoint=False).round().astype(int)]
        verts.append(V.reshape((-1,3)));vgrp.append(np.full((ny*nx,),gid,np.int16))
        a,b=np.indices((ny-1,nx))
        i=(a*nx+b).ravel();j=(a*nx+(b+1)%nx).ravel()
        F=np.stack([i,j,j+nx,i+nx],axis=-1)+npts
        faces.append(F[:,::-1] if flip else F);fmat.append(np.full(len(F),mat,np.int16));npts+=ny*nx
    for label,gid,mi,P,R in fur:
        n=len(P)
        if q>=3:continue
        chance=(.288,.055,.009)[q]*(.63 if gid>=6 else 1.25)
        n2=min(n,int(n*chance+.5))
        if n2<1:continue
        ids=rnd.choice(n,n2,replace=False)
        ct=[5,4,3][q];sel=np.linspace(0,P.shape[1]-1,ct).round().astype(int)
        lock.append(P[ids][:,sel,:].astype('f'))
        fr.append((R[ids][:,sel]*[1.64,2.53,3.43][q]).astype('f'));fc.append(np.full(n2,mi,np.int32));fg.append(np.full(n2,gid,np.int16))
    ext=dict(locks=np.concatenate(lock),radii=np.concatenate(fr),shades=np.concatenate(fc),hairIDs=np.concatenate(fg)) if lock else {}
    print(q,npts,sum(len(x) for x in lock),flush=True)
    np.savez(folder/('spider%d.npz'%q),sha=signature,verts=np.vstack(verts).astype('f'),groups=np.concatenate(vgrp),faces=np.vstack(faces).astype('i'),palette=np.concatenate(fmat),J=J,axis=A,mats=np.asarray(mats),**ext)
