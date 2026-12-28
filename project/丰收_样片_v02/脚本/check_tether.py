"""Measure from the actual render guide, then sample its location in the decoded film.
The projected contacts are the central fibre only. A defocused line or a strand
directly in front of another can have low contrast despite an exact 3D pin.
"""
from pathlib import Path
from takes import native,anchors
import sys,json,hashlib,os
os.environ['OPENBLAS_NUM_THREADS']='1'
import cv2 as cv
import numpy as np
cv.setNumThreads(2)
cv.ocl.setUseOpenCL(False)
root=Path(__file__).resolve().parents[1]
review=root/'review'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
mode=sys.argv[1] if len(sys.argv)>1 else 'final'
dry=mode in ('first','geometry','graded')
dest=root/'work'/'check' if dry else review/'draft_review' if mode=='draft' else review/'final'
dest.mkdir(exist_ok=True,parents=True)
frames=range(150,450)
data=[read(anchors(f,dry))for f in frames]
assert len(data)==300 and [a['frame']for a in data]==list(frames)
ref=read(review/'contact_paths.json')
ref2=read(review/'walking_contacts.json')
project={s['frame']:s['pull'] for s in ref['shotB']}
project.update({s['f']:s['pull']for s in ref2['upper']})
rows=[]
px=np.array([720.,1280.])
norm=lambda a:float(np.linalg.norm(a))
nearpt=[];tip3=[];alpha3=[];arm_s=[];clip=[];lengths=[]
arc=[];masks=[]
first=None;last=None
for f,d in zip(frames,data):
    assert len(d['paths'])==15
    x=np.array(d['paths']);tip,claw=d['error3d']
    expected=np.array(d['wing']);arm=np.array(d['arm'])
    assert np.isfinite(x).all() and np.isfinite(arm).all()
    assert x.shape[1] in [9,26]
    if f>=162:tip3.append(tip);nearpt.append(norm(expected-x[0,0]))
    if f>=158:alpha3.append(claw)
    if f in project:arm_s.append(norm(np.array(project[f][:2])*px-arm))
    if tip<5.e-6 and first is None:first=f
    if f>=158:assert all(bool(k[0])and float(k[1])<1.e-6 for k in d['vis'])
    assert norm(np.array(d['base'])-x[0,0])<1.e-6
    assert norm(np.array(d['grip'])-x[0,-1])<1.e-6
    if f>=300:
        inter=d['interaction']
        if inter['deflection']>1.e-5:arc.append(f)
        masks.append(inter['clearance'])
    if f>=312 and f<=390:
        assert (expected>0).all()and (expected<px).all()
        assert (arm>0).all()and (arm<px).all()
        lengths.append(norm(arm-expected))
    rows.append(dict(f=f,wing=expected.round(3).tolist(),claw=arm.round(3).tolist(),
        offset=round(norm(expected-x[0,0]),5),deflected=round(d['interaction'].get('deflection',0.),8)))
summary=dict(total=len(data),first_contact=first,latched=len(tip3),max_hook_error=max(alpha3),
        max_wing_error=max(tip3),max_wing_gap_px=max(nearpt),max_tracking_error_px=max(arm_s),
        first_deflection=min(arc) if arc else None,deflect_frames=len(arc),min_barrel_clearance=min(masks),bank_frames=len(lengths),
        projected_span_px=[float(min(lengths)),float(max(lengths))])
print('Anchors:',summary)
assert first==162 and max(alpha3)<5.e-6 and max(tip3)<5.e-6 and max(nearpt)<.05 and max(arm_s)<.1
assert min(masks)>.00056 and len(arc)==0 # foreground line must clear all four bounds, including the wings
if not dry:
    # Independent projection pass with the identical 720 x 1280 camera.
    errs=[]
    for f,d in zip(frames,data):
        oracle=read(root/'work'/'anchors'/'arc_check'/('%04d.json'%f))
        errs.append(abs(np.array(d['paths'])-np.array(oracle['paths'])).max())
    summary['max_path_replay_px']=float(max(errs))
    assert max(errs)<.1,[(f,float(errs[f-150]))for f in frames if errs[f-150]>.1][:6]
result=dict(measurements=summary,rows=rows,
    units='Top-left pixel origin, 720 x 1280. World-space contact and barrel clearance in local scene units. Distances to the padded bounds of the tilted hull, both wings, nacelles and tail over 25 piecewise-linear segments.')
if mode=='geometry':
    (dest/'anchors.json').write_text(json.dumps(result,indent=1),encoding='utf-8');sys.exit(0)
def bilinear(a,x,y):
    p=np.ascontiguousarray(x,dtype=np.float32);q=np.ascontiguousarray(y,dtype=np.float32)
    return cv.remap(a,p,q,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101).astype('f')
