import json, requests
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
    if not (b.get("client_key") and b.get("client_secret") and b.get("code")):
        return jsonify(error="missing client_key/client_secret/code"), 400
    return _post({"client_key": b["client_key"], "client_secret": b["client_secret"], "code": b["code"],
                  "grant_type": "authorization_code", "redirect_uri": b.get("redirect_uri", "")})


@tt.route("/api/tiktok/refresh", methods=["POST"])
def tiktok_refresh():
    b = request.get_json(silent=True) or {}
    if not (b.get("client_key") and b.get("client_secret") and b.get("refresh_token")):
        return jsonify(error="missing"), 400
    return _post({"client_key": b["client_key"], "client_secret": b["client_secret"],
                  "grant_type": "refresh_token", "refresh_token": b["refresh_token"]})


app.register_blueprint(tt)


@app.after_request
def _inject(resp):
    try:
        if request.path == "/" and resp.mimetype == "text/html" and resp.status_code == 200:
            resp.direct_passthrough = False
            b = resp.get_data()
            if b"tiktok.js" not in b:
                resp.set_data(b.replace(b"</body>", b'<script src="/static/tiktok.js"></script></body>'))
        elif request.path == "/api/platforms" and resp.status_code == 200:
            j = json.loads(resp.get_data())
            if "tiktok" in j:
                j["tiktok"]["fields"] = ["client_key", "client_secret"]
                resp.set_data(json.dumps(j))
    except Exception:
        pass
    return resp
