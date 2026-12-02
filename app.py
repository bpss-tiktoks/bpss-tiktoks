import os
import re
import shutil
from pathlib import Path
from urllib.parse import quote
from flask import Flask, jsonify, make_response, render_template_string, request, send_from_directory
import yt_dlp

BASE_DIR = Path(__file__).resolve().parent
DL_DIR = BASE_DIR / "downloads"
DL_DIR.mkdir(parents=True, exist_ok=True)

def find_ffmpeg():
    candidates = [
        shutil.which("ffmpeg"),
        str(BASE_DIR / "ffmpeg_bin" / "ffmpeg.exe"),
        str(BASE_DIR / "ffmpeg.exe"),
        r"C:\tiktok_dl_backup_antes_limpiar\ffmpeg_bin\ffmpeg.exe",
    ]
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    return None

def clean_filename(name: str) -> str:
    stem, ext = os.path.splitext(name)
    stem = re.sub(r"[^\w\s-]", "", stem, flags=re.ASCII)
    stem = re.sub(r"\s+", "_", stem).strip("_")
    if not stem:
        stem = "media_bpss"
    stem = stem[:45]
    return f"{stem}{ext.lower()}"

FFMPEG_PATH = find_ffmpeg()

app = Flask(__name__)

FAVICON_SVG = (
    "data:image/svg+xml,"
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
    "%3Cdefs%3E%3ClinearGradient id='g' x1='0' y1='0' x2='1' y2='1'%3E"
    "%3Cstop offset='0%25' stop-color='%2338bdf8'/%3E"
    "%3Cstop offset='100%25' stop-color='%23c084fc'/%3E"
    "%3C/linearGradient%3E%3C/defs%3E"
    "%3Crect width='64' height='64' rx='16' fill='%23070b14'/%3E"
    "%3Cpath d='M32 14v24m0 0l-10-9m10 9l10-9M18 46h28' "
    "stroke='url(%23g)' stroke-width='5' stroke-linecap='round' stroke-linejoin='round' fill='none'/%3E"
    "%3C/svg%3E"
)

HTML_PAGE = """<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <link rel="icon" type="image/svg+xml" href="{{ favicon_url }}" />
  <title>BPSS-HDY</title>
  <style>
    :root {
      --bg: #070b14;
      --panel: #0f172a;
      --accent: #38bdf8;
      --accent2: #c084fc;
      --text: #f8fafc;
      --muted: #94a3b8;
      --ok: #22c55e;
      --err: #ef4444;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: Segoe UI, system-ui, sans-serif;
      background: radial-gradient(circle at top right, rgba(192,132,252,.16), transparent 45%),
                  radial-gradient(circle at bottom left, rgba(56,189,248,.14), transparent 45%),
                  var(--bg);
      color: var(--text);
      min-height: 100vh;
      display: grid;
      place-items: center;
      padding: 24px;
    }
    .card {
      width: 100%;
      max-width: 600px;
      background: var(--panel);
      border: 1px solid rgba(255,255,255,.08);
      border-radius: 18px;
      padding: 28px;
      box-shadow: 0 20px 50px rgba(0,0,0,.45);
    }
    h1 {
      margin: 0 0 8px;
      font-size: 1.55rem;
      background: linear-gradient(90deg, var(--accent), var(--accent2));
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }
    p.sub { margin: 0 0 20px; color: var(--muted); font-size: .95rem; }
    label { display: block; margin-bottom: 6px; font-size: .9rem; color: var(--muted); }
    input[type="text"], select {
      width: 100%;
      padding: 12px 14px;
      border-radius: 10px;
      border: 1px solid rgba(255,255,255,.14);
      background: #070b14;
      color: var(--text);
      margin-bottom: 14px;
      font-size: .95rem;
    }
    button {
      width: 100%;
      padding: 13px;
      border: 0;
      border-radius: 10px;
      font-weight: 700;
      font-size: 1rem;
      cursor: pointer;
      color: #050811;
      background: linear-gradient(90deg, var(--accent), var(--accent2));
    }
    #out {
      margin-top: 18px;
      padding: 14px;
      border-radius: 10px;
      background: #050811;
      font-size: .9rem;
      white-space: pre-wrap;
      word-break: break-word;
      display: none;
    }
    .badge {
      display: inline-block;
      padding: 4px 10px;
      border-radius: 999px;
      font-size: .78rem;
      background: rgba(56,189,248,.12);
      color: var(--accent);
      margin-bottom: 14px;
    }
    a.dl-link { color: var(--ok); font-weight: 700; }
  </style>
</head>
<body>
  <div class="card">
    <div class="badge">FFmpeg: {{ "LISTO" if ffmpeg_ok else "NO DETECTADO" }} · MAX RES</div>
    <h1>Descargador BPSS-HDY</h1>
    <p class="sub">Máxima resolución con audio o MP3 directo.</p>
    <form id="dlForm">
      <label for="url">Enlace</label>
      <input id="url" name="url" type="text" placeholder="https://..." required />
      <label for="mode">Formato</label>
      <select id="mode" name="mode">
        <option value="video">Máxima resolución MP4 con audio</option>
        <option value="audio">Solo audio MP3 (320k)</option>
      </select>
      <button type="submit">Descargar</button>
    </form>
    <div id="out"></div>
  </div>
  <script>
    const form = document.getElementById("dlForm");
    const out = document.getElementById("out");
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      out.style.display = "block";
      out.style.color = "#38bdf8";
      out.textContent = "Descargando en máxima calidad y uniendo audio...";
      const fd = new FormData(form);
      const res = await fetch("/bpss-hdy", { method: "POST", body: fd });
      const data = await res.json();
      if (data.ok && data.download_url) {
        out.style.color = "#22c55e";
        out.innerHTML = "Listo: " + (data.safe_title || data.title) + "<br><a class='dl-link' href='" + data.download_url + "' download='" + data.filename + "'>Guardar archivo</a>";
      } else {
        out.style.color = "#ef4444";
        out.textContent = "Error: " + (data.error || "No se pudo descargar");
      }
    });
  </script>
</body>
</html>
"""

