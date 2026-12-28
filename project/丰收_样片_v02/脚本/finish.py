"""A deterministic lens/transfer function for the native frames.

No retiming, generated frames or synthesized in-betweens. A non-learned
patch registration between the adjacent full renders supplies a velocity
estimate. Within a frame every shutter tap is on the central rendered frame.
Neighbouring samples are used only to reject very low-amplitude Monte Carlo
noise on static surfaces. No history across scene cuts.
"""
import sys,argparse,time,os,math,json
os.environ['OMP_NUM_THREADS']='1'
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
import cv2 as cv
from pathlib import Path
from takes import native
from functools import lru_cache
cv.setNumThreads(2)
cv.ocl.setUseOpenCL(False)
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('frames',nargs='?',default='150:484')
parser.add_argument('--pre',action='store_true')
parser.add_argument('--partial',action='store_true')
parser.add_argument('--tag',default='grade')
parser.add_argument('--redo',action='store_true')
parser.add_argument('--draft',action='store_true')
parser.add_argument('--flat',action='store_true')
parser.add_argument('--no-grain',action='store_true')
parser.add_argument('--dry',action='store_true')
parser.add_argument('--slow',action='store_true')
parser.add_argument('--source',default='frames')
args=parser.parse_args()
work=root/'work'
out=work/args.tag
out.mkdir(exist_ok=True)
def select(tag):
    s=[]
    for x in tag.split(','):
        if not ':' in x:s.append(int(x))
        else:s.extend(range(*map(int,x.split(':'))))
    return s
seq=select(args.frames)
baseline=root.parent/'丰收_样片_v01'/'work'
def rawfile(i):
    if 150<=i<484:return native(i)
    if i>=484:return baseline/'test'/('web_%04d.png'%i)
    return baseline/'frames'/('f%04d.png'%i)
def correction(i):
    if i<44 or 91<=i<144:return 'wing'
    return None
def corrected(y,i):
    # Regional re-renders are actual same-size ray samples. Only denoiser
    # margins are feathered; no scaling, camera shift, or time-domain warp.
    name=correction(i)
    if not name or args.pre:return y
    p=baseline/'test'/(name+'_%04d.png'%i)
    if not p.exists():
        if args.partial:return y
        raise FileNotFoundError(p)
    b=cv.imdecode(np.fromfile(p,np.uint8),cv.IMREAD_COLOR)
    assert b.shape[1]==y.shape[1]
    if b.shape==y.shape:return b
    assert name!='arch'
    h=len(b)
    # The border is in empty sky on the wing side. On the upper support
    # side it is below the whole new geometry, in the static cable field.
    a=y[-h:] if name=='wing' else y[:h]
    u=np.arange(h,dtype='f')
    w=smooth(u,1.,40.) if name=='wing' else smooth(u,h-2.,h-39.)
    if name=='ledge' and i>398:w*=1.-smooth(i,398,404)
    if name=='ledge' and i<303:w*=smooth(i,300.,303.)
    a[:]=np.uint8(a+(b.astype('f')-a)*w[:,None,None]+.5)
    return y
@lru_cache(maxsize=4)
def raw(i):
    f=rawfile(i)
    y=cv.imdecode(np.fromfile(f,np.uint8),cv.IMREAD_COLOR)
    if y is None:raise FileNotFoundError(f)
    assert y.shape[:2]==(1280,720),(i,y.shape)
    return corrected(y,i)
def write(f,x):
    ok,dst=cv.imencode('.png',x,[cv.IMWRITE_PNG_COMPRESSION,1])
    assert ok
    tmp=f.with_name('.tmp'+f.name)
    dst.tofile(tmp)
    tmp.replace(f)
H,W=1280,720
Y,X=np.indices((H,W),np.float32)
cx=(X-W*.5)/W;cy=(Y-H*.5)/H
vign0=(cx**2*.89+cy**2*1.23)
VX=cx*(1.+vign0*2.2)
VY=cy*1.54*(1.+vign0*2.2)
LUT=np.arange(256,dtype=np.float32)*(1./255.)
toLin=np.where(LUT<=.04045,LUT/12.92,np.power((LUT+.055)/1.055,2.4))
fromLin=np.arange(32768,dtype=np.float32)/32767.
fromLin=255.*np.where(fromLin<=.0031308,fromLin*12.92,1.055*np.power(fromLin,1./2.4)-.055)
def lerp(a,b,t):return a+(b-a)*t
def smooth(f,a,b):
    z=np.clip((f-a)/(b-a),0.,1.)
    return float(z*z*(3-2*z)) if np.ndim(z)==0 else z*z*(3-2*z)
