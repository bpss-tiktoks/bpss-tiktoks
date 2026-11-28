import base64
import os
import shutil
import subprocess
import tempfile
import urllib.request
from flask import Flask, after_this_request, jsonify, render_template_string, request, send_file
import yt_dlp

app = Flask(__name__)

IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")
VIDEO_EXTS = (".mp4", ".mov", ".webm", ".mkv")

HTML_PAGE = """
<!doctype html>
<html lang="es" data-theme="dark">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Bpss TikToks</title>
  <style>
    :root {
      --bg: #0f1117;
      --surface: #181c26;
      --surface-2: #222836;
      --text: #eef2f7;
      --muted: #9aa4b8;
      --border: rgba(255, 255, 255, 0.09);
      --accent: #7c6cf0;
      --accent-soft: rgba(124, 108, 240, 0.16);
      --accent-text: #ffffff;
      --shadow: 0 10px 28px rgba(0, 0, 0, 0.28);
    }

    html[data-theme="light"] {
      --bg: #f0f2f5;
      --surface: #ffffff;
      --surface-2: #f5f7fa;
      --text: #1c1e21;
      --muted: #606770;
      --border: rgba(28, 30, 33, 0.10);
      --accent: #4f6ef7;
      --accent-soft: rgba(79, 110, 247, 0.12);
      --accent-text: #ffffff;
      --shadow: 0 8px 24px rgba(15, 23, 42, 0.07);
    }

    html[data-theme="pink"] {
      --bg: #1a1218;
      --surface: #251922;
      --surface-2: #31212d;
      --text: #f8eff5;
      --muted: #c2a7b9;
      --border: rgba(244, 143, 177, 0.16);
      --accent: #d977a6;
      --accent-soft: rgba(217, 119, 166, 0.18);
      --accent-text: #fff9fc;
      --shadow: 0 10px 28px rgba(0, 0, 0, 0.30);
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      min-height: 100vh;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, Arial, sans-serif;
      background: var(--bg);
      color: var(--text);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 24px 16px;
      transition: background 0.22s ease, color 0.22s ease;
    }

    .card {
      width: 100%;
      max-width: 660px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 18px;
      padding: 24px;
      box-shadow: var(--shadow);
    }

    .top-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 18px;
    }

    .brand-wrap {
      display: flex;
      align-items: center;
      gap: 10px;
    }

    .pulse-dot {
      width: 10px;
      height: 10px;
      border-radius: 999px;
      background: var(--accent);
      box-shadow: 0 0 0 5px var(--accent-soft);
    }

    h1 {
      margin: 0;
      font-size: 1.2rem;
      font-weight: 700;
      letter-spacing: -0.01em;
    }

    .theme-pills {
      display: inline-flex;
      gap: 6px;
      background: var(--surface-2);
      padding: 4px;
      border-radius: 999px;
      border: 1px solid var(--border);
    }

    .theme-btn {
      border: none;
      background: transparent;
      color: var(--muted);
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.18s ease;
    }

    .theme-btn.active {
      background: var(--accent);
      color: var(--accent-text);
    }

    .field-row {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      margin-bottom: 14px;
    }

    input[type="url"] {
      flex: 1;
      min-width: 220px;
      padding: 13px 16px;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      font-size: 14.5px;
      outline: none;
      transition: border-color 0.18s ease, box-shadow 0.18s ease;
    }

    input[type="url"]:focus {
      border-color: var(--accent);
      box-shadow: 0 0 0 3px var(--accent-soft);
    }

    select#mode {
      padding: 13px 14px;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      font-size: 14px;
      cursor: pointer;
      outline: none;
    }

    .actions {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 10px;
      margin-top: 8px;
    }

    .btn {
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      padding: 12px 14px;
      border-radius: 12px;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
      transition: transform 0.12s ease, background 0.18s ease, border-color 0.18s ease;
    }

    .btn:hover {
      border-color: var(--accent);
      background: var(--accent-soft);
    }

    .btn:active {
      transform: scale(0.99);
    }

    .btn.primary {
      background: var(--accent);
      color: var(--accent-text);
      border-color: transparent;
    }

    .btn.primary:hover {
      opacity: 0.94;
      background: var(--accent);
    }

    pre#out {
      margin: 18px 0 0;
      padding: 14px 16px;
      border-radius: 14px;
      background: var(--surface-2);
      border: 1px solid var(--border);
      color: var(--text);
      font-size: 13px;
      line-height: 1.45;
      overflow-x: auto;
      white-space: pre-wrap;
    }
  </style>
</head>
<body>
  <div class="card">
    <div class="top-bar">
      <div class="brand-wrap">
        <span class="pulse-dot"></span>
        <h1>Bpss TikToks</h1>
      </div>
      <div class="theme-pills" role="group" aria-label="Temas">
        <button type="button" class="theme-btn active" data-theme-val="dark">Oscuro</button>
        <button type="button" class="theme-btn" data-theme-val="light">Claro</button>
        <button type="button" class="theme-btn" data-theme-val="pink">Rosa</button>
      </div>
    </div>

    <form id="dlForm">
      <div class="field-row">
        <input type="url" id="url" name="url" placeholder="Pega enlace de TikTok" required>
        <select id="mode" name="mode" aria-label="Formato">
          <option value="mp4">MP4</option>
          <option value="mp3">MP3</option>
          <option value="photo">Foto</option>
          <option value="media_mp4">Foto / Carrusel -> MP4 HD</option>
          <option value="info">Info</option>
        </select>
      </div>

      <div class="actions">
        <button type="submit" id="mainSubmitBtn" class="btn primary">Descarga</button>
        <button type="button" id="btnMp4" class="btn">MP4</button>
        <button type="button" id="btnMp3" class="btn">MP3</button>
      </div>
    </form>

    <pre id="out">Listo para probar un enlace.</pre>
  </div>

  <script>
    const rootEl = document.documentElement;
    const themeBtns = document.querySelectorAll('.theme-btn');
    const savedTheme = localStorage.getItem('bpss_theme') || 'dark';

    function applyTheme(theme) {
      rootEl.setAttribute('data-theme', theme);
      localStorage.setItem('bpss_theme', theme);
      themeBtns.forEach((b) => {
        b.classList.toggle('active', b.getAttribute('data-theme-val') === theme);
      });
    }

    applyTheme(savedTheme);
    themeBtns.forEach((btn) => {
      btn.addEventListener('click', () => applyTheme(btn.getAttribute('data-theme-val')));
    });

    const formEl = document.getElementById('dlForm');
    const urlInput = document.getElementById('url');
    const modeSelect = document.getElementById('mode');
    const outEl = document.getElementById('out');

    async function runDownload(selectedMode) {
      const url = urlInput.value.trim();
      if (!url) {
        urlInput.focus();
        outEl.textContent = JSON.stringify({ ok: false, error: 'Pega un enlace de TikTok.' }, null, 2);
        return;
      }
      const mode = selectedMode || modeSelect.value;
      modeSelect.value = mode;
      outEl.textContent = 'Procesando...';

      try {
        const res = await fetch('/api/download', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ url, mode })
        });
        const contentType = res.headers.get('content-type') || '';
        if (res.ok && !contentType.includes('application/json')) {
          const blob = await res.blob();
          const disp = res.headers.get('content-disposition') || '';
          const match = disp.match(/filename="?([^"]+)"?/i);
          const fallbackName = mode === 'mp3' ? 'tiktok.mp3' : 'tiktok.mp4';
          const filename = match ? match[1] : fallbackName;
          const a = document.createElement('a');
          a.href = URL.createObjectURL(blob);
          a.download = filename;
          document.body.appendChild(a);
          a.click();
          a.remove();
          URL.revokeObjectURL(a.href);
          outEl.textContent = JSON.stringify({ ok: true, downloaded: filename }, null, 2);
          return;
        }
        const data = await res.json();
        outEl.textContent = JSON.stringify(data, null, 2);
      } catch (err) {
        outEl.textContent = JSON.stringify({ ok: false, error: String(err) }, null, 2);
      }
    }

    formEl.addEventListener('submit', (e) => {
      e.preventDefault();
      runDownload(modeSelect.value);
    });

    document.getElementById('btnMp4').addEventListener('click', () => runDownload('mp4'));
    document.getElementById('btnMp3').addEventListener('click', () => runDownload('mp3'));
  </script>
</body>
</html>
"""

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

    local_default = os.path.join(os.path.dirname(__file__), "cookies.txt")
    if os.path.exists(local_default):
        return local_default

    return None

