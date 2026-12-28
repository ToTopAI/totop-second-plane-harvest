"""Physically layered cumulus bank and sky. Integrate single-scattering and light cones through a noisy density field.
The result is an HDR radiance cache used behind the moving geometry of the real camera.
"""
import os,sys,math,time
from pathlib import Path
os.environ.setdefault('NUMBA_NUM_THREADS','8')
import numpy as np
from numba import njit,prange
from math import sqrt,exp,sin,cos
root=Path(__file__).resolve().parents[1]
size=int(sys.argv[1]) if len(sys.argv)>1 else 480
rng=np.random.default_rng(293)
lut=rng.uniform(0,1,(128,128,128)).astype(np.float32)
@njit(fastmath=True,inline='always')
def mix(a,b,u):return a+(b-a)*u
@njit(fastmath=True)
def noise(a,b,c):
    i,j,k=math.floor(a),math.floor(b),math.floor(c)
    x,y,z=a-i,b-j,c-k
    x=x*x*(3.-2.*x);y=y*y*(3.-2.*y);z=z*z*(3.-2.*z)
    l=(i+1)&127;m=(j+1)&127;n=(k+1)&127;i=i&127;j=j&127;k=k&127
    A=mix(mix(lut[i,j,k],lut[l,j,k],x),mix(lut[i,m,k],lut[l,m,k],x),y)
    B=mix(mix(lut[i,j,n],lut[l,j,n],x),mix(lut[i,m,n],lut[l,m,n],x),y)
    return mix(A,B,z)
@njit(fastmath=True)
def fb(a,b,c,n,r):
    h=0.;w=1.
    for _ in range(n):
        h+=w*(noise(a,b,c)-.5)
        a,b,c=2.071*(-.8*b-.6*c)+.61,2.054*(.8*a+.36*b-.48*c)+1.6,2.013*(.6*a-.48*b+.64*c)+2.91
        w*=r
    return h
@njit(fastmath=True)
def ball(x,y,z):
    return 1.-math.sqrt(x*x+y*y+z*z)
@njit(fastmath=True)
def shape(x,y,z):
    # The central break and a high shelf above it give the jet a field of clean negative space.
    l1=ball((x+2.61)/1.63,(y-9.1)/1.91,(z+1.63)/1.36)
    l2=ball((x+2.1)/.821,(y-8.63)/1.329,(z+.885)/.99)
    l3=ball((x+1.87)/1.143,(y-10.1)/1.51,(z+1.49)/.873)
    l4=ball((x+1.299)/.73,(y-9.48)/1.06,(z+1.663)/.571)
    rr=ball((x-2.394)/1.029,(y-11.256)/2.54,(z+.02)/2.423)
    r2=ball((x-1.832)/.647,(y-10.5)/.997,(z+.587)/.824)
    r3=ball((x-1.987)/.687,(y-10.854)/1.176,(z-.695)/.904)
    b1=ball((x+.883)/1.149,(y-10.676)/1.077,(z+2.872)/.867)
    b2=ball((x+.371)/.576,(y-10.836)/1.414,(z+2.235)/.64)
    b3=ball((x+.51)/.961,(y-10.366)/.922,(z+2.323)/.803)
    b4=ball((x+.768)/1.206,(y-6.11)/1.764,(z+2.77)/1.228)
    top=ball((x+2.86)/3.49,(y-12.149)/2.02,(z-2.929)/1.053)
    t1=ball((x+2.37)/1.343,(y-11.34)/2.196,(z-1.18)/1.39)
    t2=ball((x+1.06)/.851,(y-11.236)/1.196,(z-2.26)/.761)
    return max(l1,l2,l3,l4,rr,r2,r3,b1,b2,b3,b4,top,t1,t2)
@njit(fastmath=True)
def rho(x,y,z,octs):
    w=shape(x,y,z)
    if w<-.649:return -1.
    a=noise(x*1.153,y*.941,z*.937)-.5
    b=noise(x*1.771+18.08,y*1.631,z*1.6+5.1)-.5
    p=x+.421*a;q=y+.197*b;r=z+.197*a+.121*b
    h=shape(p,q,r)
    if h<-.421:return min(-.15,h+.15)
    d=.675*fb(3.18*p,3.26*q,3.121*r,octs,.568)
    return h+d+.213*a+.083*b-.056
