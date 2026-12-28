"""Frame locked acoustic design: 48k, 2 channels. Each sound is constructed
from locally excited filters and mechanical resonators, without samples,
speech, music, a remote service, or any inference."""
import numpy as np, scipy.signal as sig, scipy.ndimage as ndi
from pathlib import Path
from math import pi,tau,exp
import math, json,soundfile as sf
from kinetic import Stepper
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work'/'audio'
OUT.mkdir(exist_ok=True)
sr=48000;k=sr//24;N=624*k
rng=np.random.default_rng(9022198)
a,b,c,d=[np.zeros((N,2),np.float64) for _ in range(4)]
def seconds(n):return np.arange(n)/sr
t=seconds(N);F=24*t
def rms(x):return np.sqrt(np.mean(x*x)+1.e-17)
def norm(x):return x/rms(x)
def smooth(x):
    x=np.clip(x,0.,1.)
    return x*x*(3.-2.*x)
def ease(x,st,end):return smooth((x-st)/(end-st))
def env(framevals,X=F):
    # Piecewise normalized cosine crossfades
    pts=np.array(framevals,dtype=float)
    return np.interp(X,pts[:,0],pts[:,1]) if len(pts)==2 else np.interp(X,pts[:,0],pts[:,1])
def bell(x,pos,scale):return np.exp(-.5*((x-pos)/scale)**2)
def bp(x,lo,hi,order=2):
    return sig.sosfilt(sig.butter(order,[lo,hi],fs=sr,btype='bandpass',output='sos'),x)
def air(n,lo,hi,order=2):
    # Ramp in from a settled filter, including the narrow bearing resonances.
    pad=max(1200,int(sr*4./lo))
    return norm(bp(rng.normal(0,1,n+pad),lo,hi,order)[pad:])
def wander(n,rate=11):
    x=np.arange(0,n+2*sr/rate,sr/rate)
    y=rng.normal(0.,1.,len(x))
    return np.interp(np.arange(n),x,y)
def drift(n,r,scale):return np.exp(np.clip(wander(n,r)*scale,-.63,.62))
def pan(stem,x,f,amount=0.,amp=1.):
    h=int(round(f*k));m=max(0,-h);n=min(len(x),N-h)
    if m>=n:return
    mono=x[m:n]*amp
    # Constant energy stereo, short interaural difference above 800 Hz.
    g=np.sqrt([1.-amount,1.+amount])
    for side in (0,1):
        lag=int(max(0,amount*(1-2*side))*23)
        start=h+m+lag
        end=min(N,h+n+lag)
        if end>start:stem[start:end,side]+=g[side]*mono[:end-start]
def wash(stem,amp,low,high,spread=.23,order=2,flutter=.035,rate=2.1):
    mono=air(N,low,high,order)*drift(N,rate,flutter)
    decor=air(N,low,high,order)*drift(N,rate*1.107,flutter)
    for side in range(2):stem[:,side]+=(mono+decor*spread*(1.-2.*side))/math.sqrt(1+spread**2)*amp
def impulse(stem,f,amp,lo,hi,duration,p=0.,attack=.0012,kink=0.,cloth=0.):
    n=int(sr*duration*5.2+sr*attack*2+4);u=seconds(n)
    shape=(1-np.exp(-u/attack))*np.exp(-u/duration)
    if kink:shape=shape*(.87+.57*bell(u,duration*.72,kink))
    x=air(n,lo,hi,2)
    if cloth:x+=cloth*air(n,2118,4480,1)
    pan(stem,x*shape,f,p,amp)
def reson(stem,f,amp,pars,p=0.,pitch=1.,speed=1.,on=.00096):
    # Damped modes of a struck laminate. Frequency, amplitude and decay time.
    n=int(sr*max(i[2] for i in pars)*5.2*speed)
    v=seconds(n);out=np.zeros(n)
    for freq,g,damp in pars:
        shift=.017*np.exp(-v/.011)
        ph=tau*np.cumsum(freq*(1.+shift)*pitch+freq*.0025*wander(n,34))/sr
        out+=g*np.sin(ph+rng.uniform(-.061,.061))*np.exp(-v/(damp*speed))
    pan(stem,out*(1.-np.exp(-v/on)),f,p,amp)
