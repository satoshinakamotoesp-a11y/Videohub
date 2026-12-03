(function(){
var L={ar:'ربط حساب TikTok (تسجيل الدخول)',es:'Conectar TikTok',fr:'Connecter TikTok',en:'Connect TikTok'};
function ga(){try{return JSON.parse(localStorage.getItem('acc')||'{}')}catch(e){return{}}}
function addBtn(){var c=document.querySelector('#accs .acc.tiktok');if(!c)return;
 var a=c.querySelector('.ttlogin');var txt=L[document.documentElement.lang]||L.en;
 if(a){if(a.textContent!==txt)a.textContent=txt;return}
 a=document.createElement('a');a.className='btn full ttlogin';a.href='/tiktok/login';a.style.marginTop='12px';a.textContent=txt;
 var h=c.querySelector('.hd');if(h)h.after(a)}
new MutationObserver(addBtn).observe(document.body,{childList:true,subtree:true});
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