def piece(t,knots):
    return float(np.interp(t,[i[0] for i in knots],[i[1]for i in knots]))
def g(x,r):
    return cv.GaussianBlur(x,(0,0),r,borderType=cv.BORDER_REFLECT_101)
def mini(x,f):
    return cv.resize(x,(max(2,round(x.shape[1]*f)),max(2,round(x.shape[0]*f))),interpolation=cv.INTER_AREA)
def expand(x,wh=(W,H)):return cv.resize(x,wh,interpolation=cv.INTER_LINEAR)
def light(z):return cv.transform(z,np.array([[.0722,.7152,.2126]],np.float32))
def mapxy(M,x,y,method=cv.INTER_LINEAR):
    return cv.remap(M,np.asarray(x,dtype="f"),np.asarray(y,dtype="f"),method,borderMode=cv.BORDER_REFLECT_101)
# Non-neural DIS uses inverse patch search and spatial regularization.
flow=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
flow.setFinestScale(0 if not args.draft else 1)
flow.setGradientDescentIterations(16 if not args.draft else 9)
flow.setVariationalRefinementIterations(4 if not args.draft else 2)
flow.setUseSpatialPropagation(True)
# Suppress contrast flicker but don't smooth geometric detail.
@lru_cache(maxsize=4)
def scale(i):
    mono=cv.cvtColor(raw(i),cv.COLOR_BGR2GRAY)
    n=cv.resize(mono,(432,768) if not args.draft else (288,512),interpolation=cv.INTER_AREA)
    return cv.LUT(n,np.uint8(255.*LUT**.733))
def velocities(i,j):
    a=scale(i);b=scale(j)
    v=flow.calc(a,b,None)
    mag=cv.magnitude(v[:,:,0],v[:,:,1])
    if mag.max()>.286*a.shape[1]:v*=np.minimum(1.,(.286*a.shape[1])/(mag+.001))[:,:,None]
    return v*(W/a.shape[1])