def scrim(stem,f,duration,amp,p,soft=1.,density=1.,dir=1.):
    # Many strands losing their grips at different times; the thicker
    # fibres release before the higher partials in a dry, irregular cascade.
    n=max(64,int(sr*duration))
    u=seconds(n);y=u/duration
    accel=.313+.687*y if dir>=0 else .913-.639*y
    contact=np.maximum(0.,1.+.624*wander(n,33.))
    rub=air(n,121*soft,442*soft)*.894+air(n,513*soft,1189*soft)*.511+air(n,1781*soft,4329*soft)*.215*soft**.73
    win=(np.sin(pi*y)**.66)*contact*accel
    pan(stem,rub*win,f,p,amp)
    for j in range(int(duration*density*39)+3):
        a=rng.uniform(.04,.997)
        h=f+a*duration*24.
        pitch=rng.uniform(.692,1.294)*soft
        val=amp*rng.uniform(.316,1.28)*(math.sin(pi*a)**.61)
        impulse(stem,h,val,362.*pitch,1734.*pitch,rng.uniform(.0018,.013),p,.00044,cloth=.13*soft)
        if j%4==1:
            reson(stem,h,val,[(574,1.,.014),(1331,.38,.006),(1723,.22,.008)],p,pitch,.773)
def groan(stem,f,dur,amp,p=.0,base=1.0):
    # Slip-stick friction under structural load. The excitation is a
    # cluster of short noise pulses, never a triggered tone or chord.
    n=int(sr*dur);u=seconds(n);x=u/dur
    rate=(31.+rng.uniform(11,32)*np.sin(x*pi)**2)*drift(n,37,.317)
    q=np.flatnonzero(np.diff(np.floor(np.cumsum(rate)/sr))>0)
    pulses=np.zeros(n)
    pulses[q]=rng.uniform(.11,.89,len(q))*rng.choice([-1.,1.],len(q))
    pulses+=rng.normal(0,.039,n)
    shape=smooth(x/.23)*smooth((1.-x)/.57)*drift(n,7.13,.33)
    z=np.zeros(n)
    for freq,Q,weight in [(68,4.1,.687),(128,8.,.533),(192,4.8,.384),(418,9.1,.235),(767,7.1,.102),(1211,5.3,.039)]:
        A,B=sig.iirpeak(freq*base,Q,fs=sr)
        z+=weight*norm(sig.lfilter(A,B,pulses))
    pan(stem,z*shape,f,p,amp)
# 01–07: cabin. Flight rumble and compressed boundary-layer hiss behind a double pane.
inside=1.-ease(F,449.37,450.)
outside=ease(F,449.57,450.24)
startup=.78+.22*ease(F,0.,4.)
airflow=env([(0,1.),(40,1.032),(90,.993),(124,1.093),(139,.927),(150,.681),(172,.634),(200,.703),(236,.613),(268,.644),(292,.827),(312,.947),(360,.811),(391,.748),(421,.728),(445,.516),(450,.461)])
idle=(1.03-.297*ease(F,130,188)-.111*ease(F,237,267)+.167*ease(F,283,302)-.048*ease(F,405,437))
wash(a,.396*idle,41,112,.081,3)
wash(a,.227*idle,108,214,.129,3,.061)
wash(a,.25*airflow,155,368,.184,2)
wash(a,.154*airflow,333,827,.286,2)
wash(a,.103*airflow,787,1611,.321,2)
wash(a,.067*airflow,1461,3910,.382,2)
wash(a,.029*airflow,3361,8491,.523,2)
# Soft, nearly blended shaft order and compressor bands, RPM wandering a little in turbulence.
rot=(88.614+.22*wander(N,3.)+1.42*ease(F,50,128)-7.713*ease(F,135,222)-3.761*ease(F,231,320)-5.146*ease(F,391,440))
for shift,p,e in [(.247,-.214,.78),(-.143,.301,.969)]:
    ph=tau*np.cumsum(rot+shift+.098*wander(N,4.2))/sr
    sig0=.071*np.sin(ph)+.052*np.sin(ph*2.0124)+.0241*np.sin(ph*3.959)+.0112*np.sin(ph*11.637)
    pan(a,sig0*idle*drift(N,3.7,.113),0.,p,e)