@app.route("/", methods=["GET"])
def index():
    return render_template_string(HTML_PAGE, ffmpeg_ok=bool(FFMPEG_PATH), favicon_url=FAVICON_SVG)

@app.route("/files/<path:filename>", methods=["GET"])
def serve_file(filename):
    safe_name = clean_filename(os.path.basename(filename))
    target_path = DL_DIR / safe_name
    if not target_path.exists():
        raw_path = DL_DIR / os.path.basename(filename)
        if raw_path.exists():
            raw_path.replace(target_path)
    if not target_path.exists():
        return jsonify({"ok": False, "error": "Archivo no encontrado"}), 404

    ext = target_path.suffix.lower()
    mime = "audio/mpeg" if ext == ".mp3" else "video/mp4"
    resp = make_response(send_from_directory(str(DL_DIR), safe_name, mimetype=mime, as_attachment=True))
    quoted = quote(safe_name)
    resp.headers["Content-Disposition"] = f"attachment; filename=\"{safe_name}\"; filename*=UTF-8''{quoted}"
    resp.headers["Content-Length"] = str(target_path.stat().st_size)
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp

@app.route("/bpss-hdy", methods=["GET", "POST"])
def bpss_hdy():
    payload = request.get_json(silent=True) or request.form.to_dict() or request.args.to_dict() or {}
    url = (payload.get("url") or "").strip()
    mode = (payload.get("mode") or ("audio" if str(payload.get("audio", "")).lower() in ("1", "true", "yes", "mp3") else "video")).lower()

    if not url:
        return jsonify({
            "ok": True,
            "endpoint": "/bpss-hdy",
            "ffmpeg": FFMPEG_PATH,
            "quality": "bestvideo+bestaudio/best",
            "message": "Envía 'url' por GET o POST para descargar en máxima resolución con audio."
        })

    out_tmpl = str(DL_DIR / "%(id)s_media.%(ext)s")
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "outtmpl": out_tmpl,
    }
    if FFMPEG_PATH:
        ydl_opts["ffmpeg_location"] = FFMPEG_PATH

    if mode == "audio":
        ydl_opts["format"] = "bestaudio/best"
        if FFMPEG_PATH:
            ydl_opts["postprocessors"] = [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "320",
            }]
    else:
        if FFMPEG_PATH:
            ydl_opts["format"] = "bestvideo+bestaudio/best"
            ydl_opts["merge_output_format"] = "mp4"
        else:
            ydl_opts["format"] = "best"

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filepath = ydl.prepare_filename(info)
            if mode == "audio" and FFMPEG_PATH:
                mp3_candidate = os.path.splitext(filepath)[0] + ".mp3"
                if os.path.exists(mp3_candidate):
                    filepath = mp3_candidate
            elif mode != "audio" and FFMPEG_PATH:
                mp4_candidate = os.path.splitext(filepath)[0] + ".mp4"
                if os.path.exists(mp4_candidate):
                    filepath = mp4_candidate

            raw_name = os.path.basename(filepath)
            final_name = clean_filename(raw_name)
            final_path = DL_DIR / final_name
            if os.path.exists(filepath) and os.path.abspath(filepath) != str(final_path):
                if final_path.exists():
                    final_path.unlink()
                os.replace(filepath, str(final_path))

            return jsonify({
                "ok": True,
                "title": info.get("title"),
                "safe_title": final_name,
                "filename": final_name,
                "download_url": f"/files/{final_name}",
                "ffmpeg_used": bool(FFMPEG_PATH)
            })
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
