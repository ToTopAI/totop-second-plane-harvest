# Validate only our new, local offline HTML file using an isolated, headless browser.
import os,time,json,sys,tempfile,asyncio,subprocess,base64,uuid
from pathlib import Path
from websockets.asyncio.client import connect
D=Path(__file__).resolve().parents[1]
TMP=(D/'试光').resolve()
assert TMP.is_relative_to(D)
file=(D/'足节校正_v12.1'/'查看八足活动.html').resolve()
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
        if await evaluate("document.readyState==='complete' && !!document.getElementById('pic')"):break
        await asyncio.sleep(.05)
    await evaluate("Promise.all(Object.values(pictures).map(i=>i.decode())).then(()=>true)")
    for wh in [(1440,900),(1280,720),(1024,768),(390,844),(320,640)]:
        await size(*wh)
        a=await evaluate("[document.documentElement.scrollWidth,document.documentElement.scrollHeight]")
        print(wh,a)
        assert a[0]<=wh[0]
        if wh==(1280,720):await snap('单足桌面')
        if wh==(390,844):await snap('单足手机')
    for k in ('L1','L2','L3','L4','R1','R2','R3','R4'):
        status=await evaluate("""(async()=>{let id='%s';document.querySelector('[data-leg="'+id+'"]').click();if(!lift)$('flex').click();await $('pic').decode();
            let good=key===id&&$('pic').src.endsWith(id+'.jpg')&&$('pic').naturalWidth===1100;
            $('stage').click();await $('pic').decode();let old=!lift&&$('pic').src.endsWith('rest.jpg');
            $('stage').click();await $('pic').decode();return good&&old&&lift&&$('pic').src.endsWith(id+'.jpg')})()"""%k)
        assert status,(k,status)
    assert not errors,errors
    print('Verified leg switching, rest and flex 8/8, no JS errors')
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
