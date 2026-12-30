// SPDX-License-Identifier: GPL-3.0-or-later
'use strict';
const $=id=>document.getElementById(id);
const root=$('store'),dock=$('dock'),native=window.Terra;
const GH='GitHub', PLAY='Google Play',FD='F-Droid',IZ='IzzyOnDroid',GP='Guardian Project';
const all='Все',primary=[GH,PLAY,FD,IZ,GP],newList='Новые 10 000',firstList='Выбор Terra';
let names=[],extras=[],repoQuery='';
const enabled=()=>names.slice(1).filter(s=>!disabled.has(s));
const colors={[GH]:'#7250e9',[FD]:'#76b742',[IZ]:'#fe9948',[GP]:'#7556ed',[PLAY]:'#17b7a3'};
const paths={
 home:'M3 10 12 3l9 7v9a2 2 0 0 1-2 2h-4v-7H9v7H5a2 2 0 0 1-2-2Z',
 games:'M3 9Q4 5 8 6h8q4-1 5 3l1 7q0 5-4 3l-3-3H9l-3 3q-4 2-4-3ZM8 9v4m-2-2h4m5 1h.1m2.8-2h.1',
 library:'M4 4v16M9 4v16M14 5l2-1 5 15-2 1z',
 layers:'M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',
 heart:'M12 21S2 15 2 8a5.4 5.4 0 0 1 10-2.7A5.4 5.4 0 0 1 22 8c0 7-10 13-10 13Z',
 search:'M18 10.5A7.5 7.5 0 1 1 3 10.5a7.5 7.5 0 1 1 15 0ZM16 16l5.5 5.5',
 close:'M6 6l12 12M6 18 18 6',back:'M20 12H4M11 5l-7 7 7 7',arrow:'M3 12h17M13 5l7 7-7 7',
 next:'M9 5l7 7-7 7',download:'M12 3v12m-5-5 5 5 5-5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4',
 sparkle:'M10 3Q10 12 2 12q8 0 8 9 0-9 8-9-8 0-8-9ZM19 2v5m-2.5-2.5h5',
 refresh:'M21 5v6h-6M3 19v-6h6M21 11a9 9 0 0 0-16-5M3 13a9 9 0 0 0 16 5',
 checked:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM8 12l3 3 5-6',
 empty:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0Z',
 external:'M14 3h7v7m0-7L11 13M19 14v5a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h5',
 check:'M5 12l4 4L19 6',list:'M4 6h16M4 12h11M4 18h6',
 shield:'M12 2 4 5v6q0 7 8 11 8-4 8-11V5ZM8.5 12l2.5 2.5 5-6',
 box:'M12 2l9 5v10l-9 5-9-5V7ZM3 7l9 5 9-5M12 12v10',
 more:'M3 6h18M3 12h18M3 18h18'
};
function ico(name,n=22,fill=false){
 return '<svg aria-hidden="true" width="'+n+'" height="'+n+'" viewBox="0 0 24 24" fill="'+(fill?'currentColor':'none')+'" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[name]+'"/></svg>';
}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function btn(act,label,content,cls='',extra=''){
 return '<button class="'+cls+'" data-act="'+act+'" aria-label="'+esc(label)+'" '+extra+'>'+content+'</button>';
}
function read(k){try{return JSON.parse(localStorage.getItem('terra.'+k))||[];}catch(e){return [];}}
function persist(k,ids){try{localStorage.setItem('terra.'+k,JSON.stringify(ids));}catch(e){show('Сохранение недоступно');}}
const fav=new Set(read('fav')),disabled=new Set(read('off'));
let data,apps,byId,installed={},verified={},versions={},checking=false,results=[],shown=0,toastTimer,waitSearch;
const transfers=new Map(),historyViews=[];
const sdk=native?native.sdk():35,abis=native?native.abis().split(','):['arm64-v8a','armeabi-v7a'];
const directPlay=native&&native.play();
const heroes=[
 ['Космос<br>в кармане','Наблюдай за звёздами и спутниками','com.google.android.stardroid com.rtbishop.look4sat com.jacquesb.planetario_a com.vayunmathur.astronomy'],
 ['На своей<br>волне','Плееры, радио и подкасты','de.danoeh.antennapod org.akanework.gramophone org.videolan.vlc com.poupa.vinylmusicplayer com.github.libretube'],
 ['Игры<br>в дорогу','Стратегии, головоломки и приключения','com.shatteredpixel.shatteredpixeldungeon io.anuke.mindustry com.unciv.app org.supertuxkart.stk org.andstatus.game2048 com.bagaturchess'],
 ['Вселенная<br>Terra','Все приложения автора на GitHub','']
];
const curated='com.aurora.store org.breezyweather org.schabi.newpipe org.videolan.vlc de.danoeh.antennapod org.telegram.messenger org.fossify.gallery com.termux com.google.android.youtube org.wikipedia net.osmand.plus org.fdroid.fdroid org.kde.kdeconnect_tp com.discord com.whatsapp com.unciv.app org.mozilla.fennec_fdroid org.thoughtcrime.securesms com.nextcloud.client com.google.android.stardroid';
const tabs=[['home','Главная'],['games','Игры'],['library','Мои'],['layers','Источники']];
function initial(tab='home'){return {tab,view:'feed',source:all,hero:tab==='games'?2:3,lib:'Избранное',q:'',cat:'Все',order:0};}
let state=initial();
function show(s){
 clearTimeout(toastTimer);$('toast').hidden=false;$('toast').textContent=s;
 toastTimer=setTimeout(()=>{$('toast').hidden=true;},3900);
}
function command(action,arg='',src=''){
 if(native) {native.request(action,arg,src);return;}
 const item=byId.get(arg),variant=item&&item.variants.find(v=>v.source===src);
 if(action==='refresh'){location.reload();return;}
 if(action==='github') window.open('https://github.com/ermolajkinv-creator/cool-android-repo','_blank','noopener');
 else if(action==='search') window.open('https://play.google.com/store/search?c=apps&q='+encodeURIComponent(arg),'_blank','noopener');
 else if(variant&&variant.url.startsWith('https://'))window.open(variant.url,'_blank','noopener');
}
function number(n){return String(n).replace(/\B(?=(\d{3})+(?!\d))/g,' ');}
function size(bytes){return bytes>=1e9?(bytes/1e9).toFixed(2).replace('.',',')+' ГБ':bytes>=1e6?(bytes/1e6).toFixed(bytes<1e8?1:0).replace('.',',')+' МБ':Math.ceil(bytes/1000)+' КБ';}
function norm(s){return s.toLowerCase().replace(/ё/g,'е').replace(/[\s._-]+/g,'');}
const featuredGames=new Set(heroes[2][2].split(' '));
function game(a){return /game|puzzle|arcade|strategy|adventure|racing|^action$|roguelike/i.test(a.category)||featuredGames.has(a.id);}
function group(a){
 const c=a.category||'';
 if(game(a))return 'Игры';
 if(/music|multimedia|podcast|cast|media player|entertainment|audio|radio|video/i.test(c))return 'Медиа';
 if(/communic|social|email|messag|phone|sms/i.test(c))return 'Общение';
 if(/security|password|vpn|proxy|privacy/i.test(c))return 'Безопасность';
 if(/science|reading|book|educat|news|translation|language|dictionary/i.test(c))return 'Знания';
 if(/travel|weather|maps|navigation|transport/i.test(c))return 'Путешествия';
 if(/photo|camera|gallery|graphics|art\b/i.test(c))return 'Фото и графика';
 if(/business|productivity|development|office|note|task|writing|finance|calendar/i.test(c))return 'Работа';
 if(/sport|health|workout|fitness|medical/i.test(c))return 'Здоровье';
 return 'Утилиты';
}
function ranked(ids){return ids.split(' ').map(id=>byId.get(id)).filter(Boolean);}
function sources(a){return a.variants.filter(v=>!disabled.has(v.source));}
function allowed(v,src){return !disabled.has(v.source)&&(src===all||src===v.source);}
function compatible(v){
 return (!v.minSdk||sdk>=v.minSdk)&&(!v.maxSdk||sdk<=v.maxSdk)&&(!v.abi||v.abi.split(',').some(t=>abis.includes(t)))&&
 !(v.targetSdk&&((sdk>=35&&v.targetSdk<24)||(sdk===34&&v.targetSdk<23)));
}
function update(a,v){return installed[a.id]&&v.apk&&compatible(v)&&v.code>installed[a.id]&&verified[a.id]===v.signer;}
function preferred(a,src){
 const vs=a.variants.filter(v=>allowed(v,src));
 return vs.filter(v=>update(a,v)).sort((a,b)=>b.code-a.code)[0]||vs.find(compatible)||vs[0]||a.variants[0];
}
function mark(a){
 const letter=Array.from(a.name)[0]||'T',hue=Array.from(a.id).reduce((n,c)=>n+c.charCodeAt(0),0)%360;
 const local=a.id==='dev.terra.store.plus'?'logo.svg':window.icons[a.id];
 const image=local||a.icon,src=image&&(local||image.startsWith('https://'))?'<img loading="lazy" decoding="async" alt="" src="'+esc(image)+'">':'';
 return '<div class="mark" style="--art:linear-gradient(145deg,hsl('+hue+',65%,62%),hsl('+((hue+38)%360)+',58%,38%))">'+esc(letter.toUpperCase())+src+'</div>';
}
document.addEventListener('load',e=>{if(e.target.tagName==='IMG')e.target.classList.add('loaded');},true);
function plural(n){
 const d=n%10,h=n%100;
 return h>=11&&h<=14?'приложений':d===1?'приложение':d>=2&&d<=4?'приложения':'приложений';
}
function configureSources(){
 const feeds=Object.keys(data.sources).filter(k=>data.sources[k]>0);
 extras=feeds.filter(k=>!primary.includes(k)).sort(byName);
 names=[all,...primary.filter(k=>feeds.includes(k)),...extras];
 for(const key of disabled)if(!feeds.includes(key))disabled.delete(key);
 if(!enabled().length)disabled.clear();
 if(!names.includes(state.source)||disabled.has(state.source))state.source=all;
 extras.forEach((s,i)=>{colors[s]='hsl('+((i*137+178)%360)+',58%,44%)';});
}
function bullet(s){return '<span class="bullet" style="--dot:'+colors[s]+'"></span>';}
function label(a,v){
 if(transfers.has(a.id))return transfers.get(a.id);
 if(update(a,v))return 'Обновить';
 if(installed[a.id])return a.id==='dev.terra.store.plus'?'Подробнее':'Открыть';
 return !compatible(v)?'Подробнее':v.apk?'Скачать':'В Play';
}
function row(a){
 const v=preferred(a,state.source);
 const extra=update(a,v)?' · '+(versions[a.id]||'#'+installed[a.id])+' → '+v.version:
   v.source===GH?' · '+v.version+' · '+size(v.bytes):v.bytes?' · '+size(v.bytes):' · '+a.group;
 return '<div class="entry" data-id="'+esc(a.id)+'">'+btn('detail',a.name,mark(a)+'<div class="meta"><b>'+esc(a.name)+'</b><small>'+esc(v.source+extra)+'</small></div>','open')+
 btn('get',label(a,v)+' '+a.name,esc(label(a,v)),'acquire')+'</div>';
}
function drawDock(){
 dock.hidden=state.view==='detail';
 dock.innerHTML=tabs.map(([key,title])=>btn('tab',title,'<span>'+ico(key)+'</span>'+title,'dockitem'+(state.tab===key?' sel':''),'data-key="'+key+'"')).join('');
}
function section(title,link=''){
 return '<div class="between section"><h2>'+esc(title)+'</h2>'+link+'</div>';
}
function head(title,back=false,right=''){
 const lhs=back?btn('back','Назад',ico('back'),'square'):(state.tab==='home'?'<img class="brand" src="logo.svg" alt="">':'');
 return '<header class="head"><div class="flex">'+lhs+'<h1>'+esc(title)+'</h1></div>'+right+'</header>';
}
function favButton(a){return btn('fav',fav.has(a.id)?'Убрать из избранного':'В избранное',ico('heart',22,fav.has(a.id)),fav.has(a.id)?'square on':'square');}
function searchbar(){
 return '<div class="field">'+ico('search',21)+'<input autocomplete="off" type="search" autocapitalize="off" spellcheck="false" maxlength="160" id="query" aria-label="Поиск" placeholder="Поиск приложений и игр" value="'+esc(state.q)+'">'+
 (state.q?btn('clear','Очистить',ico('close',20),'square'):btn('sort','Сортировка',ico('list',21),'square'))+'</div>';
}
function rail(items,key,current){
 return '<div class="rail">'+items.map(n=>btn('filter',n,(colors[n]?bullet(n):'')+esc(n),'pill'+(current===n?' sel':''),'data-key="'+key+'" data-val="'+esc(n)+'" aria-pressed="'+(current===n)+'"')).join('')+'</div>';
}
function promo(){
 const h=heroes[state.hero];
 const personal=state.hero===3;
 const tiles=personal?'<span class="tiles">'+ranked(h[2]).slice(0,3).map(mark).join('')+'</span>':'';
 return btn('collection',h[1],'<span class="kicker">'+ico('sparkle',15)+(personal?'GitHub':'Подборка')+'</span><h2>'+h[0]+'</h2><span class="cta">Смотреть '+ico('arrow',15)+'</span>'+tiles,'hero alt'+state.hero)+
 (state.tab==='games'?'':'<div class="dots">'+heroes.map((h,i)=>i===3&&(disabled.has(GH)||!h[2])?'':btn('slide',h[1],'',state.hero===i?'sel':'','data-val="'+i+'"')).join('')+'</div>');
}
function empty(icon,title,note){return '<div class="empty">'+ico(icon,34)+'<b>'+esc(title)+'</b><p>'+esc(note)+'</p></div>';}
const orderLabels=['Рекомендуем','А — Я','По дате обновления','Сначала лёгкие'];
const byName=new Intl.Collator('ru').compare;
function select(){
 if(state.view==='collection')return ranked(heroes[state.hero][2]).filter(a=>sources(a).length);
 let list=(disabled.size===0&&state.source===all)?apps.slice():apps.filter(a=>a.variants.some(v=>allowed(v,state.source)));
 if(state.tab==='games')list=list.filter(a=>a.group==='Игры');
 if(state.tab==='library'){
  if(state.lib==='Избранное')list=list.filter(a=>fav.has(a.id));
  if(state.lib==='На устройстве')list=list.filter(a=>installed[a.id]);
  if(state.lib==='Обновления')list=list.filter(a=>sources(a).some(v=>update(a,v)));
  if(state.lib==='Загрузки')list=list.filter(a=>transfers.has(a.id)||readDownloads.has(a.id));
 }
 if(state.cat===firstList||state.cat===newList){
  const field=state.cat===newList?'newPick':'picked';
  list=list.filter(a=>a[field]&&a.variants.some(v=>v.source===PLAY&&allowed(v,state.source)));
 }
 else if(state.cat!==all)list=list.filter(a=>a.group===state.cat);
 const raw=state.q.trim().toLowerCase(),q=norm(raw);
 if(raw&&!q)return [];
 if(q){
  const rank=a=>a.n===q||a.id.toLowerCase()===raw?0:a.n.startsWith(q)?1:a.n.includes(q)?2:a.pkg.includes(q)?3:4;
  list=list.filter(a=>a.n.includes(q)||a.pkg.includes(q)||a.variants.some(v=>allowed(v,state.source)&&v.authorKey.includes(q))).sort((a,b)=>rank(a)-rank(b));
 }
 if(state.order===1)list.sort((a,b)=>byName(a.name,b.name));
 if(state.order===2)list.sort((a,b)=>(b.fresh||0)-(a.fresh||0));
 if(state.order===3)list.sort((a,b)=>(a.weight||Infinity)-(b.weight||Infinity));
 return list;
}
const readDownloads=new Set(read('downloads'));
function renderRows(n=24){
 const block=$('entries');
 if(!block)return;
 let next=Math.min(results.length,shown+n);
 block.insertAdjacentHTML('beforeend',results.slice(shown,next).map(row).join(''));
 shown=next;
 $('more').hidden=shown>=results.length;
}
function listing(n){
 results=select();shown=0;
 let title='',right='';
 if(state.view==='collection')title='В подборке';
 else if(state.tab==='library')title=state.lib;
 else if(state.q)title='Найдено · '+number(results.length);
 else if(state.view==='browse') title=number(results.length)+' '+plural(results.length);
 else title=state.order?orderLabels[state.order]:state.source===all?'Рекомендуем':state.source;
 if(state.view==='feed'&&!state.q&&state.tab!=='library')right=btn('browse','Все приложения','Все'+ico('next',16),'link');
 if(state.view==='browse')right=btn('sort','Сортировка',ico('list',22),'square');
 let out=section(title,right);
 if(state.tab==='library'&&state.lib==='Обновления'){
  out+='<p class="note">'+(checking?'Проверяем подписанный каталог…':'Обновления из GitHub и открытых репозиториев. Показываем только совместимые версии с той же подписью.')+'</p>'+
   btn('rescan','Проверить обновления',ico('refresh',18)+(checking?'Проверяем…':'Проверить обновления'),'btn light',checking?'disabled':'');
 }
 if(state.q&&!disabled.has(PLAY)&&(state.source===all||state.source===PLAY)&&state.tab!=='library')out+=btn('online','Искать в Google Play',ico('search',18)+'Искать в Google Play','btn light');
 if(!results.length&&!(checking&&state.tab==='library'&&state.lib==='Обновления')){
  const favorite=state.tab==='library'&&state.lib==='Избранное';
  out+=empty(favorite?'heart':'search',favorite?'Пока пусто':state.lib==='Обновления'&&state.tab==='library'?'Обновлений не найдено':'Здесь пока пусто',
  favorite?'Открой карточку и нажми на сердце.':state.q?'Попробуй другое название или идентификатор пакета.':state.tab==='library'?'Здесь появятся приложения из доступных источников.':'Попробуй другой фильтр.');
 }
 $('listing').innerHTML=out+'<div class="grid" id="entries"></div>'+btn('more','Показать ещё','Показать ещё','btn light','id="more"');
 renderRows(n||24);
}
function searchArea(n){
 const isLib=state.tab==='library';
 if(state.hero===3 && (disabled.has(GH)||!heroes[3][2]))state.hero=0;
 const browse=state.view==='browse';
 const showPicks=!disabled.has(PLAY)&&(state.source===all||state.source===PLAY);
 if(!showPicks&&(state.cat===firstList||state.cat===newList))state.cat=all;
 $('body').innerHTML=(!isLib&&!browse&&!state.q?'<div id="promo">'+promo()+'</div>':'')+
 (isLib?rail(['Избранное','На устройстве','Обновления','Загрузки'],'lib',state.lib):rail(names.filter(x=>!disabled.has(x)),'source',state.source))+
 (browse?rail([all,...(showPicks?[newList,firstList]:[]),'Игры','Общение','Медиа','Работа','Путешествия','Знания','Безопасность','Утилиты','Здоровье','Фото и графика'],'cat',state.cat):'')+
 (state.order?'<p class="sub">'+esc(orderLabels[state.order])+'</p>':'')+'<section id="listing"></section>';
 listing(n);
}
function home(n){
 let browse=state.view==='browse',lib=state.tab==='library';
 let title=browse?(state.source===all?'Каталог':state.source):lib?'Мои приложения':state.tab==='games'?'Игры':'Terra Store Plus';
 root.innerHTML=head(title,browse,lib?btn('rescan','Обновить список',ico('refresh'),'square'):
  '<div class="flex">'+btn('bookmarks','Избранное',ico('heart'),'square plain')+btn('downloads','Загрузки',ico('download',21),'square')+'</div>')+
  searchbar()+'<div id="body"></div>';
 searchArea(n);
}
function fact(k,v,cls=''){
 return v?'<div class="fact '+cls+'"><span>'+esc(k)+'</span><b>'+esc(v)+'</b></div>':'';
}
function detail(){
 const a=byId.get(state.id),v=a.variants.find(x=>x.source===state.variant)||preferred(a,state.source);
 const conflict=installed[a.id]&&v.signer&&v.signer!==verified[a.id];
 let control='';
 if(transfers.has(a.id)){
  control=btn('cancel','Отменить загрузку',ico('close',18)+esc(transfers.get(a.id))+' · Отменить','btn light');
 }else if(!compatible(v)){
  control='<p class="note">Эта сборка не подходит для твоей версии Android или процессора. Проверь другие источники.</p>';
 }else if(conflict){
  control='<p class="note">'+(verified[a.id]?'Установленная версия подписана другим ключом. Выбери источник с совпадающей подписью, чтобы сохранить данные.':'Не удалось проверить подпись установленной версии. Обновление недоступно.')+'</p>';
 }else if(a.id==='dev.terra.store.plus'&&installed[a.id]&&!update(a,v)){
  control='<p class="note">Установлена актуальная версия Terra Store Plus.</p>';
 }else if(installed[a.id]&&!update(a,v)){
  control=btn('launch','Открыть приложение','Открыть приложение','btn');
 }else if(v.apk){
  const title=readDownloads.has(a.id)&&!installed[a.id]?'Установить':update(a,v)?'Обновить':'Скачать';
  control=btn('install',title,ico('download',20)+title+' · '+size(v.bytes),'btn');
 }else if(directPlay){
  control=btn('play','Получить через Terra Store',ico('download',20)+'Получить через Terra Store','btn');
 }
 const alt=v.apk?btn('website','Страница источника',ico('external',18)+'Страница источника','btn outline'):
  '<div class="tools">'+btn('market','Google Play',ico('external')+'Google Play','btn light')+btn('aurora','Aurora Store',ico('external')+'Aurora Store','btn light')+'</div>';
 if(v.source===GH&&installed[a.id]){
  const current=versions[a.id]||'#'+installed[a.id];
  control='<div class="builds">'+ico('box',17)+'<span>Установлена '+esc(current)+(update(a,v)?' → '+esc(v.version):'')+'</span></div>'+control;
 }
 if(a.id==='dev.wintr.suite.rustschool' && v.source===GH && (!installed[a.id]||installed[a.id]<37)){
  const tools=ranked('ru.terra.local dev.wintr.patcher.v2').filter(t=>sources(t).length);
  control+=tools.length?section('Обновление до 1.32.0')+'<div class="grid">'+tools.map(row).join('')+'</div>':'';
 }
 const explain=v.apk?'Сверяем SHA-256, имя пакета, версию и сертификат. Установку подтверждаешь в Android.':directPlay?'Прямая загрузка доступна для поддерживаемых бесплатных приложений через библиотеку Aurora. Для покупок и остальных версий открой Google Play.':'Открой приложение в Google Play или установленном Aurora Store.';
 const when=v.updated?new Date(v.updated).toLocaleDateString('ru-RU'):'';

 root.innerHTML=head('Приложение',true,favButton(a))+
 '<div class="details">'+mark(a)+'<div><h1>'+esc(a.name)+'</h1><p>'+esc(v.author||a.group)+'</p></div></div>'+
 '<div class="tag">'+bullet(v.source)+esc(v.source)+'</div><div class="tag">'+esc(a.group)+'</div>'+
 (a.summary?'<p class="note summary">'+esc(a.summary)+'</p>':'')+control+alt+
 '<p class="note">'+explain+'</p>'+section('Источники')+
 '<div class="box">'+sources(a).map(opt=>btn('variant',opt.source,
 '<span class="square">'+bullet(opt.source)+'</span><div class="meta"><b>'+esc(opt.source)+'</b><small>'+esc(opt.apk?opt.version+' · '+size(opt.bytes):'Выбор версии в Google Play')+'</small></div>'+ico(opt===v?'checked':'empty'),
 'choice','data-val="'+esc(opt.source)+'" aria-pressed="'+(opt===v)+'"')).join('')+'</div>'+
 section('О приложении')+'<div class="box facts">'+fact('Пакет',a.id)+fact('Версия',v.version)+fact('Код версии',v.code)+fact('Обновлено',when)+fact('Минимальный API',v.minSdk)+fact('Процессор',v.abi)+fact('Лицензия',v.license)+fact('SHA-256 файла',v.sha256,'code')+fact('Сертификат APK',v.signer,'code')+'</div>';
}
function sourceRow(s){
 const on=!disabled.has(s),n=data.sources[s],key=esc(s),count=number(n)+' '+plural(n);
 return '<div class="repo-row'+(on?'':' off')+'">'+
  btn('directory','Открыть '+s,
   '<span class="repo-logo" style="--repo:'+colors[s]+'">'+esc(Array.from(s)[0])+'</span>'+
   '<span class="meta"><b>'+key+'</b><small>'+count+'</small></span>'+ico('next',17),
   'repo-link','data-val="'+key+'"'+(on?'':' disabled'))+
  btn('toggle',s,'<span class="switch"></span>','repo-toggle',
   'data-val="'+key+'" aria-pressed="'+on+'"')+'</div>';
}
function renderSources(){
 const query=repoQuery.trim().toLowerCase();
 const sectionRows=(title,keys)=>{
  const filtered=keys.filter(s=>s.toLowerCase().includes(query));
  return filtered.length?section(title)+'<div class="box repo-grid">'+filtered.map(sourceRow).join('')+'</div>':'';
 };
 $('enabledCount').textContent=enabled().length+' из '+(names.length-1);
 $('sourceRows').innerHTML=sectionRows('Основные',primary.filter(s=>names.includes(s)))+
  sectionRows('Другие репозитории',extras)||empty('search','Источник не найден','Проверь название репозитория.');
}
function repos(){
 root.innerHTML=head('Источники',false,'<span id="enabledCount" class="repo-total"></span>')+
 '<div class="box catalog-info"><h2>'+number(apps.length)+' '+plural(apps.length)+'</h2>'+
 '<p class="note">Подписанный каталог от '+new Date(data.revision*1000).toLocaleDateString('ru-RU')+'</p>'+
 btn('refresh','Обновить каталог',ico('refresh',20)+(checking?'Проверяем…':'Обновить каталог'),'btn',checking?'disabled':'')+'</div>'+
 '<label class="field repo-search">'+ico('search',20)+'<input id="repoQuery" aria-label="Найти источник" type="search" autocomplete="off" placeholder="Найти источник" value="'+esc(repoQuery)+'"></label>'+
 '<div id="sourceRows"></div>'+
 '<p class="note">Поиск по каталогу работает без интернета. Значки могут загружаться с серверов источников. Список установленных приложений остаётся на устройстве.</p>'+
 btn('github','Исходный код на GitHub',ico('external',18)+'Репозиторий на GitHub','btn outline')+
 '<p class="note">Terra Store Plus 1.3.0 · GPLv3+<br>Данные Google Play — abhijitdalal@26, Buthayna AlMulla и Andrii Zhukovskyi, CC BY 4.0. Состав и названия адаптированы. Источники и лицензия в разделе catalog/PLAY.md на GitHub.<br>Независимый клиент. Доступность приложений в Google Play зависит от страны и устройства.</p>';
 renderSources();
}
function render(y=0,n=24){
 clearTimeout(waitSearch);drawDock();
 if(state.view==='detail')detail();
 else if(state.view==='collection'){
  root.innerHTML=head('Подборка',true)+promo()+'<p class="note">'+heroes[state.hero][1]+'</p><section id="listing"></section>';
  listing();
 }else if(state.tab==='layers')repos();else home(n);
 for(const rail of document.querySelectorAll('.rail')){
  const active=rail.querySelector('.sel');
  if(active)rail.scrollLeft=Math.max(0,active.offsetLeft-rail.offsetLeft-54);
 }
 window.scrollTo(0,y);
}
function visit(changes){
 historyViews.push({state:Object.assign({},state),scroll:scrollY,n:shown});
 Object.assign(state,changes);
 render();
}
window.goBack=function(){
 if(historyViews.length){
  const last=historyViews.pop();state=last.state;render(last.scroll,last.n);return true;
 }
 if(state.q){state.q='';render();return true;}
 if(state.tab!=='home'||state.source!==all||state.order){state=initial();render();return true;}
 if(scrollY>10){scrollTo(0,0);return true;}
 return false;
};
function slide(i){
 state.hero=(i+heroes.length)%heroes.length;
 if(state.hero===3&&(disabled.has(GH)||!heroes[3][2]))state.hero=i<0?2:0;
 if($('promo'))$('promo').innerHTML=promo();else render();
}
let startX=0,startY=0;
root.addEventListener('touchstart',evt=>{
 startX=evt.touches[0].clientX;startY=evt.touches[0].clientY;
},{passive:true});
root.addEventListener('touchend',evt=>{
 if(!evt.target.closest('.hero')||state.tab==='games')return;
 const delta=evt.changedTouches[0].clientX-startX;
 if(Math.abs(delta)>50&&Math.abs(evt.changedTouches[0].clientY-startY)<40)slide(state.hero+(delta<0?1:-1));
},{passive:true});
function choose(id){
 const a=byId.get(id);
 if(a)visit({view:'detail',id,variant:preferred(a,state.source).source});
}
function setTransfer(id,statusText){
 if(statusText)transfers.set(id,statusText);else transfers.delete(id);
 if(state.view==='detail'&&state.id===id)detail();
 else {
  const block=document.querySelector('[data-id="'+id+'"] .acquire');
  const a=byId.get(id);
  if(block&&a)block.textContent=window.actionLabel(a);
 }
}
window.actionLabel=a=>label(a,preferred(a,state.source));
function checkUpdates(){
 if(checking)return;
 checking=true;
 if(state.tab==='layers')repos();
 else if(state.lib==='Обновления')listing();
 command('scan');
 command('refresh');
}
function dispatch(b){
 const act=b.dataset.act,k=b.dataset.key,v=b.dataset.val;
 const row=b.closest('[data-id]'),id=row?row.dataset.id:state.id;
 const a=byId.get(id),src=state.variant;
 switch(act){
 case 'directory':
  if(enabled().includes(v))visit(Object.assign(initial(),{view:'browse',source:v}));
  break;
 case 'tab':repoQuery='';state=initial(k);historyViews.length=0;render();break;
 case 'bookmarks':case 'downloads':visit(Object.assign(initial('library'),{lib:act==='bookmarks'?'Избранное':'Загрузки'}));break;
 case 'back':goBack();break;
 case 'filter':state[k]=v;render();
  if(k==='lib'&&v==='Обновления')checkUpdates();
  break;
 case 'sort':state.order=(state.order+1)%orderLabels.length;show(orderLabels[state.order]);render();break;
 case 'slide':slide(Number(v));break;
 case 'collection': if(state.view!=='collection')visit({view:'collection',source:all});else $('listing').scrollIntoView();break;
 case 'browse':visit({view:'browse',q:'',cat:all});break;
 case 'online':if(state.q.trim())command('search',state.q.trim());break;
 case 'clear':state.q='';render();$('query').focus();break;
 case 'more':renderRows(48);break;
 case 'detail':choose(id);break;
 case 'get':{
  const selected=preferred(a,state.source);
  if(id!=='dev.terra.store.plus'&&!transfers.has(id)&&installed[id]&&!update(a,selected))command('open',id);
  else choose(id);
  break;
 }
 case 'variant':state.variant=v;detail();break;
 case 'fav':
  if(fav.has(id)){fav.delete(id);show('Удалено из избранного');}
  else {fav.add(id);show('Добавлено в избранное');}
  persist('fav',Array.from(fav));detail();break;
 case 'install':if(!transfers.has(id)){if(native)setTransfer(id,'Запрос…');command('download',id,src);} break;
 case 'cancel':command('cancel',id);break;
 case 'launch':command('open',id);break;
 case 'play':case 'market':case 'aurora':case 'website':command(act,id,src);break;
 case 'github':command('github');break;
 case 'refresh':case 'rescan':checkUpdates();break;
 case 'toggle':
  if(disabled.has(v))disabled.delete(v);
  else if(enabled().length>1)disabled.add(v);
  else {show('Оставь хотя бы один источник');break;}
  persist('off',Array.from(disabled));renderSources();break;
 }
}
document.addEventListener('click',e=>{const b=e.target.closest('button[data-act]');if(b&&!b.disabled)dispatch(b);});
root.addEventListener('input',e=>{
 if(e.target.id==='repoQuery'){repoQuery=e.target.value;renderSources();return;}
 if(e.target.id!=='query')return;
 state.q=e.target.value;
 const button=e.target.nextElementSibling;
 const act=state.q?'clear':'sort';
 if(button.dataset.act!==act){
  button.dataset.act=act;button.setAttribute('aria-label',state.q?'Очистить':'Сортировка');button.innerHTML=ico(state.q?'close':'list',20);
 }
 clearTimeout(waitSearch);
 waitSearch=setTimeout(()=>{if($('body')){searchArea();scrollTo(0,0);}},130);
});
document.addEventListener('keydown',e=>{
 if(e.key==='Escape')goBack();
 if(e.key==='Enter'&&e.target.id==='query')e.target.blur();
});
let pendingScroll=false;
window.addEventListener('scroll',()=>{
 if(!pendingScroll&&$('entries')&&window.innerHeight+scrollY>document.documentElement.scrollHeight-380&&shown<results.length){
  pendingScroll=true;requestAnimationFrame(()=>{pendingScroll=false;renderRows(24);});
 }
},{passive:true});
window.terraEvent=function(name,value){
 if(name==='versions'){versions=JSON.parse(value);return;}
 if(name==='installed'||name==='signers'){
  if(name==='installed')installed=JSON.parse(value);else verified=JSON.parse(value);
  if(!apps||document.activeElement===$('query'))return;
  if(state.view==='detail')detail();else if(state.tab==='library')render(scrollY,shown);
  else document.querySelectorAll('.entry').forEach(el=>{
   const a=byId.get(el.dataset.id);if(a)el.querySelector('.acquire').textContent=window.actionLabel(a);
  });
 }
 if(name==='updated'){
  checking=false;
  if(value==='new'){init(true);return;}
  show(({same:'У тебя актуальный каталог',offline:'Не удалось скачать каталог. Сохранена текущая версия.',signature:'Подпись каталога не совпала. Обновление отклонено.'})[value]);
  if(state.tab==='layers')repos();
  else if(state.tab==='library'&&state.view!=='detail')render(scrollY,shown);
 }
 if(name==='progress'){
  const [id,status]=value.split('|');
  if(/^\d+$/.test(status)){setTransfer(id,status+'%');return;}
  if(status==='verify'){setTransfer(id,'Проверка…');return;}
  if(status==='ready'){readDownloads.add(id);persist('downloads',Array.from(readDownloads));}
  setTransfer(id,'');
  show(({retry:'Загрузка прервалась. Нажми «Скачать» ещё раз, чтобы продолжить.',current:'Уже установлена эта или более новая версия.',ready:'APK проверен. Подтверди установку в Android.',cancel:'Загрузка отменена',unsafe:'Проверка APK не пройдена. Установка заблокирована.',different:'Установленная версия подписана другим ключом. Проверь источник.',space:'Недостаточно места для загрузки',error:'Ошибка загрузки. Проверь подключение или обнови каталог.'})[status]||'Попробуй ещё раз');
  if(state.tab==='library'&&state.view!=='detail')render(scrollY,shown);
 }
};
async function init(refreshed=false){
 try{
  const response=await fetch('/catalog',{cache:'no-store'});
  if(!response.ok)throw Error('catalog');
  data=await response.json();
  if(data.schema!==1||!data.apps.length)throw Error('schema');
  if(native) {versions=native.versions?JSON.parse(native.versions()):{};installed=JSON.parse(native.installed());verified=JSON.parse(native.signers());}
  configureSources();
  byId=new Map();
  data.apps.forEach(a=>{
   byId.set(a.id,a);a.n=norm(a.name);a.pkg=norm(a.id);a.group=group(a);
   a.variants.forEach(v=>v.authorKey=norm(v.author||''));
   a.fresh=Math.max(...a.variants.map(v=>v.updated||0));a.weight=Math.min(...a.variants.map(v=>v.bytes||Infinity));
  });
  const github=data.apps.filter(a=>a.variants.some(v=>v.source===GH));
  const order='dev.wintr.suite.rustschool dev.terra.emu games.afterbell.sudo dev.wintr.suite.rustschool.window com.localmind.chat.gpu dev.rustfish.chess ru.terra.local dev.wintr.patcher.v2'.split(' ');
  const rank=a=>order.includes(a.id)?order.indexOf(a.id):999;
  github.sort((a,b)=>rank(a)-rank(b)||byName(a.name,b.name));
  heroes[3][2]=github.map(a=>a.id).join(' ');
  const featured=Array.from(new Set(github.slice(0,3).concat(ranked(curated+' '+heroes[2][2]),github.slice(3))));
  const top=new Set(featured.map(a=>a.id));
  const rest=data.apps.filter(a=>!top.has(a.id));
  const play=rest.filter(a=>a.variants[0].source===PLAY);
  const fd=rest.filter(a=>a.variants[0].source!==PLAY).sort((a,b)=>b.fresh-a.fresh);
  apps=featured;
  for(let i=0;i<Math.max(play.length,fd.length);i++){
   if(play[i])apps.push(play[i]);if(fd[i])apps.push(fd[i]);
  }
  if(state.view==='detail'&&!byId.has(state.id))state=initial();
  render();
  if(refreshed)show('Каталог обновлён');
 }catch(e){
  root.innerHTML='<div class="splash"><img src="logo.svg" alt=""><h2>Каталог недоступен</h2><button class="btn" id="retry">Повторить</button></div>';
  $('retry').onclick=()=>location.reload();
  console.error(e);
 }
}
init();
