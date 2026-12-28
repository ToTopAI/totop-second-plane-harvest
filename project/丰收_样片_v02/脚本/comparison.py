"""Two rows of full uncropped frames sampled at matching times from the actual exports."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont
import cv2 as cv
from online import base,movie,review,hashfile
cv.setNumThreads(2)
root=review/'final'
old=base.parent/'丰收_样片_v01/output/第二架Ⅱ_丰收_样片_v01.mp4'
labels=[(171,'翼尖挂丝'),(358,'巨蛛换足'),(420,'客机悬吊'),(446,'蛛丝贴窗')]
fonts=Path('C:/Windows/Fonts')
def typeface(size,s='msyh.ttc'):return ImageFont.truetype(str(fonts/s),size)
num=typeface(22,'consola.ttf');small=typeface(19,'msyh.ttc');large=typeface(36,'msyhbd.ttc')
def frames(p):
    cap=cv.VideoCapture(str(p))
    assert cap.isOpened()and int(cap.get(cv.CAP_PROP_FRAME_COUNT))==624 and abs(cap.get(cv.CAP_PROP_FPS)-24.)<.001
    requested={x for x,y in labels}|{310,325,339,350,355,365,370,375,381,389}
    out={}
    for i in range(max(requested)+1):
        if i not in requested:assert cap.grab();continue
        success,img=cap.read()
        assert success and img.shape[:2]==(1280,720)
        out[i]=Image.fromarray(cv.cvtColor(img,cv.COLOR_BGR2RGB))
    cap.release()
    return out
before=frames(old)
after=frames(movie)
assert hashfile(movie)==json.loads((root/'inspection.json').read_text('utf-8'))['sha256']
assert hashfile(old)==json.loads((review/'sources/source-report.json').read_text('utf-8'))['inputs'][0]['sha256']
ink='#e0e9ef';dark='#0b1015';light='#9bacb6';aqua='#99dfdc';amber='#e9c59a'
W,H,g,left=360,640,11,40
sheet=Image.new('RGB',(W*4+g*3+left*2,H*2+251),dark)
d=ImageDraw.Draw(sheet)
d.text((left,20),'第二架 Ⅱ   丰收',font=large,fill=ink)
d.text((sheet.width-left,33),'V01   /   V02     ·     同帧对照',font=typeface(22),fill=light,anchor='ra')
d.line([(left,88),(sheet.width-left,88)],'#30404b',2)
for j,(label,body,shade)in enumerate([('V01   原样片',before,light),('V02   动作修订',after,aqua)]):
    y=141+j*(H+52)
    d.text((left,y-35),label,font=typeface(21,'msyhbd.ttc'),fill=shade)
    for k,(f,title)in enumerate(labels):
        x=left+k*(W+g)
        sheet.paste(body[f].resize((W,H),Image.Resampling.LANCZOS),(x,y))
        if j==1:
            d.text((x,y+H+14),title,font=typeface(23),fill=ink)
            d.text((x+W,y+H+17),'%05.2f s   F%03d'%(f/24,f),font=num,fill=amber,anchor='ra')
sheet.save(root/'同帧对照.jpg',quality=94,subsampling=0,optimize=True)
# A level crop in screen coordinates for every frame shows the whole body
# and two forelimbs at a readable scale. The film never uses this crop.
seq=[310,325,339,350,355,358,365,370,375,381]
w=306;h=round(774*w/720)
land=Image.new('RGB',(5*w+g*4+left*2,2*h+214),dark)
d=ImageDraw.Draw(land);d.text((left,25),'巨蛛换足与收丝',font=large,fill=ink)
d.text((land.width-left,35),'画面上部连续取样',font=typeface(22),fill=light,anchor='ra')
for j,f in enumerate(seq):
    x=left+(w+g)*(j%5);y=100+(j//5)*(h+60)
    land.paste(after[f].crop((0,0,720,774)).resize((w,h),Image.Resampling.LANCZOS),(x,y))
    d.text((x+3,y+h+11),'F%03d    %05.2f s'%(f,f/24.),font=num,fill=aqua if f in (350,370,375) else light)
land.save(root/'巨蛛换足.jpg',quality=94,subsampling=0,optimize=True)
print('Verified matching source hashes and timestamps for action contact sheets.')