def raw_exposure(i):
    assert 150<=i<484
    b=raw(i)
    if args.flat:return toLin[b]
    lo,hi=(0,149) if i<150 else ((150,449) if i<450 else (450,622))
    prev=i>lo and rawfile(i-1).exists()
    nxt=i<hi and rawfile(i+1).exists()
    if not args.partial:
        assert i==lo or prev,(i,'Missing preceding frame')
        assert i==hi or nxt,(i,'Missing following frame')
    if not(prev or nxt):return toLin[b]
    q0=velocities(i,i-1) if prev else None
    q1=velocities(i,i+1) if nxt else None
    if not prev:d=q1
    elif not nxt:d=-q0
    else:
        # The shorter of inconsistent vectors contributes less blur at
        # occlusions, variable zoom and the change of focus through silk.
        d=(q1-q0)*.5
        er=cv.magnitude(q1[:,:,0]+q0[:,:,0],q1[:,:,1]+q0[:,:,1])
        s0=cv.magnitude(d[:,:,0],d[:,:,1])
        d*=np.clip(1.14-er/(s0+2.4)*.57,.31,1.)[:,:,None]
    # Real-time changes in exposure. Freeze the eyelashes, let the engine
    # streak; optical zoom speeds up, hesitates, then locks.
    amt=piece(i,[(0,.181),(32,.218),(42,.271),(49,.3),(59,.219),(80,.196),
      (86,.31),(96,.217),(129,.279),(135,.418),(149,.479),(150,.428),
      (162,.333),(182,.247),(212,.241),(218,.326),(227,.293),(243,.297),
      (250,.156),(286,.174),(295,.328),(304,.379),(315,.36),(328,.311),
      (364,.328),(401,.356),(428,.331),(442,.254),(449,.248),(450,.311),
      (461,.354),(475,.422),(488,.383),(520,.377),(536,.41),(554,.368),(565,.258),(623,.252)])
    # Occasional subpixel motion should not soften a stationary frame.
    sm=cv.magnitude(d[:,:,0],d[:,:,1])
    avail=np.percentile(sm,98.73)
    # Confidence-guided conservative anti-flicker in the darkest diffuse areas.
    if not args.draft and i>145 and prev and nxt:
        y=cv.cvtColor(b,cv.COLOR_BGR2GRAY).astype('f')
        w0=expand(q0);w1=expand(q1)
        n0=mapxy(raw(i-1),X+w0[:,:,0],Y+w0[:,:,1])
        n1=mapxy(raw(i+1),X+w1[:,:,0],Y+w1[:,:,1])
        dist=np.maximum.reduce([cv.absdiff(n0,b).max(2),cv.absdiff(n1,b).max(2)])
        mix=smooth(dist,16.,3.)*smooth(y,195.,44.)*smooth(expand(er),4.9,.5)*.267
        # Static noise only: clip to ±1.5 display codes.
        mov=cv.addWeighted(n0,.5,n1,.5,0.)
        b=np.uint8(np.clip(b+np.clip((mov.astype('f')-b)*mix[:,:,None],-1.5,1.5)+.5,0.,255.))
        del n0,n1,w0,w1,mix
    a=toLin[b]
    peak=amt*avail
    if peak<.516:return a
    g0=np.minimum(1.,(25.+5.*float(132<i<155))/(amt*sm+.0001))
    g0*=smooth(sm,.542,2.64)
    nd=expand(g(d*g0[:,:,None],.531))*(amt*.5)
    rad=int(min(11 if not args.draft else 4,max(1,math.ceil(peak*.54))))
    x=np.zeros_like(a)
    total=0.
    # Stratified shutter taps inside the same physical frame.
    for j in range(-rad,rad+1):
        u=j/(rad+.5)
        weight=.88+.12*math.cos(math.pi*u)
        if j==0:x+=weight*a
        else:
            tap=mapxy(a,X+nd[:,:,0]*u,Y+nd[:,:,1]*u)
            x+=weight*tap
        total+=weight
    return x/total
tracepath=root/'review'/'loads_D.json'
beacons={} if not tracepath.exists() else {q['f']:q for q in json.loads(tracepath.read_text(encoding='utf8'))['data']}
def halation(z,f,day):
    # Multi-scale optical scatter in display-linear light.
    y=light(z)
    little=mini(z,.25)
    l=light(little)
    mask=smooth(l,.141+.159*day,.489+.27*day)
    pr=little*mask[:,:,None]
    mid=expand(g(pr,1.41))
    wide=expand(g(mini(pr,.25),2.51))
    glints=smooth(y,.38+.155*day,.85)
    bloom=g(z*glints[:,:,None],1.7)
    # Red emergency light spreads further through the pressure glass.
    rmask=smooth(little[:,:,2]-.58*(little[:,:,1]+little[:,:,0]),.064,.41)
    red=expand(g(little*rmask[:,:,None],2.89))*.241
    proj=beacons.get(f)
    if proj and proj['flash']>0 and f>=474:
        fx,fy,d=proj['beacon'];px,py=W*fx,H*fy
        # Photographic hot core of the real, projected aircraft light.
        # Below one pixel the point itself is covered by the antialias filter.
        r=math.sqrt(15.47/max(d,1.))*.696+1.067
        dx,dy=round(px),round(py)
        if 44<=dx<W-45 and 44<=dy<H-45:
            win=(slice(dy-44,dy+45),slice(dx-44,dx+45))
            k=(X[win]-px)**2+(Y[win]-py)**2
            scatter=.966*np.exp(-k/(r*r))+.264*np.exp(-k/(14*r*r))+.033*np.exp(-k/(104*r*r))
            red[win]+=scatter[:,:,None]*np.array([.006,.022,.974],np.float32)*proj['flash']*(.731+.371*smooth(f,517,549))
    z=z+mid*.064+wide*(.052+.012*day)+bloom*.071+red
    return z
