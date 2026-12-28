"""Collect verified release evidence. Neither output nor working footage is changed."""
import sys, json, os, math, re, platform, subprocess
from pathlib import Path
import numpy as np
from online import base,review,movie,plan,hashfile,probe,audio,wb
def read(p):return json.loads((base/p).read_text(encoding='utf-8'))
def write(p,text): (base/p).write_text(text,encoding='utf-8')
def index(p,data):write(p,json.dumps(data,ensure_ascii=False,indent=2)+'\n')
ep=read('editorial-plan.json')
refs=ep['sources']
prev=read('review/sources/source-report.json')['inputs'][0]
assets=[]
for s in refs:
    p=base/s['source']
    if s['type']=='v01' and p.suffix.lower()=='.mp4':
        assert p.resolve()==Path(prev['path']).resolve()
        h=hashfile(p)
        assert h==prev['sha256']
    else:h=hashfile(p)
    assets.append(dict(s,sha256=h,bytes=p.stat().st_size))
shape=assets[0]['sha256']
models=[]
for i in range(4):
    p=base.parent/'丰收_样片_v01'/f'work/cache/spider{i}.npz'
    with np.load(p,allow_pickle=False)as a:
        desc=dict(detail=i,verts=len(a['verts']),polygons=len(a['faces']),strands=len(a['locks'])if'locks'in a else 0,source=str(a['sha'].item()))
        assert desc['source']==shape
        models.append(desc)
from importlib.metadata import version,PackageNotFoundError
def pack(q):
    try:return version(q)
    except PackageNotFoundError:return 'provided separately'
def tool(cmd):
    return subprocess.check_output(cmd,stderr=subprocess.DEVNULL,encoding='utf8',errors='ignore').splitlines()[0]
C=read('review/gait_C.json');D=read('review/gait_D.json')
loads=read('review/loads_D.json')
walk=read('review/walking_contacts.json')
rig=read('review/contact_paths.json')['summary']
def stats(l):
    return dict(distinct=len(l),instances=sum(v['instances']for v in l),minimum_support=min(v['min_support']for v in l),
        rig_error=max(v['actual_rig_error'] for v in l),toe_slip=max(v['lock_err']for v in l),landings_per_unique_cycles=sum(v['landings']for v in l))
data=dict(sources=assets,modelLOD=models,shotC=stats(C),shotD=stats(D),closeup=rig,
    projection_checks=dict(support_samples=walk['support_samples'],max_gap=walk['max_thread_gap']),
    far_load={k:v for k,v in loads.items()if k!='data'},
    tools={'blender':'5.2.0 LTS · fbe6228777e7 · Cycles OptiX / CPU', 'python':platform.python_version(),
    'ffmpeg':tool(['ffmpeg','-version']),'ffprobe':tool(['ffprobe','-version']),'workbench':str(wb),
    'packages':{q:pack(q)for q in ['numpy','numba','opencv-python','opencv-python-headless','scipy','Pillow','soundfile']}},
    scripts={str(p.relative_to(base).as_posix()):hashfile(p) for p in sorted((base/'脚本').glob('*')) if p.is_file() and p.suffix in ('.py','.ps1','.html','.cjs')})
data['frame_sources']=[
  dict(begin=0,end_exclusive=150,working_path='../丰收_样片_v01/work/grade/f%04d.png'),
  dict(begin=150,end_exclusive=300,working_path='work/grade/f%04d.png',native='work/test/awake_%04d.png'),
  dict(begin=300,end_exclusive=450,working_path='work/grade/f%04d.png',native='work/test/depth_%04d.png'),
  dict(begin=450,end_exclusive=484,working_path='work/grade/f%04d.png',native='work/test/awake_%04d.png'),
  dict(begin=484,end_exclusive=624,working_path='../丰收_样片_v01/work/grade/f%04d.png')]
