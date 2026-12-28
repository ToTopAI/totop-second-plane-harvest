from pathlib import Path
from PIL import Image,ImageStat
import hashlib,json,re
d=Path(__file__).resolve().parents[1]
v=d/'实渲'
orb=d/'环视'
assert len(list(v.glob('*.png')))==8
assert len(list(orb.glob('*.jpg')))==48
def checksum(f):return hashlib.sha256(f.read_bytes()).hexdigest()
report={}
for f in sorted([*orb.glob('*.jpg'),*v.glob('*.png')]):
    with Image.open(f) as im:
        im.verify()
    with Image.open(f) as im:
        im.load()
        dims=(1150,874) if f.suffix=='.jpg' else (1080,1920) if f.stem.rpartition('_')[-1].isdecimal() else (1600,1216)
        assert im.size==dims,(f.name,dims,im.size)
        state=ImageStat.Stat(im)
        assert state.stddev[1]>9
        event=dict(sha256=checksum(f),px=dims)
        report[f.relative_to(d).as_posix()]=event
assert len(set(q['sha256'] for q in report.values()))==56
for link in re.findall(r'\]\(([^)]+)\)',(d/'读我.md').read_text(encoding='utf8')):
    assert (d/link).is_file(),link
for n in ['05_捕网蛛_v12.blend','make_spider.py','捕网蛛_看模型.html','读我.md','几何校验.json','检查记录.json']:
    report[n]=dict(sha256=checksum(d/n))
for f in (d/'工具').iterdir():
    if f.is_file():report[f.relative_to(d).as_posix()]=dict(sha256=checksum(f))
print('Renders valid (8 stills, 48 views), all links present.',len(report))
(d/'文件校验.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