def finish(z,f):
    if f==623:return np.zeros((H,W,3),'uint8')
    day=1.-smooth(f,114.,149.)
    z=halation(z,f,day)
    # Subtle highlight compression to avoid a hard video clip.
    z=z/(1.+.119*np.maximum(z-.548,0.))
    # Lens vignetting is stronger at the wide end, weaker on the phone crop.
    zoom=smooth(f,41.,57.)-smooth(f,83.,102.)+smooth(f,211.,248.)-smooth(f,300.,319.)
    fac=1.-(.334-.159*zoom)*vign0-.173*vign0*vign0
    z*=fac[:,:,None]
    z=fromLin[np.minimum(32767,np.maximum(0.,z*32767.)).astype('i')]
    l=light(z)
    wide=expand(g(mini(l,.125),4.2))
    # Retain hair detail at the toe; reduce the milky fog in the gallery.
    gray=smooth(l,3.,45.)*smooth(l,255.,168.)
    texture=(l-wide)*(.071+.035*day)*gray
    finite=g(l,1.19)
    detail=(l-finite)*(.166-.041*day)
    detail*=smooth(abs(l-finite),.811,3.42)
    detail*=smooth(f,243,249) if 243<=f<=249 else 1.
    # S-curve with a gradual flare shoulder. Cyan, steel and amber stay separated.
    xv=[0,8,16,24,37,52,74,103,137,167,196,226,244,255]
    night=[2.2,9.8,17.5,25.,37.,52.,76.9,108.2,146.,180.1,209.,234.7,247.7,253.2]
    sun=[2.2,8.21,14.9,21.7,33.4,46.,65.2,94.1,131.,167.,200.7,233.,248.4,253.]
    tab=np.interp(np.arange(256),xv,lerp(np.array(night),np.array(sun),day)).astype('f')
    lv=np.clip(l,0,254.99);ix=lv.astype('uint8')
    lout=lerp(tab[ix],tab[ix+1],lv-ix)
    base=lout+texture+detail
    tint=z-l[:,:,None]
    # Lower blue levels in daylight shade, preserving saturated safety lights.
    gain=.935-.031*day+.107*smooth(np.max(abs(tint),axis=2),37.,91.)
    out0=base[:,:,None]+tint*gain[:,:,None]
    mid=smooth(l,6.,66.)*smooth(l,233.,143.)
    hi=smooth(l,132.,231.)
    out0[:,:,0]+=mid*(.87-1.37*day)-hi*(.72+3.33*day)
    out0[:,:,1]+=mid*(.51+.651*day)+hi*.51
    out0[:,:,2]+=(-.61*mid+hi*(.333+2.34*day))
    # Subpixel lateral lens spread. Center of frame, eye and load point stay crisp.
    ca=.168-.071*zoom
    out0[:,:,0]=mapxy(out0[:,:,0],X+ca*VX,Y+ca*VY)
    out0[:,:,2]=mapxy(out0[:,:,2],X-ca*.691*VX,Y-ca*.691*VY)
    if not args.no_grain:
        rng=np.random.default_rng(947291+f)
        grain=rng.standard_normal((H,W),dtype=np.float32)
        grain+=.27*expand(rng.standard_normal((H//2,W//2),dtype=np.float32))
        grain*=.511+.351*mid-.14*hi
        out0+=grain[:,:,None]
    return np.uint8(np.clip(out0+.5,0,255))
start=time.perf_counter()
for i,f in enumerate(seq):
    name=out/('f%04d.png'%f)
    if name.exists() and not args.redo:
        deps=[rawfile(k)for k in (f-1,f,f+1)if (150<=f<450 and 150<=k<450)or(450<=f<484 and 450<=k<=484)]
        if deps and all(p.exists() and p.stat().st_mtime_ns<=name.stat().st_mtime_ns for p in deps):continue
    z=finish(raw_exposure(f),f) if f!=623 else np.zeros((H,W,3),np.uint8)
    if not args.dry:write(name,z)
    if i%14==0 or i==len(seq)-1:print('Grade',f,'%d/%d'%(i+1,len(seq)),'%.2f'%(time.perf_counter()-start),flush=True)
    if args.slow:time.sleep(.054)
