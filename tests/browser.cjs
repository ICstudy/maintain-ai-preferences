const { chromium } = require('playwright');
const {pathToFileURL} = require('node:url');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');

async function run(){
 const root=process.argv[2]||path.join(__dirname,'..','Start.html');
 const temp=fs.mkdtempSync(path.join(os.tmpdir(),'map-browser-'));
 let browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||undefined,args:['--disable-background-networking','--disable-sync','--no-first-run']});
 const results=[];
 function pass(s){results.push(s);console.log('ok',s)}
 try{
 const page=await browser.newPage({viewport:{width:1400,height:900},acceptDownloads:true});
 const requests=[],errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 page.on('request',r=>{if(!r.url().startsWith("file:")&&!r.url().startsWith("blob:"))requests.push(r.resourceType())});
 page.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,80))});
 await page.route(/^https?:/,r=>r.abort());
 await page.addInitScript(()=>Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async val=>window.testClip=val}}));
 page.setDefaultTimeout(5000);
 await page.goto(pathToFileURL(root).href);
 const find=q=>page.locator(q);
 const txt=async q=>find(q).innerText();
 const read=async q=>find(q).inputValue();
 const click=async q=>find(q).click();
 const fill=async(q,v)=>find(q).fill(v);
 const count=async q=>find(q).count();
 const file=(name,v)=>({name,mimeType:'text/markdown',buffer:Buffer.from(v)});
 async function download(id){
  const [d]=await Promise.all([page.waitForEvent('download'),click(id)]);
  const name=d.suggestedFilename(); assert.equal(name,path.basename(name));
  const f=path.join(temp,name);
  await d.saveAs(f);
  return {name,data:fs.readFileSync(f)};
 }
 assert.equal(await count('#kinds button'),6);
 assert.equal(await read('#preview'),'');
 assert.ok(await find('#download').isDisabled());
 await click('#toggle');assert.ok(await find('#help').isVisible());await click('#toggle');
 pass('Empty on first open, no auto-fill, six record types');
 const seed=await download('#seed');assert.equal(seed.name,'AI-Memory-v0.1.0.zip');
 const data=fs.readFileSync(root,'utf8').match(/const starterBase64='([A-Za-z0-9+/=]+)'/)[1];
 assert.ok(seed.data.equals(Buffer.from(data,'base64')));
 pass('Actual starter ZIP download matches embedded library');
 await click('#example');const demo=await read('#preview');
 assert.match(demo,/虚构示例 · 团队周报/);assert.match(demo,/以后先写本周结果/);
 assert.match(demo,/那次省略了下周计划/);assert.match(demo,/把下周计划写回来/);
 const sample=await download('#download');assert.equal(sample.data.toString(),demo);
 await click('#copy');assert.equal(await page.evaluate(()=>window.testClip),demo);
 pass('Project export, byte identity and clipboard channel (mocked)');
 await click('#kinds button:nth-child(2)');
 await fill('#f-title','初审安排');await fill('#f-src','本人说明');await fill('#f-line0','内部协作');await fill('#f-line1','先确定日期');
 assert.equal(await find('#download').isDisabled(),true);assert.match(await read('#preview'),/尚未确认/);
 await click('#agree');assert.equal(await find('#download').isEnabled(),true);
 await fill('#f-line2','仅在有截止日时');assert.equal(await find('#agree').isChecked(),false);
 await click('#agree'); const pref=await download('#download');assert.match(pref.data.toString(),/本人已确认/);
 await click('#kinds button:first-child');assert.equal(await read('#preview'),demo);
 pass('Confirmation must precede export, edits reset it, drafts kept separately');
 const roundtrip=async f=>{
  await find('#loadNote').setInputFiles(file(f.name,f.data));await page.waitForFunction(()=>!document.getElementById('openNote').disabled);
 };
 page.once('dialog',d=>d.dismiss());await roundtrip(pref);
 assert.equal(await read('#preview'),demo);
 page.once('dialog',d=>d.accept());await roundtrip(pref);
 assert.equal(await read('#f-title'),'初审安排');assert.equal(await find('#download').isDisabled(),true);
 await fill('#f-line1','先确定负责人');await click('#agree');
 const changed=await download('#download');
 assert.match(changed.name,/_修订/);assert.match(changed.data.toString(),/先确定负责人/);
 assert.match(changed.data.toString(),/最近修订/);assert.match(pref.data.toString(),/先确定日期/);
 await roundtrip({name:'无关.md',data:'# Custom note'});
 assert.match(await txt('#loaded'),/没有导入/);
 assert.equal(await read('#f-line1'),'先确定负责人');
 page.once('dialog',d=>d.accept());await roundtrip(changed);
 assert.equal(await read('#f-line1'),'先确定负责人');
 await click('#kinds button:first-child');assert.equal(await read('#preview'),demo);
 pass('Import preserves drafts on cancel and invalid files, requires confirmation, revised note reopens');
 let pending;
 for(const i of [3,4,5,6]){
  await click('#kinds button:nth-child('+i+')');
  await fill('#f-title','项目-'+i);await fill('#f-src','测试说明');
  const areas=find('#fields textarea');
  for(let n=0;n<await areas.count();n++)await areas.nth(n).fill('字段 '+n);
  if(i!==4){assert.ok(await find('#download').isDisabled());await click('#agree')}
  assert.ok(await find('#download').isEnabled());
  const saved=await download('#download');
  assert.equal(saved.data.toString(),await read('#preview'));
  page.once('dialog',d=>d.accept());await roundtrip(saved);
  assert.equal(await read('#f-title'),'项目-'+i);
  assert.match(await txt('#loaded'),/修订记录/);
  if(i===6){pending=saved;assert.match(await txt('#target'),/库外/)}
 }
 pass('Context, case, method and pending exports, imports and destinations');
 await click('#kinds button:first-child');
 page.once('dialog',d=>d.dismiss());await click('#clear');assert.equal(await read('#preview'),demo);
 page.once('dialog',d=>d.accept());await click('#clear');assert.equal(await read('#preview'),'');
 await fill('#f-title','../../CON');await fill('#f-src','模拟');await fill('#f-line0','内容');
 assert.ok(!/[\/\\]/.test((await download('#download')).name));
 await fill('#f-title','AUX');assert.notEqual((await download('#download')).name.toUpperCase(),'AUX.MD');
 await fill('#f-title','A'.repeat(120));
 for(let w of [320,390,740,810,1024,1366]){
  await page.setViewportSize({width:w,height:810});
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),'layout at '+w);
 }
 pass('Reset guard, safe filenames and six viewport widths');
 await click('#shareTab');
 const set=async(list)=>{await find('#pick').setInputFiles(list);await page.waitForFunction(()=>!document.getElementById('choose').disabled)};
 await set([file('项目甲.md',demo),file('内部说明.md',pref.data)]);
 assert.equal(await count('#chosen li'),2);
 await fill('#request','继续下一轮');
 assert.match(await read('#packet'),/继续下一轮/);
 assert.match(await read('#packet'),/以后先写本周结果/);
 assert.match(await read('#packet'),/先确定日期/);
 assert.doesNotMatch(await read('#packet'),/项目甲\.md/);
 await fill('#packet','只分享这一句');
 page.once('dialog',d=>d.dismiss());await click('#rebuild');assert.equal(await read('#packet'),'只分享这一句');
 const note=await download('#shareDownload');assert.equal(note.data.toString(),'只分享这一句');
 await click('#shareCopy');assert.equal(await page.evaluate(()=>window.testClip),'只分享这一句');
 page.once('dialog',d=>d.accept());await click('#chosen button:first-of-type >> nth=0');
 assert.equal(await count('#chosen li'),1);assert.doesNotMatch(await read('#packet'),/以后先写本周结果/);
 pass('User-selected notes, redactions preserved on cancel, handoff export, remove');
 const base=await read('#packet');
 for(const [files,re] of [
 [[file('记录.md',pref.data)],/重复/],
 [[file('新.md','x'),file('记录.md',pending.data)],/待确认/],
 [[file('data.md','s'.repeat(262145))],/256/],
 [[file('fake.md',Buffer.from([255,254,252]))],/UTF-8/],
 [[file('sample.bin','xx')],/Markdown/],
 [[file('_template.md','实例')],/模板/],
 [[file('blank.md','')],/为空/],
 [Array.from({length:8},(_,i)=>file(i+'.md',String(i))),/8 份/]
 ]){
   await set(files);assert.match(await txt('#inputMsg'),re);
   assert.equal(await read('#packet'),base);
 }
 pass('Reject duplicate, pending, too large, invalid UTF-8, wrong format, template, blank, count limit');
 await set([file('literal.md','<em id="untrusted">文字</em>')]);
 assert.match(await read('#packet'),/untrusted/);assert.equal(await count('#untrusted'),0);
 page.once('dialog',d=>d.accept());await click('#empty');
 assert.equal(await read('#packet'),'');assert.equal(await count('#chosen li'),0);
 assert.ok(await find('#shareDownload').isDisabled());
 pass('Imported text remains inert, handoff can be cleared');
 await fill('#packet','temporary');
 await page.evaluate(()=>{navigator.clipboard.writeText=async()=>{throw Error('simulated')}});
 await click('#shareCopy');
 assert.match(await txt('#shareMsg'),/手动复制/);
 await page.reload();assert.equal(await read('#preview'),'');assert.equal(await read('#packet'),'');assert.equal(await read('#f-title'),'');
 assert.equal(await page.evaluate(()=>[localStorage.length,sessionStorage.length].join()),'0,0');
 assert.deepEqual(requests,[]);assert.deepEqual(errors,[]);
 pass('Clipboard fallback, reload, no page storage, external requests or script errors');
 console.log('PASSED',results.length);
 }finally{await browser.close();fs.rmSync(temp,{recursive:true,force:true})}
}
run().catch(e=>{console.error(e);process.exitCode=1});