# Exterior sound on the fuselage changes as the engine passes above.
wash(a,.529*bell(F,145.34,6.1)+.213*bell(F,134,6.8),33,87,.082,3,.091)
wash(a,.219*bell(F,143.82,4.4),79,149,.112,2,.081)
wash(a,.178*bell(F,162.8,3.7)+.214*bell(F,197.6,3.31),61,143,.16,1)
for f,h,w,p in [(40.6,.181,.127,-.22),(44.4,.079,.094,-.087),(83.4,.139,.08,-.17),(148.1,.106,.141,.19),(210.3,.089,.077,.113),(239.65,.116,.053,.027)]:
    scrim(b,f,h,w,p,.837,.537)
# Trim flex. A light contact on the wing at 162 and an echo at the aircraft's first tug.
frame_modes=[(57.3,1.14,.201),(111,.658,.124),(247,.598,.073),(498,.376,.041),(672,.161,.051),(1524,.106,.019)]
def rattle(f,amp,p,amount=1.):
    for j in range(12):
        delay=.028*j+rng.uniform(.002,.047)
        scale=amp*math.exp(-delay/.113)*rng.uniform(.3,1.3)
        impulse(b,f+24*delay,scale,152.3,1068.*amount,.011,p,.00028,cloth=.063)
        reson(b,f+24*delay,scale*.32,frame_modes,p,rng.uniform(1.54,2.25),.34)
for f,level in [(162,.467),(195.5,.274)]:
    reson(b,f,level,frame_modes,.198,1.,.83)
    impulse(b,f,level*.612,47,224,.046,.18)
    rattle(f,level*.72,.244)
    scrim(b,f+.34,.412,level*.076,.18,.591,.88)
# No cue at the eyes. The load becomes audible only through the wing.
groan(b,266,.763,.161,.17,.872)
scrim(b,271.1,.43,.082,.285,.83,1.3)
groan(b,283,1.031,.194,.168,.711)
wash(b,.613*bell(F,295.6,4.212),28,95,.073,3,.187)
# 294, then 297. The blow to the airframe precedes the little phone impact.
reson(b,294.03,1.54,frame_modes,.172,.857,1.11)
impulse(b,293.98,1.31,69,427,.078,.28,attack=.0009)
impulse(b,294.27,.751,184,1358,.028,.24,.00064,cloth=.076)
rattle(294.32,.712,.18,.879)
reson(b,296.93,.629,[(189,1.28,.038),(631,1.,.029),(1193,.74,.011),(1842,.419,.006),(3581,.231,.0032)],-.054)
impulse(b,296.96,.883,389,2381,.015,-.04,.00035,cloth=.181)
impulse(b,298.51,.218,742,1730,.016,-.07,.0007,cloth=.226)
scrim(b,297.24,.362,.221,-.129,.891,.821,-1.)
groan(b,300.2,1.578,.321,.052,.893)


