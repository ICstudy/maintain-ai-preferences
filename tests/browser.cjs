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
 page.setDefaultTimeout(15000);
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
 const seed=await download('#seed');assert.equal(seed.name,'AI-Memory-v0.1.1-rc.1.zip');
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
 await click('#writeTab');

 // Regression cases use real downloads and reload the page between export and import.
 const begin=async(title='内容检查',first='正文')=>{
  await page.reload();
  await fill('#f-title',title);await fill('#f-src','虚构数据');await fill('#f-line0',first);
 };
 const reopen=async f=>{
  await page.reload();await roundtrip(f);assert.match(await txt('#loaded'),/修订记录/);
 };
 for (const name of ['COM¹','LPT²','Com².txt','lpt³.zip','com³','LPT¹.备份.md','AUX.txt','NUL .txt','com7']){
  await begin(name);
  const fileName='记录-'+name+'.md';
  const out=await download('#download');
  assert.equal(out.name,fileName);
  assert.ok((await txt('#target')).endsWith(fileName));
  assert.equal(out.data.toString().split('\n')[0],'# '+name);
 }
 await begin('COM10');
 assert.equal((await download('#download')).name,'COM10.md');
 pass('Windows device names, superscript digits and extensions preserve the original title');

 for(let n=1;n<=6;n++){
  await page.reload();
  await click('#kinds button:nth-child('+n+')');
  await fill('#f-title','样例-'+n);await fill('#f-src','虚构');
  const areas=find('#fields textarea');
  const fields=Array(await areas.count()).fill('');
  const headings=(await read('#preview')).match(/^## .+$/gm);
  fields[0]='未记录';
  fields[1]='  引导语  \n\n## 第二步\n\n'+headings[2]+'\n\n正文 🍐\n\n';
  fields[2]='未记录';
  for(const [idx,v] of fields.entries())await areas.nth(idx).fill(v);
  if(await count('#agree'))await click('#agree');
  const out=await download('#download');
  assert.ok(out.data.equals(Buffer.from(await read('#preview'))));
  await reopen(out);
  const checkFields=async()=>{
   assert.equal(await read('#f-title'),'样例-'+n);
   for(const [idx,v] of fields.entries())assert.equal(await areas.nth(idx).inputValue(),v);
  };
  await checkFields();
  if(await count('#agree')){assert.ok(!await find('#agree').isChecked());await click('#agree')}
  const again=await download('#download');
  await reopen({name:again.name,data:again.data.toString().replace(/\n/g,'\r\n')});
  await checkFields();
 }
 pass('All six record types preserve Markdown headings, literal placeholders, spaces, emoji, blank lines and CRLF');

 const fromOld=demo.replace(/^- 字段行数　.*\n/m,'').replace(/^- 最近修订　.*\n/m,'');
 const oldFields=fromOld.split(/\n## /);
 const oldProject=[oldFields[0],...oldFields.slice(1).map((s,i)=>s.split('\n')[0]+'\n\n'+
   (i===1?'虚构引导语\n\n## 第二步\n\n虚构检查点。':'未记录')+'\n')].join('\n## ');
 await reopen({name:'旧稿.md',data:oldProject.replace(/\n/g,'\r\n')});
 assert.equal(await read('#f-line0'),'未记录');assert.equal(await read('#f-line1'),'虚构引导语\n\n## 第二步\n\n虚构检查点。');
 assert.equal(await read('#f-line2'),'');assert.match(await txt('#loaded'),/选填项/);
 const converted=await download('#download');await reopen(converted);
 assert.equal(await read('#f-line0'),'未记录');assert.equal(await read('#f-line2'),'');
 assert.doesNotMatch(await txt('#loaded'),/选填项/);
 const unchanged=await read('#preview');
 for(const bad of [
  oldProject.replace('## 第二步','## 决定与原因'),
  demo.replace(/^- 字段行数　.*$/m,'- 字段行数　1,0,0,0,0'),
  demo.replace('字段行数　','字段行数　-'),
  demo.replace('字段行数　','字段行数　0,'),
  demo+'无关内容',demo.slice(0,-65)
 ]){
  await roundtrip({name:'结构有误.md',data:bad});assert.match(await txt('#loaded'),/没有导入/);
  assert.equal(await read('#preview'),unchanged);
 }
 pass('Legacy records migrate with ambiguity notice, malformed boundaries never replace an existing draft');

 const max=256*1024;
 for (const alphabet of ['abc','验证']){
  await begin('字节测试','a');
  const available=max-(Buffer.byteLength(await read('#preview'))-1);
  const each=Buffer.byteLength(alphabet);
  const body=alphabet.repeat(Math.floor(available/each))+'x'.repeat(available%each);
  assert.equal(Buffer.byteLength(body),available);
  for(const delta of [-1,0,1]){
   const smaller=body.slice(0,-1);
   const target=delta===-1?smaller+'a'.repeat(available-1-Buffer.byteLength(smaller)):body+'x'.repeat(delta);
   await fill('#f-line0',target);
   assert.equal(Buffer.byteLength(await read('#preview')),max+delta);
   if(delta<=0){
    const out=await download('#download');assert.equal(out.data.length,max+delta);
    await reopen(out);
    assert.equal(await read('#f-line0'),target);
    const second=await download('#download');assert.equal(second.data.length,max+delta);
    await reopen(second);assert.equal(await read('#f-line0'),target);
   }else{
    assert.ok(await find('#download').isDisabled());assert.match(await txt('#msg'),/256 KiB/);
    assert.ok(await find('#copy').isEnabled());
    await roundtrip({name:'超限.md',data:await read('#preview')});
    assert.match(await txt('#loaded'),/超过 256 KiB/);assert.equal(await read('#f-line0'),target);
   }
  }
 }
 await begin('长篇','验'.repeat(90000));assert.ok(await find('#download').isDisabled());
 assert.match(await txt('#msg'),/拆成几篇/);assert.ok(await find('#copy').isEnabled());
 await fill('#f-line0','已经缩短');assert.ok(await find('#download').isEnabled());
 pass('Final UTF-8 bytes at limit minus one, exactly 256 KiB and one byte over in ASCII and Chinese, long text recovery');
 await click('#shareTab');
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
