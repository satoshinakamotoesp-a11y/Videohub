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


@app.after_request
def _inject(resp):
    try:
        if request.path == "/" and resp.mimetype == "text/html" and resp.status_code == 200:
            resp.direct_passthrough = False
            b = resp.get_data()
            if b"tiktok.js" not in b:
                v = str(int(os.path.getmtime(os.path.join(app.static_folder, "tiktok.js"))))
                resp.set_data(b.replace(b"</body>", ('<script src="/static/tiktok.js?v=' + v + '"></script></body>').encode()))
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