# 06: a few of the near footsteps as transmitted through the same sheet as the
# outer wing. The distant crowd is seen, not heard. Follow actual stance entries.
meta=[]
J=np.load(ROOT.parent/'丰收_样片_v01'/'work'/'cache'/'spider0.npz')
def steps(seed,period,walk,panpos,gain,ext=False):
    st=450 if ext else 300;en=623 if ext else 449
    sm=Stepper(J['J'],J['axis'],seed,st,en,period,2.28 if ext else 2.29,walk=walk)
    register=np.argwhere((sm.u[:-1]>0.)&(sm.u[1:]==0.))
    for i,j in register:
        f=int(i+st+1);j=int(j)
        if not ext:
            if f<310 or f>414:continue
            amount=math.exp(-((f-365)/52)**2)*gain
            if j in (5,6,7):amount*=.45
            lag=1.36 if panpos<0 else 2.16
        else:
            if f<486 or f>609:continue
            amount=gain*math.exp(-((f-565)/62)**2)
            lag=2.5 if panpos<0 else 3.1
        side=panpos+.073*((j%2)*2.-1.)
        p=q0=rng.uniform(.83,1.22)
        cv=d if ext else b
        # Contact deposits the load into a short creak and later 50–130 Hz rattle.
        tim=f+lag
        meta.append(dict(source='out' if ext else 'in',seed=seed,leg=j,land=f,airframe_frame=tim))
        impulse(cv,tim,.754*amount,92*p,376*p,.051,side,.0036)
        reson(cv,tim+.016,.748*amount,[(72,1.11,.131),(129,.6,.085),(358,.358,.047),(667,.182,.021)],side,p)
        scrim(cv,tim+.38,.089,amount*.43,side,1.21 if ext else .696,.94)
        if j<3:groan(cv,tim+.62,.317,amount*.63,side,.912*p)
steps(130,53,.938,-.26,.286);steps(872,56,.896,.216,.214)
wash(b,.196*bell(F,335,15)+.243*bell(F,377,24),43,127,.17,2,.23)
scrim(b,316.9,.247,.132,.249,.83,1.12)
groan(b,353.2,1.413,.228,-.114,.932)
groan(b,383.3,1.369,.198,.18,.642)
wash(b,.21*bell(F,398,8.96),68,176,.18,2,.08)
scrim(b,400.5,.289,.071,-.373,.661,.914)
# 07: sticky fibres strike the local side of the pane. Slight hollow slap.
for f,h,p in [(434.,.441,.34),(436.,.299,.241),(438.,.213,.221),(439.,.296,.148),(441.,.378,.13),(443.,.142,.08),(445.,.603,.043)]:
    impulse(b,f,h*.869,442.,2437.,.0134,p,.00054,cloth=.246)
    impulse(b,f+.027,h*.684,155.,512.,.034,p,.00137)
    reson(b,f,h*.53,[(254,1.,.039),(741,.687,.027),(1837,.43,.018),(3315,.129,.008)],p,rng.uniform(.922,1.13))
scrim(b,433.1,.663,.183,.202,1.123,1.38)
scrim(b,444.1,.387,.24,.12,.851,1.48,-1.)
groan(b,439.3,.514,.185,.123,1.42)
# 08–09: outside. Sound perspective changes at the cut, not a cross-fade
# over the last cabin shot. Shear peaks and falls away from the airframe.
jetenv=env([(0.,.51),(449,.51),(450,.86),(460,1.),(471,1.06),(486,.859),(504,.682),(518,.563),(531,.297),(548,.185),(565,.093),(590,.084),(624,.078)])
wash(c,.596*jetenv,49,189,.243,3,.061)
wash(c,.385*jetenv,146,461,.389,2,.071)
wash(c,.227*jetenv,337,1318,.421,2,.104)
wash(c,.174*jetenv,1271,3689,.63,2,.126)
wash(c,.091*jetenv,3413,7814,.681,2,.16)
# The exhaust is nearer the first window and quickly becomes a point source.
hz=592.+13.3*wander(N,3.4)-128.*ease(F,456,496)
pan(c,np.sin(tau*np.cumsum(hz)/sr)*drift(N,10.,.16)*jetenv**2,0.,-.127,.041)
wind=env([(0,.056),(450,.121),(468,.27),(497,.358),(520,.497),(548,.78),(558,.677),(571,.547),(585,.591),(595,.55),(613,.342),(624,.214)])
wash(c,.673*wind,31,86,.163,3,.131)
wash(c,.388*wind,103,244,.26,3,.173)
wash(c,.194*wind,213,521,.39,3,.167)
wash(c,.159*wind,557,1274,.614,2,.17)
wash(c,.068*wind,1793,6447,.764,2,.23)
# Low broad-band escapes, crossing walls of fibre and backwash.
wash(c,.381*bell(F,502,13)+.379*bell(F,539,13),46,108,.117,3,.122)
wash(c,.132*bell(F,502,9)+.174*bell(F,539,11),153,462,.338,2,.127)
for f,w,v,p in [(456.,.621,.326,.17),(463.,.474,.197,-.1),(474.,.291,.203,.317),(485.,.738,.256,.138),
                (499.,.488,.296,.236),(511.,.473,.151,-.163),(529.,.714,.156,-.574),(544.,.672,.141,.49),(558.,.431,.173,.423),(567.,.914,.271,.38)]:
    scrim(d,f,w,v,p,rng.uniform(.694,1.23),rng.uniform(.68,1.39))
