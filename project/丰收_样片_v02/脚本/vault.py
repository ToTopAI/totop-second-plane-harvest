"""Spatial lighting and web layers, shared by the interior and exterior views."""
from lib import *
import silk as S
def fogshader(center=(0,0,0),scale=1.,power=1.):
    m,t,o=mat('Cold aperture   /   scattered light')
    o.location=(2910,40)
    pos=n(t,'ShaderNodeNewGeometry',-1380,0).outputs['Position']
    sub=n(t,'ShaderNodeVectorMath',-1390,220);sub.operation='SUBTRACT';t.links.new(pos,sub.inputs[0]);sub.inputs[1].default_value=center
    scl=n(t,'ShaderNodeVectorMath',-1290,13);scl.operation='SCALE';lin(t,sub,0,scl,0);scl.inputs['Scale'].default_value=1./scale
    pos=scl.outputs['Vector']
    def inp(node,slot,v):
        if isinstance(v,(float,int)):node.inputs[slot].default_value=float(v)
        else:t.links.new(v,node.inputs[slot])
    ix={}
    def mathn(op,a,b=None):
        x=round((max(getattr(getattr(s,'node',None),'location',(-1200,0))[0] for s in (a,b))+160)/160)*160
        j=ix.get(x,0);ix[x]=j+1
        r=n(t,'ShaderNodeMath',x,840-j*176);r.operation=op
        inp(r,0,a)
        if b is not None:inp(r,1,b)
        return r.outputs[0]
    def plus(a,b):return mathn('ADD',a,b)
    def mult(a,b):return mathn('MULTIPLY',a,b)
    def gauss(a,width):
        b=mult(a,1/width)
        return mathn('EXPONENT',mult(-1,mult(b,b)))
    def dot(v,x):
        r=n(t,'ShaderNodeVectorMath',-1130,x);r.operation='DOT_PRODUCT';r.inputs[1].default_value=v;t.links.new(pos,r.inputs[0]);return r.outputs['Value']
    u=dot((.565,0,-.409),640)
    v=dot((0,0,.544),180)
    w=dot((.544,0,.145),-310)
    def cloud(freq,z,detail,stretch=(1.,.91,1.)):
        v=n(t,'ShaderNodeVectorMath',-1150,z);v.operation='MULTIPLY';v.inputs[1].default_value=stretch;t.links.new(pos,v.inputs[0])
        f=n(t,'ShaderNodeTexNoise',-914,z)
        f.inputs['Scale'].default_value=freq;f.inputs['Detail'].default_value=detail;f.inputs['Roughness'].default_value=.625
        f.inputs['Distortion'].default_value=.78
        t.links.new(v.outputs['Vector'],f.inputs['Vector']);return f.outputs['Fac']
    a=cloud(.444,-680,7.72)
    b=cloud(1.24,-1110,4.)
    c=cloud(.35,-1590,4.,(1,.34,.13))
    shift=plus(plus(u,-1.23),mult(.621,plus(a,-.5)))
    narrow=gauss(shift,.281)
    shaft=plus(mult(narrow,.247),plus(mult(gauss(shift,1.52),.432),mult(gauss(shift,3.7),.167)))
    roll=gauss(plus(v,-4.6),7.05)
    scatter=plus(plus(mult(a,.69),mult(b,.181)),mult(c,.129))
    den=plus(.053,mult(1.19,mult(scatter,scatter)))
    beam=mult(mult(plus(.09,mult(roll,.93)),shaft),den)
    fall=mult(gauss(plus(v,1.4),6.45),gauss(w,7.61))
    shade=plus(plus(.032,mult(1.136,beam)),mult(mult(.169,den),fall))
    # Behind the open chelicerae there is a break through deep banks of cloud.
    brokenedge=plus(plus(v,1.968),plus(mult(1.3,plus(b,-.5)),mult(3.13,plus(a,-.5))))
    wisp=mult(gauss(brokenedge,1.01),gauss(plus(w,.61),1.47))
    keyslit=mult(gauss(plus(shift,.251),.496),gauss(plus(v,1.32),2.02))
    shade=plus(shade,mult(mult(plus(.21,mult(1.3,a)),den),plus(mult(.417,wisp),mult(.207,keyslit))))
    gate=gauss(plus(v,-6.01),1.6)
    opening=mult(mult(gauss(plus(shift,.11),.23),gate),4.1)
    scale=plus(shade,opening)
    pal=n(t,'ShaderNodeValToRGB',2100,120)
    col=pal.color_ramp
    col.elements[0].color=(.0021,.0044,.0069,1)
    col.elements[1].color=(.658,.765,.861,1)
    for p,rgb in [(.087,(.016,.027,.036)),(.169,(.027,.044,.061)),(.271,(.076,.114,.145)),(.48,(.248,.335,.408)),(.75,(.36,.494,.625))]:
        col.elements.new(p).color=(*rgb,1)
    t.links.new(shade,pal.inputs[0])
    e=n(t,'ShaderNodeEmission',2450,120)
    lin(t,pal,'Color',e,0);inp(e,1,mult(power,plus(1.18,mult(5.9,opening))));lin(t,e,0,o,0)
    if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
    return m

