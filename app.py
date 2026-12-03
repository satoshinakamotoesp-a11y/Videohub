"""VideoHub: download videos (YouTube / TikTok / Instagram / Facebook) and publish them to several platforms.
Run:  pip install -r requirements.txt   then   python app.py
"""
import json
import os
import re
import shutil
import threading
import time
import uuid
from pathlib import Path

import requests
import yt_dlp
from flask import Flask, jsonify, request, send_file, send_from_directory

BASE = Path(__file__).parent
DL_DIR = BASE / "downloads"
DL_DIR.mkdir(exist_ok=True)


def _restore_icons():
    """Icons are pulled from the old 'app (2).py' (EMBED dict) when they are not in static/."""
    old = BASE / "app (2).py"
    if not old.exists():
        return
    try:
        import ast
        import base64
        for n in ast.parse(old.read_text(encoding="utf-8")).body:
            if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "EMBED":
                d = ast.literal_eval(n.value)
                (BASE / "static").mkdir(exist_ok=True)
                for k, v in d.items():
                    f = BASE / "static" / k
                    if k.endswith(".png") and not f.exists():
                        f.write_bytes(base64.b64decode(v))
    except Exception:  # noqa: BLE001
        pass


_restore_icons()

app = Flask(__name__, static_folder=str(BASE / "static"), static_url_path="/static")
JOBS = {}
PUBS = {}

ALLOWED_HOSTS = (
    "youtube.com", "youtu.be", "tiktok.com", "instagram.com",
    "facebook.com", "fb.watch", "fb.com", "m.facebook.com",
)
HAS_FFMPEG = shutil.which("ffmpeg") is not None


def extract_url(text: str) -> str:
    m = re.search(r"https?://[^\s]+", text or "")
    return m.group(0).rstrip(").,") if m else ""


def host_ok(url: str) -> bool:
    m = re.match(r"https?://([^/]+)", url)
    if not m:
        return False
    host = m.group(1).lower()
    return any(host == h or host.endswith("." + h) for h in ALLOWED_HOSTS)


def cleanup_old():
    now = time.time()
    for p in DL_DIR.glob("*"):
        try:
            if now - p.stat().st_mtime > 3 * 3600:
                p.unlink()
        except OSError:
            pass


@app.get("/api/whoami")
def whoami():
    return jsonify(owner=True, pin_required=False)


def ydl_opts(extra=None):
    o = {"quiet": True, "no_warnings": True, "noplaylist": True, "socket_timeout": 30, "retries": 3}
    if HAS_FFMPEG:
        o["format"] = "bv*[ext=mp4][vcodec^=avc1]+ba[ext=m4a]/bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b"
        o["merge_output_format"] = "mp4"
    else:
        o["format"] = "b[ext=mp4]/b"
    if extra:
        o.update(extra)
    return o


@app.post("/api/info")
def api_info():
    url = extract_url((request.get_json(silent=True) or {}).get("url", ""))
    if not url or not host_ok(url):
        return jsonify(error="invalid_url", code="invalid_url"), 400
    try:
        with yt_dlp.YoutubeDL(ydl_opts({"skip_download": True})) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as e:  # noqa: BLE001
        return jsonify(error=str(e)[:200], code="read_failed"), 400
    return jsonify(
        url=url,
        title=info.get("title") or "video",
        uploader=info.get("uploader") or "",
        duration=info.get("duration"),
        thumbnail=info.get("thumbnail"),
        platform=(info.get("extractor_key") or "").lower(),
    )


