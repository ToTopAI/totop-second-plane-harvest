from lib import *
from walker import Spider,proof
import silk
sleep_collection(BEAST,WEB,WING,JET)
hero.animation_data_clear();ff.animation_data_clear()
for o in SKY.objects:
    if not o.name.startswith('Distant '):off(o)
for o in CAM.objects:
    if o.type=='LIGHT':off(o)
s=Spider('S01',(0.,0.,.02),(.36,.014,.41),.474,613,300,390,54,2.49,0,True,silk.wash,.74)
others=[s]
lamp('Cloud cut',(2.,2.,2.88),(0,0,0),491,2,2,(.7,.85,.97))
lamp('Fill',(-4.,-6.,2.17),(0,0,0),248,3,4,(.83,.884,1.))
lamp('Needle',(-3.11,3.5,1.55),(0,0,0),303,.84,1.8,(.91,.95,.98))
proof(others,'T')
def frame(f):
    phone(f,0,0,1,0,0,23,14.)
    if f in (328,355):s.place((0.,0.,.02),rot((.08,-.05,1.19) if f==328 else (1.48,.01,.04)),.509)
    s.set(f)