def _is_image_url(candidate_url):
    if not candidate_url or not isinstance(candidate_url, str):
        return False
    clean = candidate_url.split("?", 1)[0].lower()
    return clean.endswith(IMAGE_EXTS)

def extract_photo_media(info):
    """Funcion extra separada para detectar fotos/carruseles reales sin mezclar audio."""
    photos = []
    if not isinstance(info, dict):
        return photos

    entries = info.get("entries")
    if isinstance(entries, list):
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            e_url = entry.get("url")
            if e_url and (_is_image_url(e_url) or entry.get("ext", "").lower() in ("jpg", "jpeg", "png", "webp")):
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

def _image_to_hd_clip(img_path, clip_path, seconds=3, width=1080, height=1920):
    vf_filter = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,"
        f"setsar=1,format=yuv420p"
    )
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1",
        "-t", str(seconds),
        "-i", img_path,
        "-vf", vf_filter,
        "-r", "30",
        "-an",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        clip_path,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def _video_to_hd_mp4(src_video_path, out_mp4_path, width=1080, height=1920):
    vf_filter = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,"
        f"setsar=1,format=yuv420p"
    )
    cmd = [
        "ffmpeg", "-y",
        "-i", src_video_path,
        "-vf", vf_filter,
        "-r", "30",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "19",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        out_mp4_path,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def render_media_to_mp4(info, tmp_dir, out_mp4_path, seconds_per_photo=3):
    """
    Funcion adicional enlazada a /api/download para convertir:
    1) Foto animada / clip existente -> MP4 alta resolucion.
    2) Carrusel de fotos -> MP4 alta resolucion pasando una por una.
    3) Foto estatica -> MP4 alta resolucion.
    """
    downloaded_videos = [
        os.path.join(tmp_dir, f)
        for f in sorted(os.listdir(tmp_dir))
        if os.path.splitext(f)[1].lower() in VIDEO_EXTS
    ]
    if downloaded_videos:
        _video_to_hd_mp4(downloaded_videos[0], out_mp4_path)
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

    cmd_concat = [
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", concat_list_path,
        "-c:v", "libx264",
        "-preset", "veryfast",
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
        return jsonify({"ok": False, "error": "Falta el enlace de TikTok."}), 400
    if mode not in ("info", "mp4", "mp3", "photo", "media_mp4"):
        return jsonify({"ok": False, "error": "Modo no valido. Usa info, mp4, mp3, photo o media_mp4."}), 400

    cookie_path = resolve_cookiefile()
    tmp_dir = tempfile.mkdtemp(prefix="tt_dl_")
    should_download = mode in ("mp4", "mp3", "media_mp4")

    ydl_opts = {
        "outtmpl": os.path.join(tmp_dir, "%(id)s.%(ext)s"),
        "skip_download": not should_download,
        "quiet": True,
        "no_warnings": True,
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
                    "used_cookies": bool(cookie_path)
                })

            if mode == "media_mp4":
                rendered_mp4 = os.path.join(tmp_dir, f"tiktok_hd_{info.get('id') or 'media'}.mp4")
                try:
                    ok_render, media_kind = render_media_to_mp4(info, tmp_dir, rendered_mp4)
                except Exception as media_exc:
                    shutil.rmtree(tmp_dir, ignore_errors=True)
                    return jsonify({
                        "ok": False,
                        "error": f"Fallo en render_media_to_mp4: {media_exc}",
                        "detail": "exception"
                    }), 502
                if not ok_render or not os.path.exists(rendered_mp4):
                    shutil.rmtree(tmp_dir, ignore_errors=True)
                    return jsonify({
                        "ok": False,
                        "error": "No se pudo convertir la foto/carrusel/animacion a MP4.",
                        "detail": media_kind
                    }), 502

                @after_this_request
                def cleanup_media(response):
                    shutil.rmtree(tmp_dir, ignore_errors=True)
                    return response

                download_name = f"tiktok_{media_kind}_{info.get('id') or 'media'}.mp4"
                return send_file(rendered_mp4, as_attachment=True, download_name=download_name)

            if not should_download:
                shutil.rmtree(tmp_dir, ignore_errors=True)
                return jsonify({
                    "ok": True,
                    "id": info.get("id"),
                    "title": info.get("title"),
                    "uploader": info.get("uploader"),
                    "duration": info.get("duration"),
                    "used_cookies": bool(cookie_path)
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
            hint = "TikTok bloqueo la peticion desde la IP del servidor. Configura TIKTOK_COOKIES_B64 en Render."
        return jsonify({
            "ok": False,
            "error": msg,
            "hint": hint,
            "used_cookies": bool(cookie_path)
        }), 502
    finally:
        if cookie_path and cookie_path.startswith(tempfile.gettempdir()) and os.path.exists(cookie_path):
            try:
                os.remove(cookie_path)
            except OSError:
                pass

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
