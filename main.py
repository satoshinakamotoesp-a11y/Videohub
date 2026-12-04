import os, time, json, requests
from flask import Blueprint, request, Response, jsonify
from app import app

tt = Blueprint("tt", __name__)
TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"

CALLBACK = """<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>
<body style='font-family:sans-serif;padding:24px;text-align:center'><p id=m>TikTok...</p>
<script>(async()=>{const m=document.getElementById('m'),p=new URLSearchParams(location.search);
try{const code=p.get('code');
if(!code){m.textContent='TikTok: '+(p.get('error_description')||p.get('error')||'no code');return}
if(p.get('state')!==localStorage.getItem('tts')){m.textContent='State mismatch, try again';return}
const a=JSON.parse(localStorage.getItem('acc')||'{}'),t=a.tiktok||{};
const r=await fetch('/api/tiktok/exchange',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({client_key:t.client_key,client_secret:t.client_secret,code:code,redirect_uri:location.origin+'/tiktok/callback'})});
const j=await r.json();
if(!j.access_token){m.textContent='TikTok error: '+JSON.stringify(j).slice(0,300);return}
t.access_token=j.access_token;t.refresh_token=j.refresh_token||'';t.expires_at=Date.now()+(j.expires_in||86400)*1000;a.tiktok=t;
localStorage.setItem('acc',JSON.stringify(a));location.replace('/')}catch(e){m.textContent='Error: '+e}})()</script></body>"""


def _srv():
    k = os.environ.get("TIKTOK_CLIENT_KEY", "").strip()
    s = os.environ.get("TIKTOK_CLIENT_SECRET", "").strip()
    return (k, s) if k and s else ("", "")


def _keys(b):
    k, s = _srv()
    return (k, s) if k else (b.get("client_key", ""), b.get("client_secret", ""))


@tt.route("/api/tiktok/config")
def tiktok_config():
    return jsonify(client_key=_srv()[0])


@tt.route("/tiktok/callback")
def tiktok_callback():
    return Response(CALLBACK, mimetype="text/html")


def _post(data):
    try:
        j = requests.post(TOKEN_URL, data=data, timeout=30,
                          headers={"Content-Type": "application/x-www-form-urlencoded"}).json()
    except Exception as e:
        return jsonify(error=str(e)), 502
    return jsonify({k: j.get(k) for k in ("access_token", "refresh_token", "expires_in", "error", "error_description")})


@tt.route("/api/tiktok/exchange", methods=["POST"])
def tiktok_exchange():
    b = request.get_json(silent=True) or {}
    k, sec = _keys(b)
    if not (k and sec and b.get("code")):
        return jsonify(error="missing client_key/client_secret/code"), 400
    return _post({"client_key": k, "client_secret": sec, "code": b["code"],
                  "grant_type": "authorization_code", "redirect_uri": b.get("redirect_uri", "")})


@tt.route("/api/tiktok/refresh", methods=["POST"])
def tiktok_refresh():
    b = request.get_json(silent=True) or {}
    k, sec = _keys(b)
    if not (k and sec and b.get("refresh_token")):
        return jsonify(error="missing"), 400
    return _post({"client_key": k, "client_secret": sec,
                  "grant_type": "refresh_token", "refresh_token": b["refresh_token"]})


app.register_blueprint(tt)

# ---- Instagram: support Instagram-Login tokens (IGAA...) on graph.instagram.com
import app as core


def _ig_host(tok):
    return "https://graph.instagram.com/v21.0" if str(tok).startswith("IG") else "https://graph.facebook.com/v21.0"


def _base(cfg):
    return (cfg.get("public_base_url") or os.environ.get("RENDER_EXTERNAL_URL") or "").rstrip("/")