def run_download(job_id: str, url: str):
    job = JOBS[job_id]

    def hook(d):
        if d["status"] == "downloading":
            tot = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            if tot:
                job["progress"] = round(d.get("downloaded_bytes", 0) * 100 / tot)
        elif d["status"] == "finished":
            job["progress"] = 99

    try:
        out = str(DL_DIR / f"{job_id}.%(ext)s")
        with yt_dlp.YoutubeDL(ydl_opts({"outtmpl": out, "progress_hooks": [hook]})) as ydl:
            info = ydl.extract_info(url, download=True)
        files = sorted(DL_DIR.glob(f"{job_id}.*"))
        files = [f for f in files if f.suffix.lower() in (".mp4", ".mkv", ".webm", ".mov")]
        if not files:
            raise RuntimeError("download failed")
        f = files[0]
        title = re.sub(r'[\\/:*?"<>|\n\r]+', " ", info.get("title") or "video").strip()[:80] or "video"
        job.update(status="done", progress=100, file=str(f), filename=f"{title}{f.suffix}",
                   size=f.stat().st_size, title=info.get("title") or "")
    except Exception as e:  # noqa: BLE001
        job.update(status="error", error=str(e)[:300])


@app.post("/api/download")
def api_download():
    cleanup_old()
    url = extract_url((request.get_json(silent=True) or {}).get("url", ""))
    if not url or not host_ok(url):
        return jsonify(error="invalid_url", code="invalid_url"), 400
    job_id = uuid.uuid4().hex[:12]
    JOBS[job_id] = {"status": "running", "progress": 0}
    threading.Thread(target=run_download, args=(job_id, url), daemon=True).start()
    return jsonify(id=job_id)


@app.get("/api/job/<job_id>")
def api_job(job_id):
    j = JOBS.get(job_id)
    if not j:
        return jsonify(error="not found"), 404
    return jsonify({k: v for k, v in j.items() if k != "file"})


@app.get("/api/file/<job_id>")
def api_file(job_id):
    j = JOBS.get(job_id)
    if not j or j.get("status") != "done":
        return jsonify(error="not ready"), 404
    return send_file(j["file"], as_attachment=request.args.get("inline") != "1",
                     download_name=j["filename"], mimetype="video/mp4", conditional=True)


PLATFORMS = {
    "facebook": {"label": "Facebook", "fields": ["page_id", "page_token"]},
    "instagram": {"label": "Instagram", "fields": ["ig_user_id", "access_token", "public_base_url"]},
    "tiktok": {"label": "TikTok", "fields": ["access_token"]},
    "threads": {"label": "Threads", "fields": ["threads_user_id", "access_token", "public_base_url"]},
    "whatsapp_business": {"label": "WhatsApp Business", "fields": ["phone_number_id", "access_token", "to"]},
    "youtube": {"label": "YouTube", "fields": ["client_id", "client_secret", "refresh_token"]},
}


@app.get("/api/platforms")
def api_platforms():
    """Field names only. Accounts stay in each user's browser, never on the server."""
    return jsonify({p: {"label": m["label"], "fields": m["fields"]} for p, m in PLATFORMS.items()})


def test_platform(p, cfg):
    g = "https://graph.facebook.com/v21.0"
    if p == "facebook":
        r = requests.get(f"{g}/{cfg['page_id']}", params={"fields": "name", "access_token": cfg["page_token"]}, timeout=20)
        d = r.json()
        if r.ok and d.get("name"):
            return True, d["name"]
        return False, (d.get("error") or {}).get("message", r.text[:150])
    if p == "instagram":
        r = requests.get(f"{g}/{cfg['ig_user_id']}", params={"fields": "username", "access_token": cfg["access_token"]}, timeout=20)
        d = r.json()
        if r.ok and d.get("username"):
            return True, "@" + d["username"]
        return False, (d.get("error") or {}).get("message", r.text[:150])
    if p == "tiktok":
        r = requests.get("https://open.tiktokapis.com/v2/user/info/", params={"fields": "display_name"},
                         headers={"Authorization": f"Bearer {cfg['access_token']}"}, timeout=20)
        d = r.json()
        name = ((d.get("data") or {}).get("user") or {}).get("display_name")
        if r.ok and name:
            return True, name
        err = d.get("error") or {}
        if err.get("code") in ("ok", None, "") and r.ok:
            return True, "TikTok"
        if err.get("code") == "scope_not_authorized":
            return True, "TikTok (token ok)"
        return False, err.get("message", r.text[:150])
    if p == "youtube":
        r = requests.post("https://oauth2.googleapis.com/token", data={
            "client_id": cfg["client_id"], "client_secret": cfg["client_secret"],
            "refresh_token": cfg["refresh_token"], "grant_type": "refresh_token"}, timeout=20)
        if not r.ok:
            return False, r.json().get("error_description", r.text[:150])
        tok = r.json()["access_token"]
        c = requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "snippet", "mine": "true"},
                         headers={"Authorization": f"Bearer {tok}"}, timeout=20).json()
        items = c.get("items") or []
        return True, items[0]["snippet"]["title"] if items else "YouTube"
    if p == "threads":
        r = requests.get("https://graph.threads.net/v1.0/" + cfg["threads_user_id"], params={"fields": "username", "access_token": cfg["access_token"]}, timeout=20)
        d = r.json()
        if r.ok and d.get("username"):
            return True, "@" + d["username"]
        return False, (d.get("error") or {}).get("message", r.text[:150])
    if p == "whatsapp_business":
        r = requests.get(f"{g}/{cfg['phone_number_id']}", params={"fields": "display_phone_number,verified_name", "access_token": cfg["access_token"]}, timeout=20)
        d = r.json()
        if r.ok and (d.get("display_phone_number") or d.get("verified_name")):
            return True, d.get("verified_name") or d.get("display_phone_number")
        return False, (d.get("error") or {}).get("message", r.text[:150])
    return False, "unknown"


