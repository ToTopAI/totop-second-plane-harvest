"""Film QC only. Crops centred once per sequence, never baked into a video."""
import json,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
base=Path(__file__).resolve().parents[1]
rv=base/'review'
x=json.loads((rv/'walking_contacts.json').read_text(encoding='utf8'))
mode=sys.argv[1] if len(sys.argv)>1 else 'raw'
out=rv/'final' if mode=='final' else rv
pool=x['candidates'][:8]
if mode=='final':pool=[pool[3],pool[6],pool[0]]
def crop(f,r):
    if mode=='final':
        import subprocess
        src=base/json.loads((base/'render-plan.json').read_text(encoding='utf8'))['output']
        a=subprocess.check_output(['ffmpeg','-v','error','-xerror','-threads','2','-ss','%.8f'%(f/24),'-i',str(src),
           '-frames:v','1','-an','-filter_threads','2','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24','-f','rawvideo','pipe:1'])
        source=Image.frombytes('RGB',(720,1280),a)
    else:
        source=Image.open(base/'work'/('grade' if mode=='grade'else 'frames')/('f%04d.png'%f))
    chip=source.crop(r)
    source.close()
    return chip
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',12)
w=184
seq=[-11,-6,-2,0,4,7,13]
panel=Image.new('RGB',((w+2)*len(seq),(w+23)*len(pool)),(12,18,24))
draw=ImageDraw.Draw(panel)
for j,q in enumerate(pool):
    records={a['f']:a for a in x['walk']if q['leg']==a['leg'] and q['id']==a['id']}
    i=q['f']
    center=np.rint(np.mean([np.array(records[i+dt]['toe'])*[720,1280] for dt in seq],axis=0)).astype(int)
    xx,yy=np.clip(center-w//2,[0,0],[720-w,1280-w])
    for k,dt in enumerate(seq):
        a=records[i+dt]
        L,T=(w+2)*k,(w+23)*j
        panel.paste(crop(i+dt,(xx,yy,xx+w,yy+w)),(L,T))
        draw.text((L+3,T+w+3),'%s.%s   %03d   %4.1f px'%(q['id'],q['leg'],i+dt,a['deflect_px']),font=font,fill=('#ffd093'if dt==0 else '#acbccd'))
panel.save(out/'steps.jpg',quality=96,subsampling=0)
print('Landing strips',len(pool),len(seq),'samples from',mode)
