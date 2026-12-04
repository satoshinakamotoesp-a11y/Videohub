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


def _tt_inbox(path, cfg):
    H = {"Authorization": f"Bearer {cfg['access_token']}", "Content-Type": "application/json; charset=UTF-8"}
    size = os.path.getsize(path)
    chunk, total = (size, 1) if size <= 64 * 1024 * 1024 else (32 * 1024 * 1024, size // (32 * 1024 * 1024))
    r = requests.post(_TT + "inbox/video/init/", headers=H, timeout=60, json={"source_info": {
        "source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk, "total_chunk_count": total}})
    e = _tt_err(r)
    if not r.ok or e.get("code") not in ("ok", "", None):
        c = e.get("code") or ""
        if c == "spam_risk_too_many_pending_share":
            raise RuntimeError("TikTok: too many drafts waiting. Open TikTok > Inbox, post or delete the old drafts, then retry")
        raise RuntimeError("TikTok (" + c + "): " + (e.get("message") or r.text[:200]))
    data = r.json().get("data") or {}
    with open(path, "rb") as fh:
        for i in range(total):
            start = i * chunk
            end = size - 1 if i == total - 1 else start + chunk - 1
            fh.seek(start)
            buf = fh.read(end - start + 1)
            requests.put(data["upload_url"], data=buf, timeout=900, headers={"Content-Type": "video/mp4",
                         "Content-Length": str(len(buf)), "Content-Range": f"bytes {start}-{end}/{size}"}).raise_for_status()
    return "tiktok_draft"


def pub_tiktok_direct(path, caption, cfg, job_id):
    tok = cfg["access_token"]
    H = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8"}
    r = requests.post(_TT + "creator_info/query/", headers=H, json={}, timeout=30)
    e = _tt_err(r)
    if not r.ok or e.get("code") not in ("ok", "", None):
        if e.get("code") in ("scope_not_authorized", "scope_permission_missed"):
            return _tt_inbox(path, cfg)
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
                          "disable_comment": bool(uo.get("disable_comment", False)),
                          "disable_duet": bool(uo.get("disable_duet", False)),
                          "disable_stitch": bool(uo.get("disable_stitch", False)),
                          "brand_content_toggle": bool(uo.get("brand_content_toggle", False)),
                          "brand_organic_toggle": bool(uo.get("brand_organic_toggle", False))},
            "source_info": {"source": "FILE_UPLOAD", "video_size": size,
                            "chunk_size": chunk, "total_chunk_count": total}})

    uo = cfg.get("_opts") or {}
    if uo.get("privacy_level") in opts:
        privacy = uo["privacy_level"]
    else:
        privacy = "PUBLIC_TO_EVERYONE" if "PUBLIC_TO_EVERYONE" in opts else opts[0]
    r = init(privacy)
    e = _tt_err(r)
    if (not r.ok or e.get("code") not in ("ok", "", None)) and privacy != "SELF_ONLY":
        privacy = "SELF_ONLY"
        r = init(privacy)
        e = _tt_err(r)
    if e.get("code") == "unaudited_client_can_only_post_to_private_accounts":
        # App not audited and the account is public: send it to the TikTok inbox as a draft instead
        return _tt_inbox(path, cfg)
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


# ---- Instagram: tokens that don't expire (auto-refresh + Facebook page fallback) and Reels in feed
_FBG = "https://graph.facebook.com/v21.0"


def _ig_expired(msg):
    m = str(msg).lower()
    return any(w in m for w in ("session has expired", "error validating access token", "invalid oauth", "expired"))


def _ig_publish(g, uid, tok, base, caption, job_id):
    r = requests.post(f"{g}/{uid}/media", data={"media_type": "REELS", "share_to_feed": "true",
                      "video_url": f"{base}/api/file/{job_id}?inline=1", "caption": caption, "access_token": tok}, timeout=60)
    if not r.ok:
        raise RuntimeError(((r.json() or {}).get("error") or {}).get("message", r.text[:200]))
    cid = r.json()["id"]
    for _ in range(90):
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


def _ig_via_page(cfg):
    pt, pid = cfg.get("_fb_page_token"), cfg.get("_fb_page_id")
    if not (pt and pid):
        return None, None
    r = requests.get(f"{_FBG}/{pid}", params={"fields": "instagram_business_account", "access_token": pt}, timeout=20).json()
    return ((r.get("instagram_business_account") or {}).get("id")), pt


def pub_instagram2(path, caption, cfg, job_id):
    base = _base(cfg)
    if not base:
        raise RuntimeError("Instagram needs the public app URL (public_base_url)")
    tok, uid, first_err = cfg.get("access_token"), cfg.get("ig_user_id"), None
    if tok and uid and uid != "auto":
        try:
            return _ig_publish(_ig_host(tok), uid, tok, base, caption, job_id)
        except Exception as e:  # noqa: BLE001
            if not _ig_expired(e):
                raise
            first_err = e
    iid, pt = _ig_via_page(cfg)
    if iid:
        return _ig_publish(_FBG, iid, pt, base, caption, job_id)
    raise RuntimeError("Instagram: press 'Conectar Facebook e Instagram' in Cuentas (old token expired)") if first_err \
        else RuntimeError("Instagram: press 'Conectar Facebook e Instagram' in Cuentas")


_orig_run_publish = core.run_publish


def _run_publish(pub_id, path, caption, job_id, platforms, acc):
    try:
        fb, ig = acc.get("facebook") or {}, dict(acc.get("instagram") or {})
        if fb.get("page_token") and fb.get("page_id"):
            ig["_fb_page_token"], ig["_fb_page_id"] = fb["page_token"], fb["page_id"]
            if not (ig.get("access_token") and ig.get("ig_user_id")):
                ig.setdefault("access_token", fb["page_token"])
                ig["ig_user_id"] = ig.get("ig_user_id") or "auto"
            acc = dict(acc, instagram=ig)
    except Exception:
        pass
    return _orig_run_publish(pub_id, path, caption, job_id, platforms, acc)


core.run_publish = _run_publish
core.PUBLISHERS["instagram"] = pub_instagram2


@app.post("/api/ig/refresh")
def ig_refresh():
    tok = ((request.get_json(silent=True) or {}).get("access_token") or "").strip()
    if not tok:
        return jsonify(error="missing"), 400
    try:
        if tok.startswith("IG"):
            j = requests.get("https://graph.instagram.com/refresh_access_token",
                             params={"grant_type": "ig_refresh_token", "access_token": tok}, timeout=20).json()
        else:
            aid, sec = os.environ.get("FB_APP_ID", "").strip(), os.environ.get("FB_APP_SECRET", "").strip()
            if not (aid and sec):
                return jsonify(error="no_app_keys")
            j = requests.get(f"{_FBG}/oauth/access_token", params={"grant_type": "fb_exchange_token", "client_id": aid,
                             "client_secret": sec, "fb_exchange_token": tok}, timeout=20).json()
    except Exception as e:  # noqa: BLE001
        return jsonify(error=str(e)), 502
    return jsonify(access_token=j.get("access_token"), expires_in=j.get("expires_in"),
                   error=(j.get("error") or {}).get("message") if isinstance(j.get("error"), dict) else j.get("error"))


# ---- Trends: today's Google search trends -> hashtags
_TRENDS = {}


@app.get("/api/trends")
def api_trends():
    import re, html
    geo = (request.args.get("geo") or "MA").upper()[:2]
    c = _TRENDS.get(geo)
    if c and time.time() - c[0] < 1800:
        return jsonify(geo=geo, trends=c[1])
    try:
        x = requests.get("https://trends.google.com/trending/rss", params={"geo": geo}, timeout=20,
                         headers={"User-Agent": "Mozilla/5.0"}).text
        items = [html.unescape(t).strip() for t in re.findall(r"<item>\s*<title>(.*?)</title>", x, re.S)]
    except Exception as e:  # noqa: BLE001
        return jsonify(error=str(e), trends=[]), 502
    _TRENDS[geo] = (time.time(), items[:20])
    return jsonify(geo=geo, trends=items[:20])


# ---- Facebook Login: one button links Facebook page + Instagram, page tokens never expire
FB_APP_ID = os.environ.get("FB_APP_ID", "1537860404830466").strip()
FB_CONFIG_ID = os.environ.get("FB_CONFIG_ID", "1491296209580462").strip()
FB_SCOPES = "pages_show_list,pages_read_engagement,pages_manage_posts,business_management,instagram_basic,instagram_content_publish"

FB_CALLBACK = """<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>
<body style='font-family:sans-serif;padding:24px;text-align:center'><p id=m>Facebook...</p>
<script>(async()=>{const m=document.getElementById('m'),p=new URLSearchParams(location.search);
try{const code=p.get('code');
if(!code){m.textContent='Facebook: '+(p.get('error_description')||p.get('error')||'no code');return}
const r=await fetch('/api/fb/exchange',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:code,redirect_uri:location.origin+'/fb/callback'})});
const j=await r.json();
if(!j.page_token){m.textContent='Facebook error: '+(j.error||JSON.stringify(j)).slice(0,300);return}
const a=JSON.parse(localStorage.getItem('acc')||'{}');
a.facebook=Object.assign(a.facebook||{},{page_id:j.page_id,page_token:j.page_token});
if(j.ig_user_id){a.instagram=Object.assign(a.instagram||{},{ig_user_id:j.ig_user_id,access_token:j.page_token,ig_ref:Date.now()})}
localStorage.setItem('acc',JSON.stringify(a));location.replace('/?fb=ok')}catch(e){m.textContent='Error: '+e}})()</script></body>"""


@app.get("/api/fb/config")
def fb_config():
    return jsonify(app_id=FB_APP_ID, config_id=FB_CONFIG_ID, scopes=FB_SCOPES, ready=bool(FB_APP_ID and os.environ.get("FB_APP_SECRET", "").strip()))


@app.get("/fb/callback")
def fb_callback():
    return Response(FB_CALLBACK, mimetype="text/html")


@app.post("/api/fb/exchange")
def fb_exchange():
    b = request.get_json(silent=True) or {}
    sec = os.environ.get("FB_APP_SECRET", "").strip()
    if not (sec and b.get("code")):
        return jsonify(error="FB_APP_SECRET missing on server"), 400
    try:
        j = requests.get(f"{_FBG}/oauth/access_token", params={"client_id": FB_APP_ID, "client_secret": sec,
                         "redirect_uri": b.get("redirect_uri", ""), "code": b["code"]}, timeout=20).json()
        ut = j.get("access_token")
        if not ut:
            return jsonify(error=(j.get("error") or {}).get("message", str(j)))
        ll = requests.get(f"{_FBG}/oauth/access_token", params={"grant_type": "fb_exchange_token", "client_id": FB_APP_ID,
                          "client_secret": sec, "fb_exchange_token": ut}, timeout=20).json().get("access_token") or ut
        pages = requests.get(f"{_FBG}/me/accounts", params={"fields": "id,name,access_token,instagram_business_account",
                             "access_token": ll, "limit": 50}, timeout=20).json().get("data") or []
    except Exception as e:  # noqa: BLE001
        return jsonify(error=str(e)), 502
    if not pages:
        return jsonify(error="No Facebook page found")
    pg = next((p for p in pages if p.get("instagram_business_account")), pages[0])
    return jsonify(page_id=pg["id"], page_name=pg.get("name"), page_token=pg["access_token"],
                   ig_user_id=(pg.get("instagram_business_account") or {}).get("id"))


# ---- TikTok creator info for the posting panel (TikTok content sharing guidelines)
@app.post("/api/tiktok/creator")
def tiktok_creator():
    tok = ((request.get_json(silent=True) or {}).get("access_token") or "").strip()
    if not tok:
        return jsonify(error="not_linked"), 400
    try:
        r = requests.post(_TT + "creator_info/query/", headers={"Authorization": f"Bearer {tok}",
                          "Content-Type": "application/json; charset=UTF-8"}, json={}, timeout=20)
        j = r.json()
    except Exception as e:  # noqa: BLE001
        return jsonify(error=str(e)), 502
    e = j.get("error") or {}
    if e.get("code") not in ("ok", "", None):
        return jsonify(error=e.get("message") or e.get("code"), code=e.get("code"))
    return jsonify(j.get("data") or {})


# ---- TikTok URL-prefix verification file
@app.get("/tiktokznrstVcNbynJhqX7fEh6zO9lb3CFwTjd.txt")
def tiktok_verify():
    return Response("tiktok-developers-site-verification=znrstVcNbynJhqX7fEh6zO9lb3CFwTjd", mimetype="text/plain")