@app.post("/api/accounts/test")
def api_accounts_test():
    acc = (request.get_json(silent=True) or {}).get("accounts") or {}
    out = {}
    for p, meta in PLATFORMS.items():
        cfg = acc.get(p, {})
        need = [f for f in meta["fields"] if f != "public_base_url"]
        if not all(cfg.get(f) for f in need):
            out[p] = {"state": "empty"}
            continue
        try:
            ok, msg = test_platform(p, cfg)
            out[p] = {"state": "ok" if ok else "bad", "msg": msg}
        except Exception as e:  # noqa: BLE001
            out[p] = {"state": "bad", "msg": str(e)[:150]}
    return jsonify(out)


def pub_facebook(path, caption, cfg, job_id):
    page, tok = cfg["page_id"], cfg["page_token"]
    g = "https://graph.facebook.com/v21.0"
    r = requests.post(f"{g}/{page}/video_reels", data={"upload_phase": "start", "access_token": tok}, timeout=60)
    r.raise_for_status()
    d = r.json()
    vid, up = d["video_id"], d["upload_url"]
    size = os.path.getsize(path)
    with open(path, "rb") as fh:
        r = requests.post(up, data=fh, timeout=900, headers={
            "Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)})
    r.raise_for_status()
    r = requests.post(f"{g}/{page}/video_reels", data={
        "upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
        "description": caption, "access_token": tok}, timeout=120)
    r.raise_for_status()
    return "ok"


def pub_facebook_post(path, caption, cfg, job_id):
    """Regular video post on the Page (not a Reel)."""
    g = "https://graph.facebook.com/v21.0"
    with open(path, "rb") as fh:
        r = requests.post(f"{g}/{cfg['page_id']}/videos", data={"description": caption, "access_token": cfg["page_token"]},
                          files={"source": ("video.mp4", fh, "video/mp4")}, timeout=900)
    r.raise_for_status()
    return "ok"


def pub_instagram(path, caption, cfg, job_id):
    base = cfg.get("public_base_url", "").rstrip("/")
    if not base:
        raise RuntimeError("Instagram needs the public app URL (public_base_url) to fetch the video")
    g = "https://graph.facebook.com/v21.0"
    uid, tok = cfg["ig_user_id"], cfg["access_token"]
    r = requests.post(f"{g}/{uid}/media", data={
        "media_type": "REELS", "video_url": f"{base}/api/file/{job_id}?inline=1",
        "caption": caption, "access_token": tok}, timeout=60)
    r.raise_for_status()
    cid = r.json()["id"]
    for _ in range(60):
        s = requests.get(f"{g}/{cid}", params={"fields": "status_code", "access_token": tok}, timeout=30).json()
        if s.get("status_code") == "FINISHED":
            break
        if s.get("status_code") == "ERROR":
            raise RuntimeError("Instagram rejected the video")
        time.sleep(5)
    r = requests.post(f"{g}/{uid}/media_publish", data={"creation_id": cid, "access_token": tok}, timeout=60)
    r.raise_for_status()
    return "ok"


def pub_tiktok(path, caption, cfg, job_id):
    tok = cfg["access_token"]
    size = os.path.getsize(path)
    if size <= 64 * 1024 * 1024:
        chunk, total = size, 1
    else:
        chunk = 32 * 1024 * 1024
        total = size // chunk
    r = requests.post("https://open.tiktokapis.com/v2/post/publish/inbox/video/init/",
                      headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8"},
                      json={"source_info": {"source": "FILE_UPLOAD", "video_size": size,
                                            "chunk_size": chunk, "total_chunk_count": total}}, timeout=60)
    r.raise_for_status()
    data = r.json().get("data") or {}
    if not data.get("upload_url"):
        raise RuntimeError(f"TikTok: {r.text[:200]}")
    with open(path, "rb") as fh:
        for i in range(total):
            start = i * chunk
            end = size - 1 if i == total - 1 else start + chunk - 1
            fh.seek(start)
            buf = fh.read(end - start + 1)
            rr = requests.put(data["upload_url"], data=buf, timeout=900, headers={
                "Content-Type": "video/mp4", "Content-Length": str(len(buf)),
                "Content-Range": f"bytes {start}-{end}/{size}"})
            rr.raise_for_status()
    return "tiktok_draft"


def pub_youtube(path, caption, cfg, job_id):
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": cfg["client_id"], "client_secret": cfg["client_secret"],
        "refresh_token": cfg["refresh_token"], "grant_type": "refresh_token"}, timeout=30)
    r.raise_for_status()
    tok = r.json()["access_token"]
    title = (caption.split("\n")[0] or "Video")[:90] + " #Shorts"
    meta = {"snippet": {"title": title, "description": caption}, "status": {"privacyStatus": "public"}}
    size = os.path.getsize(path)
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                      headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json",
                               "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)},
                      json=meta, timeout=60)
    r.raise_for_status()
    with open(path, "rb") as fh:
        rr = requests.put(r.headers["Location"], data=fh, timeout=1800,
                          headers={"Content-Type": "video/mp4", "Content-Length": str(size)})
    rr.raise_for_status()
    return "ok"


