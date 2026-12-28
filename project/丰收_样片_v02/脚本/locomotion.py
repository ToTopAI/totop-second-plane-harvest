"""Motion score for the 12.1 spider in the retreat from the passenger zoom.
Evaluate in world space. Unit is the same as in the capture model. No camera input.
The animation writer below keeps a dense record of ALL the world-space grip points.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np, json
from scipy.spatial.transform import Rotation
from scipy.interpolate import PchipInterpolator
from pathlib import Path
root=Path(__file__).resolve().parents[1]
store=root/'work/cache'
rig=np.load(store/'native150.npz')
F=np.arange(150,450,dtype=float)
idx=np.minimum(F-150,176).astype(int)
labels=rig['labels'];frames=len(F);ar=np.array
def norm(a):return np.linalg.norm(a,axis=-1)
def unit(a):return a/np.maximum(norm(a)[...,None],1e-10)
def curve(t,*keys):
    ts=np.array([k[0]for k in keys])
    y=np.array([k[1:]for k in keys],float)
    return PchipInterpolator(np.r_[ts[0]-1,ts,ts[-1]+1],np.concatenate([y[:1],y,y[-1:]]))(np.clip(t,ts[0],ts[-1]))
def s(t,a,b):
    q=np.clip((t-a)/(b-a),0.,1.)
    return q*q*(3.-2.*q)
def wave(t,hit,decay=6.1,omega=.704):
    x=np.maximum(t-hit,0.)
    return np.exp(-x/decay)*np.sin(omega*x)
def peak(t,a,b,c):return s(t,a,b)*(1-s(t,b,c))
def xyz(x,y,z):return np.stack(np.broadcast_arrays(x,y,z),axis=-1)
def mv(M,p):return (M@p[...,None])[...,0]
def R(x,y,z):return Rotation.from_euler('xyz',xyz(x,y,z),degrees=True).as_matrix()
def crossm(x):
    a,b,c=np.moveaxis(x,-1,0);o=a*0
    return np.stack([o,-c,b,c,o,-a,-b,a,o],axis=-1).reshape(x.shape[:-1]+(3,3))
def align(u,v):
    x=unit(u);y=unit(v)
    Q=crossm(np.cross(x,y))
    return np.eye(3)+Q+(Q@Q)/np.maximum(.001,1.+np.sum(x*y,axis=-1))[...,None,None]
def xf(Q,t,src=None):
    M=np.zeros(Q.shape[:-2]+(4,4));M[...,:3,:3]=Q;M[...,:3,3]=t if src is None else t-mv(Q,src);M[...,3,3]=1.;return M
original=rig['bones'][idx].copy();knots=rig['hook'][idx].copy();head=rig['head'][idx]
center=head[:,0,:3,3]
# Body arcs. An outboard feeler scouts while the weight is still on the left.
# The body runs through the weight transfer before hanging from the inner line.
def chest(t):
    x=curve(t,(150,-.627,1.572,.691),(165,-.555,1.356,.537),(175,-.421,1.061,.401),(185,-.206,.724,.078),(196,-.147,.493,.17),(211,.038,.185,-.069),(217,.065,.126,-.114),(231,-.036,.048,-.01),(242,-.089,.021,.042),(258,-.031,-.109,-.052),(267,.052,-.198,-.126),(279,.128,-.087,.085),(286,.105,-.052,.137),(301,0,0,0),(312,-.155,-.123,.092),(324,-.224,-.322,.046),
            (335,.014,-.676,-.336),(350,.508,-1.29,-1.066),(358,.614,-1.424,-1.215),
            (364,.579,-1.482,-1.246),(375,.357,-1.637,-.894),(382,.293,-1.781,-.982),
            (396,.176,-2.184,-1.465),(407,.195,-2.266,-1.553),(421,.21,-2.286,-1.51),(449,.27,-2.34,-1.585))
    x+=wave(t,331,5.,.64)[:,None]*[.009,.008,-.028]+wave(t,375,6.4,.487)[:,None]*[-.014,.023,.041]
    v=curve(t,(150,-13.,6.3,18.),(164,-9.,7.,14.4),(176,1.2,2.6,10.3),(185,6.,-5.8,4.7),(194,1.8,-8.4,1.3),(212,6.1,-2.1,-5.2),(226,2.9,1.4,-2.6),(244,-2.2,-3.7,3.8),(264,5.9,-6.7,3.1),(276,1.6,-9.1,-2.6),(285,-3.2,-6.4,-4.1),(301,0,0,0),(313,2.3,-1.3,-5.4),(325,3.1,3.1,-2.1),(340,9.3,1.2,5.8),
            (354,14.3,-9.7,5.0),(363,15.5,-11.6,2.7),(374,4.53,-16.9,-3.4),(383,6.2,-15.,-5.1),
            (397,12.6,-10.1,-9.6),(412,13.2,-12.3,-9.9),(449,11.2,-12.8,-8.2))
    return x,R(*v.T)
T,body=chest(F)
# Appendages are articulated off their real hinges. The petiole trails a surge.
Mhead=np.zeros_like(head);Mhead[:,0]=xf(body,center+T,center)@head[:,0]
def limb(i,parent,Q):
    base=Mhead[:,parent]@np.linalg.inv(head[:,parent])@head[:,i]
    Mhead[:,i]=base
    Mhead[:,i,:3,:3]=Mhead[:,parent,:3,:3]@Q@np.linalg.inv(head[:,parent,:3,:3])@head[:,i,:3,:3]
trail=chest(F-5.8)[0]-T
limb(1,0,R(12.8*trail[:,2]-5.3*peak(F,321,353,381)-1.42*s(F,380,407),-6*trail[:,0]+1.9*s(F,336,371),
             16*trail[:,0]+3*s(F,345,365)-5.2*s(F,381,403)))
for side,start in [(-1.,2),(1.,7)]:
    k=F-(1.6 if side<0 else 0.)
    bare=.68*peak(k,159,182,201)+.59*peak(k,207,228,244)+.951*peak(k,246,264,277)+.29*peak(k,280,289,302)+.52*peak(k,302,315,331)+.85*peak(k,337,362,374)+.57*s(k,378,389)-.25*s(k,390,411)
    taste=.65*peak(k,160,174,192)+.75*peak(k,194,208,223)+.37*peak(k,223,233,249)+.91*peak(k,246,259,268)+.55*peak(k,271,276,288)+peak(k,302,311,319)+.617*peak(k,322,331,342)+.768*peak(k,349,361,377)+.92*peak(k,380,386,405)
    limb(start,0,R(-3.7*bare,-side*3.9*bare,side*1.4*bare))
    limb(start+1,start,R(-4.8*bare,-side*8.1*bare,side*1.5*bare))
    limb(start+2,0,R(2.14*taste,-side*3.2*taste,side*1.9*taste))
    limb(start+3,start+2,R(-12.1*taste,-side*7.7*taste,-side*3.0*taste))
    limb(start+4,start+3,R(7.*taste,side*3.3*taste,side*.9*taste))
# First leg is the fork. The other front leg is the running noose and wing cable.
D=np.zeros_like(knots)
# Lower, weight-bearing near forefoot. A short probe, a clamp, a long
# pull and a second step down the running line, never a held 'salute'.
holds=curve(F,(150,-2.772,-3.628,-1.202),(165,-2.737,-3.619,-1.264),
    (174,-2.676,-3.727,-1.077),(181,-2.031,-4.896,-1.054),(188,-1.373,-5.326,-2.22),
    (192,-1.351,-5.373,-2.439),(206,-1.286,-5.014,-2.071),(221,-1.425,-4.96,-2.233),
    (243,-1.477,-4.882,-2.17),(263,-1.541,-5.036,-2.222),(277,-1.23,-5.262,-2.451),
    (292,-1.281,-5.196,-2.329),(307,-1.377,-5.241,-2.303),
    (318,-1.404,-5.337,-2.408),(344,-1.24,-5.371,-2.494),
    (353,-1.04,-5.515,-2.132),(361,-.583,-6.727,-2.492),(370,-.611,-7.146,-3.777),
    (375,-.517,-7.293,-4.049),(386,-.596,-7.129,-3.741),(405,-.671,-7.284,-3.916),(449,-.662,-7.287,-3.93))
holds+=wave(F,188,6.,.796)[:,None]*[.04,-.017,-.074]+wave(F,277,7.,.617)[:,None]*[.047,-.019,-.045]+wave(F,370,6.,.764)[:,None]*[.046,-.009,-.073]
D[:,0]=holds-knots[:,0]
def haul(t):
    d=curve(t,(150,1.18,1.072,-.278),(161,.931,.617,-.19),(171,.604,.457,-.561),(186,.259,.147,-.075),(198,.188,-.304,-.399),(211,.057,-.596,-.574),(224,-.094,-.232,-.277),(240,-.057,-.057,-.163),(255,.071,-.146,-.267),(266,.084,-.216,-.421),(278,.014,.091,.048),(283,-.021,.094,.091),(291,-.053,.05,-.021),(302,0,0,0),(312,.103,-.142,-.174),(321,.002,-.356,-.309),
            (333,.398,-.955,-.827),(351,.747,-2.6,-1.987),(362,1.039,-3.06,-2.258),
            (365,1.116,-3.043,-2.186),(374,1.49,-2.527,-1.178),(379,1.281,-2.351,-1.043),
            (387,.82,-2.631,-1.578),(401,.136,-3.016,-2.296),(414,.097,-2.964,-2.25),(449,.043,-3.07,-2.38))
    return d+wave(t,374,6.6,.761)[:,None]*[.051,.032,.109]
D[:,1]=haul(F)
# Free / loaded phases are separate. A released fibre returns to the position
# it would occupy without the spider and does not follow the claw in mid air.
steps={}
def foot(i,start,end,goal,mid,load):
    steps[i]=(start,end,np.array(goal))
    drift=curve(F,(start,0.,0.,0.),*mid,(end,*goal))
    travel=F-end
    rise=s(F,end,end+5)-.28*s(F,end+6,end+13)+.46*s(F,end+13,end+29)
    D[:,i]=drift+(rise+.249*wave(F,end,5.6,.85))[:,None]*load
foot(3,309,330,[.042,-2.962,-1.384],
    [(314,.32,-.177,.297),(320,1.187,-1.14,.371),(325,.91,-2.22,-.453)],[-.309,-.121,-.22])
foot(7,318,341,[-.439,-2.365,-.456],
    [(325,-.05,-.213,.582),(333,-.17,-1.464,.681)],[-.068,-.14,-.114])
foot(2,331,350,[1.269,-2.77,-1.05],
    [(337,-.218,-.526,.455),(343,.227,-1.74,.119),(347,.978,-2.389,-.486)],[.058,-.214,-.243])
foot(6,336,358,[.574,-2.087,-.121],
    [(342,-.064,-.429,.197),(351,.114,-1.43,.319)],[.056,-.081,-.157])
for i in (4,5):
    D[:,i]=T*([.138,.128,.148] if i==4 else [.112,.132,.106])
    D[:,i]+=wave(F,333 if i==4 else 349,6,.641)[:,None]*[.023,.022,-.041]
contact=knots+D
# Separate weighted angular guides for each main knee. Control anatomical
# direction with pole paths while solving distance constraints as equalities.
pole=np.zeros((frames,8,8,3))
def bend(i,ofs,mask=(0.,0.,.22,1.,.97,.34,.057,0.)):
    pole[:,i]+=ofs[:,None,:]*ar(mask)[None,:,None]
bend(0,curve(F,(300,0,0,0),(315,-.036,.11,-.21),(326,.028,.075,-.184),
        (348,.13,-.263,-.34),(362,.214,-.306,-.42),(375,-.214,-.099,.13),
        (398,-.172,-.416,-.623),(449,-.148,-.433,-.659)))
bend(1,curve(F,(150,-.235,.176,.369),(172,.411,-.1,-.424),(186,-.072,-.347,.548),(203,.213,-.367,-.157),(214,.37,-.438,-.435),(228,-.146,-.277,.136),(250,.068,-.029,-.021),(267,.281,-.216,-.396),(280,-.094,-.021,.221),(300,0,0,0),(318,.138,-.233,.351),(339,.484,-.74,.152),
        (358,.949,-.55,-.387),(366,.797,-.666,-.209),(376,.078,-.637,.656),
        (388,.229,-.477,.299),(403,.487,-.698,-.199),(449,.47,-.67,-.19)))
bend(1,curve(F,(301,0,0,0),(316,.19,-.25,-.121),(341,.58,-.503,-.41),
        (362,.624,-.518,-.599),(377,.65,-.12,.0),(407,.497,-.389,-.31),(449,.51,-.42,-.34)),(0,0,0,0,0,.72,1.,0))
bend(2,curve(F,(331,0,0,0),(340,-.126,-.53,.712),(351,.356,-1.062,-.34),(383,.12,-.86,-.191),(449,.15,-.823,-.36)))
bend(3,curve(F,(309,0,0,0),(318,.83,.36,-.09),(329,.96,.244,-.56),(349,1.19,.18,-.708),
        (370,1.12,-.127,-.616),(394,.897,-.178,-.83),(449,.91,-.17,-.91)))
bend(3,peak(F,150,171,199)[:,None]*[.217,.22,-.219],(0,0,1.,.55,.46,.1,.0,0.))
bend(1,peak(F,150,171,199)[:,None]*[-.014,-.161,.118],(0,0,1.,.31,.2,.1,.0,0.))
bend(7,peak(F,318,330,345)[:,None]*[.232,.089,.349])
bend(7,peak(F,303,330,361)[:,None]*[.159,-.067,.112],(0,0,1.,.94,.1,.0,.0,0.))
bend(6,peak(F,336,347,364)[:,None]*[-.04,.167,.41])
def solve():
    p0=np.concatenate([original[...,:3,3],knots[:,:,None]],axis=2)
    p=mv(body[:,None,None],p0-center[:,None,None])+center[:,None,None]+T[:,None,None]
    d=contact-p[:,:,-1]
    # Compensate for trunk roll as the shoulder tracks the plane of support.
    # Each segment remains rigid, including the off-axis hook on the tarsus.
    u=ar([0.,0.,.085,.323,.403,.653,.825,1.])[None,None,:,None]
    q=p+u*d[:,:,None]+pole
    q[:,:,-1]=contact
    # R1 now reaches down to the line on the camera side. Carry the outer
    # elbow around the shell, the wrist unfolds before the claw hooks.
    kp=curve(F,(150,-3.491,-1.486,1.39),(164,-3.37,-1.76,1.247),(175,-3.374,-2.04,1.431),
      (188,-3.045,-2.454,1.207),(199,-3.12,-2.711,1.516),(220,-3.091,-3.294,1.249),
      (245,-3.118,-3.04,1.451),(266,-3.16,-3.36,1.412),(281,-2.81,-3.31,1.704),
      (312,-3.205,-3.284,1.363),(333,-3.595,-3.515,1.064),(350,-3.001,-4.056,.739),
      (366,-2.095,-4.782,.43),(380,-2.16,-4.742,.415),(400,-2.449,-5.204,-.16),(449,-2.398,-5.211,-.26))
    kn=kp+xyz(-.476,-.458,-.137-.094*peak(F,261,277,304))
    q[:,0,2]=p[:,0,2]+.1*(kp-p[:,0,3])
    q[:,0,3]=kp
    q[:,0,4]=kn
    q[:,0,5]=.53*kn+.47*holds+xyz(-.014,-.633,-.299)
    q[:,0,6]=.23*kn+.77*holds+xyz(.096,-.283,.155)
    q[:,0,6]+=peak(F,170,181,191)[:,None]*[.41,-.132,.306]+peak(F,344,359,372)[:,None]*[.37,-.159,.516]
    a=norm(np.diff(p0,axis=2))
    weights=ar([0.,0.,.193,1.,1.,1.4,.771,0.])[None,None,:,None]
    Q=q.copy()
    for k in range(110):
        t=np.diff(Q[:,:,1:],axis=2)
        h=norm(t)
        N=unit(t)
        error=h-a[:,:,1:]
        z=weights[:,:,1:]
        diag=z[:,:,:-1,0]+z[:,:,1:,0]
        off=-np.sum(N[:,:,:-1]*N[:,:,1:],axis=-1)*z[:,:,1:-1,0]
        pull=(q-Q)*(.245 if k<83 else .138 if k<94 else 0.)
        b=error+np.sum(N*np.diff(pull[:,:,1:],axis=2),axis=-1)
        A=np.eye(6)*np.broadcast_to(diag,h.shape)[...,None,:]
        u0=np.arange(5)
        A[:,:,u0,u0+1]=A[:,:,u0+1,u0]=off
        y=np.linalg.solve(A,b[...,None])
        change=pull.copy()
        change[:,:,1:-1]+=weights[:,:,1:-1]*N*y
        change[:,:,2:]-=weights[:,:,2:]*N*y
        Q+=change*(.843 if k<94 else 1.)
        if k>20 and np.max(norm(change))<4e-8:break
    err=norm(np.diff(Q,axis=2))-a
    U=align(np.diff(p,axis=2),np.diff(Q,axis=2))@body[:,None,None]
    M=xf(U@original[...,:3,:3],Q[:,:,:7])
    return M,Q,err
solved,qs,errors=solve()
# Sling and airframe rotate about their loaded point, instead of rotating the
# aircraft around its visual centre. The payload follows a few frames later.
jet=rig['jet'][idx]
sl0=jet[:,:3,3]+mv(jet[:,:3,:3],rig['sling'])
def payload(t):
    beta=.29*peak(t,183,197,218)+.42*peak(t,265,280,299)+peak(t,360,374,386);lift=.76*peak(t,151,176,198)+.37*peak(t,232,262,271)+peak(t,327,349,369)
    J=R(8.6*lift-17.1*beta+4.32*s(t,373,398),10.*lift-26.7*beta+12.5*wave(t,376,9.,.356),
        12.*lift+15.*beta-9.*s(t,377,396)+8.8*wave(t,377,7.6,.517))
    drift=haul(t-1.78)-haul(t)
    offset=sl0-knots[:,1]+.62*drift+curve(t,(150,-.034,.017,-.1),(170,-.095,.085,-.178),(201,.03,.087,-.12),(220,-.077,.094,-.028),(246,.014,-.054,-.051),(266,.086,.11,-.103),(280,.08,.06,-.12),(301,0,0,0),(330,.018,.073,-.088),(351,.136,.156,-.119),
            (364,.076,.162,-.161),(375,.195,-.057,-.257),(384,.108,.055,-.094),(399,-.02,.056,-.092),(449,.01,.127,-.128))
    dist=norm(sl0-knots[:,1])
    length=np.clip(norm(offset),dist*.981,dist*1.038)
    new=contact[:,1]+unit(offset)*length[:,None]
    return xf(J,new,sl0)@jet,new
jetdraw,sling=payload(F)
writer={}
writer['start']=int(F[0]);writer['end']=int(F[-1]);writer['frames']=len(F)
writer['legs']={}
for i,l in enumerate(labels):
    m=qs[:,i];dd=norm(np.diff(m,axis=0))
    lengths=norm(np.diff(m,axis=1))
    joints=norm(m[:,-1]-m[:,1])
    u=unit(np.diff(m,axis=1))
    angles=np.rad2deg(np.arccos(np.clip(np.sum(u[:,:-1]*u[:,1:],axis=-1),-1.,1.)))
    record=dict(length_error=float(abs(errors[:,i]).max()),frame=int(F[abs(errors[:,i]).max(1).argmax()]),speed=float(dd.max()),fastest=int(F[dd.max(1).argmax()]),min_slack=float((lengths[:,1:].sum(1)-joints).min()),max_angle=float(angles.max()))
    writer['legs'][str(l)]=record
    print(l,'err %.2g/%d speed %.4f/%d slack %.2f curl %.1f'%tuple(record.values()),flush=True)
np.savez(store/'performance.npz',original=original,layers=solved,limbs=qs,grip=contact,old=knots,palps=Mhead,parts=rig['parts'],labels=labels,jet=jetdraw,sling=sling,steps=np.array([[i,a,b,*goal]for i,(a,b,goal) in steps.items()]),center=center+T,rotation=body)
(root/'review/trajectory.json').write_text(json.dumps(writer,indent=2),encoding='utf-8')
