"""Decode the actual H.264/AAC file. Film contact, strips, cadence, optics, sync and source-match QC."""
import argparse,os,sys,subprocess,json,hashlib,math,csv
from pathlib import Path
from fractions import Fraction
import numpy as np
import cv2 as cv
from PIL import Image,ImageDraw,ImageFont
import soundfile as sf
from scipy.signal import correlate,correlation_lags
from online import base,review,plan,probe,movie,audio,hashfile,grade_input
cv.setNumThreads(2)
cv.ocl.setUseOpenCL(False)
p=argparse.ArgumentParser()
p.add_argument('which',choices=['monitor','draft','final'])
args=p.parse_args()
mode=args.which
isfinal=(mode=='final')
pilot=(mode=='monitor')
video={'monitor':base/'work/check/monitor.mp4','draft':review/'draft.mp4','final':movie}[mode]
out={'monitor':base/'work/check/qc','draft':review/'draft_review','final':review/'final'}[mode]
out.mkdir(exist_ok=True,parents=True)
strips=out/'strips';strips.mkdir(exist_ok=True)
stills=out/'stills';stills.mkdir(exist_ok=True)
fps=24
vf=probe(video)
vt,at=vf['streams']
W,H=vt['width'],vt['height']
N=460 if pilot else 624
assert W*16==H*9 and Fraction(vt['avg_frame_rate'])==fps and int(vt['nb_frames'])==N
assert vt['codec_name']=='h264' and vt['pix_fmt']=='yuv420p'
assert at['codec_name']=='aac' and int(at['sample_rate'])==48000 and at['channels']==2
assert float(vt['start_time'])==float(at['start_time'])==0
assert all(vt[i]=='bt709'for i in ('color_primaries','color_space','color_transfer'))
if not pilot:
    assert abs(float(at['duration'])-26)<.0001
    assert abs(float(vt['duration'])-26)<.0001
    assert W==(720 if isfinal else 450)
with open(video,'rb')as f:
    header=f.read(2048)
    assert b'moov' in header and (b'mdat'not in header or header.index(b'moov')<header.index(b'mdat'))
# Presentation timestamps, in presentation (not encoded/B-frame) order.
raw=subprocess.check_output(['ffprobe','-v','error','-threads','2','-select_streams','v:0','-show_entries','frame=best_effort_timestamp,key_frame','-of','json',str(video)])
ts=json.loads(raw)['frames'];tick=Fraction(vt['time_base'])
assert len(ts)==N and all(int(q['best_effort_timestamp'])*tick==Fraction(i,fps)for i,q in enumerate(ts))
brief=json.loads((base/'editorial-plan.json').read_text(encoding='utf8'))
marks=[0,18,36,45,63,79,95,114,129,139,149,160,175,188,202,222,244,253,267,279,295,310,333,358,386,407,416,442,450,475,490,517,540,563,584,620]
marks=[x for x in marks if x<N]
zones={
 36:[22,26,30,34,37,39,41,43],
 42:[39,41,42,44,47,50,54,58],
 63:[53,56,59,62,66,70,76,82],
 84:[80,83,84,87,90,94,99,103],
 111:[99,102,106,110,114,118,122,128],
 132:[128,131,132,134,136,138,140,142],
 150:[145,147,148,149,150,151,153,156],
 171:[158,161,164,167,170,173,177,182],
 192:[185,188,190,191,192,193,196,201],
 210:[200,206,210,214,217,221,225,229],
 240:[232,236,240,243,244,247,249,252],
 267:[256,261,265,267,269,271,273,275],
 279:[268,272,275,278,281,284,288,292],
 295:[290,292,293,294,295,296,297,299],
 300:[298,299,300,301,302,305,310,315],
 323:[310,311,314,316,319,320,321,326],
 344:[327,330,333,337,340,344,347,350],
 370:[355,359,362,366,369,371,373,376],
 357:[333,342,349,355,360,366,372,379],
 390:[379,380,381,385,389,390,395,400],
 405:[400,402,403,404,405,406,408,411],
 416:[407,410,412,414,416,419,423,427],
 440:[429,432,435,438,441,444,447,449],
 450:[446,448,449,450,451,452,454,457],
 460:[456,457,458,459,460,461,462,464],
 484:[478,480,482,483,484,485,486,488],
 487:[467,471,475,480,485,490,497,504],
 516:[504,508,513,515,516,519,522,525],
 546:[527,532,537,542,547,552,557,562],
 565:[560,562,564,565,566,569,572,575],
 582:[570,574,578,581,584,588,592,597],
 620:[599,607,615,618,620,621,622,623]}