def pub_threads(path, caption, cfg, job_id):
    base = cfg.get("public_base_url", "").rstrip("/")
    if not base:
        raise RuntimeError("Threads needs the public app URL (public_base_url)")
    g = "https://graph.threads.net/v1.0"
    uid, tok = cfg["threads_user_id"], cfg["access_token"]
    r = requests.post(f"{g}/{uid}/threads", data={"media_type": "VIDEO", "video_url": f"{base}/api/file/{job_id}?inline=1",
                                                   "text": caption[:500], "access_token": tok}, timeout=60)
    r.raise_for_status()
    cid = r.json()["id"]
    for _ in range(60):
        s = requests.get(f"{g}/{cid}", params={"fields": "status", "access_token": tok}, timeout=30).json()
        if s.get("status") == "FINISHED":
            break
        if s.get("status") in ("ERROR", "EXPIRED"):
            raise RuntimeError("Threads rejected the video")
        time.sleep(5)
    r = requests.post(f"{g}/{uid}/threads_publish", data={"creation_id": cid, "access_token": tok}, timeout=60)
    r.raise_for_status()
    return "ok"


def pub_whatsapp_business(path, caption, cfg, job_id):
    """Sends the video as a message to the numbers in 'to' via WhatsApp Cloud API (not Status: no API)."""
    g = "https://graph.facebook.com/v21.0"
    pid, tok = cfg["phone_number_id"], cfg["access_token"]
    H = {"Authorization": f"Bearer {tok}"}
    with open(path, "rb") as f:
        r = requests.post(f"{g}/{pid}/media", headers=H, data={"messaging_product": "whatsapp", "type": "video/mp4"},
                          files={"file": ("video.mp4", f, "video/mp4")}, timeout=300)
    r.raise_for_status()
    mid = r.json()["id"]
    nums = [n.strip().lstrip("+") for n in re.split(r"[,\s;]+", cfg["to"]) if n.strip()]
    if not nums:
        raise RuntimeError("no recipient numbers")
    errs = []
    for n in nums:
        r = requests.post(f"{g}/{pid}/messages", headers=H, json={
            "messaging_product": "whatsapp", "to": n, "type": "video", "video": {"id": mid, "caption": caption[:1000]}}, timeout=60)
        if not r.ok:
            errs.append(f"{n}: {(r.json().get('error') or {}).get('message', r.text[:80])}")
    if errs:
        raise RuntimeError("; ".join(errs)[:240])
    return "ok"


