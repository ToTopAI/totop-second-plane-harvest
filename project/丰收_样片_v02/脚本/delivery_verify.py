"""Verify the exact portion used in the review excerpt after both encodes."""
from online import base,movie,review,hashfile,probe
import json,os,subprocess,sys
from pathlib import Path
import numpy as np
import cv2 as cv
cv.setNumThreads(1)
cv.ocl.setUseOpenCL(False)
def read(path):return json.loads(path.read_text(encoding='utf-8'))
output=read(base/'editorial-plan.json')['deliveryOutputs']
fout=review/'final'
clip=base/output['excerpt']
source=read(fout/'validation.json')
cut=read(base/'work/brace/bench/validation.json')
assert hashfile(movie)==source['sha256'] and hashfile(clip)==cut['sha256']
for path,frames in ((movie,624),(clip,324)):
    v,a=probe(path)['streams']
    assert v['codec_name']=='h264'and a['codec_name']=='aac'and a['sample_rate']=='48000'and a['channels']==2
    assert v['avg_frame_rate']=='24/1'and v['width']==720 and v['height']==1280
    assert v['color_space']=='bt709' and v['color_range']=='tv'
    for track in [v,a]:
        assert abs(float(track['start_time']))<1e-5 and abs(float(track['duration'])-frames/24)<.0011
    assert int(v['nb_frames'])==frames
a=cv.VideoCapture(str(movie));b=cv.VideoCapture(str(clip))
for k in range(144):assert a.grab()
scores=[]
for k in range(324):
    ok,x=a.read();assert ok
    ok,y=b.read();assert ok
    score=cv.PSNR(cv.cvtColor(x,cv.COLOR_BGR2GRAY),cv.cvtColor(y,cv.COLOR_BGR2GRAY))
    scores.append(score)
assert not b.grab() and len(scores)==324
b.release();a.release()
assert min(scores)>34,(min(scores),np.argmin(scores))
def pcm(fn,frames):
    samples=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(fn),'-map','0:a:0','-ac','2','-ar','48000','-f','f32le','pipe:1'])
    raw=np.frombuffer(samples,'<f4').reshape(-1,2)
    assert len(raw)>=frames*2000 and len(raw)<frames*2000+1024
    return raw[:frames*2000]
p=pcm(movie,624)[144*2000:468*2000];q=pcm(clip,324)
ratios=[];lags=[]
for i in range(1,323,14):
    for j in [0,1]:
        t=i*2000+1000
        u=p[t-2000:t+2000,j];v=q[t-2024:t+2024,j]
        c=np.correlate(v,u,'valid')
        lags.append(int(np.argmax(c))-24)
        ratios.append(float(np.corrcoef(u,v[24:-24])[0,1]))
assert min(ratios)>.978 and max(abs(k)for k in lags)<=1,(min(ratios),lags)
snip=dict(master=source['sha256'],excerpt=cut['sha256'],first_frame=144,end_exclusive=468,
          frame_count=len(scores),fps=24,seconds=13.5,psnr_luma_min=min(scores),psnr_luma_median=float(np.median(scores)),worst_frame=144+int(np.argmin(scores)),
          sample_rate=48000,stereo_checkpoints=len(lags),peak_offset_samples=max(abs(q)for q in lags),min_r=float(min(ratios)))
(fout/'excerpt_sync.json').write_text(json.dumps(snip,ensure_ascii=False,indent=2),encoding='utf8')
print('Matched frames',len(scores),'worst PSNR',round(min(scores),2),'min audio r',round(min(ratios),5),'offset',max(abs(q)for q in lags))
