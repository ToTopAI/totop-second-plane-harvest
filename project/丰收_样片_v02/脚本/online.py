"""Finish only the numbered Cycles frames and synchronized foley.
Run the online, draft and master passes separately so an artist can review
the proxy and its transition strips before approving the full encode.
"""
import argparse, hashlib, json, os, pathlib, shlex, shutil, subprocess, sys, time, wave
from pathlib import Path
from takes import native
base=Path(__file__).resolve().parents[1]
os.chdir(base)
baseline=base.parent/'丰收_样片_v01'
binroot=baseline/'work/bin/node_modules/@ffprobe-installer/win32-x64'
if binroot.is_dir():os.environ['PATH']=str(binroot)+os.pathsep+os.environ['PATH']
os.environ.update(PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',PYTHONIOENCODING='utf-8',OPENBLAS_NUM_THREADS='1')
wb=Path(os.environ.get('VIDEO_WORKBENCH','E:/CodexData/CodexHome/skills/video-editing/scripts/video_workbench.py'))
settings=base/'render-plan.json'
plan=json.loads(settings.read_text(encoding='utf8'))
graph=(base/plan['filtergraph']).read_text(encoding='utf8')
movie=base/plan['output']
online=base/plan['inputs'][0]
audio=base/plan['inputs'][1]
grade=base/'work/grade'
review=base/'review'
n=624
fps=24
framesize=(720,1280)
tmp=base/'work/check'
def hashfile(p):
    with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(args,log=None):
    p=list(map(str,args));print(subprocess.list2cmdline(p),flush=True)
    if log:
        log.parent.mkdir(parents=True,exist_ok=True)
        log.write_text(subprocess.list2cmdline(p)+'\n',encoding='utf8')
    subprocess.run(p,check=True,stdin=subprocess.DEVNULL)
def probe(p):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)]))
def grade_input(i):
    return (grade if 150<=i<484 else baseline/'work/grade')/('f%04d.png'%i)
def ensure_range(i,j):
    raw=base/'work/frames';test=base/'work/test'
    missing=[];stale=[]
    for k in range(i,j):
        img=grade_input(k)
        files=[native(f)for f in (k-1,k,k+1) if (150<=k<450 and 150<=f<450)or(450<=k<484 and 450<=f<484)]
        if k==483:files.append(baseline/'work/test/web_0484.png')
        for p in [*files,img]:
            if not p.is_file():missing.append(p.name)
        if missing:continue
        if any(p.stat().st_mtime_ns>img.stat().st_mtime_ns for p in files):stale.append(k)
    if missing:raise RuntimeError('Missing '+str(len(missing))+' files, e.g. '+', '.join(missing[:9]))
    if stale:raise RuntimeError('Grades older than their source '+str(stale[:9]))
def lossless(dst,lo=0,hi=n,folder=review/'final'):
    ensure_range(lo,hi)
    dst.parent.mkdir(exist_ok=True,parents=True)
    part=dst.with_name('stage_'+dst.name)
    # bgr0 is a reversible FFV1 RGB format. No YCbCr round trip on the proxy.
    folder.mkdir(exist_ok=True,parents=True)
    cmd=['ffmpeg','-nostdin','-v','error','-y','-f','image2pipe','-framerate',str(fps),
        '-vcodec','png','-threads','3','-i','pipe:0','-frames:v',str(hi-lo),
        '-c:v','ffv1','-level','3','-threads','5','-pix_fmt','bgr0','-g','1','-slicecrc','1','-an',str(part)]
    (folder/'conform-command.txt').write_text(subprocess.list2cmdline(cmd)+'\n'+'\n'.join(str(grade_input(i))for i in range(lo,hi)),encoding='utf8')
    with subprocess.Popen(cmd,stdin=subprocess.PIPE)as child:
        try:
            for i in range(lo,hi):child.stdin.write(grade_input(i).read_bytes())
        finally:child.stdin.close()
        assert child.wait()==0
    k=probe(part)['streams'][0]
    assert k['codec_name']=='ffv1' and k['pix_fmt']=='bgr0' and k['avg_frame_rate']=='24/1',k
    # Compare checksums in decoded RGB for every frame against the grade.
    p=subprocess.Popen(['ffmpeg','-v','error','-xerror','-threads','3','-i',str(part),'-map','0:v:0','-an',
        '-filter_threads','2','-pix_fmt','bgr24','-f','rawvideo','pipe:1'],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE)
    from PIL import Image
    check=[]
    try:
        for i in range(lo,hi):
            frame=p.stdout.read(framesize[0]*framesize[1]*3)
            og=grade_input(i)
            with Image.open(og)as im:
                assert im.size==framesize and im.mode=='RGB'
                ref=im.tobytes('raw','BGR')
            assert frame==ref,('Conform mismatch',i)
            check.append(hashlib.sha256(frame).hexdigest()+'  '+og.name)
        assert not p.stdout.read(1) and p.wait()==0
    finally:
        if p.poll()is None:p.kill();p.wait()
    os.replace(part,dst)
    (folder/'conform-bgr24.sha256').write_text('\n'.join(check)+'\n',encoding='utf-8')
    print('Conformed',len(check),'frames 1:1 verified',flush=True)
