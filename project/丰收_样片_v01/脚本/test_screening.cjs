// Test only this project's offline player, with a temporary, isolated browser profile.
'use strict'
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url')
const root=path.resolve(__dirname,'..')
const {chromium}=require(path.join(root,'work/player-tests/node_modules/playwright-core'))
const assert=require('node:assert/strict')
const temp=process.argv.includes('--test')
const project=temp?'work/check/monitor.html':'逐帧看片.html'
const rootOut=temp?'work/check':'review/final'
const url=pathToFileURL(path.join(root,project)).href
const out=path.join(root,rootOut)
;(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_BIN||'C:/Program Files/Google/Chrome/Application/chrome.exe',
 args:['--disable-gpu','--disable-extensions','--disable-background-networking','--mute-audio','--disable-sync','--no-first-run']})
 const report={version:browser.version(),test:temp,page:project,failures:[],frames:[],screens:[]}
 try{
  const c=await browser.newContext({viewport:{width:1380,height:840},deviceScaleFactor:1,locale:'zh-CN',reducedMotion:'reduce',offline:true})
  const p=await c.newPage()
  p.setDefaultTimeout(18500)
  p.on('pageerror',a=>report.failures.push(a.message))
  p.on('request',rq=>{if(/^https?:/.test(rq.url()))report.failures.push('Nonlocal request')})
  const seen=async f=>{
   await p.waitForFunction(f=>{let v=document.getElementById('film');return v.readyState>=2&&!v.seeking&&v.paused&&Math.abs(v.currentTime*24-f)<.95&&Number(document.getElementById('track').value)===f},f)
   const snap=await p.evaluate(()=>{const rect=q=>{let {x,y,width,height}=document.querySelector(q).getBoundingClientRect();return [x,y,width,height].map(k=>Math.round(k*100)/100)};let v=document.querySelector('video');return {position:v.currentTime,clock:document.getElementById('nframe').textContent,frame:Math.floor(v.currentTime*24),shot:document.querySelector('#sceneNow').textContent,support:rect('#support'),load:rect('#load'),video:rect('video')}})
   assert.equal(snap.frame,f)
   report.frames.push(snap);return snap
  }
  const pic=async(tag,w,h,screen=true)=>{
   await p.setViewportSize({width:w,height:h})
   const j=await p.evaluate(()=>{let sz=s=>document.querySelector(s).getBoundingClientRect();let v=sz('video'),cost=sz('#brace');return {width:window.innerWidth,height:window.innerHeight,docW:document.documentElement.scrollWidth,docH:document.documentElement.scrollHeight,display:[v.width,v.height],top:v.y,bottom:v.bottom,brace:cost.bottom,controls:sz('#controls').bottom}})
   assert(j.docW<=w+1,JSON.stringify(j));assert(Math.abs(j.display[0]*16/9-j.display[1])<1.1)
   assert(j.controls<=h+2,JSON.stringify(j))
   report.screens.push(j)
   if(screen)await p.screenshot({path:path.join(out,'player_'+tag+'.jpg'),type:'jpeg',quality:89,fullPage:true})
  }
  await p.goto(url+'#brace',{waitUntil:'load'})
  const at=await seen(202)
  assert(at.support[2]>0&&at.load[2]>0)
  await pic('desk',1380,840)
  await pic('compact',1280,720,false)
  await pic('narrow',390,844)
  await pic('small',360,740,false)
  await p.setViewportSize({width:1280,height:800})
  await p.locator('#next').click();await seen(203)
  await p.keyboard.press('ArrowLeft');await seen(202)
  await p.locator('button[data-speed=".5"]').click()
  assert.equal(await p.evaluate(()=>document.querySelector('video').playbackRate),.5)
  await p.locator('#play').click()
  await p.waitForFunction(()=>{const v=document.querySelector('video');return !v.paused&&v.currentTime*24>204})
  await p.keyboard.press('Space')
  await p.waitForFunction(()=>document.querySelector('video').paused)
  await p.locator('button[data-f="266"]').click();const b=await seen(266)
  assert.equal(b.support[2],0);assert(b.load[2]>0)
  if(!temp)await p.screenshot({path:path.join(out,'player_pull.jpg'),quality:89,type:'jpeg'})
  await p.locator('#mute').click();assert(await p.locator('video').evaluate(v=>v.muted))
  await p.locator('#mute').click();assert(!await p.locator('video').evaluate(v=>v.muted))
  await p.locator('button[data-f="390"]').click();let no=await seen(390);assert.equal(no.load[2],0)
  await p.locator('#brace').click();await seen(202);await p.locator('#brace').click();assert(await p.locator('#support').isHidden())
  await p.locator('#stepping').click()
  let step=await seen(334)
  assert(step.support[2]>step.load[2]&&step.load[2]>0)
  await p.keyboard.press('Shift+ArrowRight');await seen(346);await p.keyboard.press('ArrowRight');let same=await seen(347)
  const pt=r=>[r[0]+r[2]*.5,r[1]+r[3]*.5]
  assert(Math.hypot(...pt(same.support).map((a,i)=>a-pt(same.load)[i]))<1)
  await p.screenshot({path:path.join(out,'player_step.jpg'),quality:91,type:'jpeg'})
  await p.locator('#snag').click()
  const snag=await seen(159)
  assert(snag.support[2]>0&&snag.load[2]>0)
  assert(await p.locator('#guide').isVisible())
  await p.keyboard.press('ArrowRight');await seen(160)
  await p.keyboard.press('ArrowRight');const caught=await seen(161)
  await p.keyboard.press('ArrowRight');await seen(162)
  await p.evaluate(()=>location.hash='#bank');const tied=await seen(358)
  await p.waitForFunction(()=>document.querySelector('#warp').getAttribute('points').split(' ').length>18)
  const tie=await p.evaluate(()=>document.querySelector('#warp').getAttribute('points').split(' ').map(t=>t.split(',').map(Number)))
  for(const [i,node] of [[0,tied.support],[tie.length-1,tied.load]]){
   assert(Math.hypot(...pt(node).map((q,k)=>q-(tied.video[k]+tie[i][k]/[720,1280][k]*tied.video[2+k])))<1)
  }
  await p.screenshot({path:path.join(out,'player_bank.jpg'),quality:91,type:'jpeg'})
  await p.evaluate(()=>location.hash='#arc');const arc=await seen(411)
  assert(arc.support[2]>0&&arc.load[2]===0)
  await p.screenshot({path:path.join(out,'player_silk.jpg'),quality:91,type:'jpeg'})
  await p.locator('#snag').click()
  assert(await p.locator('#guide').isHidden())
  await p.keyboard.press('Home');await seen(0)
  if(!temp){
   await p.keyboard.press('End');await seen(623)
   for(const n of [42,84,132,192,266,300,390,450,565]){
    await p.locator('button[data-f="'+n+'"]').click();await seen(n)
   }
   await p.locator('button[data-speed="1"]').click()
   await p.locator('#play').click();await p.waitForFunction(()=>document.querySelector('video').ended)
   const summary=await p.locator('#film').evaluate(v=>({duration:v.duration,width:v.videoWidth,height:v.videoHeight}))
   assert.deepEqual(summary,{duration:26,width:720,height:1280})
   await p.locator('#play').click()
   await p.waitForFunction(()=>{const v=document.querySelector('video');return !v.paused&&v.currentTime>0&&v.currentTime<2})
   await p.locator('#play').click()
   assert(fs.existsSync(path.join(out,'contact.jpg')))
  }
  assert.equal(report.failures.length,0)
  report.passed=true
  console.log('Playback checks passed',report.frames.length,'seeks,',report.screens.length,'layouts')
 }finally{
  await browser.close()
  fs.writeFileSync(path.join(out,'player_checks.json'),JSON.stringify(report,null,2))
 }
})().catch(e=>{console.error(e.stack);process.exitCode=1})