for f,w,v,p,u in [(453.,.943,.36,-.2,1.21),(464.,1.4,.533,.23,.772),(482.,1.014,.531,.03,.681),(496.,1.49,.359,.084,1.04),
                  (513.,.91,.267,-.3,.628),(521.,1.652,.32,.311,.733),(545.,1.823,.309,-.39,.535),(557.84,1.166,.419,.426,.858),(567.,1.091,.307,.313,.634)]:
    groan(d,f,w,v,p,u)
steps(152,77,.731,-.43,.136,True);steps(372,71,.817,.449,.136,True)
# Load checked by wing box at the end of the pull. No pulse on any red light.
for f,v,p,base in [(473.6,.448,.191,.813),(485.43,.706,.207,.708),(503.71,.36,-.198,.681),(561.6,.572,.461,.791),(581.3,.892,.206,.621)]:
    impulse(d,f,v,37.*base,221.*base,.137,p,.0107)
    impulse(d,f+.31,v*.41,109.,618.*base,.052,p,.0043)
    reson(d,f+.17,v*.661,[(61,1.,.29),(116,.719,.174),(212,.472,.273),(481,.31,.063),(747,.168,.139)],p,base,1.257,.011)
    scrim(d,f-.432,.245,v*.352,p,.977,.843)
# Aftershock crosses the hanging web. Shorter strands settle first.
for i in range(45):
    f=581.53+rng.uniform(.0,22.)
    side=rng.uniform(-.913,.91)
    v=.134*exp(-(f-582.)*.074)
    impulse(d,f,v*.876,82,641,.039,side,.00339)
    if i%2:scrim(d,f,.107,v*.562,side,.869,.61)
wash(d,.334*bell(F,584.6,8.4),26,77,.081,3,.084)
wash(d,.183*bell(F,590.1,9.6),92,198,.166,2,.063)
groan(d,588.01,1.296,.154,-.422,.61)

def cable(stem,f,sec,amp,side,base,hard):
    # Stress noise generated by a stick-slip bow acting on lossy composite
    # panel resonances. Friction locks and breaks; the filters do the ringing.
    n=int(sr*sec);t=seconds(n);u=t/sec;w=drift(n,13,.241)
    start=sr//42
    excitation=(np.tanh(1.2*wander(n,177.))+air(n,330.,2307.)*.36)
    freq=base*(112.+smooth(u/.79)*86.+11.*wander(n,16.4))
    phase=np.cumsum(freq)/sr
    pulses=np.maximum(0.,np.sin(tau*phase))**5
    source=excitation*(pulses+.069)*w
    layer=np.zeros(n)
    for k,z,level in [(172,22,.76),(259.,29,.551),(387,16,.293),(692.,22,.314),(896.,15,.198),(1197,13,.198*hard),(1738.,17,.092*hard)]:
        A,B=sig.iirpeak(k*base,z,fs=sr)
        layer+=level*norm(sig.lfilter(A,B,source))
    v=1.286*bell(u,.41,.23)*smooth(u/.227)*smooth((1.-u)/.18)
    v*=.81+.32*np.sin(u**1.3*17.)+.09*np.cos(u*33.)
    pan(stem,layer*v,f,side,amp)
