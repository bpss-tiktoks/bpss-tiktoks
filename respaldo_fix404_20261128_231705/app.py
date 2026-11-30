import base64
import os
import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path
from urllib.parse import urlparse
from flask import Flask, after_this_request, jsonify, render_template_string, request, send_file
import yt_dlp

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
DOWNLOAD_DIR = BASE_DIR / "downloads"
UI_V2_DIR = BASE_DIR / "ui_v2_sandbox"
DL_V2_DIR = BASE_DIR / "downloads_v2"

DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
UI_V2_DIR.mkdir(parents=True, exist_ok=True)
DL_V2_DIR.mkdir(parents=True, exist_ok=True)

IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")
VIDEO_EXTS = (".mp4", ".mov", ".webm", ".mkv")
V2_HOSTS = (
    "tiktok.com",
    "vm.tiktok.com",
    "vt.tiktok.com",
    "facebook.com",
    "fb.watch",
    "twitter.com",
    "x.com",
    "instagram.com",
)

FUTURISTIC_PAGE = """<!doctype html>
<html lang="es" data-theme="dark">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Bpss · Descarga en HD</title>
  <style>
    :root {
      --bg-0: #07070d;
      --bg-1: #0e0d1a;
      --glass: rgba(18, 17, 31, 0.78);
      --glass-2: rgba(29, 27, 49, 0.74);
      --line: rgba(167, 139, 250, 0.22);
      --line-glow: rgba(139, 92, 246, 0.58);
      --ink: #f5f3ff;
      --sub: #a7a1c2;
      --neon: #8b5cf6;
      --neon-2: #a855f7;
      --ok: #34d399;
      --err: #fb7185;
    }
    html[data-theme="light"] {
      --bg-0: #f3f1fa;
      --bg-1: #e7e2f8;
      --glass: rgba(255, 255, 255, 0.86);
      --glass-2: rgba(244, 241, 252, 0.92);
      --line: rgba(124, 58, 237, 0.18);
      --line-glow: rgba(124, 58, 237, 0.45);
      --ink: #141124;
      --sub: #5b5475;
      --neon: #7c3aed;
      --neon-2: #9333ea;
      --ok: #059669;
      --err: #e11d48;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
      color: var(--ink);
      background:
        radial-gradient(900px 500px at 15% -5%, rgba(139, 92, 246, 0.24), transparent 60%),
        radial-gradient(750px 480px at 88% 105%, rgba(168, 85, 247, 0.18), transparent 60%),
        linear-gradient(160deg, var(--bg-0), var(--bg-1));
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 24px 16px;
    }
    .shell {
      width: 100%;
      max-width: 640px;
      background: var(--glass);
      backdrop-filter: blur(20px);
      -webkit-backdrop-filter: blur(20px);
      border: 1px solid var(--line);
      border-radius: 22px;
      padding: 28px 24px;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.42), inset 0 1px 0 rgba(255, 255, 255, 0.06);
    }
    .top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 22px;
    }
    .brand { display: flex; align-items: center; gap: 10px; }
    .dot {
      width: 10px; height: 10px; border-radius: 999px;
      background: var(--neon); box-shadow: 0 0 14px var(--neon-2);
    }
    .brand-title { font-size: 1.15rem; font-weight: 700; letter-spacing: -0.02em; }
    .brand-tag {
      font-size: 0.75rem; color: var(--sub);
      border: 1px solid var(--line); background: var(--glass-2);
      padding: 4px 10px; border-radius: 999px;
    }
    .theme-btn {
      border: 1px solid var(--line); background: var(--glass-2); color: var(--ink);
      padding: 7px 13px; border-radius: 999px; font-size: 0.8rem; font-weight: 600;
      cursor: pointer; transition: all 0.2s ease;
    }
    .theme-btn:hover { border-color: var(--line-glow); }
    .input-wrap { position: relative; margin-bottom: 14px; }
    input[type="url"] {
      width: 100%; height: 50px; padding: 0 16px; border-radius: 14px;
      border: 1px solid var(--line); background: var(--glass-2); color: var(--ink);
      font-size: 0.96rem; outline: none; transition: border-color 0.2s ease, box-shadow 0.2s ease;
    }
    input[type="url"]:focus {
      border-color: var(--line-glow); box-shadow: 0 0 0 3px rgba(139, 92, 246, 0.16);
    }
    .actions-main {
      display: grid; grid-template-columns: 1.4fr 1fr; gap: 10px; margin-bottom: 10px;
    }
    .actions-sub { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
    .btn {
      height: 44px; border-radius: 12px; border: 1px solid var(--line);
      background: var(--glass-2); color: var(--ink); font-size: 0.88rem; font-weight: 600;
      cursor: pointer; transition: transform 0.14s ease, border-color 0.2s ease, box-shadow 0.2s ease;
    }
    .btn:hover:not(:disabled) { transform: translateY(-1px); border-color: var(--line-glow); }
    .btn:disabled { opacity: 0.55; cursor: not-allowed; }
    .btn.go {
      border: 0; background: linear-gradient(135deg, var(--neon), var(--neon-2));
      color: #ffffff; box-shadow: 0 10px 26px rgba(139, 92, 246, 0.34);
    }
    .btn.go:hover:not(:disabled) { box-shadow: 0 12px 30px rgba(168, 85, 247, 0.48); }
    .notice {
      margin-top: 16px; min-height: 20px; font-size: 0.86rem; color: var(--sub);
      display: flex; align-items: center; gap: 8px;
    }
    .notice.ok { color: var(--ok); }
    .notice.err { color: var(--err); }
    .gallery {
      margin-top: 16px; display: grid;
      grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px;
    }
    .tile {
      background: var(--glass-2); border: 1px solid var(--line); border-radius: 12px;
      padding: 8px; display: flex; flex-direction: column; gap: 6px;
    }
    .tile img, .tile video {
      width: 100%; height: 150px; object-fit: cover; border-radius: 8px; background: #090910;
    }
    .tile a {
      text-decoration: none; text-align: center; font-size: 0.78rem; font-weight: 600;
      color: #fff; background: linear-gradient(135deg, var(--neon), var(--neon-2));
      padding: 6px 8px; border-radius: 8px;
    }
    @media (max-width: 520px) {
      .actions-main { grid-template-columns: 1fr; }
      .actions-sub { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <main class="shell">
    <div class="top">
      <div class="brand">
        <span class="dot"></span>
        <span class="brand-title">Bpss HD</span>
        <span class="brand-tag">Video · Foto · Carrusel · Audio</span>
      </div>
      <button type="button" id="themeSwitch" class="theme-btn">Tema</button>
    </div>

    <div class="input-wrap">
      <input id="linkBox" type="url" placeholder="Pega el enlace aquí..." autocomplete="off">
    </div>

    <div class="actions-main">
      <button type="button" id="btnVideo" class="btn go">Descargar Video HD</button>
      <button type="button" id="btnPreview" class="btn">Ver Fotos / Carrusel</button>
    </div>

    <div class="actions-sub">
      <button type="button" id="btnPhotos" class="btn">Bajar Fotos</button>
      <button type="button" id="btnSlideshow" class="btn">Carrusel a MP4</button>
      <button type="button" id="btnAudio" class="btn">Extraer Audio</button>
    </div>

    <div id="statusLine" class="notice">Listo para descargar.</div>
    <div id="gallery" class="gallery"></div>
  </main>

  <script>
    const htmlRoot = document.documentElement;
    const themeSwitch = document.getElementById("themeSwitch");
    const linkBox = document.getElementById("linkBox");
    const statusLine = document.getElementById("statusLine");
    const gallery = document.getElementById("gallery");
    const allBtns = Array.from(document.querySelectorAll("button.btn"));

    let theme = localStorage.getItem("bpss_ui_theme") || "dark";
    function applyTheme(t) {
      theme = (t === "light") ? "light" : "dark";
      htmlRoot.setAttribute("data-theme", theme);
      try { localStorage.setItem("bpss_ui_theme", theme); } catch (_) {}
      themeSwitch.textContent = theme === "dark" ? "Modo Claro" : "Modo Oscuro";
    }
    applyTheme(theme);
    themeSwitch.addEventListener("click", () => applyTheme(theme === "dark" ? "light" : "dark"));

    function setBusy(busy, msg, stateClass = "") {
      allBtns.forEach(b => b.disabled = busy);
      statusLine.className = "notice" + (stateClass ? " " + stateClass : "");
      statusLine.textContent = msg;
    }

    function getUrl() {
      const val = linkBox.value.trim();
      if (!val) {
        linkBox.focus();
        setBusy(false, "Pega un enlace válido primero.", "err");
        return "";
      }
      return val;
    }

    function showGallery(items) {
      gallery.innerHTML = "";
      if (!Array.isArray(items) || !items.length) return;
      items.forEach((it, idx) => {
        const card = document.createElement("div");
        card.className = "tile";
        if (it.kind === "photo") {
          const img = document.createElement("img");
          img.src = it.url;
          img.alt = "Foto " + (idx + 1);
          const dl = document.createElement("a");
          dl.href = it.url;
          dl.download = `bpss_foto_${idx + 1}.jpg`;
          dl.target = "_blank";
          dl.rel = "noopener";
          dl.textContent = `Guardar #${idx + 1}`;
          card.appendChild(img);
          card.appendChild(dl);
        } else {
          const vid = document.createElement("video");
          vid.src = it.url;
          vid.controls = true;
          vid.muted = true;
          card.appendChild(vid);
        }
        gallery.appendChild(card);
      });
    }

    async function inspectUrl() {
      const url = getUrl();
      if (!url) return;
      gallery.innerHTML = "";
      setBusy(true, "Revisando contenido...");
      try {
        const r = await fetch("/api/v2/inspect?url=" + encodeURIComponent(url));
        const d = await r.json();
        if (!r.ok || !d.ok) {
          setBusy(false, d.error || "No se pudo revisar el enlace.", "err");
          return;
        }
        if (Array.isArray(d.items) && d.items.length > 0) {
          showGallery(d.items);
          setBusy(false, `Listo: ${d.items.length} elemento(s) encontrados.`, "ok");
        } else {
          setBusy(false, "Elemento detectado.", "ok");
        }
      } catch (_) {
        setBusy(false, "Error de conexión con el servidor local.", "err");
      }
    }

    async function savePhotos(photos, idPrefix) {
      let count = 0;
      for (let i = 0; i < photos.length; i++) {
        try {
          const resp = await fetch(photos[i]);
          if (!resp.ok) continue;
          const blob = await resp.blob();
          const ext = (photos[i].split("?")[0].match(/\.(jpg|jpeg|png|webp)$/i) || [".jpg"])[0];
          const a = document.createElement("a");
          a.href = URL.createObjectURL(blob);
          a.download = `bpss_${idPrefix || "media"}_${i + 1}${ext}`;
          document.body.appendChild(a);
          a.click();
          a.remove();
          setTimeout(() => URL.revokeObjectURL(a.href), 1500);
          count++;
        } catch (_) {}
      }
      return count;
    }

    async function runMode(mode) {
      const url = getUrl();
      if (!url) return;
      gallery.innerHTML = "";
      setBusy(true, mode === "media_mp4" ? "Generando MP4..." : "Procesando descarga...");
      try {
        const res = await fetch("/api/download", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url, mode })
        });
        const ct = res.headers.get("content-type") || "";
        if (res.ok && !ct.includes("application/json")) {
          const blob = await res.blob();
          const disp = res.headers.get("content-disposition") || "";
          const m = disp.match(/filename="?([^"]+)"?/i);
          const fallback = mode === "mp3" ? "bpss_audio.mp3" : "bpss_video.mp4";
          const fname = m ? m[1] : fallback;
          const a = document.createElement("a");
          a.href = URL.createObjectURL(blob);
          a.download = fname;
          document.body.appendChild(a);
          a.click();
          a.remove();
          setTimeout(() => URL.revokeObjectURL(a.href), 1500);
          setBusy(false, `Descargado: ${fname}`, "ok");
          return;
        }
        const data = await res.json();
        if (!res.ok || !data.ok) {
          setBusy(false, data.error || "No se pudo completar la descarga.", "err");
          return;
        }
        if (mode === "photo" && Array.isArray(data.photos) && data.photos.length > 0) {
          showGallery(data.photos.map(u => ({ url: u, kind: "photo" })));
          const saved = await savePhotos(data.photos, data.id);
          setBusy(false, `Fotos listas (${saved} guardadas).`, "ok");
          return;
        }
        setBusy(false, "Listo.", "ok");
      } catch (_) {
        setBusy(false, "No se pudo conectar con el servidor local.", "err");
      }
    }

    document.getElementById("btnVideo").addEventListener("click", () => runMode("mp4"));
    document.getElementById("btnPreview").addEventListener("click", inspectUrl);
    document.getElementById("btnPhotos").addEventListener("click", () => runMode("photo"));
    document.getElementById("btnSlideshow").addEventListener("click", () => runMode("media_mp4"));
    document.getElementById("btnAudio").addEventListener("click", () => runMode("mp3"));
  </script>
</body>
</html>
"""