zones={k:v for k,v in zones.items()if max(v)<N}
picks=[0,17,39,63,112,137,158,180,202,220,252,266,278,294,310,330,358,390,412,441,449,450,461,484,514,546,565,584,620,622]
picks=[x for x in picks if x<N]
wanted=set(marks+picks+[f for v in zones.values()for f in v])
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',13) if Path('C:/Windows/Fonts/consola.ttf').is_file()else ImageFont.load_default(size=12)
def tile(X):return Image.fromarray(cv.cvtColor(X,cv.COLOR_BGR2RGB))
def sheet(frames,path,w=216,c=4):
    hh=round(w*16/9);gap=4;ph=21
    canvas=Image.new('RGB',(c*w+(c+1)*gap,math.ceil(len(frames)/c)*(hh+ph+gap)+gap),(10,15,20))
    ctx=ImageDraw.Draw(canvas)
    for n,f in enumerate(frames):
        xy=(gap+(w+gap)*(n%c),gap+(hh+ph+gap)*(n//c))
        im=thumb[f]
        if im.size!=(w,hh):im=im.resize((w,hh),Image.Resampling.LANCZOS)
        canvas.paste(im,xy)
        flag=f in (149,150,191,192,299,300,449,450,459,460,565,623)
        ctx.text((xy[0]+3,xy[1]+hh+3),'F%03d   %05.2f s'%(f,f/24),font=font,fill='#ffcc8c'if flag else'#b7c6d1')
    canvas.save(path,quality=93,subsampling=0,optimize=True)
thumb={};rows=[];dups=[];black=[];last=None;prev=None;low=[];ssims=[];framebytes=W*H*3
def ssim(a,b):
    a=a.astype('f');b=b.astype('f')
    def g(x):return cv.GaussianBlur(x,(11,11),1.5)
    u=g(a);v=g(b);cov=g(a*b)-u*v
    return float(np.mean((2*u*v+6.5025)*(2*cov+58.5225)/((u*u+v*v+6.5025)*(g(a*a)+g(b*b)-u*u-v*v+58.5225))))
dec=['ffmpeg','-v','error','-xerror','-nostdin','-threads','3','-i',str(video),'-map','0:v:0','-an','-filter_threads','3','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=bicubic+accurate_rnd+full_chroma_int','-pix_fmt','bgr24','-fps_mode','passthrough','-f','rawvideo','pipe:1']
proc=subprocess.Popen(dec,stdout=subprocess.PIPE,stdin=subprocess.DEVNULL)
try:
    for f in range(N):
        data=proc.stdout.read(framebytes)
        if len(data)!=framebytes:raise RuntimeError('Short frame at %d'%f)
        img=np.frombuffer(data,'uint8').reshape((H,W,3))
        if f in wanted:thumb[f]=tile(cv.resize(img,(234,416),interpolation=cv.INTER_AREA))
        if f in picks:tile(img).save(stills/('f%04d.jpg'%f),quality=97,subsampling=0)
        y=cv.cvtColor(img,cv.COLOR_BGR2GRAY)
        small=cv.resize(y,(180,320),interpolation=cv.INTER_AREA)
        mn=int(y.min());mx=int(y.max())
        if mx<7:black.append(f)
        if last is not None and np.array_equal(last,y):dups.append(f)
        dm=float(cv.absdiff(prev,small).mean()) if prev is not None else 0.
        if f and dm<.3:low.append(f)
        h=cv.calcHist([y],[0],None,[256],[0,256]).ravel()/(W*H)
        lo,med,hi=np.searchsorted(np.cumsum(h),[.02,.50,.98])
        row=dict(frame=f,sec=round(f/fps,5),key=int(ts[f]['key_frame']),min=mn,max=mx,mean=round(float(y.mean()),3),
            dark_p02=int(lo),p50=int(med),p98=int(hi),black_ratio=round(float(h[:6].sum()),5),
            white_ratio=round(float(h[250:].sum()),5),mean_change=round(dm,3),detail=round(float(cv.Laplacian(small,cv.CV_32F).std()),3))
        if isfinal:
            reference=cv.imdecode(np.fromfile(grade_input(f),np.uint8),cv.IMREAD_COLOR)
            y0=cv.cvtColor(reference,cv.COLOR_BGR2GRAY)
            delta=cv.absdiff(y,y0)
            row['luma_mae']=round(float(delta.mean()),3)
            row['luma_mse']=round(float(cv.norm(y,y0,cv.NORM_L2SQR))/(W*H),4)
            if f in wanted or f%10==0:
                score=ssim(y,y0)
                ssims.append((score,f))
                row['luma_ssim']=round(score,5)
        rows.append(row);last=y;prev=small
        if f%100==0:print('Decoded',mode,f,'of',N,flush=True)
    assert not proc.stdout.read(1) and proc.wait()==0
finally:
    if proc.poll()is None:proc.kill();proc.wait()
sheet(marks,out/'contact.jpg',180,6)
for k,frames in zones.items():sheet(frames,strips/('f%04d.jpg'%k))
if not pilot:
    sheet([16 if 16 in thumb else 17,112,202,266,358,412,484,584],out/'story.jpg',234,4)
    sheet([202,220,266,278],out/'front_legs.jpg',234,4)
    sheet([450,475,490,517,540,563,584,620],out/'pullback.jpg',234,4)
with (out/'frame_metrics.csv').open('w',newline='',encoding='utf-8-sig') as stream:
    fields=list(rows[0]);writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(rows)
def group(start,end):
    sub=[q for q in rows if start<q['frame']<end]
    if not sub:return None
    dif=[v['mean_change']for v in sub]
    return {'from':start,'to_exclusive':min(end,N),'mean_luma':round(float(np.mean([v['mean']for v in sub])),2),
    'median_change':round(float(np.median(dif)),3),'peak_change':max(dif),'peak_frame':int(sub[int(np.argmax(dif))]['frame'])}
cuts={x['id']:group(x['start_frame'],x['end_exclusive'])for x in brief['outputBeats'] if x['start_frame']<N}
jumps=sorted([(r['mean_change'],r['frame'])for r in rows],reverse=True)[:18]
# Audio alignment: compensate only AAC encoder priming specified by MP4.
# Measure the sample with maximum correlation at the window impact and exit.
pcm=np.frombuffer(subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(video),'-map','0:a:0','-af','aresample=48000','-ac','2','-f','f32le','pipe:1']),'<f4').reshape((-1,2))
sound,sr=sf.read(str(audio),dtype='float32')
src=sound[:N*2000]*10**(-1.24/20)
m=min(len(src),len(pcm))
def gain_db(z):return round(float(20*math.log10(max(1.e-9,z))),4)
def md(x):return np.sqrt(np.mean(x*x))
def sim(a,b):return float(np.mean(a*b)/(md(a)*md(b)+1e-12))
lags=[];effects=[]
for f in (40,133,208,270,294,320,414,450,492,580,620):
    if f>=N:continue
    i=max(0,(f-4)*2000);j=min((f+4)*2000,m)
    a=src[i:j].mean(1);b=pcm[i:j].mean(1)
    corr=correlate(b,a,mode='full',method='fft')
    a0=int(np.argmax(corr)-len(a)+1)
    lags.append(a0);effects.append(dict(f=f,lag_samples=a0,ref_correlation=round(sim(a,b),6),rms_db=gain_db(md(b))))