def failure(stem,f,amp,side,base,rate):
    # Very short shear stutters, with a blunt trailing hook rather than a pitched sting.
    for j in range(5):
        shift=j*.472+rng.uniform(.0,.17)
        w=amp*(1.-.146*j)
        impulse(stem,f+shift,w,293*base,1224*base,.011,side,.00039,cloth=.142)
        reson(stem,f+shift,w,[(147,1.,.044),(315,.457,.031),(512,.39,.013),(1146,.218,.019),(1776,.149,.014)],side,base*rng.uniform(.907,1.106),rate)
    impulse(stem,f,amp*1.43,57*base,159*base,.176,side,.002)
# Airspeed falls sharply as silk takes the wing. The fan tone winds down
# and the lower structural frequencies continue where the airflow dies.
cabin_env=env([(0,1.),(51,1.),(104,.971),(129,1.047),(140,.941),(157,.851),(174,.744),(198,.677),(224,.567),(257,.45),(279,.527),(294,.412),(308,.641),(317,.611),(352,.582),(375,.732),(400,.596),(431,.392),(450,.291)])
a*=cabin_env[:,None]
# The phone shifts against fabric, just before the first fast zoom.
scrim(b,39.52,.219,.33,-.129,.963,1.156)
scrim(b,84.03,.139,.254,.084,.917,1.066,-1.)
cable(b,161.76,.592,.198,.104,.829,.446)
failure(b,162.64,.237,.071,.817,.844)
groan(b,194.08,.479,.192,.117,1.21)
cable(b,267.53,.977,.186,.317,.714,.491)
scrim(b,278.02,.29,.136,.273,.669,.98)
cable(b,288.26,.411,.126,.136,.871,.929)
impulse(b,294.23,.978,45.,139.,.263,.121,.0118)
failure(b,295.91,.337,.137,.89,.878)
cable(b,318.71,.621,.096,-.206,.713,.677)
cable(b,350.1,.546,.174,-.181,.954,.574)
cable(b,364.82,.417,.114,.171,.71,.871)
cable(b,373.94,.82,.192,-.178,.62,.477)
failure(b,382.17,.22,-.124,.93,.894)
scrim(b,414.47,.329,.057,.146,.466,.82)
cable(b,432.6,.529,.17,.228,1.121,.82)
# Several exposure changes reveal the independent currents in the canyon.
c*=env([(0,.726),(450,.716),(461,.863),(477,.8),(500,.729),(517,.663),(531,.813),(551,.794),(560,.633),(572,.367),(580,.331),(593,.591),(610,.513),(624,.638)])[:,None]
cable(d,454.17,.847,.268,.341,1.218,1.051)
failure(d,476.7,.426,.184,.937,1.43)
cable(d,476.83,1.217,.328,.199,.673,.891)
cable(d,501.49,.834,.314,-.357,.72,1.276)
cable(d,521.95,1.287,.317,.527,.494,.692)
scrim(d,533.97,.745,.417,-.41,.74,.861)
cable(d,556.48,.854,.326,.577,.637,1.214)
cable(d,565.81,1.026,.416,.271,.438,1.)
failure(d,581.4,.427,.171,.644,1.916)
impulse(d,581.22,.761,37.6,103.,.434,-.01,.0267)
impulse(d,581.56,.39,91.,183.,.257,.187,.0297)
cable(d,585.93,1.036,.198,-.128,.511,1.16)