def measure(gray,d):
    h,w=gray.shape;ratio=w/720.
    # Sample the three load-bearing members at equal screen-space intervals.
    # A bilateral surround ten to twenty pixels away is used as the baseline.
    x=np.array(d['paths'])[:3]
    segment=x[:,1:]-x[:,:-1]
    cum=np.cumsum(np.linalg.norm(segment,axis=2),axis=1)
    pts=[]
    for v,l in zip(x,cum):
        l=np.r_[0.,l]/l[-1]
        pts.append(np.column_stack([np.interp(np.linspace(.13,.89,119),l,p)for p in v.T]))
    P=np.stack(pts,0)
    normal=np.gradient(P,axis=1)[:,:,::-1]*np.array([1.,-1.])
    normal/=np.maximum(.001,np.linalg.norm(normal,axis=2,keepdims=True))
    def probe(offset):
        q=P[:,:,None,:]+normal[:,:,None,:]*np.array(offset)[None,None,:,None]
        q=ratio*q-.5
        a=bilinear(gray,*[q[:,:,:,k].reshape(3*119,-1) for k in (0,1)]).reshape(3,119,-1)
        return a
    main=probe([-1,0,1]).mean(2)
    base=.5*(probe([-20,-16,-12,-9]).mean(2)+probe([9,12,16,20]).mean(2))
    diff=main-base
    contrast=np.max(diff,axis=0)
    # The local path has the strongest contrast on one of the three strands.
    return dict(avg=round(float(np.mean(contrast)),3),median=round(float(np.median(contrast)),3),
        coverage=round(float(np.mean(contrast>6.)),4),peak=round(float(np.quantile(contrast,.9)),3))
if mode=='graded':
    scores=[]
    for f in range(312,391):
        filepath=root/'work'/'grade'/('f%04d.png'%f)
        source=native(f)
        if not source.exists()or not filepath.exists()or filepath.stat().st_mtime_ns<source.stat().st_mtime_ns:continue
        pic=cv.imdecode(np.fromfile(filepath,np.uint8),cv.IMREAD_COLOR)
        scores.append(dict(frame=f,**measure(cv.cvtColor(pic,cv.COLOR_BGR2GRAY),data[f-150])))
    vals=[s['median']for s in scores]
    print('Graded',len(scores),'frames. Contrast p10, p50, p90',np.quantile(vals,[.1,.5,.9]).round(3))
    print('Lowest',sorted(scores,key=lambda v:v['median'])[:3])
    print('Mean coverage',np.mean([s['coverage'] for s in scores]))
    (dest/'graded_line.json').write_text(json.dumps(scores,indent=1),encoding='utf-8')
    sys.exit(0)
target=review/'draft.mp4' if mode=='draft' else root/read(root/'render-plan.json')['output']
cap=cv.VideoCapture(str(target));assert cap.isOpened()
scores=[];shots={};targetFrames=[159,161,162,164,168,182,202,221,312,330,347,358,378,390,405,411,427,435]
for f in range(450):
    if not (312<=f<=390 or f in targetFrames):
        assert cap.grab();continue
    ok,b=cap.read();assert ok
    info=data[f-150]
    if 312<=f<=390:
        score=measure(cv.cvtColor(b,cv.COLOR_BGR2GRAY),info)
        scores.append(dict(frame=f,**score))
    if f in targetFrames:
        shots[f]=b
cap.release()
result['sampled_contrast']=dict(note='Full-resolution-equivalent luma difference at a projected fibre compared with its shoulders. Wide angle frames 312 to 390 only. Descriptive, separate from the geometric and human checks.',
   median_delta=float(np.median([s['median']for s in scores])),mean_visible_fraction=float(np.mean([s['coverage']for s in scores])),
   sample_count=len(scores),details=scores)
print('Decoded',mode,'median luma contrast',result['sampled_contrast']['median_delta'],'mean evidence',round(result['sampled_contrast']['mean_visible_fraction'],3))
with target.open('rb')as stream:result['sha256']=hashlib.file_digest(stream,'sha256').hexdigest()
(dest/'tension_paths.json').write_text(json.dumps(result,indent=1),encoding='utf-8')
# QA contact sheets are direct crops from native decoded frames. They are
# not reprojected or used as an input to rendering.
def write(name,pic):
    ok,buf=cv.imencode('.jpg',pic,[cv.IMWRITE_JPEG_QUALITY,95]);assert ok;buf.tofile(dest/name)
def checks(fr,region,tw,th,tag,cols=3):
    cells=[]
    for i in fr:
        b=shots[i];h,w=b.shape[:2]
        x,y,X,Y=region
        bx=b[int(y*h/1280):int(Y*h/1280),int(x*w/720):int(X*w/720)]
        img=cv.resize(bx,(tw,th),interpolation=cv.INTER_AREA if bx.shape[1]>=tw else cv.INTER_CUBIC)
        sheet=np.full((th+35,tw+4,3),(20,16,11),np.uint8)
        sheet[1:th+1,2:tw+2]=img
        cv.putText(sheet,'F%03d   %05.2fs'%(i,i/24.),(13,th+23),cv.FONT_HERSHEY_SIMPLEX,.49,(213,215,213),1,cv.LINE_AA)
        cells.append(sheet)
    write(tag+'.jpg',np.vstack([np.hstack(cells[i:i+cols])for i in range(0,len(cells),cols)]))
checks([159,161,162,164,168,182],(44,231,551,992),324,488,'capture')
checks([312,330,347,358,378,390],(0,133,538,1110),322,586,'bank')
checks([405,411,427],(0,40,720,1160),431,670,'wrap')
if mode=='final':
    assert result['sampled_contrast']['median_delta']>5.
    assert result['sampled_contrast']['mean_visible_fraction']>.46
print('Checked load path in',target.name)
