// Check the already shipped Plus client against the next signed catalog.
const {chromium}=require('playwright');
const {execFileSync}=require('node:child_process');
const fs=require('node:fs'),zlib=require('node:zlib'),assert=require('node:assert/strict');
const old='downloads/TerraStore-Plus-1.2.0.apk';
const archive=name=>execFileSync('unzip',['-p',old,'assets/'+name],{maxBuffer:24*1024*1024});
const bundled=zlib.gunzipSync(archive('terra.json.gz'));
const next=zlib.gunzipSync(fs.readFileSync('catalog/plus/terra.json.gz'));
const pkg='dev.terra.store.plus';
const newer=JSON.parse(next).apps.find(a=>a.id===pkg).variants.find(v=>v.source==='GitHub');
assert.ok(JSON.parse(next).revision>JSON.parse(bundled).revision);
assert.ok(newer.code>3);
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',args:['--disable-dev-shm-usage','--no-sandbox']});
 try{
  const page=await browser.newPage({viewport:{width:392,height:836},isMobile:true,hasTouch:true,locale:'ru-RU'});
  const errors=[];
  page.on('pageerror',err=>errors.push(err.message));
  let synced=false;
  await page.addInitScript(({pkg,cert})=>{
   window.calls=[];
   window.Terra={sdk:()=>35,abis:()=>'arm64-v8a',installed:()=>JSON.stringify({[pkg]:3}),
    signers:()=>JSON.stringify({[pkg]:cert}),play:()=>true,request:(...args)=>window.calls.push(args)};
  },{pkg,cert:newer.signer});
  await page.route('**/*',r=>{
   const u=new URL(r.request().url()),name=u.pathname.slice(1);
   if(u.host!=='appassets.androidplatform.net')return r.abort();
   if(name==='catalog')return r.fulfill({contentType:'application/json',body:synced?next:bundled});
   if(!/^[a-z0-9-]+\.(js|css|html|svg)$/.test(name))return r.abort();
   const mime={js:'application/javascript',css:'text/css',html:'text/html',svg:'image/svg+xml'};
   return r.fulfill({contentType:mime[name.split('.').at(-1)],body:archive(name)});
  });
  const click=name=>page.getByRole('button',{name,exact:true}).first().click({timeout:6000});
  await page.goto('https://appassets.androidplatform.net/index.html');
  await click('Мои');await click('Обновления');
  assert.equal(await page.evaluate(()=>window.calls.at(-1)[0]),'refresh');
  synced=true;
  await page.evaluate(()=>window.terraEvent('updated','new'));
  await click('Terra Store Plus');await click('Обновить');
  assert.deepEqual(await page.evaluate(()=>window.calls.at(-1)),['download',pkg,'GitHub']);
  assert.deepEqual(errors,[]);
  console.log('PASS Plus 1.2.0 WebView assets can select the update to '+newer.version);
 }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