def pub_instagram(path, caption, cfg, job_id):
    base = _base(cfg)
    if not base:
        raise RuntimeError("Instagram needs the public app URL (public_base_url)")
    uid, tok = cfg["ig_user_id"], cfg["access_token"]
    g = _ig_host(tok)
    r = requests.post(f"{g}/{uid}/media", data={"media_type": "REELS", "video_url": f"{base}/api/file/{job_id}?inline=1",
                      "caption": caption, "access_token": tok}, timeout=60)
    if not r.ok:
        raise RuntimeError(((r.json() or {}).get("error") or {}).get("message", r.text[:200]))
    cid = r.json()["id"]
    for _ in range(60):
        s = requests.get(f"{g}/{cid}", params={"fields": "status_code", "access_token": tok}, timeout=30).json()
        if s.get("status_code") == "FINISHED":
            break
        if s.get("status_code") == "ERROR":
            raise RuntimeError("Instagram rejected the video")
        time.sleep(5)
    r = requests.post(f"{g}/{uid}/media_publish", data={"creation_id": cid, "access_token": tok}, timeout=60)
    if not r.ok:
        raise RuntimeError(((r.json() or {}).get("error") or {}).get("message", r.text[:200]))
    return "ok"


try:
    core.PUBLISHERS["instagram"] = pub_instagram
    _orig_test = core.test_platform

    def _test(p, cfg):
        if p == "instagram":
            tok = cfg["access_token"]
            r = requests.get(f"{_ig_host(tok)}/{cfg['ig_user_id']}", params={"fields": "username", "access_token": tok}, timeout=20)
            d = r.json()
            if r.ok and d.get("username"):
                return True, "@" + d["username"]
            return False, (d.get("error") or {}).get("message", r.text[:150])
        return _orig_test(p, cfg)
    core.test_platform = _test
except Exception:
    pass



_JS_PATCH = [
    ("'user.info.basic,video.upload'", "'user.info.basic,video.upload,video.publish'"),
    (""" var of=window.fetch;""", """ var of=window.fetch;"""),
    ("""window.fetch=async function(u,o){
 try{if(u==='/api/publish'&&o&&o.body){
  await ttRefresh();
  var b=JSON.parse(o.body);b.accounts=ga();o=Object.assign({},o,{body:JSON.stringify(b)});
 }}catch(e){}
 return of.call(this,u,o)};""", """var PV={ar:'تنشر فـ TikTok ✔ ولكن خاص (غير أنا) حتى توافق TikTok على التطبيق',es:'Publicado en TikTok ✔ pero privado (solo yo) hasta que TikTok apruebe la app',fr:'Publié sur TikTok ✔ mais privé (moi uniquement) jusqu\\'à l\\'approbation de l\\'app',en:'Posted to TikTok ✔ but private (only me) until TikTok approves the app'},DR={};
window.fetch=async function(u,o){
 try{if(u==='/api/publish'&&o&&o.body){
  await ttRefresh();
  var b=JSON.parse(o.body);b.accounts=ga();o=Object.assign({},o,{body:JSON.stringify(b)});
 }}catch(e){}
 var res=await of.call(this,u,o);
 try{if(typeof u==='string'&&u.indexOf('/api/publish/')===0){
  var j=await res.clone().json(),v=j&&j.results&&j.results.tiktok;
  for(var k in T){if(!(k in DR))DR[k]=T[k].pub_tiktok;T[k].pub_tiktok=DR[k]}
  if(v&&v.code==='tiktok_private'){v.code='tiktok_draft';for(var k2 in T){T[k2].pub_tiktok=PV[k2]||PV.en}
   return new Response(JSON.stringify(j),{status:res.status,headers:{'Content-Type':'application/json'}})}
 }}catch(e){}
 return res};"""),
]