def _find_ffmpeg():
    found = shutil.which("ffmpeg")
    if found:
        return found
    candidates = [
        r"C:\ffmpeg\bin\ffmpeg.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages"),
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
        if os.path.isdir(c):
            for root, _, files in os.walk(c):
                if "ffmpeg.exe" in files:
                    return os.path.join(root, "ffmpeg.exe")
    return "ffmpeg"

def resolve_cookiefile():
    cookies_b64 = os.environ.get("TIKTOK_COOKIES_B64", "").strip()
    if cookies_b64:
        try:
            raw = base64.b64decode(cookies_b64)
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".txt", prefix="tt_cookies_")
            tmp.write(raw)
            tmp.close()
            return tmp.name
        except Exception:
            return None
    cookies_file = os.environ.get("TIKTOK_COOKIES_FILE", "").strip()
    if cookies_file and os.path.exists(cookies_file):
        return cookies_file
    local_default = str(BASE_DIR / "cookies.txt")
    if os.path.exists(local_default):
        return local_default
    return None

def _is_image_url(candidate_url):
    if not candidate_url or not isinstance(candidate_url, str):
        return False
    clean = candidate_url.split("?", 1)[0].lower()
    return clean.endswith(IMAGE_EXTS)

def extract_photo_media(info):
    photos = []
    if not isinstance(info, dict):
        return photos

    def _add(u):
        if u and isinstance(u, str) and u.startswith(("http://", "https://")) and u not in photos:
            photos.append(u)

    entries = info.get("entries")
    if isinstance(entries, list):
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            nested = entry.get("entries")
            if isinstance(nested, list):
                for n in nested:
                    if isinstance(n, dict):
                        nu = n.get("url") or n.get("thumbnail")
                        if nu and (_is_image_url(nu) or (n.get("ext") or "").lower() in ("jpg", "jpeg", "png", "webp")):
                            _add(nu)
            e_url = entry.get("url") or entry.get("thumbnail")
            if e_url and (_is_image_url(e_url) or (entry.get("ext") or "").lower() in ("jpg", "jpeg", "png", "webp") or (entry.get("vcodec") or "").lower() == "none"):
                _add(e_url)

    formats = info.get("formats")
    if isinstance(formats, list):
        for fmt in formats:
            if not isinstance(fmt, dict):
                continue
            ext = (fmt.get("ext") or "").lower()
            fmt_url = fmt.get("url")
            if fmt_url and (ext in ("jpg", "jpeg", "png", "webp") or _is_image_url(fmt_url)):
                _add(fmt_url)

    thumbs = info.get("thumbnails")
    if isinstance(thumbs, list) and not photos:
        best_thumb = None
        best_score = -1
        for th in thumbs:
            if isinstance(th, dict) and th.get("url"):
                score = (th.get("width") or 0) * (th.get("height") or 0)
                if score > best_score:
                    best_score = score
                    best_thumb = th.get("url")
        if best_thumb:
            _add(best_thumb)

    thumb = info.get("thumbnail")
    if thumb and not photos:
        _add(thumb)

    return photos