data['dependencies']={q:hashfile(base/q) for q in ['units.json','editorial-plan.json','render-plan.json','filtergraphs/finish.ffgraph','work/cache/native150.npz','work/cache/performance.npz','work/cache/frustum.npz']}
data['selected_units']=['shootP','finishP','shootB','bankFinal','shootD0','shootD1']
data['assembly']=['finish.py 150:484','online.py online','online.py draft','qc.py draft','check_tether.py draft','online.py master','qc.py final','check_tether.py final','check_relight.py','online.py brace','delivery_verify.py','action_compare.py','comparison.py','screening.py','node test_screening.cjs','document.py']
index('review/sources/asset-index.json',data)
print('All four mesh caches match the source blend file. Unique walking rigs and instances',data['shotC'],data['shotD'])
if '--source-only'in sys.argv:sys.exit(0)
folder=base/plan['work_dir']
official=read(folder/'validation.json')
checks=read(folder/'inspection.json')
player=read(folder/'player_checks.json')
tie=read(folder/'tension_paths.json')
T=tie['measurements']
assert tie['sha256']==official['sha256'] and T['first_contact']==162 and T['max_path_replay_px']<.1
assert T['latched']==288 and T['max_wing_gap_px']<.05 and T['min_barrel_clearance']>0.
assert not player['test'] and player['passed']
assert official['passed']and checks['passed']
assert checks['sha256']==official['sha256']==hashfile(movie)
assert not checks['duplicates'] and checks['black_frames']==[623]
assert not rig['intersections']and max(rig['thread_slip'],rig['hull_pin_error'],rig['glass_max_slip'],walk['max_thread_gap'],loads['worst_pin'])<1.e-5
assert all(d['minimum_support']>=4 for d in [data['shotC'],data['shotD']])
st=probe(movie)['streams'];size=movie.stat().st_size
assert len(st)==2 and int(st[0]['nb_frames'])==624 and st[0]['avg_frame_rate']=='24/1'
motion=read('review/contact_paths.json')['locked']
clip=ep['deliveryOutputs']['excerpt']
clipinfo=read('work/brace/bench/validation.json')
assert clipinfo['passed'] and clipinfo['sha256']==hashfile(base/clip)
snippet=read(folder/'excerpt_sync.json')
assert snippet['master']==official['sha256'] and snippet['excerpt']==clipinfo['sha256'] and snippet['frame_count']==324
pair=ep['deliveryOutputs']['comparison']
ab=read('work/motion/bench/matched.json')
red=read(folder/'side_brace.json')
assert red['sha256']==ab['version2']==player['movie_sha256']==official['sha256']
assert ab['version1']==prev['sha256'] and ab['frame_count']==258
assert ab['comparison']==hashfile(base/pair)==player['compare_sha256']
assert red['focus']['samples']==5 and red['focus']['min_px']>20 and red['count']==150
assert red['min_support']>=5 and red['max_pin_error']<1.e-5
assert read('work/motion/bench/validation.json')['passed']
guide=f"""# 第二架 Ⅱ · 丰收　动作修订版

[播放 26 秒样片]({plan['output']})　·　[看 13.5 秒修订片段]({clip})　·　[双屏看动作]({pair})　·　[循环看巨蛛](逐帧看片.html#hunt)　·　[同帧对照](review/final/同帧对照.jpg)　·　[全片缩略图](review/final/contact.jpg)

**720 × 1280**　每秒 24 帧，共 624 帧，{size/1.e6:.1f} MB。H.264 High，BT.709，48 kHz 双声道 AAC。画面上没有字幕和控制标记。声音取自本地合成的气流、翼梁振动、撞击与机内声场。

双屏片段取同一时刻的画面上部，左侧 V01，右侧 V02。先原速播放 12.83 至 16.42 秒这段动作，再半速重放。两遍都保留了全部 86 个源帧，半速时每帧显示两次。仅对照片带版本和速度标记，单独静音。

## 动作从哪里开始

- [6.75 秒，翼尖挂丝](逐帧看片.html#snag)　看翼尖前缘。第一缕丝挂上，再从边缘往后贴。乘客抬高镜头，从绷紧的丝找到上方那只巨蛛。[连续帧](review/final/capture.jpg)
- [8.42 秒，前爪承重](逐帧看片.html#brace)　画面左侧的爪先扣住分叉，右侧的爪收丝。镜头第二次推近时，巨蛛侧倾，触肢和螯牙先后打开。远机被拉偏，本机的窗框稍后才震动。[近景](review/final/front_legs.jpg)
- [12.83 秒，巨蛛换足](逐帧看片.html#hunt)　点击播放即可循环。中足、后足错开落网，胸部压低，腹部跟进。切到[爪尖追踪](逐帧看片.html#step)可观察蓝色网结和金色爪尖在第 370 帧接合。前爪扣住、另一侧收紧。第 378 帧，翼尖受力向上弯约 {abs(rig["wing_bend_px"][1]):.0f} 像素，紧接着反向回摆约 {rig["overshoot_px"][1]:.0f} 像素。[前爪连帧](review/final/巨蛛换足.jpg)　·　[广角](review/final/bank.jpg)
- [17.13 秒，悬空的飞机](逐帧看片.html#arc)　镜头掠过一架被斜向兜住的黄尾客机。看机翼和引擎的遮挡关系，以及缠丝下还露着的舷窗。[悬吊细节](review/final/wrap.jpg)
- [18.08 秒，舷窗粘丝](逐帧看片.html#f434)　断丝分批贴在玻璃上，只有悬空的部分还在震。18.75 秒切到舷窗外，机身缩进整张网，再露出白茧和洞壁上的蜘蛛群。[机外拉远](review/final/pullback.jpg)

## 核验记录

| 检查 | 本次结果 |
| --- | --- |
| [主蛛](review/contact_paths.json) | 第 150 至 449 帧，八足分段求解，至少有 {rig['support_min']} 个支点。固定第 358 帧机位观察第 312 至 390 帧，左、右画面两只前爪最大位移分别约 {motion['R1']['max_span_px']:.0f} 和 {motion['L1']['max_span_px']:.0f} 像素，胸部约 {motion['thorax']['max_span_px']:.0f} 像素。 |
| [受力线](review/final/tension_paths.json) | 从第 {T['first_contact']} 帧开始追踪 {T['latched']} 帧。翼尖和主丝的最大投影误差 {T['max_wing_gap_px']:.3f} 像素。 |
| [侧网和吊丝](review/final/side_brace.json) | 第 348 至 352 帧的采样中，侧网与红尾机到前爪连线的投影间距至少 {red['focus']['min_px']:.1f} 像素。吊住黄尾机的丝单独布光，避开穿过丝束的机身灯。 |
| [双屏对照](work/motion/bench/matched.json) | 核验了 {ab['frame_count']} 对画面与两版正片的对应关系。 |
| [前景蛛群](review/walking_contacts.json) | 核对了 {walk['support_samples']} 个支撑采样。 |
| [舷窗近景](review/final/strips/f0440.jpg) | 玻璃上的丝在第 {rig['glass_first_fixed']} 至 {rig['glass_fully_set']} 帧逐步粘住。 |
| [修订片段](review/final/excerpt_sync.json) | 取自正片第 144 至 467 帧。已对照全部 {snippet['frame_count']} 帧和 {snippet['stereo_checkpoints']} 个分声道采样点，最大音频偏差为 {snippet['peak_offset_samples']} 个采样。 |
| [逐帧复核](review/final/inspection.json) | 全部时间戳正确，无重复帧，末帧有意切黑。各对齐点的音频偏差最多 {max(abs(i) for i in checks['audio']['sync_lags'])} 个采样。 |
| [输出检查](review/final/validation.json) | 已完整解码，综合响度 {official['loudness']['input_i']} LUFS，真峰值 {official['loudness']['input_tp']} dBTP。 |

## 素材与复现

本版使用 [V12.1 三维源模型]({refs[0]['source']})、[第十一稿]({refs[1]['source']}) 和 [V01 工程](../丰收_样片_v01)。第 150 至 483 帧为本次重拍，前后沿用 V01 的逐帧素材。请一同保留模型、V01 的帧序列和缓存。单独播放只需要 MP4。如需搬动看片页，请连同 output 目录、review/巨蛛换足_双屏对照.mp4 和 review/final/contact.jpg 一起搬动，保留相对路径。

动作采用足节约束、接触点绑定和受力后的延迟回弹。毛发、飞机、网和窗上的丝在 Blender 中渲染。声效在本地合成。全片未调用视频生成模型。

[源文件清单](review/sources/asset-index.json)中的 selected_units 按顺序列出本版使用的渲染分段。中间第 300 至 449 帧使用 bankFinal，对应 work/test/depth_ 序列，包含第 378 帧的机翼弯曲。assembly 字段列出之后的合成和检查顺序。

[源文件清单](review/sources/asset-index.json)　·　[镜头表](editorial-plan.json)　·　[渲染分段](units.json)　·　[转场连续帧](review/final/strips)　·　[合成声轨](work/audio/soundtrack_source.wav)
"""
for target in re.findall(r'\]\((.*?)\)',guide):
    if not (base/target.split('#')[0]).exists():raise FileNotFoundError(target)
write('制作记录.md',guide)
print('Verified links in 制作记录.md')
print('Final size',size,official['sha256'])