@app.after_request
def _inject(resp):
    try:
        if request.path == "/" and resp.mimetype == "text/html" and resp.status_code == 200:
            resp.direct_passthrough = False
            b = resp.get_data()
            if b"tiktok.js" not in b:
                v = str(int(os.path.getmtime(os.path.join(app.static_folder, "tiktok.js")))) + "dp2"
                resp.set_data(b.replace(b"</body>", ('<script src="/static/tiktok.js?v=' + v + '"></script></body>').encode()))
                resp.headers["Cache-Control"] = "no-cache"
        elif request.path == "/static/tiktok.js" and resp.status_code == 200:
            resp.direct_passthrough = False
            b = resp.get_data().decode("utf-8")
            for a, c in _JS_PATCH:
                b = b.replace(a, c, 1)
            resp.set_data(b.encode("utf-8"))
            resp.headers.pop("ETag", None)
            resp.headers["Cache-Control"] = "no-cache"
        elif request.path.startswith("/static/") and request.path.endswith(".js"):
            resp.headers["Cache-Control"] = "no-cache"
        elif request.path == "/api/platforms" and resp.status_code == 200:
            j = json.loads(resp.get_data())
            for k in ("whatsapp_business", "youtube", "threads"):
                j.pop(k, None)
            if "tiktok" in j:
                j["tiktok"]["fields"] = [] if _srv()[0] else ["client_key", "client_secret"]
                resp.set_data(json.dumps(j))
    except Exception:
        pass
    return resp


# ---- TikTok Direct Post (public when allowed, private before TikTok's audit, drafts as last resort)
_TT = "https://open.tiktokapis.com/v2/post/publish/"


def _tt_err(r):
    try:
        return (r.json().get("error") or {})
    except Exception:
        return {"code": "", "message": r.text[:200]}


def pub_tiktok_direct(path, caption, cfg, job_id):
    tok = cfg["access_token"]
    H = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8"}
    r = requests.post(_TT + "creator_info/query/", headers=H, json={}, timeout=30)
    e = _tt_err(r)
    if not r.ok or e.get("code") not in ("ok", "", None):
        if e.get("code") in ("scope_not_authorized", "scope_permission_missed"):
            return core.pub_tiktok(path, caption, cfg, job_id)
        raise RuntimeError("TikTok: " + (e.get("message") or e.get("code") or r.text[:200]))
    opts = ((r.json().get("data") or {}).get("privacy_level_options")) or ["SELF_ONLY"]
    size = os.path.getsize(path)
    if size <= 64 * 1024 * 1024:
        chunk, total = size, 1
    else:
        chunk = 32 * 1024 * 1024
        total = size // chunk

    def init(privacy):
        return requests.post(_TT + "video/init/", headers=H, timeout=60, json={
            "post_info": {"title": (caption or "")[:2200], "privacy_level": privacy,
                          "disable_comment": False, "disable_duet": False, "disable_stitch": False},
            "source_info": {"source": "FILE_UPLOAD", "video_size": size,
                            "chunk_size": chunk, "total_chunk_count": total}})

    privacy = "PUBLIC_TO_EVERYONE" if "PUBLIC_TO_EVERYONE" in opts else opts[0]
    r = init(privacy)
    e = _tt_err(r)
    if (not r.ok or e.get("code") not in ("ok", "", None)) and privacy != "SELF_ONLY":
        privacy = "SELF_ONLY"
        r = init(privacy)
        e = _tt_err(r)
    if not r.ok or e.get("code") not in ("ok", "", None):
        raise RuntimeError("TikTok: " + (e.get("message") or e.get("code") or r.text[:200]))
    data = r.json().get("data") or {}
    url, pid = data.get("upload_url"), data.get("publish_id")
    with open(path, "rb") as fh:
        for i in range(total):
            start = i * chunk
            end = size - 1 if i == total - 1 else start + chunk - 1
            fh.seek(start)
            buf = fh.read(end - start + 1)
            requests.put(url, data=buf, timeout=900, headers={
                "Content-Type": "video/mp4", "Content-Length": str(len(buf)),
                "Content-Range": f"bytes {start}-{end}/{size}"}).raise_for_status()
    for _ in range(60):
        s = requests.post(_TT + "status/fetch/", headers=H, json={"publish_id": pid}, timeout=30)
        st = ((s.json().get("data") or {}).get("status")) if s.ok else None
        if st == "PUBLISH_COMPLETE":
            break
        if st == "FAILED":
            raise RuntimeError("TikTok: " + str((s.json().get("data") or {}).get("fail_reason") or "failed"))
        time.sleep(5)
    return "ok" if privacy == "PUBLIC_TO_EVERYONE" else "tiktok_private"


try:
    core.PUBLISHERS["tiktok"] = pub_tiktok_direct
except Exception:
    pass