def _download_remote_file(file_url, dest_path, headers=None, timeout=30):
    req = urllib.request.Request(
        file_url,
        headers=headers or {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(dest_path, "wb") as out_f:
        shutil.copyfileobj(resp, out_f)
    return os.path.exists(dest_path) and os.path.getsize(dest_path) > 0

def _image_to_hd_clip(img_path, clip_path, seconds=2, width=720, height=1280):
    ffmpeg_bin = _find_ffmpeg()
    vf_filter = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,"
        f"setsar=1,format=yuv420p"
    )
    cmd = [
        ffmpeg_bin, "-y",
        "-loop", "1",
        "-t", str(seconds),
        "-i", img_path,
        "-vf", vf_filter,
        "-r", "30",
        "-an",
        "-c:v", "libx264",
        "-threads", "1",
        "-preset", "ultrafast",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        clip_path,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def _video_to_hd_mp4(src_video_path, out_mp4_path, width=720, height=1280):
    ffmpeg_bin = _find_ffmpeg()
    vf_filter = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,"
        f"setsar=1,format=yuv420p"
    )
    cmd = [
        ffmpeg_bin, "-y",
        "-i", src_video_path,
        "-vf", vf_filter,
        "-r", "30",
        "-an",
        "-c:v", "libx264",
        "-threads", "1",
        "-preset", "ultrafast",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        out_mp4_path,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def render_media_to_mp4(info, tmp_dir, out_mp4_path, seconds_per_photo=2):
    downloaded_videos = [
        os.path.join(tmp_dir, f)
        for f in sorted(os.listdir(tmp_dir))
        if os.path.splitext(f)[1].lower() in VIDEO_EXTS and os.path.abspath(os.path.join(tmp_dir, f)) != os.path.abspath(out_mp4_path)
    ]
    photos = extract_photo_media(info)

    if len(photos) > 1:
        clips = []
        for idx, p_url in enumerate(photos, start=1):
            raw_img = os.path.join(tmp_dir, f"slide_{idx}.img")
            clip_mp4 = os.path.join(tmp_dir, f"slide_{idx}.mp4")
            try:
                if _download_remote_file(p_url, raw_img):
                    _image_to_hd_clip(raw_img, clip_mp4, seconds=seconds_per_photo)
                    if os.path.exists(clip_mp4) and os.path.getsize(clip_mp4) > 0:
                        clips.append(clip_mp4)
            except Exception:
                continue
        if clips:
            if len(clips) == 1:
                shutil.copyfile(clips[0], out_mp4_path)
                return os.path.exists(out_mp4_path), "carousel_single_slide"
            concat_list_path = os.path.join(tmp_dir, "carousel_list.txt")
            with open(concat_list_path, "w", encoding="utf-8") as lf:
                for c_path in clips:
                    safe_p = c_path.replace("\\", "/").replace("'", "'\\''")
                    lf.write(f"file '{safe_p}'\n")
            ffmpeg_bin = _find_ffmpeg()
            cmd_concat = [
                ffmpeg_bin, "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", concat_list_path,
                "-c:v", "libx264",
                "-threads", "1",
                "-preset", "ultrafast",
                "-crf", "20",
                "-pix_fmt", "yuv420p",
                "-movflags", "+faststart",
                out_mp4_path,
            ]
            subprocess.run(cmd_concat, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return os.path.exists(out_mp4_path), "carousel_slideshow"

    if downloaded_videos:
        norm_clip = os.path.join(tmp_dir, "norm_animated.mp4")
        _video_to_hd_mp4(downloaded_videos[0], norm_clip)
        if os.path.exists(norm_clip) and os.path.getsize(norm_clip) > 0:
            shutil.copyfile(norm_clip, out_mp4_path)
            return os.path.exists(out_mp4_path), "animated_photo_or_video"

    if len(photos) == 1:
        raw_img = os.path.join(tmp_dir, "single_photo.img")
        clip_mp4 = os.path.join(tmp_dir, "single_photo.mp4")
        if _download_remote_file(photos[0], raw_img):
            _image_to_hd_clip(raw_img, clip_mp4, seconds=seconds_per_photo)
            if os.path.exists(clip_mp4) and os.path.getsize(clip_mp4) > 0:
                shutil.copyfile(clip_mp4, out_mp4_path)
                return os.path.exists(out_mp4_path), "static_photo"

    return False, "no_media_found"

@app.get("/")
@app.get("/v2")
@app.get("/tiktokdescargarvideoenhd.com")
@app.get("/tiktokdescargarvideoenhd")
def index():
    return render_template_string(FUTURISTIC_PAGE)

@app.post("/api/download")
def api_download():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    mode = (data.get("mode") or "info").strip().lower()
    if not url:
        return jsonify({"ok": False, "error": "Falta el enlace."}), 400
    if mode not in ("info", "mp4", "mp3", "photo", "media_mp4"):
        return jsonify({"ok": False, "error": "Modo no válido."}), 400

    cookie_path = resolve_cookiefile()
    tmp_dir = tempfile.mkdtemp(prefix="tt_dl_")
    should_download = mode in ("mp4", "mp3", "media_mp4")
    ffmpeg_bin = _find_ffmpeg()

    ydl_opts = {
        "outtmpl": os.path.join(tmp_dir, "%(id)s.%(ext)s"),
        "skip_download": not should_download,
        "quiet": True,
        "no_warnings": True,
        "ffmpeg_location": ffmpeg_bin,
        "http_headers": {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        },
    }
    if cookie_path:
        ydl_opts["cookiefile"] = cookie_path
    if mode == "mp4":
        ydl_opts["format"] = "mp4/best"
    elif mode == "mp3":
        ydl_opts["format"] = "bestaudio/best"
        ydl_opts["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }]
    elif mode == "media_mp4":
        ydl_opts["format"] = "mp4/best"

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=should_download)

            if mode == "photo":
                shutil.rmtree(tmp_dir, ignore_errors=True)
                photos = extract_photo_media(info)
                return jsonify({
                    "ok": True,
                    "id": info.get("id") if isinstance(info, dict) else None,
                    "title": info.get("title") if isinstance(info, dict) else None,
                    "photos": photos,
                    "photo_count": len(photos),
                    "used_cookies": bool(cookie_path),
                })

            if mode == "media_mp4":
                info_dict = info if isinstance(info, dict) else {}
                rendered_mp4 = os.path.join(tmp_dir, f"tiktok_hd_{info_dict.get('id') or 'media'}.mp4")
                ok_render, media_kind = render_media_to_mp4(info_dict, tmp_dir, rendered_mp4)
                if not ok_render or not os.path.exists(rendered_mp4):
                    shutil.rmtree(tmp_dir, ignore_errors=True)
                    return jsonify({"ok": False, "error": "No se pudo convertir a MP4.", "detail": media_kind}), 502

                @after_this_request
                def cleanup_media(response):
                    shutil.rmtree(tmp_dir, ignore_errors=True)
                    return response

                return send_file(rendered_mp4, as_attachment=True, download_name=f"tiktok_{media_kind}_{info_dict.get('id') or 'media'}.mp4")

            if not should_download:
                info_dict = info if isinstance(info, dict) else {}
                shutil.rmtree(tmp_dir, ignore_errors=True)
                return jsonify({
                    "ok": True,
                    "id": info_dict.get("id"),
                    "title": info_dict.get("title"),
                    "uploader": info_dict.get("uploader"),
                    "duration": info_dict.get("duration"),
                    "used_cookies": bool(cookie_path),
                })

            files = [os.path.join(tmp_dir, f) for f in os.listdir(tmp_dir)]
            target_file = None
            if mode == "mp3":
                mp3s = [f for f in files if f.lower().endswith(".mp3")]
                target_file = mp3s[0] if mp3s else (files[0] if files else None)
            else:
                target_file = files[0] if files else None

            if not target_file or not os.path.exists(target_file):
                shutil.rmtree(tmp_dir, ignore_errors=True)
                return jsonify({"ok": False, "error": "No se generó el archivo descargado."}), 502

            @after_this_request
            def cleanup(response):
                shutil.rmtree(tmp_dir, ignore_errors=True)
                return response

            info_dict = info if isinstance(info, dict) else {}
            download_name = f"tiktok_{info_dict.get('id') or 'video'}{os.path.splitext(target_file)[1]}"
            return send_file(target_file, as_attachment=True, download_name=download_name)
    except Exception as exc:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        msg = str(exc)
        if "Unexpected response from webpage request" in msg and not cookie_path:
            msg = "La plataforma bloqueó la consulta desde esta IP o requiere cookies.txt en C:\\tiktok-dl."
        return jsonify({"ok": False, "error": msg, "used_cookies": bool(cookie_path)}), 502
    finally:
        if cookie_path and cookie_path.startswith(tempfile.gettempdir()) and os.path.exists(cookie_path):
            try:
                os.remove(cookie_path)
            except OSError:
                pass


def _v2_valid_url(u: str) -> bool:
    try:
        p = urlparse((u or "").strip())
        if p.scheme not in ("http", "https"):
            return False
        h = (p.hostname or "").lower()
        return any(h == x or h.endswith("." + x) for x in V2_HOSTS)
    except Exception:
        return False

def _v2_collect_items(info: dict) -> list:
    if not isinstance(info, dict):
        return []
    entries = info.get("entries")
    if isinstance(entries, list) and len(entries) > 0:
        items = []
        for e in entries:
            if not isinstance(e, dict):
                continue
            ext = (e.get("ext") or "").lower()
            vcodec = (e.get("vcodec") or "").lower()
            src = e.get("url") or e.get("thumbnail")
            if not src:
                continue
            is_photo = ext in ("jpg", "jpeg", "png", "webp") or _is_image_url(src) or vcodec == "none"
            items.append({"url": src, "kind": "photo" if is_photo else "mp4"})
        if items:
            return items

    ext = (info.get("ext") or "").lower()
    vcodec = (info.get("vcodec") or "").lower()
    src = info.get("url") or info.get("thumbnail")
    if not src:
        return []
    is_photo = ext in ("jpg", "jpeg", "png", "webp") or _is_image_url(src) or vcodec == "none"
    return [{"url": src, "kind": "photo" if is_photo else "mp4"}]

def _v2_detect_kind(info: dict) -> tuple:
    items = _v2_collect_items(info)
    if len(items) > 1:
        return "carousel", items
    if len(items) == 1:
        return items[0]["kind"], items
    return "mp4", []

@app.get("/api/v2/inspect")
def bpss_v2_inspect():
    url = (request.args.get("url") or "").strip()
    if not _v2_valid_url(url):
        return jsonify({"ok": False, "error": "URL no soportada (TikTok, Facebook, Twitter/X o Instagram)"}), 400
    cookie_path = resolve_cookiefile()
    opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": False,
        "format": "best[ext=mp4]/best",
        "http_headers": {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        },
    }
    if cookie_path:
        opts["cookiefile"] = cookie_path
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
        kind, items = _v2_detect_kind(info or {})
        if not items:
            return jsonify({"ok": False, "error": "No se encontró contenido descargable en el enlace."}), 422
        return jsonify({"ok": True, "kind": kind, "title": (info or {}).get("title") or "Media", "items": items})
    except Exception as exc:
        msg = str(exc)
        if "blocked" in msg.lower() or "ip" in msg.lower():
            msg = "La plataforma bloqueó la consulta desde esta IP o el enlace no es público."
        return jsonify({"ok": False, "error": msg}), 422
    finally:
        if cookie_path and cookie_path.startswith(tempfile.gettempdir()) and os.path.exists(cookie_path):
            try:
                os.remove(cookie_path)
            except OSError:
                pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