# Low-frequency load signals through the wing spar. A distant footfall
# remains inaudible unless its web is in contact with our aircraft.
saved_rng=rng
rng=np.random.default_rng(54528)
for leg,contact,lag,amp,pan0,scale in [('R1',188,3.43,.284,-.183,.934),('L2',330,2.83,.372,.188,1.019),
        ('R2',350,2.51,.241,-.141,1.084),('R1',370,2.36,.391,-.213,.829)]:
    f=contact+lag
    reson(b,f,amp,frame_modes,pan0,.804*scale,.672)
    impulse(b,f+.046,.544*amp,44.*scale,176.*scale,.13,pan0,.0065)
    impulse(b,f+.151,.351*amp,139.*scale,783.*scale,.039,pan0,.0016,cloth=.091)
    scrim(b,f+.192,.13,.223*amp,pan0,.748,.86)
    meta.append(dict(source='hero',leg=leg,land=contact,airframe_frame=f))
# The second take-up is deliberately smaller than the violent cabin stop at 294.
cable(b,203.91,.53,.083,.221,.849,.65)
cable(b,333.81,.683,.112,.192,.716,.489)
groan(b,368.2,.558,.177,.181,.693)
impulse(b,377.37,.532,49.,158.,.221,.124,.0077)
rattle(377.77,.216,.173,.791)
reson(b,377.51,.396,frame_modes,.223,.689,.781)
meta.append(dict(source='hero',leg='L1',land=374,airframe_frame=377.37))
rng=saved_rng
# Airframe reflections and the distinct, much slower return of the nest.
def room(x,length,first,amount,hpf,lpf,decay):
    irs=[]
    for i in range(2):
        n=int(length*sr);u=seconds(n)
        g=bp(rng.normal(0.,1.,n),hpf,lpf,2)
        g*=np.exp(-u/decay)*smooth((u-first)/(first*.492))
        g/=np.sqrt(np.sum(g*g))
        for j in range(6):
            t=int(sr*first*rng.uniform(1.,7.35))
            g[t]+=rng.uniform(.131,.257)*(1 if j%3==0 else -1)
        irs.append(g)
    y=np.zeros_like(x)
    for i in range(2):
        y[:,i]=sig.oaconvolve(.698*x[:,i]+.302*x[:,1-i],irs[i],mode='full')[:N]
    return x+y*amount
a=room(a,.184,.0021,.068,162.,2535.,.0233)
b=room(b,.416,.0021,.193,197.,2196.,.061)
d=room(d,2.93,.103,.369,71.,1926.,.496)
mix0=(a+b)*inside[:,None]+(c+d)*outside[:,None]
mix0*=startup[:,None]
# De-rumble; low ratio buss compression with a short attack and slow release.
raw=sig.sosfilt(sig.butter(3,28.,'highpass',fs=sr,output='sos'),mix0,axis=0)
ref=bp(raw[:,0]+raw[:,1],94,5910)
ms=np.sqrt(np.maximum(0,ndi.uniform_filter1d(ref**2,int(sr*.047))))
det=ndi.maximum_filter1d(ms,int(sr*.156),origin=int(sr*.047))
duck=np.maximum(1.,det/1.16)**-.379
raw*=ndi.uniform_filter1d(duck,int(.059*sr))[:,None]
# Transparent peak guard. No look-ahead leg is left in the output.
lim=ndi.maximum_filter1d(np.max(np.abs(raw),axis=1),int(.057*sr))
gain=ndi.uniform_filter1d(np.minimum(1.,3.01/np.maximum(lim,.05)),int(.029*sr))
mix=raw*gain[:,None]
mix*=((1.-ease(F,622.69,623.01))*(.022+.978*ease(F,0.,.251)))[:,None]
mix/=np.abs(mix).max()
assert mix.shape==(1248000,2) and np.isfinite(mix).all()
sf.write(str(OUT/'soundtrack_source.wav'),mix*.792,sr,subtype='PCM_24')
data=dict(rate=sr,frames=624,samples=N,peak=float(np.max(abs(mix))*.792),RMS=float(rms(mix*.792)),stereo_correlation=float(np.corrcoef(mix.T)[0,1]),events=meta)
(ROOT/'review'/'cues.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
print('48K STEREO local foley',mix.shape,'peak',round(data['peak'],4),'RMS',round(data['RMS'],4),'correlation',round(data['stereo_correlation'],4),'events',len(meta))