PUBLISHERS = {"facebook": pub_facebook, "facebook_post": pub_facebook_post, "instagram": pub_instagram,
              "tiktok": pub_tiktok, "youtube": pub_youtube, "threads": pub_threads,
              "whatsapp_business": pub_whatsapp_business}


def run_publish(pub_id, path, caption, job_id, platforms, acc):
    res = PUBS[pub_id]["results"]

    def one(p):
        try:
            base = "facebook" if p == "facebook_post" else p
            cfg = acc.get(base, {})
            need = [f for f in PLATFORMS[base]["fields"] if f != "public_base_url"]
            if not all(cfg.get(f) for f in need):
                res[p] = {"ok": False, "code": "not_linked", "msg": ""}
                return
            res[p] = {"ok": True, "code": PUBLISHERS[p](path, caption, cfg, job_id), "msg": ""}
        except Exception as e:  # noqa: BLE001
            res[p] = {"ok": False, "code": "failed", "msg": str(e)[:250]}

    ts = [threading.Thread(target=one, args=(p,)) for p in platforms if p in PUBLISHERS]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    PUBS[pub_id]["done"] = True


@app.post("/api/publish")
def api_publish():
    b = request.get_json(silent=True) or {}
    j = JOBS.get(b.get("job"))
    if not j or j.get("status") != "done":
        return jsonify(error="not_ready", code="not_ready"), 400
    platforms = b.get("platforms") or list(PUBLISHERS)
    pub_id = uuid.uuid4().hex[:12]
    PUBS[pub_id] = {"done": False, "results": {}}
    threading.Thread(target=run_publish, args=(pub_id, j["file"], b.get("caption", ""), b["job"], platforms, b.get("accounts") or {}),
                     daemon=True).start()
    return jsonify(id=pub_id)


@app.get("/api/publish/<pub_id>")
def api_publish_status(pub_id):
    return jsonify(PUBS.get(pub_id) or {"error": "not found"})


@app.get("/api/health")
def health():
    return jsonify(ok=True, ffmpeg=HAS_FFMPEG, ytdlp=yt_dlp.version.__version__)


_LEGAL = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>%s - VideoHub</title>
<body style="font-family:system-ui;max-width:680px;margin:40px auto;padding:0 18px;line-height:1.6"><h1>%s</h1>%s<p><a href="/">VideoHub</a></p></body>"""


@app.get("/terms")
def terms():
    body = ("<p>VideoHub lets you download videos you are allowed to use and publish them to your own social accounts. "
            "You are responsible for the content you publish and for respecting the rights of the original creators and each platform's rules. "
            "The service is provided as is, without warranty.</p>")
    return _LEGAL % ("Terms of Service", "Terms of Service", body)


@app.get("/privacy")
def privacy():
    body = ("<p>VideoHub does not store your account keys or tokens on its servers: they stay in your own browser and are sent only when you test or publish. "
            "Downloaded videos are kept temporarily (a few hours) and then deleted. We do not sell or share personal data.</p>")
    return _LEGAL % ("Privacy Policy", "Privacy Policy", body)


@app.get("/manifest.json")
def manifest():
    return send_from_directory(app.static_folder, "manifest.json", mimetype="application/manifest+json")


@app.get("/sw.js")
def sw():
    r = send_from_directory(app.static_folder, "sw.js", mimetype="application/javascript")
    r.headers["Cache-Control"] = "no-cache"
    return r


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), threaded=True)
