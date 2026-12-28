"""Test the actual 06 second pass against the independent contact solve and the master."""
from pathlib import Path
import json,sys
import cv2 as cv
import numpy as np
from online import movie,base,review,hashfile,plan
from takes import anchors,native
cv.setNumThreads(2)
cv.ocl.setUseOpenCL(False)
partial='--progress' in sys.argv
folder=review/'final'
def load(f):return json.loads(f.read_text(encoding='utf8'))
A={}
def window(a,x,y,w,h):
    v=a[y:y+h,x:x+w]
    return dict(p95=round(float(np.percentile(v,95)),1),max=int(v.max()),over200=int((v>200).sum()))
bars={}
for i in range(300,450):
    if partial and not native(i).is_file():continue
    assert native(i).stem=='depth_%04d'%i and native(i).is_file()
    a,b=load(anchors(i)),load(anchors(i,True))
    assert a['frame']==b['frame']==i
    c=a['interaction'];ref=b['interaction']
    assert c['support']==ref['support'] and len(c['support'])>=5
    drift=max(np.abs(np.array(c[x])-np.array(ref[x])).max()for x in ['head','fore','grasp','toe','sling','next_node','tip_bend'])
    err=max(c['pins'],c['hierarchy'],c['junction_gap'],c['sling_slip'],c['enamel_error'],c['glass']['slip'],*a['error3d'])
    xy=c['crossing']
    assert np.linalg.norm(np.array(c['sling'][:2])*[720,1280]-np.array(xy['red']))<.12
    assert err<1.0e-5 and drift<.00015,(i,err,drift)
    A[i]=dict(crossing=xy,mesh_anchor_error=err,reference_delta=drift,support_count=len(c['support']),source=hashfile(native(i)))
    if i==390:
        for key,t in [('first_pass','kick'),('relit','depth')]:
            path=base/'work'/'test'/(t+'_0390.png')
            if path.exists():bars[key]=window(cv.imdecode(np.fromfile(path,dtype=np.uint8),cv.IMREAD_GRAYSCALE),470,638,80,74)
        assert bars['relit']['p95']<178 and bars['relit']['over200']<21,bars
def minimum(start,end):
    picks=[(A[f]['crossing']['gap_px'],f)for f in A if start<=f<end]
    if not picks:return {}
    gap,f=min(picks);return dict(min_px=round(gap,3),frame=f,samples=len(picks))
focus=minimum(348,353)
bank=minimum(323,393)
print('Evaluated',len(A),'actual frames. F348..352',focus,'during bank',bank,'F390',bars)
if partial:sys.exit(0)
assert focus['samples']==5 and focus['min_px']>20 and len(A)==150
v=load(folder/'validation.json');assert v['passed'] and v['sha256']==hashfile(movie)
cap=cv.VideoCapture(str(movie))
for i in range(390):assert cap.grab()
ok,x=cap.read();cap.release()
assert ok
bars['final']=window(cv.cvtColor(x,cv.COLOR_BGR2GRAY),470,638,80,74)
assert bars['final']['p95']<185 and bars['final']['over200']<25,bars
info=dict(sha256=v['sha256'],test='F300..449 replay / 11 samples along jaw-to-sling chord to all side brace polyline segments / F390 highlights x470:550 y638:712',
          focus=focus,bank=bank,hoist_highlights=bars,count=len(A),max_pin_error=max(a['mesh_anchor_error']for a in A.values()),
          max_reference_drift=max(a['reference_delta']for a in A.values()),min_support=min(a['support_count']for a in A.values()),frames=A)
(folder/'side_brace.json').write_text(json.dumps(info,indent=2,ensure_ascii=False),encoding='utf8')
print('Side brace and hoist tests passed',bars['final'])
