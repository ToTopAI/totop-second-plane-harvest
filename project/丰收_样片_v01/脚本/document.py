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
    if s['type']=='reference' and p.suffix.lower()=='.mp4':
        assert p.resolve()==Path(prev['path']).resolve()
        h=prev['sha256']
    else:h=hashfile(p)
    assets.append(dict(s,sha256=h,bytes=p.stat().st_size))
shape=assets[0]['sha256']
models=[]
for i in range(4):
    p=base/f'work/cache/spider{i}.npz'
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
    tools={'blender':'5.2.0 LTS · fbe6228777e7 · Cycles OptiX', 'python':platform.python_version(),
    'ffmpeg':tool(['ffmpeg','-version']),'ffprobe':tool(['ffprobe','-version']),'workbench':str(wb),
    'packages':{q:pack(q)for q in ['numpy','numba','opencv-python','opencv-python-headless','scipy','Pillow','soundfile']}},
    scripts={str(p.relative_to(base).as_posix()):hashfile(p) for p in sorted((base/'脚本').glob('*')) if p.is_file() and p.suffix in ('.py','.ps1','.html','.cjs')})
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
assert not rig['intersections']and max(rig['thread_slip'],rig['aircraft_pin_error'],walk['max_thread_gap'],loads['worst_pin'])<1.e-5
assert all(d['minimum_support']>=4 for d in [data['shotC'],data['shotD']])
st=probe(movie)['streams'];size=movie.stat().st_size
assert len(st)==2 and int(st[0]['nb_frames'])==624 and st[0]['avg_frame_rate']=='24/1'
guide=f"""# 第二架 Ⅱ · 丰收

[播放 26 秒样片]({plan['output']})　·　[逐帧看片](逐帧看片.html)　·　[镜头总览](review/final/contact.jpg)

竖屏 9∶16，720 × 1280，24 帧每秒，{size/1.e6:.1f} MB。H.264 High，BT.709，48 kHz 双声道 AAC。画面没有字和界面，声音只保留客舱、气流、机身震动与蛛丝受力的环境音效。

## 看这几个动作

- **[6.75 秒翼尖挂丝](逐帧看片.html#snag)**　左边先掠过几股松丝。第一股碰到翼尖时，机翼传出一声轻响。后面的丝搭上来，在风中弯折、贴到翼面。[接触过程](review/final/capture.jpg)

- **[8.42 秒看前爪](逐帧看片.html#brace)**　上方前爪扣住分叉网线，另一侧的爪尖牵着红尾机和本机翼尖。约 11.08 秒触肢打开，前爪收丝。远机侧摆后，乘客这边的窗框才震动。[两次变焦](review/final/front_legs.jpg)
- **[13.92 秒看落脚](逐帧看片.html#step)**　画面左边的蜘蛛先抬爪。第 347 帧、约 14.46 秒，爪尖落在新的网结上。随后网线下沉、回弹。两个圈对应网结与爪尖，仅在看片页内显示。可用四分之一倍速播放，或用左右箭头逐帧看。[落脚局部](review/final/steps.jpg)
- **[14.92 秒再看翼尖](逐帧看片.html#bank)**　镜头退回广角，机翼侧倾。主丝一头在爪子里，一头随着翼尖往下走。[广角连帧](review/final/bank.jpg)
- **[17.13 秒白茧擦过](逐帧看片.html#arc)**　机身轮廓顶弯同一束蛛丝。白茧转过来，裂口里露出一排舷窗。[绕过茧壳](review/final/wrap.jpg)
- **[18.75 秒转到机外](逐帧看片.html#f450)**　白丝的方向衔接两扇亮窗，镜头沿机身拉开。第 565 帧起机位停住，蓝尾机被提起，下面的茧继续晃。此时机身横向投影约占画宽的 {loads['width']*100:.1f}%。[机外远景](review/final/pullback.jpg)

## 三维与受力

镜头沿用[《窗顶的巨蛛》第十一稿]({refs[1]['source']})的 12 段节奏。[V12.1 原始模型]({refs[0]['source']})提供近景、关节与毛发。群蛛的四档网格都由这份模型提取。前片 v06 只用作观察取景的参照，本片没有剪入前片的画面和声音。

近景与巢底的巨蛛都保留了内扣的螯牙。近景螯牙上的细齿随原模型的关节运动。两个前爪各自用力，抬高的前爪扣住上方的网结，另一只牵着飞机。机翼挂丝用[接触动画](脚本/snag.py)实现。镜头退回广角时，渲染用的[牵引线](脚本/clutch.py)逐帧读取变换后的抓点。[擦过白茧](脚本/diverter.py)用机身截面和两条切线近似。

[八足动画](脚本/kinetic.py)和[蛛丝](脚本/walker.py)使用固定长度的关节链。支撑期把爪尖绑定在网结上，以每秒 120 次的弹簧阻尼计算带动相邻网线。近景收丝与飞机姿态由动画控制。远处部分蜘蛛复用同一套步态，丝网是局部受力近似，未进行整座蛛巢的材料仿真。

| 检查 | 结果 |
| --- | --- |
| [近景支撑腿](review/contact_paths.json) | 第 {rig['first']}–{rig['last']} 帧检查了 {rig['sample_count']} 次。上方前足的硬壳与非相邻关节、身体、口器未检出穿插。检查范围不含细毛。 |
| [收丝与机翼](review/final/tension_paths.json) | 第 162 帧挂上。随后至第 449 帧共 {T['latched']} 帧，主丝端点与翼尖固定点的三维投影最大相差 {T['max_wing_gap_px']:.3f} 像素。第 {T['first_deflection']} 帧起，丝线沿茧壳绕行。数值来自三维投影，另有导出成片的连帧核查。 |
| [近处落脚](review/walking_contacts.json) | 抽取三只蜘蛛的 {walk['support_samples']} 个支撑时刻，检查爪尖和实际承重丝端点的距离，最大误差 {walk['max_thread_gap']:.2g} 个场景单位。 |
| [洞壁](review/gait_C.json)与[巢底](review/gait_D.json) | 洞壁分配 {len(C)} 组步态，巢底 {len(D)} 组。行走时最少四足承重。 |
| [蓝尾机牵引](review/loads_D.json) | 机外段覆盖 {loads['count']} 帧，检查爪尖、三组牵引丝和机翼的连接。 |
| [视频与音频](review/final/inspection.json) | 全片 624 帧，时间戳逐帧连续，无相邻重复帧，仅最后一帧黑场。音轨按每帧 2000 个采样对齐。 |
| [母版检测](review/final/validation.json) | 完整解码通过。综合响度 {official['loudness']['input_i']} LUFS，真峰值 {official['loudness']['input_tp']} dBTP。 |
| [看片页](review/final/player_checks.json) | 已测试 4 种窗口大小、定位、前爪、翼尖、落脚标记、逐帧和变速。 |

## 文件

[素材与模型校验](review/sources/asset-index.json)　·　[v06 参照片源报告](review/sources/source-report.json)　·　[分段剪辑表](editorial-plan.json)　·　[全部转场连帧](review/final/strips)　·　[对白以外的音效轨](work/audio/soundtrack_source.wav)

[三维拍摄脚本](脚本)　·　[渲染参数](units.json)　·　[调色及快门](脚本/finish.py)　·　[输出设置](render-plan.json)　·　[编码命令](review/final/render-command.txt)　·　[SHA-256](review/final/master.sha256)

Blender Cycles 在本机逐帧渲染。快门模糊依据相邻渲染帧之间的像素位移估算，曝光采样取自当前三维帧。没有使用视频生成模型、生成式补帧或现成音乐。所有标记都与视频分开保存。
"""
guide=guide.replace('对白以外的音效轨','独立音效轨').replace('实拍摄像机帧之间','相邻渲染帧之间')
for target in re.findall(r'\]\((.*?)\)',guide):
    if not(base/target.split('#')[0]).exists():raise FileNotFoundError(target)
write('制作记录.md',guide)
print('Verified links in 制作记录.md')
print('Final size',size,official['sha256'])
