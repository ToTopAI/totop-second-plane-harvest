from pathlib import Path
import sys,math
from PIL import Image,ImageDraw
import numpy as np
root=Path(__file__).resolve().parents[1]
def compose(tag,seq='',wid=205,cols=5,filename=None):
    where=root/'work'/('frames' if tag=='f' else tag)
    files=sorted(where.glob('f[0-9][0-9][0-9][0-9].png')) if where.is_dir() else sorted((root/'work'/'test').glob(tag+'_[0-9][0-9][0-9][0-9].png'))
    if seq:files=[f for f in files if int(f.stem[-4:]) in seq]
    if not files:
        print('No input frames available yet');return
    ht=round(wid*16/9)
    cols=min(len(files),cols)
    out=Image.new('RGB',((wid+2)*cols,(ht+17)*math.ceil(len(files)/cols)),(19,21,24))
    d=ImageDraw.Draw(out)
    for i,F in enumerate(files):
        with Image.open(F) as I:im=I.convert('RGB').resize((wid,ht),Image.Resampling.LANCZOS)
        x,y=(i%cols)*(wid+2),(i//cols)*(ht+17)
        out.paste(im,(x,y));d.text((x+5,y+ht+1),'%s   %05.2fs'%(F.stem,int(F.stem[-4:])/24),(205,216,233))
    out.save(root/'review'/((filename or tag)+'.jpg'),quality=94,subsampling=0)
    print('checked',len(files),'frames')
if __name__=='__main__':
    seq=[]
    if len(sys.argv)>4 and sys.argv[4]!='all':
        for x in sys.argv[4].split(','):
            if ':' in x:seq+=list(range(*map(int,x.split(':'))))
            else:seq.append(int(x))
    compose(sys.argv[1],seq,int(sys.argv[2]),int(sys.argv[3]),*sys.argv[5:])
