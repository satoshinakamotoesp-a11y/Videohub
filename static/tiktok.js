(function(){
var L={ar:'ربط حساب TikTok (تسجيل الدخول)',es:'Conectar TikTok',fr:'Connecter TikTok',en:'Connect TikTok'};
var N={ar:'دخل Client key و Client secret أولاً ثم اضغط',es:'Introduce primero Client key y Client secret',fr:'Saisissez d\'abord Client key et Client secret',en:'Enter Client key and Client secret first'};
function ga(){try{return JSON.parse(localStorage.getItem('acc')||'{}')}catch(e){return{}}}
function lg(){return document.documentElement.lang}
var SC='',CFG=fetch('/api/tiktok/config').then(function(r){return r.json()}).then(function(j){SC=j.client_key||'';addBtn()}).catch(function(){});
function connect(card){
 var a=ga(),t=a.tiktok||{};
 card.querySelectorAll('input[data-p="tiktok"]').forEach(function(i){var v=i.value.trim();if(v)t[i.dataset.f]=v});
 if(SC)t.client_key=SC;
 a.tiktok=t;try{localStorage.setItem('acc',JSON.stringify(a))}catch(e){}
 if(!SC&&(!t.client_key||!t.client_secret)){alert(N[lg()]||N.en);return}
 var st=Math.random().toString(36).slice(2)+Date.now().toString(36);
 try{localStorage.setItem('tts',st)}catch(e){}
 location.href='https://www.tiktok.com/v2/auth/authorize/?client_key='+encodeURIComponent(t.client_key)+'&scope='+encodeURIComponent('user.info.basic,video.upload')+'&response_type=code&redirect_uri='+encodeURIComponent(location.origin+'/tiktok/callback')+'&state='+st}
function addBtn(){var c=document.querySelector('#accs .acc.tiktok');if(!c)return;
 if(SC){var dd=c.querySelector('details');if(dd)dd.style.display='none'}
 var a=c.querySelector('.ttlogin');var txt=L[lg()]||L.en;
 if(a){if(a.textContent!==txt)a.textContent=txt;return}
 a=document.createElement('button');a.type='button';a.className='btn full ttlogin';a.style.marginTop='12px';a.textContent=txt;
 a.onclick=function(){connect(c)};
 var d=c.querySelector('details');if(d)d.after(a);else{var h=c.querySelector('.hd');if(h)h.after(a)}}

var B={ar:['نسخ الحسابات (نسخة احتياطية)','لصق الحسابات (استرجاع)','تنسخو ✔ الصقو فـ مكان آمن','الصق الكود هنا','تسترجعو ✔','كود غير صحيح'],
es:['Copiar cuentas (copia de seguridad)','Pegar cuentas (restaurar)','Copiado ✔ guárdalo en un lugar seguro','Pega el código aquí','Restaurado ✔','Código no válido'],
fr:['Copier les comptes (sauvegarde)','Coller les comptes (restaurer)','Copié ✔ gardez-le en lieu sûr','Collez le code ici','Restauré ✔','Code invalide'],
en:['Copy accounts (backup)','Paste accounts (restore)','Copied ✔ keep it somewhere safe','Paste the code here','Restored ✔','Invalid code']};
function tx(i){return (B[lg()]||B.en)[i]}
function addBk(){var t=document.querySelector('#t-acc .card');if(!t)return;
 var w=document.getElementById('bk');
 if(w){var b=w.querySelectorAll('button');if(b[0].textContent!==tx(0))b[0].textContent=tx(0);if(b[1].textContent!==tx(1))b[1].textContent=tx(1);return}
 w=document.createElement('div');w.id='bk';w.style.cssText='display:flex;gap:8px;margin:0 0 14px;flex-wrap:wrap';
 var c=document.createElement('button');c.className='btn ghost';c.style.flex='1 1 45%';c.textContent=tx(0);
 c.onclick=async function(){var code=btoa(unescape(encodeURIComponent(JSON.stringify(ga()))));
  try{await navigator.clipboard.writeText(code)}catch(e){prompt('',code)}
  var d=document.createElement('div');d.className='toast';d.textContent=tx(2);document.body.appendChild(d);setTimeout(function(){d.remove()},3000)};
 var r=document.createElement('button');r.className='btn ghost';r.style.flex='1 1 45%';r.textContent=tx(1);
 r.onclick=function(){var v=prompt(tx(3));if(!v)return;
  try{var o=JSON.parse(decodeURIComponent(escape(atob(v.trim()))));localStorage.setItem('acc',JSON.stringify(o));alert(tx(4));location.reload()}catch(e){alert(tx(5))}};
 w.appendChild(c);w.appendChild(r);t.after(w)}
new MutationObserver(function(){addBtn();addBk()}).observe(document.body,{childList:true,subtree:true});
try{var W={ar:['شارك: حالة WhatsApp، Instagram، YouTube، Threads…','اضغط ← اختار التطبيق: WhatsApp ("حالتي")، Instagram (Reels)، YouTube (Short)، Threads… ← نشر.'],
es:['Compartir: estado de WhatsApp, Instagram, YouTube, Threads…','Pulsa → elige la app: WhatsApp ("Mi estado"), Instagram (Reels), YouTube (Short), Threads… → publicar.'],
fr:['Partager : statut WhatsApp, Instagram, YouTube, Threads…','Appuyez → choisissez l\'app : WhatsApp ("Mon statut"), Instagram (Reels), YouTube (Short), Threads… → publier.'],
en:['Share: WhatsApp Status, Instagram, YouTube, Threads…','Tap → pick the app: WhatsApp ("My status"), Instagram (Reels), YouTube (Short), Threads… → post.']};
for(var k in W){if(T[k]){T[k].wa_share=W[k][0];T[k].wa_note=W[k][1]}}
var sty=document.createElement('style');sty.textContent='.pl.whatsapp_business,.pl.youtube,.pl.threads{display:none!important}';document.head.appendChild(sty);
applyLang()}catch(e){}
var of=window.fetch;
async function ttRefresh(){try{await CFG;var a=ga(),t=a.tiktok||{};
 if(!(t.refresh_token&&(SC||(t.client_key&&t.client_secret))&&t.expires_at&&t.expires_at-Date.now()<3600000))return;
 var r=await of('/api/tiktok/refresh',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({client_key:t.client_key||SC,client_secret:t.client_secret||'',refresh_token:t.refresh_token})});
 var j=await r.json();
 if(j.access_token){t.access_token=j.access_token;t.refresh_token=j.refresh_token||t.refresh_token;t.expires_at=Date.now()+(j.expires_in||86400)*1000;a.tiktok=t;localStorage.setItem('acc',JSON.stringify(a))}}catch(e){}}
ttRefresh();
var VF=null,VS='';
try{var vid=document.getElementById('vid');
 new MutationObserver(function(){var src=vid.getAttribute('src')||'';if(!src||src===VS)return;VS=src;VF=null;
  of(src).then(function(r){return r.blob()}).then(function(b){VF=new File([b],'video.mp4',{type:'video/mp4'})}).catch(function(){})}).observe(vid,{attributes:true,attributeFilter:['src']});
 document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('#pubgo');if(!b||b.disabled||!VF)return;
  try{if(navigator.canShare&&navigator.canShare({files:[VF]})){var c=document.getElementById('cap');navigator.share({files:[VF],text:c?c.value:''}).catch(function(){})}}catch(err){}},true);
}catch(e){}
try{var st2=document.createElement('style');st2.textContent='#pres .res{cursor:pointer}#pres .res:active{opacity:.7}';document.head.appendChild(st2);
 document.addEventListener('click',function(e){var r=e.target.closest&&e.target.closest('#pres .res');if(!r)return;
  var P=['facebook_post','facebook','instagram','tiktok','youtube','threads'],p=null;for(var i=0;i<P.length;i++){if(r.classList.contains(P[i])){p=P[i];break}}if(!p)return;
  var base=p==='facebook_post'?'facebook':p,a=ga();
  if(r.classList.contains('ok')){
   if(base==='tiktok'){location.href='https://www.tiktok.com/'}
   else if(base==='facebook'){var id=(a.facebook||{}).page_id;location.href='https://www.facebook.com/'+(id||'')}
   else if(base==='instagram'){location.href='https://www.instagram.com/'}
   return}
  goTab('acc');
  var n=0,iv=setInterval(function(){var c=document.querySelector('#accs .acc.'+base);if(c||++n>30){clearInterval(iv);if(!c)return;
   var d=c.querySelector('details');if(d)d.open=true;c.scrollIntoView({behavior:'smooth',block:'start'});
   c.style.outline='3px solid #f59e0b';setTimeout(function(){c.style.outline=''},2500);
   if(base==='tiktok'){var b=c.querySelector('.ttlogin');if(b)b.focus()}}},150)});
}catch(e){}
try{navigator.storage&&navigator.storage.persist&&navigator.storage.persist()}catch(e){}
window.fetch=async function(u,o){
 try{if(u==='/api/publish'&&o&&o.body){
  await ttRefresh();
  var b=JSON.parse(o.body);b.accounts=ga();o=Object.assign({},o,{body:JSON.stringify(b)});
 }}catch(e){}
 return of.call(this,u,o)};
})();
/* ---- Instagram: keep the token alive (refresh every 24h) ---- */
(function(){var of2=window.fetch;
function ga(){try{return JSON.parse(localStorage.getItem('acc')||'{}')}catch(e){return{}}}
async function igRefresh(){try{var a=ga(),i=a.instagram||{};if(!i.access_token)return;
 if(i.ig_ref&&Date.now()-i.ig_ref<86400000)return;
 var r=await of2('/api/ig/refresh',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({access_token:i.access_token})});
 var j=await r.json();a=ga();i=a.instagram||{};
 if(j.access_token){i.access_token=j.access_token}
 i.ig_ref=Date.now();a.instagram=i;localStorage.setItem('acc',JSON.stringify(a))}catch(e){}}
igRefresh();
window.fetch=async function(u,o){
 try{if(u==='/api/publish'&&o&&o.body){await igRefresh();var b=JSON.parse(o.body);b.accounts=ga();o=Object.assign({},o,{body:JSON.stringify(b)})}}catch(e){}
 return of2.call(this,u,o)};
})();
/* ---- Trends: add trending hashtags to the caption ---- */
(function(){
var TX={ar:['🔥 ترندات اليوم','كنجيب…','ما لقيتش ترندات'],es:['🔥 Tendencias de hoy','Cargando…','Sin tendencias'],fr:['🔥 Tendances du jour','Chargement…','Aucune tendance'],en:['🔥 Today\'s trends','Loading…','No trends']};
var GEO={ar:'MA',es:'ES',fr:'FR',en:'US'};
function lg(){return document.documentElement.lang||'en'}function tx(i){return (TX[lg()]||TX.en)[i]}
function tag(s){return '#'+String(s).replace(/[^\p{L}\p{N}_]+/gu,'')}
function add(){var cap=document.getElementById('cap');if(!cap)return;var w=document.getElementById('trw');
 if(w){var b0=w.querySelector('button');if(b0&&!w.dataset.busy&&b0.textContent!==tx(0))b0.textContent=tx(0);return}
 w=document.createElement('div');w.id='trw';w.style.cssText='margin:8px 0 12px';
 var row=document.createElement('div');row.style.cssText='display:flex;gap:6px;align-items:center';
 var b=document.createElement('button');b.type='button';b.className='btn ghost';b.style.flex='1';b.textContent=tx(0);
 var g=document.createElement('select');g.style.cssText='border-radius:12px;padding:10px;border:1px solid #d6dbe8;background:#fff';
 ['MA','ES','FR','US','DZ','SA','EG','GB'].forEach(function(c){var op=document.createElement('option');op.value=op.textContent=c;g.appendChild(op)});
 g.value=GEO[lg()]||'MA';
 var box=document.createElement('div');box.style.cssText='display:flex;flex-wrap:wrap;gap:6px;margin-top:8px';
 b.onclick=async function(){w.dataset.busy=1;b.textContent=tx(1);box.innerHTML='';
  try{var j=await (await fetch('/api/trends?geo='+g.value)).json();var L=(j.trends||[]);
   if(!L.length){box.textContent=tx(2)}
   L.forEach(function(s){var c=document.createElement('button');c.type='button';c.textContent=tag(s);
    c.style.cssText='border:1px solid #f59e0b;background:#fff7ed;color:#9a3412;border-radius:999px;padding:6px 10px;font-size:14px';
    c.onclick=function(){var h=tag(s);if(cap.value.indexOf(h)<0){cap.value=(cap.value.trim()+' '+h).trim();cap.dispatchEvent(new Event('input'))}c.style.opacity='.4'};
    box.appendChild(c)})}catch(e){box.textContent=tx(2)}
  delete w.dataset.busy;b.textContent=tx(0)};
 row.appendChild(b);row.appendChild(g);w.appendChild(row);w.appendChild(box);cap.after(w)}
add();new MutationObserver(add).observe(document.body,{childList:true,subtree:true});
})();
/* ---- One-click Facebook + Instagram login; no manual keys or backup codes ---- */
(function(){
var L={ar:'ربط Facebook و Instagram (تسجيل الدخول)',es:'Conectar Facebook e Instagram',fr:'Connecter Facebook et Instagram',en:'Connect Facebook & Instagram'};
var OK={ar:'تربط Facebook و Instagram ✔',es:'Facebook e Instagram conectados ✔',fr:'Facebook et Instagram connectés ✔',en:'Facebook & Instagram connected ✔'};
function lg(){return document.documentElement.lang||'en'}
var C=null;fetch('/api/fb/config').then(function(r){return r.json()}).then(function(j){C=j;add()}).catch(function(){});
var st=document.createElement('style');st.textContent='.fbon #bk{display:none!important}'+
 '.fbon #accs .acc.facebook details,.fbon #accs .acc.instagram details{display:none!important}';document.head.appendChild(st);
function go(){location.href='https://www.facebook.com/v21.0/dialog/oauth?client_id='+C.app_id+'&redirect_uri='+encodeURIComponent(location.origin+'/fb/callback')+(C.config_id?'&config_id='+C.config_id:'&scope='+encodeURIComponent(C.scopes))+'&response_type=code&override_default_response_type=true'}
function add(){if(!C||!C.ready)return;document.body.classList.add('fbon');
 var t=document.querySelector('#t-acc .card');if(!t)return;var b=document.getElementById('fblogin');var txt=L[lg()]||L.en;
 if(b){if(b.textContent!==txt)b.textContent=txt;return}
 b=document.createElement('button');b.id='fblogin';b.type='button';b.className='btn full';b.style.cssText='margin:0 0 14px;background:#1877f2;color:#fff';
 b.textContent=txt;b.onclick=go;t.after(b)}
new MutationObserver(add).observe(document.body,{childList:true,subtree:true});
try{if(/[?&]fb=ok/.test(location.search)){history.replaceState(null,'','/');setTimeout(function(){var d=document.createElement('div');d.className='toast';d.textContent=OK[lg()]||OK.en;document.body.appendChild(d);setTimeout(function(){d.remove()},3500)},500)}}catch(e){}
})();