def workbench(path):
    if not wb.is_file():raise FileNotFoundError('Provide VIDEO_WORKBENCH to locate video_workbench.py')
    run([sys.executable,wb,'render-ffmpeg',path])
def trial(lo=406,hi=465,excerpt=False,brace=False):
    # Same RGB and audio pipeline as the feature, with sample-exact in-points.
    tmp=base/('work/pullback'if excerpt else 'work/check')
    tmp.mkdir(parents=True,exist_ok=True)
    target=review/'机外拉远_片段.mp4' if excerpt else tmp/'cut.mp4'
    if brace:tmp=base/'work/brace';target=review/'翼尖到蛛巢_修订片段.mp4'
    tmp.mkdir(parents=True,exist_ok=True)
    lossless(tmp/'cut.mkv',lo,hi,tmp)
    test=json.loads(settings.read_text(encoding='utf8'))
    test.update(inputs=['cut.mkv',str(audio)],filtergraph='cut.ffgraph',output=str(target),work_dir='bench')
    test['validation'].update(duration=(hi-lo)/24)
    del test['validation']['lufs']
    (tmp/'cut.ffgraph').write_text(graph.replace('start_sample=0:end_sample=1248000',f'start_sample={lo*2000}:end_sample={hi*2000}'),encoding='utf-8')
    file=tmp/'trial.json'
    file.write_text(json.dumps(test,ensure_ascii=False,indent=2),encoding='utf8')
    workbench(file)
    streams=probe(target)['streams']
    teststream=streams[0]
    assert len(streams)==2 and int(teststream['nb_frames'])==hi-lo
    assert abs(float(streams[1]['duration'])-(hi-lo)/24)<.0011
    assert all(teststream[u]=='bt709' for u in ['color_primaries','color_transfer','color_space'])
def ready():
    assert online.is_file()
    live=max(grade_input(i).stat().st_mtime_ns for i in range(n))
    if live>online.stat().st_mtime_ns:raise RuntimeError('Re-conform after changing the grade')
    with wave.open(str(audio),'rb')as stream:
        assert stream.getnchannels()==2 and stream.getsampwidth()==3 and stream.getframerate()==48000 and stream.getnframes()==n*2000
def draft():
    ready()
    run(['ffmpeg','-v','error','-xerror','-nostdin','-y','-threads','4','-i',online,'-i',audio,'-filter_threads','3',
         '-vf','scale=450:800:in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
         '-af','volume=-1.24dB,aresample=48000,atrim=start_sample=0:end_sample=1248000,asetpts=PTS-STARTPTS',
         '-r','24','-c:v','libx264','-threads:v','5','-crf','15','-preset','veryfast','-colorspace','bt709',
         '-color_trc','bt709','-color_primaries','bt709','-color_range','tv','-c:a','aac','-b:a','192k','-ar','48000',
         '-movflags','+faststart','-t','26','review/draft.mp4'],review/'draft-command.txt')
    v=probe(review/'draft.mp4')
    assert int(v['streams'][0]['nb_frames'])==n and len(v['streams'])==2 and float(v['format']['duration'])==26.
def master():
    ready()
    workbench(settings)
    dest=base/plan['work_dir']
    report=json.loads((dest/'validation.json').read_text(encoding='utf8'))
    assert report['passed'] and report['sha256']==hashfile(movie)
    v=probe(movie)
    assert int(v['streams'][0]['nb_frames'])==n and len(v['streams'])==2 and float(v['format']['duration'])==26.
    (dest/'sha256.txt').write_text(report['sha256']+'  '+movie.name+'\n',encoding='utf8')
    (dest/'master.sha256').write_text(report['sha256']+'  '+movie.relative_to(base).as_posix()+'\n',encoding='utf8')
    print('Verified',movie.name,'%.2f MiB'%(movie.stat().st_size/2**20))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('phase',choices=['trial','excerpt','brace','online','draft','master'])
    args=parser.parse_args()
    begin=time.perf_counter()
    if args.phase=='trial':trial()
    if args.phase=='excerpt':trial(450,624,True)
    if args.phase=='brace':trial(144,468,False,True)
    if args.phase=='online':lossless(online)
    if args.phase=='draft':draft()
    if args.phase=='master':master()
    print(args.phase,'finished in %.1f s'%(time.perf_counter()-begin),flush=True)