@njit(fastmath=True)
def light(x,y,z,ox,oy,oz):
    s=0.;h=.027
    for j in range(7):
        l=rho(x+h*ox,y+h*oy,z+h*oz,max(2,5-j))
        s+=max(0.,min(1.,l*4.6))*(h*.72+.006)*10.5
        if s>5.:break
        h=h*1.94+.006
    return s
@njit(fastmath=True)
def ray(u,v,seed):
    xdir=(u-.5)*14/23.
    zdir=(v-.5)*24/23.
    sun=(-.457,.715,.529)
    dp=(xdir*sun[0]+sun[1]+sun[2]*zdir)/sqrt(1.+xdir*xdir+zdir*zdir)
    skyglow=max(0.,dp)**9
    high=min(1.,max(0.,zdir*2.47+.238))
    cirrus=max(0.,fb(xdir*14.7-4.,2.+zdir*4.,zdir*27.,6,.564)-.136)**1.34
    scatter=.286*cirrus+.716*skyglow
    sr=.109-.069*high+scatter
    sg=.247-.137*high+scatter*.938
    sb=.462-.167*high+scatter*.793
    if zdir<-.093:
        q=1./-zdir
        ripple=fb(xdir*q*4.1,q*8.4,3.2,6,.518)
        glint=exp(-((xdir-.062)/.049)**2-((zdir+.216)/.111)**2)*(max(0.,ripple+.193*fb(xdir*q*38.,q*86.,.13,3,.55)+.096)**4)*123
        h=min(1.,(-zdir-.093)*10.8)
        sr=mix(sr,.055+.049*ripple+glint,h);sg=mix(sg,.143+.052*ripple+.893*glint,h);sb=mix(sb,.203+.067*ripple+.753*glint,h)
    # Secondary high-altitude strata appear behind the big cumulus formations.
    s=fb(xdir*16.2+2.1,zdir*31.8+1.4,1.,7,.58)
    cl=min(1.,max(0.,s+.02))*max(.0,1.-abs(zdir+.113)*15.)
    sr+=cl*.792;sg+=cl*.76;sb+=cl*.686
    a=1.;r=0.;g=0.;b=0.;Y=4.04+seed*.113
    while a>.0021 and Y<15.41:
        X=Y*xdir;Z=Y*zdir
        t=rho(X,Y,Z,8)
        if t>0.:
            ds=.012+min(t,.283)*.06
            step=1.-exp(-ds*min(1.,t*5.95)*23.)
            optical=light(X,Y,Z,sun[0],sun[1],sun[2])
            indirect=.5*light(X,Y,Z,-.176,.069,.90)
            base=.034+.043*max(0.,min(1.,.58+.291*Z))+.131*exp(-indirect*1.061)
            energy=(exp(-optical)*1.731+exp(-.37*optical)*.441+exp(-optical*.194)*.105)*(.681+1.94*skyglow)
            lining=(1.-min(1.,t*6.))*exp(-optical*.95)*(.217+2.57*skyglow)
            fade=min(1.,max(0.,(Y-5.)*.0178))
            r+=a*step*mix(base*.783+energy*1.17+lining,.367,fade)
            g+=a*step*mix(base*1.19+energy*.986+lining*.95,.538,fade)
            b+=a*step*mix(base*1.94+energy*.768+lining*.872,.876,fade)
            a*=1.-step
        elif t<-.75:ds=.166
        elif t<-.32:ds=.047
        elif t<-.128:ds=.024
        else:ds=.009
        Y+=ds*(.904+.172*seed)
    return r+a*sr,g+a*sg,b+a*sb,a
@njit(fastmath=True,parallel=True)
def mapcloud(W,H):
    res=np.zeros((H,W,4),np.float32)
    for j in prange(H):
        for i in range(W):
            seed=(i*12577+j*45193+43*i*j)%7537/7537.
            res[j,i]=ray((i+.5)/W,(j+.5)/H,seed)
    return res
if __name__=='__main__':
    now=time.time()
    H=round(size*24/14)
    print('Build far field',size,H,flush=True)
    C=mapcloud(size,H)
    print('Radiance',np.percentile(C[:,:,0],[1,50,99]),'duration',time.time()-now,flush=True)
    np.save(root/'work'/'cache'/('sky%d.npy'%size),C)
    # Display transform for a small lighting proof only
    L=C[::-1,:,:3]*1.18
    rgb=np.uint8(np.clip(((L*(2.51*L+.03))/(L*(2.43*L+.59)+.14))**.4545*255,0,255))
    rgb.tofile(root/'work'/'cache'/('dome%d.rgb'%size))
