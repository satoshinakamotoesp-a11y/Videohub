(function(){
var L={ar:'ربط حساب TikTok (تسجيل الدخول)',es:'Conectar TikTok',fr:'Connecter TikTok',en:'Connect TikTok'};
function ga(){try{return JSON.parse(localStorage.getItem('acc')||'{}')}catch(e){return{}}}
function addBtn(){var c=document.querySelector('#accs .acc.tiktok');if(!c)return;
 var a=c.querySelector('.ttlogin');var txt=L[document.documentElement.lang]||L.en;
 if(a){if(a.textContent!==txt)a.textContent=txt;return}
 a=document.createElement('a');a.className='btn full ttlogin';a.href='/tiktok/login';a.style.marginTop='12px';a.textContent=txt;
 var h=c.querySelector('.hd');if(h)h.after(a)}

var B={ar:['نسخ الحسابات (نسخة احتياطية)','لصق الحسابات (استرجاع)','تنسخو ✔ الصقو فـ مكان آمن','الصق الكود هنا','تسترجعو ✔','كود غير صحيح'],
es:['Copiar cuentas (copia de seguridad)','Pegar cuentas (restaurar)','Copiado ✔ guárdalo en un lugar seguro','Pega el código aquí','Restaurado ✔','Código no válido'],
fr:['Copier les comptes (sauvegarde)','Coller les comptes (restaurer)','Copié ✔ gardez-le en lieu sûr','Collez le code ici','Restauré ✔','Code invalide'],
en:['Copy accounts (backup)','Paste accounts (restore)','Copied ✔ keep it somewhere safe','Paste the code here','Restored ✔','Invalid code']};
function tx(i){return (B[document.documentElement.lang]||B.en)[i]}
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
var of=window.fetch;
window.fetch=async function(u,o){
 try{if(u==='/api/publish'&&o&&o.body){
  var a=ga(),t=a.tiktok||{};
  if(t.refresh_token&&t.expires_at&&t.expires_at-Date.now()<3600000){
   var r=await of('/api/tiktok/refresh',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({refresh_token:t.refresh_token})});
   var j=await r.json();
   if(j.access_token){t.access_token=j.access_token;t.refresh_token=j.refresh_token||t.refresh_token;t.expires_at=Date.now()+(j.expires_in||86400)*1000;a.tiktok=t;localStorage.setItem('acc',JSON.stringify(a))}
  }
  var b=JSON.parse(o.body);b.accounts=ga();o=Object.assign({},o,{body:JSON.stringify(b)});
 }}catch(e){}
 return of.call(this,u,o)};
})();
