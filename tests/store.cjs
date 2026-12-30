// UI tests with the actual bundled catalog, no Android data or network requests.
const {chromium}=require('playwright'),fs=require('fs'),assert=require('node:assert/strict'),zlib=require('zlib');
const path='app/src/main/assets/';
const bytes=zlib.gunzipSync(fs.readFileSync('catalog/plus/terra.json.gz'));
const data=JSON.parse(bytes);
assert.equal(data.apps.length,new Set(data.apps.map(a=>a.id)).size);
const added=data.apps.filter(a=>a.variants.some(v=>v.source==='GitHub'));
assert.equal(added.length,data.sources.GitHub);
assert.ok(added.length>=31);
const stats=JSON.parse(fs.readFileSync('catalog/plus/counts.json'));
assert.equal(data.apps.length,stats.unique);
assert.deepEqual(data.sources,stats.sources);
assert.equal(data.apps.filter(a=>a.picked).length,10000);
assert.equal(data.apps.filter(a=>a.newPick).length,10000);
assert.ok(!data.apps.some(a=>a.newPick&&a.picked));
assert.ok(data.apps.length>30937);
const tiktok=data.apps.find(a=>a.id==='com.zhiliaoapp.musically');
const terraT=fs.readFileSync('catalog/github.jsonl','utf8').trim().split('\n').map(s=>JSON.parse(s)).find(a=>a.id===tiktok.id);
if(terraT){
 assert.deepEqual(tiktok.variants.map(v=>v.source),['Google Play','GitHub']);
 assert.equal(tiktok.name,terraT.name);
 assert.ok(terraT.summary);
 assert.equal(tiktok.summary,terraT.summary);
 assert.ok(!tiktok.variants[0].apk && !tiktok.variants[0].signer);
 for(const field of ['apk','code','sha256','signer'])assert.equal(tiktok.variants[1][field],terraT[field]);
}
const local=added.find(a=>a.id==='ru.terra.local'), build=local.variants.find(v=>v.source==='GitHub');
for(const a of data.apps){
 assert.ok(a.name && a.variants.length);
 for(const v of a.variants){
  assert.match(v.url,/^https:\/\//);
  if(v.source==='Google Play'){assert.equal(v.url.split('?id=')[1],a.id);continue;}
  assert.match(v.apk,/^https:\/\//);assert.match(v.sha256,/^[a-f0-9]{64}$/);assert.match(v.signer,/^[a-f0-9]{64}$/);
 }
}
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',args:['--disable-dev-shm-usage','--no-sandbox']});
 try{
 const page=await browser.newPage({viewport:{width:392,height:836},isMobile:true,hasTouch:true,locale:'ru-RU'});
 page.setDefaultTimeout(4800);
 let errors=[];
 page.on('pageerror',err=>errors.push(err.message));
 page.on('console',m=>{if(m.type()==='error'&&!m.text().includes('Failed to load resource'))console.log(m.text())});
 await page.addInitScript(()=>{window.calls=[];window.Terra={sdk:()=>35,abis:()=>'arm64-v8a',installed:()=>'{}',signers:()=>'{}',play:()=>true,request:(...args)=>window.calls.push(args)};});
 await page.route('**/*',r=>{
  const u=new URL(r.request().url());
  if(u.host!=='appassets.androidplatform.net')return r.abort();
  if(u.pathname==='/catalog')return r.fulfill({contentType:'application/json',body:bytes});
  return r.fulfill({path:path+u.pathname.slice(1)});
 });
 const click=label=>page.getByRole('button',{name:label,exact:true}).first().click();
 const shot=async n=>{if(process.env.SHOTS){await page.locator('#toast').evaluate(el=>el.hidden=true);await page.screenshot({path:process.env.SHOTS+'/'+n+'.png'});}};
 const home=()=>page.getByText('Рекомендуем').first().waitFor();
 const fill=async v=>{await page.locator('#query').fill(v);await page.waitForTimeout(240);};
 const last=async()=>await page.evaluate(()=>window.calls.at(-1));
 await page.goto('https://appassets.androidplatform.net/index.html');
 await home();assert.equal(await page.evaluate(()=>apps.length),stats.unique);assert.equal(await page.evaluate(()=>new Set(apps.map(a=>a.id)).size===apps.length),true);await page.waitForTimeout(200);await shot('home');
 for(const width of [320,360,392,455,650,760,902]){
  await page.setViewportSize({width,height:836});
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
  if(width===760)await shot('fold');
 }
 await page.setViewportSize({width:392,height:836});
 await click('Все приложения автора на GitHub');
 assert.equal(await page.evaluate(()=>results.length),added.length);
 await click('TerraOne Chess');
 await shot('terra');
 await click('TerraOne · Сборка патча');await click('Скачать');
 assert.deepEqual(await last(),['download','ru.terra.local','GitHub']);
 await page.evaluate(()=>window.terraEvent('progress','ru.terra.local|cancel'));
 await click('Назад');await click('Назад');await click('Назад');
 await click('GitHub');await shot('github');
 const codeApp=added.find(a=>a.id==='dev.terra.code');
 const codeVersion=codeApp.variants.find(v=>v.source==='GitHub');
 assert.ok(codeVersion.code>=3);
 assert.equal(codeVersion.signer,'afd27867db7ad298944f0261f87346b8fc01e76a1678ee23ad1317e136d24427');
 await fill('terracode');await click('TerraCode');await shot('terracode');
 await click('Скачать');
 assert.deepEqual(await last(),['download','dev.terra.code','GitHub']);
 await page.evaluate(()=>window.terraEvent('progress','dev.terra.code|cancel'));
 await click('Назад');
 await fill('terrak');await click('TerraK');await shot('terrak');
 await click('Скачать');
 assert.deepEqual(await last(),['download','dev.glade.launcher.home','GitHub']);
 await page.evaluate(()=>window.terraEvent('progress','dev.glade.launcher.home|cancel'));
 await click('Назад');
 await fill('terra emu');assert.equal(await page.locator('.entry').count(),1);
 await click('TerraEmu');await click('Страница источника');
 assert.deepEqual(await last(),['website','dev.terra.emu','GitHub']);
 await click('Назад');await click('Главная');
 await click('Aurora Store');await shot('app');
 await click('В избранное');await click('IzzyOnDroid');await click('Скачать');
 assert.deepEqual(await last(),['download','com.aurora.store','IzzyOnDroid']);
 await page.evaluate(()=>window.terraEvent('progress','com.aurora.store|45'));
 await click('Отменить загрузку');assert.equal((await last())[0],'cancel');
 await page.evaluate(()=>window.terraEvent('progress','com.aurora.store|cancel'));
 await click('Назад');await click('Мои');await click('Aurora Store');
 await page.reload();await home();await click('Избранное');await click('Aurora Store');
 await click('Убрать из избранного');await click('Назад');await click('Главная');
 await fill('org.telegram.messenger');await click('Telegram');await click('Получить через Terra Store');
 assert.deepEqual(await last(),['play','org.telegram.messenger','Google Play']);
 await click('Aurora Store');assert.equal((await last())[0],'aurora');
 await click('Назад');
 if(terraT){
  await fill('TerraT');await click(tiktok.name);
  const selected=()=>page.locator('[data-act=variant][aria-pressed=true]').getAttribute('data-val');
  assert.equal(await selected(),'Google Play');
  assert.equal(await page.locator('.summary').textContent(),terraT.summary);
  await click('GitHub');
  assert.equal(await selected(),'GitHub');
  assert.equal(await page.locator('[data-act=install]').count(),1);
  await shot('terrat');
  await click('Скачать');
  assert.deepEqual(await last(),['download',tiktok.id,'GitHub']);
  await page.evaluate(id=>window.terraEvent('progress',id+'|cancel'),tiktok.id);
  await page.evaluate(({id,code,signer})=>{
   window.terraEvent('installed',JSON.stringify({[id]:Math.max(1,code-1)}));
   window.terraEvent('signers',JSON.stringify({[id]:(signer[0]==='0'?'1':'0')+signer.slice(1)}));
  },terraT);
  assert.equal(await page.getByText('Установленная версия подписана другим ключом.',{exact:false}).count(),1);
  assert.equal(await page.locator('[data-act=install]').count(),0);
  await page.evaluate(({id,signer})=>window.terraEvent('signers',JSON.stringify({[id]:signer})),terraT);
  assert.equal(await page.getByRole('button',{name:'Обновить',exact:true}).count(),1);
  await page.evaluate(()=>{window.terraEvent('installed','{}');window.terraEvent('signers','{}');});
  await click('Назад');
 }
 await fill('Minecraft');await shot('search');
 await click('Искать в Google Play');assert.equal((await last())[0],'search');
 await click('Очистить');await click('Игры');await shot('games');await click('Источники');await shot('sources');
 const repoNames=Object.keys(data.sources).filter(n=>!['Google Play','GitHub','F-Droid','IzzyOnDroid','Guardian Project'].includes(n));
 assert.ok(repoNames.length>=10);
 assert.equal(await page.locator('.repo-row').count(),Object.keys(data.sources).length);
 for(const width of [320,360,392,455,650,760,902]){
  await page.setViewportSize({width,height:836});
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
 }
 await page.setViewportSize({width:392,height:836});
 const sourceSearch=page.locator('#repoQuery');
 await sourceSearch.fill('not a repository');
 assert.equal(await page.locator('.repo-row').count(),0);
 await sourceSearch.fill('futo');
 assert.equal(await page.locator('.repo-row').count(),1);
 await click('FUTO');
 assert.ok(await page.locator('.repo-link').isDisabled());
 await click('Главная');assert.equal(await page.locator('[data-key=source][data-val=FUTO]').count(),0);
 await click('Источники');await click('FUTO');
 for(const name of repoNames){
  await click('Открыть '+name);
  assert.equal(await page.evaluate(()=>results.length),data.sources[name]);
  assert.ok(await page.evaluate(n=>results.every(a=>preferred(a,state.source).source===n),name));
  if(name==='FUTO')await shot('futo');
  await click('Назад');
 }
 await click('Открыть Bitwarden');
 await page.locator('.entry .open').first().click();
 assert.equal(await page.locator('[data-act=variant][aria-pressed=true]').getAttribute('data-val'),'Bitwarden');
 await click('Скачать');
 assert.deepEqual(await last(),['download','com.x8bit.bitwarden','Bitwarden']);
 await page.evaluate(()=>window.terraEvent('progress','com.x8bit.bitwarden|cancel'));
 await click('Назад');await click('Назад');
 await click('Главная');await click('Источники');
 await click('Google Play');await click('Главная');await fill('org.telegram.messenger');assert.ok(await page.evaluate(()=>results.every(a=>a.variants.some(v=>v.source!==PLAY))));
 await click('Источники');await click('Google Play');await click('Обновить каталог');assert.equal((await last())[0],'refresh');
 await page.evaluate(()=>window.terraEvent('updated','same'));await click('Главная');
 await page.locator('.dots button').first().click();await click('Наблюдай за звёздами и спутниками');await click('Sky Map');await click('Назад');await click('Назад');
 await click('Все приложения');await click('Новые 10 000');
 assert.equal(await page.evaluate(()=>results.length),10000);
 assert.ok(await page.evaluate(()=>results.every(a=>a.newPick&&!a.picked)));
 await shot('discover');
 const tailPick=data.apps.filter(a=>a.newPick).at(-1);
 await fill(tailPick.id);
 assert.equal(await page.locator('.entry').first().getAttribute('data-id'),tailPick.id);
 await page.locator('.entry .open').first().click();await click('Получить через Terra Store');
 assert.deepEqual(await last(),['play',tailPick.id,'Google Play']);
 await click('Назад');await click('Очистить');
 await click('Выбор Terra');
 assert.equal(await page.evaluate(()=>results.length),10000);
 const lastPick=data.apps.filter(a=>a.picked).at(-1);
 await shot('picks');await fill(lastPick.id);
 assert.equal(await page.locator('.entry').first().getAttribute('data-id'),lastPick.id);
 await page.locator('.entry .open').first().click();await click('Получить через Terra Store');
 assert.deepEqual(await last(),['play',lastPick.id,'Google Play']);
 await click('Назад');await click('Очистить');
 await click('Безопасность');assert.ok(await page.locator('.entry').count()>0);
 await click('Мои');await click('Обновления');
 await page.evaluate(()=>{window.terraEvent('installed','{"com.aurora.store":1}');window.terraEvent('signers','{"com.aurora.store":"wrong"}');});
 assert.equal(await page.locator('.entry').count(),0);
 await page.evaluate(()=>window.terraEvent('signers','{}'));
 assert.equal(await page.locator('.entry').count(),0);
 assert.equal((await last())[0],'refresh');
 await page.evaluate(b=>{
  window.terraEvent('versions',JSON.stringify({'ru.terra.local':'1.5'}));
  window.terraEvent('installed',JSON.stringify({'ru.terra.local':b.code-1}));
  window.terraEvent('signers',JSON.stringify({'ru.terra.local':b.signer}));
  window.terraEvent('updated','same');
 },build);
 assert.equal(await page.locator('.entry').count(),1);
 await shot('updates');await click('TerraOne · Сборка патча');
 await click('Обновить');assert.deepEqual(await last(),['download','ru.terra.local','GitHub']);
 await page.evaluate(()=>window.terraEvent('progress','ru.terra.local|ready'));
 await click('Назад');
 await page.evaluate(b=>window.terraEvent('installed',JSON.stringify({'ru.terra.local':b.code})),build);
 assert.equal(await page.locator('.entry').count(),0);
 await click('Проверить обновления');await page.evaluate(()=>window.terraEvent('updated','new'));
 await page.waitForFunction(()=>document.querySelector('#toast').textContent==='Каталог обновлён');
 assert.equal(await page.evaluate(()=>state.lib),'Обновления');
 await click('Главная');await click('TerraEmu');
 await page.emulateMedia({colorScheme:'dark'});await shot('dark');
 assert.deepEqual(errors,[]);console.log('PASS GitHub, '+data.apps.length+' packages, '+repoNames.length+' new feeds, 2 × 10,000 picks, 7 widths, app details, saved favourites, Play, source filters, compatibility, download, updates, games, collections.');
 } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
