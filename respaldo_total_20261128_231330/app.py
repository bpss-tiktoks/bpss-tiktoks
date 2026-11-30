import base64
import os
import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path
from urllib.parse import urlparse
from flask import Flask, after_this_request, jsonify, render_template_string, request, send_file, send_from_directory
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

HTML_PAGE = """<!doctype html>
<html lang="es" data-theme="dark">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Bpss TikToks</title>
  <style>
    :root {
      --bg: #18191a;
      --surface: #242526;
      --surface-2: #3a3b3c;
      --text: #e4e6eb;
      --muted: #b0b3b8;
      --border: rgba(255, 255, 255, 0.10);
      --accent: #2d88ff;
      --accent-hover: #3b93ff;
      --accent-soft: rgba(45, 136, 255, 0.16);
      --accent-text: #ffffff;
      --shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
    }
    html[data-theme="light"] {
      --bg: #f0f2f5;
      --surface: #ffffff;
      --surface-2: #f0f2f5;
      --text: #050505;
      --muted: #65676b;
      --border: rgba(0, 0, 0, 0.10);
      --accent: #1877f2;
      --accent-hover: #166fe5;
      --accent-soft: rgba(24, 119, 242, 0.12);
      --accent-text: #ffffff;
      --shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
    }
    html[data-theme="pink"] {
      --bg: #22161e;
      --surface: #2f1f2a;
      --surface-2: #412b3a;
      --text: #f7eef4;
      --muted: #c9b0c0;
      --border: rgba(244, 143, 177, 0.18);
      --accent: #e06c9f;
      --accent-hover: #e87dad;
      --accent-soft: rgba(224, 108, 159, 0.18);
      --accent-text: #ffffff;
      --shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      font-family: Segoe UI, system-ui, -apple-system, Roboto, Helvetica, Arial, sans-serif;
      background: var(--bg);
      color: var(--text);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 20px 14px;
      transition: background 0.2s ease, color 0.2s ease;
    }
    .card {
      position: relative;
      width: 100%;
      max-width: 720px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 22px 22px 20px;
      box-shadow: var(--shadow);
    }
    .header-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding-right: 52px;
      margin-bottom: 16px;
    }
    h1 { margin: 0; font-size: 1.25rem; font-weight: 700; }
    .theme-badge {
      font-size: 0.78rem;
      color: var(--muted);
      background: var(--surface-2);
      padding: 4px 10px;
      border-radius: 999px;
      border: 1px solid var(--border);
    }
    .theme-circle-btn {
      position: fixed;
      top: 18px;
      right: 18px;
      width: 44px;
      height: 44px;
      border-radius: 50%;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      box-shadow: var(--shadow);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      z-index: 20;
    }
    .theme-circle-btn svg { width: 20px; height: 20px; fill: currentColor; }
    .input-group { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; }
    input[type="url"] {
      flex: 1;
      min-width: 220px;
      height: 42px;
      padding: 0 14px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      font-size: 0.95rem;
      outline: none;
    }
    select#mode {
      height: 42px;
      padding: 0 12px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      font-size: 0.92rem;
      cursor: pointer;
    }
    .btn-row { display: grid; grid-template-columns: 1.4fr 1fr 1fr 1fr; gap: 8px; }
    .btn {
      height: 40px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      font-size: 0.9rem;
      font-weight: 600;
      cursor: pointer;
    }
    .btn:hover { background: var(--accent-soft); border-color: var(--accent); }
    .btn.primary { background: var(--accent); color: var(--accent-text); border-color: transparent; }
    .btn.primary:hover { background: var(--accent-hover); }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(165px, 1fr));
      gap: 10px;
      margin-top: 14px;
    }
    .item {
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 8px;
      font-size: 0.8rem;
    }
    .item img, .item video {
      width: 100%;
      height: 145px;
      object-fit: cover;
      border-radius: 6px;
      display: block;
      margin-bottom: 6px;
    }
    pre#out {
      margin: 14px 0 0;
      padding: 12px 14px;
      border-radius: 8px;
      background: var(--surface-2);
      border: 1px solid var(--border);
      color: var(--text);
      font-size: 0.82rem;
      line-height: 1.45;
      max-height: 260px;
      overflow: auto;
      white-space: pre-wrap;
    }
  </style>
</head>
<body>
  <button type="button" id="themeToggleBtn" class="theme-circle-btn" title="Cambiar tema" aria-label="Cambiar tema">
    <svg id="themeIcon" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 3a9 9 0 1 0 9 9c0-.46-.04-.92-.1-1.36a5.39 5.39 0 0 1-4.4 2.26 5.4 5.4 0 0 1-3.14-9.8c-.44-.06-.9-.1-1.36-.1z"/>
    </svg>
  </button>

  <div class="card">
    <div class="header-row">
      <h1>Bpss TikToks</h1>
      <span id="themeBadge" class="theme-badge">Oscuro</span>
    </div>

    <form id="dlForm">
      <div class="input-group">
        <input type="url" id="url" name="url" placeholder="Pega enlace de TikTok, Instagram, Facebook o X..." required>
        <select id="mode" name="mode" aria-label="Formato">
          <option value="mp4">Video (MP4)</option>
          <option value="mp3">Audio (MP3)</option>
          <option value="photo">Foto / Carrusel</option>
          <option value="media_mp4">Foto / Carrusel -> MP4</option>
          <option value="info">Info</option>
        </select>
      </div>

      <div class="btn-row">
        <button type="submit" id="mainBtn" class="btn primary">Descargar</button>
        <button type="button" id="btnInspect" class="btn">Ver / Carrusel</button>
        <button type="button" id="btnMp4" class="btn">MP4</button>
        <button type="button" id="btnMp3" class="btn">MP3</button>
      </div>
    </form>

    <div id="mediaGrid" class="grid"></div>
    <pre id="out">Listo.</pre>
  </div>

  <script>
    const THEMES = ["dark", "light", "pink"];
    const THEME_LABELS = { dark: "Oscuro", light: "Claro", pink: "Rosa" };
    const THEME_ICONS = {
      dark: '<path d="M12 3a9 9 0 1 0 9 9c0-.46-.04-.92-.1-1.36a5.39 5.39 0 0 1-4.4 2.26 5.4 5.4 0 0 1-3.14-9.8c-.44-.06-.9-.1-1.36-.1z"/>',
      light: '<path d="M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10zm0-5a1 1 0 0 1 1 1v1a1 1 0 1 1-2 0V3a1 1 0 0 1 1-1zm0 17a1 1 0 0 1 1 1v1a1 1 0 1 1-2 0v-1a1 1 0 0 1 1-1z"/>',
      pink: '<path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z"/>'
    };
    const rootEl = document.documentElement;
    const badgeEl = document.getElementById("themeBadge");
    const iconEl = document.getElementById("themeIcon");
    const toggleBtn = document.getElementById("themeToggleBtn");
    let currentTheme = localStorage.getItem("bpss_theme") || "dark";
    if (!THEMES.includes(currentTheme)) currentTheme = "dark";
    function setTheme(name) {
      currentTheme = THEMES.includes(name) ? name : "dark";
      rootEl.setAttribute("data-theme", currentTheme);
      try { localStorage.setItem("bpss_theme", currentTheme); } catch (e) {}
      badgeEl.textContent = THEME_LABELS[currentTheme];
      iconEl.innerHTML = THEME_ICONS[currentTheme];
    }
    setTheme(currentTheme);
    toggleBtn.addEventListener("click", () => {
      setTheme(THEMES[(THEMES.indexOf(currentTheme) + 1) % THEMES.length]);
    });

    const formEl = document.getElementById("dlForm");
    const urlInput = document.getElementById("url");
    const modeSelect = document.getElementById("mode");
    const gridEl = document.getElementById("mediaGrid");
    const outEl = document.getElementById("out");

    function renderGallery(items) {
      gridEl.innerHTML = "";
      if (!Array.isArray(items) || items.length === 0) return;
      items.forEach((it, idx) => {
        const card = document.createElement("div");
        card.className = "item";
        if (it.kind === "photo") {
          card.innerHTML = `<img src="${it.url}" alt="Foto ${idx + 1}"><div>Foto #${idx + 1}</div><a href="${it.url}" download="foto_${idx + 1}.jpg" style="color:var(--accent)">Abrir / Guardar</a>`;
        } else {
          card.innerHTML = `<video src="${it.url}" controls muted></video><div>Video #${idx + 1}</div>`;
        }
        gridEl.appendChild(card);
      });
    }

    async function inspectMedia() {
      const url = urlInput.value.trim();
      if (!url) {
        urlInput.focus();
        outEl.textContent = JSON.stringify({ ok: false, error: "Pega un enlace primero." }, null, 2);
        return;
      }
      gridEl.innerHTML = "";
      outEl.textContent = "Inspeccionando contenido...";
      try {
        const r = await fetch("/api/v2/inspect?url=" + encodeURIComponent(url));
        const d = await r.json();
        outEl.textContent = JSON.stringify(d, null, 2);
        if (d.ok && Array.isArray(d.items)) renderGallery(d.items);
      } catch (err) {
        outEl.textContent = JSON.stringify({ ok: false, error: String(err) }, null, 2);
      }
    }

    async function triggerPhotoDownloads(photos, baseId) {
      let saved = 0;
      for (let i = 0; i < photos.length; i++) {
        try {
          const resp = await fetch(photos[i]);
          if (!resp.ok) continue;
          const blob = await resp.blob();
          const extMatch = (photos[i].split("?")[0].match(/\.(jpg|jpeg|png|webp)$/i) || [".jpg"])[0];
          const a = document.createElement("a");
          a.href = URL.createObjectURL(blob);
          a.download = `bpss_${baseId || "foto"}_${i + 1}${extMatch}`;
          document.body.appendChild(a);
          a.click();
          a.remove();
          setTimeout(() => URL.revokeObjectURL(a.href), 1500);
          saved += 1;
        } catch (_) {}
      }
      return saved;
    }

    async function runDownload(selectedMode) {
      const url = urlInput.value.trim();
      if (!url) {
        urlInput.focus();
        outEl.textContent = JSON.stringify({ ok: false, error: "Pega un enlace primero." }, null, 2);
        return;
      }
      const mode = selectedMode || modeSelect.value;
      modeSelect.value = mode;
      gridEl.innerHTML = "";
      outEl.textContent = "Procesando...";
      try {
        const res = await fetch("/api/download", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url, mode })
        });
        const contentType = res.headers.get("content-type") || "";
        if (res.ok && !contentType.includes("application/json")) {
          const blob = await res.blob();
          const disp = res.headers.get("content-disposition") || "";
          const match = disp.match(/filename="?([^"]+)"?/i);
          const fallbackName = mode === "mp3" ? "audio.mp3" : "video.mp4";
          const filename = match ? match[1] : fallbackName;
          const a = document.createElement("a");
          a.href = URL.createObjectURL(blob);
          a.download = filename;
          document.body.appendChild(a);
          a.click();
          a.remove();
          setTimeout(() => URL.revokeObjectURL(a.href), 1500);
          outEl.textContent = JSON.stringify({ ok: true, downloaded: filename }, null, 2);
          return;
        }
        const data = await res.json();
        if (res.ok && mode === "photo" && Array.isArray(data.photos) && data.photos.length > 0) {
          data.downloaded_files = await triggerPhotoDownloads(data.photos, data.id);
          renderGallery(data.photos.map((u) => ({ url: u, kind: "photo" })));
        }
        outEl.textContent = JSON.stringify(data, null, 2);
      } catch (err) {
        outEl.textContent = JSON.stringify({ ok: false, error: String(err) }, null, 2);
      }
    }

    formEl.addEventListener("submit", (e) => {
      e.preventDefault();
      runDownload(modeSelect.value);
    });
    document.getElementById("btnInspect").addEventListener("click", inspectMedia);
    document.getElementById("btnMp4").addEventListener("click", () => runDownload("mp4"));
    document.getElementById("btnMp3").addEventListener("click", () => runDownload("mp3"));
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
    entries = info.get("entries")
    if isinstance(entries, list):
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            e_url = entry.get("url") or entry.get("thumbnail")
            if e_url and (_is_image_url(e_url) or (entry.get("ext") or "").lower() in ("jpg", "jpeg", "png", "webp")):
                if e_url not in photos:
                    photos.append(e_url)
    formats = info.get("formats")
    if isinstance(formats, list):
        for fmt in formats:
            if not isinstance(fmt, dict):
                continue
            ext = (fmt.get("ext") or "").lower()
            fmt_url = fmt.get("url")
            if fmt_url and (ext in ("jpg", "jpeg", "png", "webp") or _is_image_url(fmt_url)):
                if fmt_url not in photos:
                    photos.append(fmt_url)
    thumb = info.get("thumbnail")
    if thumb and _is_image_url(thumb) and thumb not in photos:
        photos.append(thumb)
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

def render_media_to_mp4(info, tmp_dir, out_mp4_path, seconds_per_photo=2):
    downloaded_videos = [
        os.path.join(tmp_dir, f)
        for f in sorted(os.listdir(tmp_dir))
        if os.path.splitext(f)[1].lower() in VIDEO_EXTS
    ]
    if downloaded_videos:
        shutil.copyfile(downloaded_videos[0], out_mp4_path)
        return os.path.exists(out_mp4_path), "animated_photo_or_video"

    photos = extract_photo_media(info)
    if not photos:
        return False, "no_media_found"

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

    if not clips:
        return False, "photo_render_failed"

    if len(clips) == 1:
        shutil.copyfile(clips[0], out_mp4_path)
        return os.path.exists(out_mp4_path), "static_photo"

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

@app.get("/")
def index():
    return render_template_string(HTML_PAGE)

@app.post("/api/download")
def api_download():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    mode = (data.get("mode") or "info").strip().lower()
    if not url:
        return jsonify({"ok": False, "error": "Falta el enlace."}), 400
    if mode not in ("info", "mp4", "mp3", "photo", "media_mp4"):
        return jsonify({"ok": False, "error": "Modo no valido."}), 400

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
                    "id": info.get("id"),
                    "title": info.get("title"),
                    "photos": photos,
                    "photo_count": len(photos),
                    "used_cookies": bool(cookie_path),
                })

            if mode == "media_mp4":
                rendered_mp4 = os.path.join(tmp_dir, f"tiktok_hd_{info.get('id') or 'media'}.mp4")
                ok_render, media_kind = render_media_to_mp4(info, tmp_dir, rendered_mp4)
                if not ok_render or not os.path.exists(rendered_mp4):
                    shutil.rmtree(tmp_dir, ignore_errors=True)
                    return jsonify({"ok": False, "error": "No se pudo convertir a MP4.", "detail": media_kind}), 502

                @after_this_request
                def cleanup_media(response):
                    shutil.rmtree(tmp_dir, ignore_errors=True)
                    return response

                return send_file(rendered_mp4, as_attachment=True, download_name=f"tiktok_{media_kind}_{info.get('id') or 'media'}.mp4")

            if not should_download:
                shutil.rmtree(tmp_dir, ignore_errors=True)
                return jsonify({
                    "ok": True,
                    "id": info.get("id"),
                    "title": info.get("title"),
                    "uploader": info.get("uploader"),
                    "duration": info.get("duration"),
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
                return jsonify({"ok": False, "error": "No se genero el archivo descargado."}), 502

            @after_this_request
            def cleanup(response):
                shutil.rmtree(tmp_dir, ignore_errors=True)
                return response

            download_name = f"tiktok_{info.get('id') or 'video'}{os.path.splitext(target_file)[1]}"
            return send_file(target_file, as_attachment=True, download_name=download_name)
    except Exception as exc:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        msg = str(exc)
        hint = None
        if "Unexpected response from webpage request" in msg and not cookie_path:
            hint = "La plataforma bloqueo la consulta desde esta IP. Coloca cookies.txt en C:\\tiktok-dl si hace falta."
        return jsonify({"ok": False, "error": msg, "hint": hint, "used_cookies": bool(cookie_path)}), 502
    finally:
        if cookie_path and cookie_path.startswith(tempfile.gettempdir()) and os.path.exists(cookie_path):
            try:
                os.remove(cookie_path)
            except OSError:
                pass


# --- RUTAS COMPATIBLES /V2 Y /API/V2/* ---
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

@app.get("/v2")
def bpss_v2_page():
    return render_template_string(HTML_PAGE)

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
            return jsonify({"ok": False, "error": "No se encontro contenido descargable en el enlace."}), 422
        return jsonify({"ok": True, "kind": kind, "title": (info or {}).get("title") or "Media", "items": items})
    except Exception as exc:
        msg = str(exc)
        if "blocked" in msg.lower() or "ip" in msg.lower():
            msg = "La plataforma bloqueo la consulta desde esta IP o el enlace no es publico."
        return jsonify({"ok": False, "error": msg}), 422
    finally:
        if cookie_path and cookie_path.startswith(tempfile.gettempdir()) and os.path.exists(cookie_path):
            try:
                os.remove(cookie_path)
            except OSError:
                pass

@app.get("/api/v2/download")
def bpss_v2_download():
    url = (request.args.get("url") or "").strip()
    mode = (request.args.get("mode") or "mp4").strip().lower()
    if not _v2_valid_url(url):
        return jsonify({"ok": False, "error": "URL no soportada"}), 400
    if mode not in ("mp4", "audio", "photo", "carousel"):
        return jsonify({"ok": False, "error": "Modo no valido"}), 400

    cookie_path = resolve_cookiefile()
    tmp_dir = tempfile.mkdtemp(prefix="v2_dl_")
    ffmpeg_bin = _find_ffmpeg()

    try:
        if mode in ("photo", "carousel"):
            opts_info = {
                "quiet": True,
                "no_warnings": True,
                "skip_download": True,
                "noplaylist": False,
                "http_headers": {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
                },
            }
            if cookie_path:
                opts_info["cookiefile"] = cookie_path
            with yt_dlp.YoutubeDL(opts_info) as ydl:
                info = ydl.extract_info(url, download=False)
            items = _v2_collect_items(info or {})
            photos = [it["url"] for it in items if it.get("url")]
            if not photos:
                shutil.rmtree(tmp_dir, ignore_errors=True)
                return jsonify({"ok": False, "error": "No se encontraron fotos o elementos de carrusel."}), 422
            saved_files = []
            for idx, p_url in enumerate(photos, start=1):
                ext = ".jpg"
                for e in IMAGE_EXTS:
                    if p_url.split("?", 1)[0].lower().endswith(e):
                        ext = e
                        break
                dest = os.path.join(tmp_dir, f"item_{idx:02d}{ext}")
                if _download_remote_file(p_url, dest):
                    saved_files.append(dest)
            if not saved_files:
                shutil.rmtree(tmp_dir, ignore_errors=True)
                return jsonify({"ok": False, "error": "No se pudieron descargar las imagenes."}), 422

            @after_this_request
            def cleanup_imgs(response):
                shutil.rmtree(tmp_dir, ignore_errors=True)
                return response

            return send_file(saved_files[0], as_attachment=True, download_name=os.path.basename(saved_files[0]))

        opts_dl = {
            "outtmpl": os.path.join(tmp_dir, "%(id)s.%(ext)s"),
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "ffmpeg_location": ffmpeg_bin,
            "http_headers": {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            },
        }
        if cookie_path:
            opts_dl["cookiefile"] = cookie_path
        if mode == "audio":
            opts_dl["format"] = "bestaudio/best"
            opts_dl["postprocessors"] = [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }]
        else:
            opts_dl["format"] = "mp4/best"

        with yt_dlp.YoutubeDL(opts_dl) as ydl:
            info = ydl.extract_info(url, download=True)

        files = [os.path.join(tmp_dir, f) for f in os.listdir(tmp_dir)]
        if mode == "audio":
            mp3s = [f for f in files if f.lower().endswith(".mp3")]
            target = mp3s[0] if mp3s else (files[0] if files else None)
        else:
            target = files[0] if files else None

        if not target or not os.path.exists(target):
            shutil.rmtree(tmp_dir, ignore_errors=True)
            return jsonify({"ok": False, "error": "No se genero el archivo."}), 422

        @after_this_request
        def cleanup_v2(response):
            shutil.rmtree(tmp_dir, ignore_errors=True)
            return response

        dl_name = f"media_{(info or {}).get('id') or 'v2'}{os.path.splitext(target)[1]}"
        return send_file(target, as_attachment=True, download_name=dl_name)
    except Exception as exc:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        msg = str(exc)
        if "blocked" in msg.lower() or "ip" in msg.lower():
            msg = "La plataforma bloqueo la descarga desde esta IP o el enlace no es publico."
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
