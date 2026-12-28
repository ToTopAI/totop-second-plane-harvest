"""Synced silent review. Left and right are crops at the same PTS from the actual masters."""
from online import base,movie,review,hashfile,probe,workbench
from pathlib import Path
import json,sys,os
import numpy as np
import cv2 as cv
cv.setNumThreads(2)
cv.ocl.setUseOpenCL(False)
test='--test' in sys.argv
pre=review/'sources/source-report.json'
v01=json.loads(pre.read_text(encoding='utf8'))['inputs'][0]
old=Path(v01['path'])
oldhash=hashfile(old);newhash=hashfile(movie)
assert oldhash==v01['sha256']
out=review/'final'
assert newhash==json.loads((out/'inspection.json').read_text(encoding='utf8'))['sha256']
work=base/'work'/('motion_trial' if test else 'motion')
work.mkdir(exist_ok=True)
comp=(work if test else review)/'巨蛛换足_双屏对照.mp4'
baseframe=308
stop=394
count=stop-baseframe
nframes=3*count
fgraph=work/'comparison.ffgraph'
W,H=720,880
gap=16
stroke=4
top=68
wide,height=2*W+gap,H+top
def prepare(i):
    return f'[{i}:v]trim=start_frame={baseframe}:end_frame={stop},settb=expr=1/24,setpts=N,crop={W}:{H}:0:0,setsar=1,format=yuv420p[v{i}]'
graph=[prepare(0),prepare(1),
       f'[v0]pad={W+gap}:{H}:0:0:color=0x0B1218[lhs]',
       f'[lhs][v1]hstack=inputs=2,pad={wide}:{height}:0:{top}:color=0x0B1218,split=2[full][study]',
       '[study]split=2[A][B]',
       '[A]setpts=2*N[even]',
       '[B]setpts=2*N+1[odd]',
       '[even][odd]interleave=nb_inputs=2:duration=longest,settb=expr=1/24,setpts=N[slow]']
dt=r"drawtext=fontfile='C\:/Windows/Fonts/msyhbd.ttc'"
mon=r"drawtext=fontfile='C\:/Windows/Fonts/consola.ttf'"
framecode=r"F %{eif\:if(lt(n,86),n+308,308+floor((n-86)/2))\:d}"
fields=['[full][slow]concat=n=2:v=1:a=0,settb=expr=1/24,setpts=N',
        'drawbox=x=0:y=64:w=720:h=4:color=0x536777:t=fill',
        'drawbox=x=736:y=64:w=720:h=4:color=0x429B97:t=fill',
        dt+":text='V01    原样片':x=20:y=16:fontsize=26:fontcolor=0xCAD5DE",
        mon+f":text='{framecode}':x=610:y=20:fontsize=25:fontcolor=0xADC0D0",
        dt+":text='V02    动作修订':x=756:y=16:fontsize=26:fontcolor=0x99E1D7",
        dt+f":text='原速':x=1370:y=19:fontsize=23:fontcolor=0xF1CB9C:enable='lt(n,{count})'",
        dt+f":text='半速':x=1370:y=19:fontsize=23:fontcolor=0xF1CB9C:enable='gte(n,{count})'",
        'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709[vout]']
graph += [','.join(fields)]
fgraph.write_text(';\n'.join(graph)+'\n',encoding='utf8')
settings=dict(version=1,inputs=[str(old.resolve()),str(movie.resolve())],filtergraph=fgraph.name,output=str(comp),work_dir='bench',
  video_map='[vout]',video=dict(codec='libx264',pixel_format='yuv420p',fps='24',width=wide,height=height,
  args=['-threads:v','3','-profile:v','high','-crf','14','-preset','fast','-g','24','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-metadata','title=巨蛛换足 · 同帧动作对照','-metadata','comment=V01 and V02 / F308-F393 / x1 + x0.5 / silent review']),
  validation=dict(duration=nframes/24,duration_tolerance=.02,codec='h264',pixel_formats=['yuv420p']))
job=work/'motion-plan.json'
job.write_text(json.dumps(settings,indent=2,ensure_ascii=False),encoding='utf8')
if '--check' not in sys.argv:workbench(job)
result=json.loads((work/'bench/validation.json').read_text(encoding='utf8'))
assert result['passed'] and result['sha256']==hashfile(comp)
p=probe(comp)
assert len(p['streams'])==1 and int(p['streams'][0]['nb_frames'])==nframes
# No interpolation. All source frames have to match both passes. Streaming a
# source frame once for each original tick keeps memory consumption modest.
def cap(file):
    v=cv.VideoCapture(str(file))
    assert v.isOpened() and int(round(v.get(cv.CAP_PROP_FPS)))==24
    return v
def frame(v):
    ok,x=v.read()
    assert ok
    return cv.cvtColor(x,cv.COLOR_BGR2GRAY)
v=cap(comp)
errs=[]
events=[]
for phase,dur in enumerate((1,2)):
    a,b=cap(old),cap(movie)
    for j in range(baseframe):
        assert a.grab() and b.grab()
    for f in range(baseframe,stop):
        pa,pb=frame(a)[:H],frame(b)[:H]
        for repeat in range(dur):
            d=frame(v)
            L,R=d[top:,:W],d[top:,W+gap:]
            err=[round(float(cv.mean(cv.absdiff(p,q))[0]),4)for p,q in [(pa,L),(pb,R)]]
            errs.append(err)
            if f in [308,344,358,370,393] and not repeat:events.append([phase,f,len(errs)-1,*err])
    a.release();b.release()
assert not v.grab();v.release()
diff=np.array(errs)
assert diff.max()<2.25,(diff.max(),diff.argmax()//2)
(w:=work/'bench'/'matched.json').write_text(json.dumps(dict(frame_count=nframes,from_frame=baseframe,end_exclusive=stop,version1=oldhash,version2=newhash,comparison=result['sha256'],max_luma_mae=diff.max(axis=0).tolist(),matched=events),indent=2),encoding='utf8')
print('Checked',nframes,'frame pairs. Maximum MAE',diff.max(axis=0),'at',diff.argmax(axis=0),comp)