def back(center,scale,power,dim=64.):
    mat=fogshader(center,scale,float(power))
    x,y,z=center
    v=arr([[-dim,y,-dim],[dim,y,-dim],[dim,y,dim],[-dim,y,dim]])
    return plain(mesh('Back · aperture',v,[[0,1,2,3]],mat,env,None,False))
def fog(lo,hi,density=.031,tint=(.63,.724,.816),an=.24):
    m,t,o=mat('Distance · suspension')
    vol=n(t,'ShaderNodeVolumeScatter',370,-85)
    vol.inputs['Color'].default_value=(*tint,1.)
    vol.inputs['Density'].default_value=density
    vol.inputs['Anisotropy'].default_value=an
    lin(t,vol,0,o,'Volume')
    q=box('Dust volume',lo,hi,m,env)
    q.display_type='WIRE'
    return q
def palette():
    return [material('Matted silk'),material('Gossamer   /   mist'),material('Gossamer   /   slit'),S.dusk,S.wash]
def arcs(bank,V,seed=561,nw=8,sd=.44,lum=.8,girth=1.,large=1.,cam=None):
    # V is an array of actual anchor points, rendered as a branching mat.
    g=np.random.default_rng(seed)
    a,b,c,d,e=palette()
    P=arr(V);K=len(P)
    radii=.00241*girth
    L=bank.veil(P,.038*girth,radii,int(71*large),b if lum>=.7 else a,c if lum>1 else d,.029*girth)
    for i in range(nw):
        dev=g.normal(0,sd,(K,3))*[.417,1.573,.61]
        dev*=girth
        dev[[0,-1]]*=.34
        dev[:,2]-=np.sin(np.linspace(0,pi,K))*g.exponential(.295*girth)
        M=bank.cable(P+dev,int(g.integers(4,15)*large)+1,radii*g.uniform(.44,1.26),.037*girth,([a,d,b][i%3] if lum<.91 else (c if i%4==1 else b)),.069*girth,g.uniform(.0,.46),.153)
        bank.link(L,M,int(g.integers(9,23)*large),radii*.47,.094*girth,a if lum<.63 else b)
        if i%3==0:L=M
    return L
def tracery(bank,left,right,seed=274,mult=1.):
    g=np.random.default_rng(seed)
    a,b,c,d,e=palette()
    for j in range(12):
        s=g.uniform(0,1)
        P=S.points(left,s);Q=S.points(right,s+g.normal(.0,.073))
        if mag(P-Q)>.013:
            bank.cable(S.roots(P,Q,g.uniform(.063,.742)*mult),int(g.integers(1,6)),g.uniform(.00069,.00221)*mult,g.uniform(.007,.061)*mult,a if j%3 else b,.037*mult)


def shafts():
    # Broken shafts of skylight through the right wall. Project a stochastic
    # slit pattern along the light field into a bounded volume behind the
    # nearest two walkers. The occlusion in front is resolved by Cycles.
    m,t,o=mat('Sun through fibrils · 空间光束')
    ge=n(t,'ShaderNodeNewGeometry',-1214,166)
    P=ge.outputs['Position']
    def calc(op,a,b=None):
        j=n(t,'ShaderNodeMath',-335.,-169);j.operation=op
        for i,q in enumerate((a,b)):
            if q is None:continue
            if isinstance(q,(int,float)):j.inputs[i].default_value=q
            else:t.links.new(q,j.inputs[i])
        return j.outputs[0]
    def dot(v):
        nd=n(t,'ShaderNodeVectorMath',-960,277);nd.operation='DOT_PRODUCT';t.links.new(P,nd.inputs[0]);nd.inputs[1].default_value=v
        return nd.outputs['Value']
    def add(a,b):return calc('ADD',a,b)
    def mul(a,b):return calc('MULTIPLY',a,b)
    def gauss(a,b):
        v=mul(a,1./b)
        return calc('EXPONENT',mul(-1.,mul(v,v)))
    u=dot((.841,-.029,-.596))
    v=dot((.0,.0,1.))
    z=dot((.0,1.,0.))
    no=n(t,'ShaderNodeTexNoise',-692,276);t.links.new(P,no.inputs[0])
    no.inputs['Scale'].default_value=.87;no.inputs['Detail'].default_value=5.7;no.inputs['Roughness'].default_value=.624
    swirl=add(.411,no.outputs[0])
    # The light columns are unevenly separated and vary in width.
    energy=.0
    for pp,ww,st in [(-1.62,.051,.035),(-1.071,.391,.041),(-.701,.091,.093),(-.417,.044,.071),(-.316,.018,.051),(-.08,.12,.059),(.142,.263,.044),(.566,.084,.039),(.717,.105,.019)]:
        energy=add(energy,mul(gauss(add(u,-pp),ww),st))
    falloff=mul(mul(gauss(add(v,-1.981),2.314),gauss(add(z,-4.09),2.426)),swirl)
    emit=n(t,'ShaderNodeEmission',274,105);emit.inputs[0].default_value=(.553,.74,1.,1.)
    t.links.new(mul(falloff,energy),emit.inputs[1]);lin(t,emit,0,o,'Volume')
    if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
    q=box('穿丝天光',(-5.,1.263,-4.63),(5.,9.684,6.),m,env)
    q.display_type='WIRE'
    return q
