import os, json, secrets, requests
from flask import Blueprint, request, redirect, Response, jsonify
from app import app

tt = Blueprint("tt", __name__)
TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"
AUTH_URL = "https://www.tiktok.com/v2/auth/authorize/"


def _creds():
    return os.environ.get("TIKTOK_CLIENT_KEY", "").strip(), os.environ.get("TIKTOK_CLIENT_SECRET", "").strip()


def _redirect_uri():
    return request.host_url.rstrip("/").replace("http://", "https://") + "/tiktok/callback"


def _page(msg, js=""):
    return Response("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
                    "<body style='font-family:sans-serif;padding:24px;text-align:center'>%s<script>%s</script></body>" % (msg, js),
                    mimetype="text/html")


@tt.route("/tiktok/login")
def tiktok_login():
    key, sec = _creds()
    if not key or not sec:
        return _page("TIKTOK_CLIENT_KEY / TIKTOK_CLIENT_SECRET not set on the server.")
    state = secrets.token_urlsafe(16)
    url = AUTH_URL + "?" + requests.compat.urlencode({
        "client_key": key, "scope": "user.info.basic,video.upload", "response_type": "code",
        "redirect_uri": _redirect_uri(), "state": state})
    r = redirect(url)
    r.set_cookie("tts", state, max_age=600, secure=True, httponly=True, samesite="Lax")
    return r


@tt.route("/tiktok/callback")
def tiktok_callback():
    key, sec = _creds()
    code = request.args.get("code")
    if not code:
        return _page("TikTok: %s" % (request.args.get("error_description") or request.args.get("error") or "no code"))
    if request.args.get("state") != request.cookies.get("tts"):
        return _page("State mismatch, please try again: <a href='/tiktok/login'>retry</a>")
    try:
        r = requests.post(TOKEN_URL, data={"client_key": key, "client_secret": sec, "code": code,
                          "grant_type": "authorization_code", "redirect_uri": _redirect_uri()},
                          headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=30)
        j = r.json()
    except Exception as e:
        return _page("Error: %s" % e)
    if not j.get("access_token"):
        return _page("TikTok error: %s" % json.dumps(j)[:300].replace("<", "&lt;"))
    data = {"access_token": j["access_token"], "refresh_token": j.get("refresh_token", ""),
            "expires_in": j.get("expires_in", 86400)}
    js = ("var d=%s;try{var a=JSON.parse(localStorage.getItem('acc')||'{}');var t=a.tiktok||{};"
          "t.access_token=d.access_token;t.refresh_token=d.refresh_token;t.expires_at=Date.now()+d.expires_in*1000;"
          "a.tiktok=t;localStorage.setItem('acc',JSON.stringify(a))}catch(e){}location.replace('/')") % json.dumps(data).replace("<", "\\u003c")
    return _page("OK ✔ TikTok linked...", js)


@tt.route("/api/tiktok/refresh", methods=["POST"])
def tiktok_refresh():
    key, sec = _creds()
    rt = (request.get_json(silent=True) or {}).get("refresh_token", "")
    if not (key and sec and rt):
        return jsonify(error="missing"), 400
    try:
        j = requests.post(TOKEN_URL, data={"client_key": key, "client_secret": sec,
                          "grant_type": "refresh_token", "refresh_token": rt}, timeout=30).json()
    except Exception as e:
        return jsonify(error=str(e)), 502
    return jsonify({k: j.get(k) for k in ("access_token", "refresh_token", "expires_in", "error", "error_description")})


app.register_blueprint(tt)


@app.after_request
def _inject(resp):
    try:
        if request.path == "/" and resp.mimetype == "text/html" and resp.status_code == 200:
            resp.direct_passthrough = False
            b = resp.get_data()
            if b"tiktok.js" not in b:
                resp.set_data(b.replace(b"</body>", b'<script src="/static/tiktok.js"></script></body>'))
    except Exception:
        pass
    return resp
