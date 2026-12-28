# Validate only our new, local offline HTML file using an isolated, headless browser.
import os,time,json,sys,tempfile,asyncio,subprocess,base64,uuid
from pathlib import Path
from websockets.asyncio.client import connect
D=Path(__file__).resolve().parents[1]
TMP=(D/'试光').resolve()
assert TMP.is_relative_to(D)
file=(D/'捕网蛛_看模型.html').resolve()
assert file.is_relative_to(D) and file.is_file()
strict='all' in sys.argv
async def inspect(ws):
    key=0
    errors=[]
    async def api(name,params=None):
        nonlocal key
        key+=1
        await ws.send(json.dumps(dict(id=key,method=name,params=params or {})))
        while True:
            msg=json.loads(await asyncio.wait_for(ws.recv(),30))
            if msg.get('method')=='Runtime.exceptionThrown':
                errors.append(msg['params']['exceptionDetails'].get('exception',{}).get('description','JS exception'))
            if msg.get('id')==key:
                assert not msg.get('error'),msg
                return msg.get('result')
    async def evaluate(source):
        res=await api('Runtime.evaluate',dict(expression=source,returnByValue=True,awaitPromise=True))
        assert not res.get('exceptionDetails'),res
        return res['result'].get('value')
    async def size(w,h):
        await api('Emulation.setDeviceMetricsOverride',dict(width=w,height=h,deviceScaleFactor=1,mobile=False))
        await evaluate('new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok(true))))')
    async def snap(n):
        data=await api('Page.captureScreenshot',dict(format="png",fromSurface=True))
        (TMP/('网页_'+n+'.png')).write_bytes(base64.b64decode(data['data']))
    await api('Runtime.enable');await api('Page.enable')
    await size(1440,900)
    await api('Page.navigate',dict(url=file.as_uri()))
    for i in range(100):
        if await evaluate("document.readyState==='complete' && !!document.getElementById('anglePic')"):break
        await asyncio.sleep(.04)
    print('Title',await evaluate("document.title"),flush=True)
    await evaluate("Promise.all([id('picture').decode(),id('anglePic').decode()]).then(()=>true)")
    assert await evaluate('pic.naturalWidth===1080&&orbit.naturalWidth===1600')
    await snap('桌面')
    for wh in [(1440,900),(1366,768),(1024,768),(865,740),(820,1140),(430,932),(390,844),(320,640)]:
        await size(*wh)
        r=await evaluate("""(()=>{const bounds=s=>{let b=document.querySelector(s).getBoundingClientRect();return [b.x,b.y,b.width,b.height].map(Math.round)};
            return {page:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight,
              scene:bounds('.scene'),model:bounds('.stage'), bar:bounds('#turnbar'),over:all('.bar,.mast,.turnbar,.shots,.nav').filter(el=>el.scrollWidth>el.clientWidth+2).map(el=>el.className)}
           })()""")
        print(wh,r,flush=True)
        assert r['page']<=wh[0]+1 and not r['over'],r
        if wh==(390,844):await snap('手机')
    await size(1280,840)
    if strict:
        for q,m in [(231,'top'),(283,'face')]:
            await evaluate("(async()=>{selectFrame("+str(q)+");changeMode('"+m+"');await pic.decode();await detail.decode();return true})()")
            await snap('选帧'+str(q))
        await evaluate("selectFrame(266);changeMode('body')")
    for frame in [202,231,283,266]:
        sizeinfo=await evaluate("(async()=>{document.querySelector('[data-frame=\""+str(frame)+"\"]').click();await pic.decode();return [pic.naturalWidth,pic.naturalHeight,id('ratio').textContent]})()")
        assert sizeinfo[:2]==[1080,1920],sizeinfo
        info=await evaluate("""(async()=>{comp.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter'}));await pic.decode();
         let a=pic.naturalWidth;comp.dispatchEvent(new KeyboardEvent('keyup',{key:'Enter'}));await pic.decode();return [a,pic.naturalWidth]})()""")
        assert info==[720,1080],info
    for target in ['face','top','scale','body']:
        test=await evaluate("""(async()=>{document.querySelector('[data-mode="%s"]').click();let x=orbit.hidden?detail:orbit;await x.decode();id('showModel').click();await big.decode();
          const a=[x.naturalWidth,big.naturalWidth,dlg.open];id('close').click();return a})()"""%target)
        assert test==[1600,1600,True],test
    assert await evaluate("""(async()=>{id('showShot').click();await big.decode();id('scale').click();let x=big.clientWidth;id('close').click();return x===1080&&!dlg.open;})()""")
    coords=await evaluate("(()=>{let b=orbit.getBoundingClientRect();return [b.x+b.width*.6,b.y+b.height*.44,b.width]})()")
    x,y,w=coords
    for kind,xx,button in [('mouseMoved',x,0),('mousePressed',x,1),('mouseMoved',x-w/3,1),('mouseReleased',x-w/3,0)]:
        await api('Input.dispatchMouseEvent',dict(type=kind,x=xx,y=y,button='left',buttons=button,clickCount=1))
    answer=await evaluate("(async()=>{await orbit.decode();return [index,orbit.naturalWidth]})()")
    print('dragged',answer,flush=True)
    assert answer==[12,1150],answer
    if strict:
        checked=await evaluate("""(async()=>{let seen=0;
        for(let i=0;i<48;i++){slider.value=i;slider.dispatchEvent(new Event('input'));await orbit.decode();
        if(index===i&&orbit.naturalWidth===(i?1150:1600))seen++}
        id('nextAngle').click();await orbit.decode();return [seen,index]})()""")
        assert checked==[48,0],checked
        print('48/48 angles read',flush=True)
    print('JS exceptions',errors,flush=True)
    assert not errors
async def run():
    with tempfile.TemporaryDirectory(dir=TMP,prefix='ui_check_',ignore_cleanup_errors=True) as t:
        profile=Path(t).resolve()
        assert profile.parent==TMP and profile.name.startswith('ui_check_')
        command=[str(Path(os.environ['ProgramFiles'])/'Google'/'Chrome'/'Application'/'chrome.exe'),
          '--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--disable-background-networking',
          '--disable-component-update','--disable-extensions','--disable-sync','--disable-crash-reporter',
          '--remote-debugging-address=127.0.0.1','--remote-debugging-port=0','--user-data-dir='+str(profile),
          '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost','about:blank']
        proc=subprocess.Popen(command,creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            marker=profile/'DevToolsActivePort'
            for _ in range(200):
                if marker.exists():break
                await asyncio.sleep(.055)
            port,br=marker.read_text().splitlines()[:2]
            import urllib.request
            data=urllib.request.build_opener(urllib.request.ProxyHandler({})).open('http://127.0.0.1:'+port+'/json/list',timeout=10)
            tab=next(q for q in json.load(data) if q['type']=='page')
            async with connect(tab['webSocketDebuggerUrl'],max_size=20000000,proxy=None) as ws:
                try:
                    await inspect(ws)
                finally:
                    try:await ws.send(json.dumps({'id':100000,'method':'Browser.close'}))
                    except Exception:pass
        finally:
            try:proc.wait(7)
            except subprocess.TimeoutExpired:
                proc.terminate();proc.wait(4)
asyncio.run(run())
