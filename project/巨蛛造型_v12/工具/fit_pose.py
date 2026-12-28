import numpy as np, math, json, os
from scipy.optimize import minimize
from pathlib import Path
from math import sin,cos,pi
import numpy as np,math
from math import sin,cos,pi,tau
def arr(a): return np.asarray(a,dtype=np.float64)
def unit(x): return x/np.maximum(1.e-10,np.linalg.norm(x,axis=-1,keepdims=True))
def clen(x): return np.linalg.norm(x,axis=-1)
c,s=cos,sin
x,y,z=.247,.337,.342
Rot=np.array([[c(z),-s(z),0],[s(z),c(z),0],[0,0,1]])@np.array([[c(y),0,s(y)],[0,1,0],[-s(y),0,c(y)]])@np.array([[1,0,0],[0,c(x),-s(x)],[0,s(x),c(x)]])
offset=arr((-.183,-.083,.203))
def G(p): return arr(p)@Rot.T+offset
def back(p): return (arr(p)-offset)@Rot
def xyz(x,y,z):return np.stack(np.broadcast_arrays(x,y,z),axis=-1)
def lerp(a,b,t):return arr(a)+(arr(b)-arr(a))*t


A=np.array([[.716,-.664,-.224],[.913,-.249,-.264],[.905,.231,-.212],[.723,.565,-.151]])
B=np.array([[1.132,-1.029,-.154],[1.313,-.446,-.213],[1.289,.342,-.208],[1.117,.819,-.164]])
abd=np.array([-.125,2.55,.505])
B[:,0]+=[.06,.128,.176,.132]
B[3,1]+=.027
B[0,1]-=.071; B[1,1]+=.039;B[2,1]-=.042;B[1,2]-=.075
targets={
'L1':[(1.461,-1.131,-.446),(3.17,-2.56,.571),(3.504,-2.714,-.069),(1.824,-2.46,-1.033),(.872,-2.111,-1.554),(.462,-2.068,-1.93)],
'R1':[(-1.297,-1.987,.52),(-1.92,-3.06,2.423),(-1.538,-3.53,2.844),(.626,-3.988,2.758),(2.108,-4.054,2.262),(2.864,-4.03,1.737)],
'L2':[(1.583,-.216,-.164),(2.926,-.691,1.034),(3.45,-.644,.794),(4.284,-.732,-1.084),(4.108,-1.053,-2.306),(3.748,-1.204,-2.78)],
'R2':[(-1.888,-.954,.062),(-3.566,-1.432,.041),(-3.849,-1.534,-.504),(-3.996,-1.973,-2.197),(-3.774,-2.544,-3.125),(-3.561,-2.844,-3.689)],
'L3':[(1.334,.75,.134),(2.728,1.344,1.864),(3.161,1.695,1.956),(4.539,1.964,1.092),(5.17,2.01,.126),(5.304,1.889,-.517)],
'R3':[(-2.045,-.198,.664),(-3.671,.221,1.52),(-4.136,.29,1.318),(-5.264,.19,-.021),(-5.386,-.026,-1.241),(-5.168,-.227,-1.813)],
'L4':[(.993,1.46,.331),(1.533,2.367,2.466),(1.721,2.924,2.701),(3.12,3.88,3.551),(4.124,4.593,3.554),(4.813,4.776,3.306)],
'R4':[(-2.013,.858,.897),(-3.844,1.681,2.113),(-3.972,2.318,2.441),(-4.901,3.588,2.298),(-5.136,4.643,1.92),(-4.863,5.094,1.531)]
}
lengths=[[.605,2.439,.661,2.282,1.586,.671],[.485,1.903,.593,1.883,1.207,.669],[.439,2.082,.529,1.801,1.19,.623],[.572,2.351,.662,1.95,1.29,.704]]
sol={}
for lab,tgt in targets.items():
    i=int(lab[1])-1
    s=1 if lab[0]=='L' else -1
    r=G(A[i]*[s,1,1]);p1=G(B[i]*[s,1,1])
    tg=arr(tgt);length=arr(lengths[i])
    inp=tg.reshape(-1)
    weight=np.ones_like(tg)
    if lab=='L1':
        weight[1:3,0]=.39
        weight[3,2]=2.
        weight[4,:]=[1.35,.8,2.2]
    if lab=='R1':
        weight[1:3,2]=3.2
        weight[-1,:]=[1.92,.62,.45]
    def evaluate(pts):
        P=pts.reshape((-1,3))
        chain=np.vstack([r,p1,P])
        d=np.diff(chain,axis=0)
        u=d/np.maximum(clen(d)[:,None],1e-8)
        bend=np.sum(u[1:]*u[:-1],axis=1)
        total=((P-tg)**2*weight).sum()
        angle_diff=np.maximum(0,[-.12,.05,-.452,-.348,.051,.107]-bend)
        prefer=([.837,.89,.544,.523,.737,.848] if lab!='L1' else [.84,.715,.092,.06,.875,.885])
        total+=15.*(angle_diff**2).sum()+.243*np.sum((bend-prefer)**2)
        if i==3:
            samples=(.5*chain[1:-1]+.5*chain[2:])
            dd=clen((back(np.vstack([samples,P]))-abd)/[1.515,1.945,1.314])
            total+=500*np.sum(np.maximum(1.273-dd,0.)**2)
        return total
    def constraints(pts):
        P=pts.reshape((-1,3))
        d=clen(np.diff(np.vstack([p1,P]),axis=0))-length
        if lab=='L1':return np.r_[d,P[-1]-tg[-1]]
        return d
    res=minimize(evaluate,inp,method='SLSQP',constraints=[dict(type='eq',fun=constraints)],options={'ftol':1e-9,'maxiter':350})
    if not res.success:raise ValueError(res.message)
    seq=np.vstack([p1,res.x.reshape((-1,3))])
    print(lab,round(res.fun,3),np.round(seq,3).tolist())
    sol[lab]=seq.round(6).tolist()
Path(__file__).with_name('pose.json').write_text(json.dumps(dict(sockets=A.tolist(),paths=sol)),encoding='utf-8')