audio_checks=dict(effective_samples=N*2000,decoder_samples=len(pcm),packet_tail_padding=len(pcm)-N*2000,sync_lags=lags,
 events=effects,lr_corr=sim(pcm[:m,0],pcm[:m,1]),mono_level=gain_db(md(pcm[:m].mean(1))),
 stereo_level=gain_db(md(pcm[:m])),peak_sample_dbfs=gain_db(float(abs(pcm[:m]).max())),reference_correlation=sim(src[:m],pcm[:m]))
results=dict(file=video.relative_to(base).as_posix(),sha256=hashfile(video),frames=N,width=W,height=H,fps=fps,colors='BT.709',
 timing='All presentation timestamps equal n / 24',duplicates=dups,black_frames=black,low_motion_below_0_3=low,changes=jumps,beats=cuts,audio=audio_checks)
if isfinal:
    results['transfer']={'luma_mae':float(np.mean([x['luma_mae']for x in rows])),
        'mean_ssim':float(np.mean([s for s,f in ssims])),'samples':len(ssims),'lowest_ssim':sorted(ssims)[:9],
        'mean_psnr_db':10.*math.log10(255.**2/max(1.e-7,np.mean([x['luma_mse']for x in rows])))}
    report=json.loads((out/'validation.json').read_text(encoding='utf8'))
    assert report['passed'] and report['sha256']==results['sha256']
    assert (out/'master.sha256').read_text(encoding='utf8').startswith(results['sha256'])
print('Decoded',N,'frames. Black / exact repeats:',black,dups)
print('Top changes',jumps[:10]);print('Audio',m,'alignment',lags,'r',round(audio_checks['reference_correlation'],6))
if isfinal:print('Picture',results['transfer'])
def save(): (out/'inspection.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
save()
if not pilot:
    assert not dups and black==[623],(dups,black)
    assert m==N*2000 and 0<=len(pcm)-N*2000<1024
    assert max(abs(v)for v in lags)<=1 and audio_checks['reference_correlation']>.99
results['passed']=True;save()
print('Checked',mode,len(zones),'strips',out,flush=True)
