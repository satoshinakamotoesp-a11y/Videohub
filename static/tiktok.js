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
/* ---- TikTok posting panel (TikTok content sharing guidelines) ---- */
(function(){
var X={
ar:{h:'إعدادات TikTok',acc:'الحساب',priv:'شكون يقدر يشوف الفيديو',choose:'اختار…',PUBLIC_TO_EVERYONE:'الكل',MUTUAL_FOLLOW_FRIENDS:'الأصدقاء',FOLLOWER_OF_CREATOR:'المتابعين',SELF_ONLY:'غير أنا',cm:'السماح بالتعليقات',du:'السماح بـ Duet',st:'السماح بـ Stitch',dis:'هاد الفيديو كيروّج لشي منتوج أو علامة',yb:'علامتي التجارية',bc:'محتوى ممول (لعلامة أخرى)',lbl_p:'غادي يتعلّم بـ "Promotional content"',lbl_b:'غادي يتعلّم بـ "Paid partnership"',need_one:'اختار واحد على الأقل',music:'بالنشر، كتوافق على Music Usage Confirmation ديال TikTok.',brand:'بالنشر، كتوافق على Branded Content Policy و Music Usage Confirmation ديال TikTok.',err_priv:'TikTok: اختار شكون يقدر يشوف الفيديو',err_len:'TikTok: الفيديو طويل بزاف لهاد الحساب',bc_priv:'المحتوى الممول ما يمكنش يكون خاص',proc:'TikTok كياخد شوية دقائق باش يعالج الفيديو ويبان فالبروفيل.',busy:'TikTok: هاد الحساب ما يقدرش ينشر دابا، جرب من بعد'},
es:{h:'Ajustes de TikTok',acc:'Cuenta',priv:'Quién puede ver este vídeo',choose:'Elige…',PUBLIC_TO_EVERYONE:'Todo el mundo',MUTUAL_FOLLOW_FRIENDS:'Amigos',FOLLOWER_OF_CREATOR:'Seguidores',SELF_ONLY:'Solo yo',cm:'Permitir comentarios',du:'Permitir Dúo',st:'Permitir Pegar',dis:'Este vídeo promociona una marca, producto o servicio',yb:'Tu marca',bc:'Contenido de marca (para otra marca)',lbl_p:'Se etiquetará como "Contenido promocional"',lbl_b:'Se etiquetará como "Colaboración pagada"',need_one:'Elige al menos una opción',music:'Al publicar, aceptas la Music Usage Confirmation de TikTok.',brand:'Al publicar, aceptas la Branded Content Policy y la Music Usage Confirmation de TikTok.',err_priv:'TikTok: elige quién puede ver el vídeo',err_len:'TikTok: el vídeo es demasiado largo para esta cuenta',bc_priv:'El contenido de marca no puede ser privado',proc:'TikTok tarda unos minutos en procesar el vídeo antes de que aparezca en tu perfil.',busy:'TikTok: esta cuenta no puede publicar ahora, inténtalo más tarde'},
fr:{h:'Réglages TikTok',acc:'Compte',priv:'Qui peut voir cette vidéo',choose:'Choisir…',PUBLIC_TO_EVERYONE:'Tout le monde',MUTUAL_FOLLOW_FRIENDS:'Amis',FOLLOWER_OF_CREATOR:'Abonnés',SELF_ONLY:'Moi uniquement',cm:'Autoriser les commentaires',du:'Autoriser le Duo',st:'Autoriser le Collage',dis:'Cette vidéo fait la promotion d\'une marque, d\'un produit ou d\'un service',yb:'Votre marque',bc:'Contenu de marque (pour une autre marque)',lbl_p:'Sera étiquetée "Contenu promotionnel"',lbl_b:'Sera étiquetée "Partenariat rémunéré"',need_one:'Choisissez au moins une option',music:'En publiant, vous acceptez la Music Usage Confirmation de TikTok.',brand:'En publiant, vous acceptez la Branded Content Policy et la Music Usage Confirmation de TikTok.',err_priv:'TikTok : choisissez qui peut voir la vidéo',err_len:'TikTok : vidéo trop longue pour ce compte',bc_priv:'Le contenu de marque ne peut pas être privé',proc:'TikTok met quelques minutes à traiter la vidéo avant qu\'elle apparaisse sur votre profil.',busy:'TikTok : ce compte ne peut pas publier maintenant, réessayez plus tard'},
en:{h:'TikTok settings',acc:'Account',priv:'Who can view this video',choose:'Choose…',PUBLIC_TO_EVERYONE:'Everyone',MUTUAL_FOLLOW_FRIENDS:'Friends',FOLLOWER_OF_CREATOR:'Followers',SELF_ONLY:'Only me',cm:'Allow comments',du:'Allow Duet',st:'Allow Stitch',dis:'This video promotes a brand, product or service',yb:'Your brand',bc:'Branded content (for another brand)',lbl_p:'Will be labeled "Promotional content"',lbl_b:'Will be labeled "Paid partnership"',need_one:'Choose at least one option',music:'By posting, you agree to TikTok\'s Music Usage Confirmation.',brand:'By posting, you agree to TikTok\'s Branded Content Policy and Music Usage Confirmation.',err_priv:'TikTok: choose who can view the video',err_len:'TikTok: the video is too long for this account',bc_priv:'Branded content can\'t be private',proc:'TikTok takes a few minutes to process the video before it shows on your profile.',busy:'TikTok: this account can\'t post right now, try later'}};
function L(){return X[document.documentElement.lang]||X.en}
function ga(){try{return JSON.parse(localStorage.getItem('acc')||'{}')}catch(e){return{}}}
var CI=null,CIT='',box=null;
function on(){var c=document.querySelector('#plats input[value="tiktok"]');return !!(c&&c.checked)}
function esc(s){return String(s||'').replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
async function loadCI(){var t=(ga().tiktok||{}).access_token;if(!t)return;if(CI&&CIT===t)return;
 try{var r=await fetch('/api/tiktok/creator',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({access_token:t})});CI=await r.json();CIT=t}catch(e){CI={error:String(e)}}render()}
function render(){var pl=document.getElementById('plats');if(!pl)return;
 if(!box){box=document.createElement('div');box.id='ttbox';box.style.cssText='border:2px solid #111;border-radius:16px;padding:14px;margin:12px 0;background:#fafafa';pl.after(box);
  box.addEventListener('change',upd)}
 box.style.display=on()?'block':'none';if(!on())return;
 var l=L(),c=CI||{},opts=c.privacy_level_options||[],prev=box.dataset.priv||'';
 var cmOff=!!c.comment_disabled,duOff=!!c.duet_disabled,stOff=!!c.stitch_disabled;
 box.innerHTML='<b style="font-size:17px">♪ '+l.h+'</b>'+
  '<div style="display:flex;align-items:center;gap:10px;margin:10px 0">'+(c.creator_avatar_url?'<img src="'+esc(c.creator_avatar_url)+'" style="width:40px;height:40px;border-radius:50%">':'')+
  '<div><small>'+l.acc+'</small><br><b>'+esc(c.creator_nickname||c.creator_username||'…')+'</b>'+(c.creator_username?' <small>@'+esc(c.creator_username)+'</small>':'')+'</div></div>'+
  '<label class="l">'+l.priv+'</label><select id="ttpriv" style="width:100%;padding:10px;border-radius:12px;border:1px solid #ccc;font-size:16px"><option value="">'+l.choose+'</option>'+
  opts.map(function(o){return '<option value="'+o+'"'+(o===prev?' selected':'')+'>'+(l[o]||o)+'</option>'}).join('')+'</select>'+
  '<div style="margin:10px 0;display:grid;gap:6px">'+
  ck('ttcm',l.cm,cmOff)+ck('ttdu',l.du,duOff)+ck('ttst',l.st,stOff)+'</div>'+
  '<label style="display:flex;gap:8px;align-items:center;font-weight:600"><input type="checkbox" id="ttdis"> '+l.dis+'</label>'+
  '<div id="ttdisw" style="display:none;margin:6px 0 0 24px;gap:6px">'+ck('ttyb',l.yb,false)+ck('ttbc',l.bc,false)+'<small id="ttlbl"></small></div>'+
  '<p id="ttcons" style="font-size:13px;color:#555;margin:10px 0 0"></p><p style="font-size:12px;color:#777;margin:4px 0 0">'+l.proc+'</p>';
 ['ttcm','ttdu','ttst','ttdis','ttyb','ttbc'].forEach(function(id){var v=box.dataset[id];var e=document.getElementById(id);if(e&&v==='1'&&!e.disabled)e.checked=true});
 upd()}
function ck(id,t,dis){return '<label style="display:flex;gap:8px;align-items:center'+(dis?';opacity:.45':'')+'"><input type="checkbox" id="'+id+'"'+(dis?' disabled':'')+'> '+t+'</label>'}
function v(id){var e=document.getElementById(id);return !!(e&&e.checked)}
function upd(){if(!box)return;var l=L(),pr=document.getElementById('ttpriv');if(!pr)return;
 ['ttcm','ttdu','ttst','ttdis','ttyb','ttbc'].forEach(function(id){box.dataset[id]=v(id)?'1':'0'});box.dataset.priv=pr.value;
 var dis=v('ttdis'),yb=v('ttyb'),bc=v('ttbc');document.getElementById('ttdisw').style.display=dis?'grid':'none';
 var so=[].slice.call(pr.options).find(function(o){return o.value==='SELF_ONLY'});
 if(so){so.disabled=dis&&bc;if(so.disabled&&pr.value==='SELF_ONLY'){pr.value='';box.dataset.priv=''}}
 document.getElementById('ttlbl').textContent=dis?(bc?l.lbl_b:(yb?l.lbl_p:l.need_one)):'';
 document.getElementById('ttcons').textContent=(dis&&bc)?l.brand:l.music}
function check(){var l=L(),c=CI||{};var pr=document.getElementById('ttpriv');
 if(c.error)return l.busy+' ('+c.error+')';
 if(!pr||!pr.value)return l.err_priv;
 if(v('ttdis')&&!v('ttyb')&&!v('ttbc'))return 'TikTok: '+l.need_one;
 if(v('ttdis')&&v('ttbc')&&pr.value==='SELF_ONLY')return 'TikTok: '+l.bc_priv;
 var vid=document.getElementById('vid');if(c.max_video_post_duration_sec&&vid&&vid.duration&&vid.duration>c.max_video_post_duration_sec)return l.err_len;
 return ''}
document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('#pubgo');if(!b||!on())return;
 var m=check();if(m){e.preventDefault();e.stopImmediatePropagation();try{toast(m)}catch(x){alert(m)}box&&box.scrollIntoView({behavior:'smooth',block:'center'});return}
 var a=ga(),t=a.tiktok||{};t._opts={privacy_level:document.getElementById('ttpriv').value,disable_comment:!v('ttcm'),disable_duet:!v('ttdu'),disable_stitch:!v('ttst'),
  brand_organic_toggle:v('ttdis')&&v('ttyb'),brand_content_toggle:v('ttdis')&&v('ttbc')};a.tiktok=t;localStorage.setItem('acc',JSON.stringify(a))},true);
document.addEventListener('change',function(e){if(e.target&&e.target.matches&&e.target.matches('#plats input')){render();if(on())loadCI()}});
new MutationObserver(function(){var pl=document.getElementById('plats');if(pl&&pl.children.length&&(!box||!document.body.contains(box))){box=null;render();if(on())loadCI()}}).observe(document.body,{childList:true,subtree:true});
})();
