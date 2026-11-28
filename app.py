import base64
import os
import shutil
import tempfile
from flask import Flask, after_this_request, jsonify, render_template_string, request, send_file
import yt_dlp

app = Flask(__name__)

HTML_PAGE = """
<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Bpss TikToks</title>
  <style>
    body { font-family: Arial, sans-serif; max-width: 720px; margin: 40px auto; padding: 0 16px; background: #111; color: #f5f5f5; }
    .row { display: flex; gap: 8px; flex-wrap: wrap; }
    input, select, button { padding: 10px; font-size: 15px; border-radius: 6px; border: 1px solid #444; }
    input { flex: 1; min-width: 240px; background: #1c1c1c; color: #fff; }
    select { background: #1c1c1c; color: #fff; }
    button { background: #7c3aed; color: #fff; border: none; cursor: pointer; }
    pre { background: #1a1a1a; padding: 14px; border-radius: 8px; overflow-x: auto; white-space: pre-wrap; margin-top: 16px; }
  </style>
</head>
<body>
  <h2>Bpss TikToks</h2>
  <form id="dlForm" class="row">
    <input type="url" id="url" name="url" placeholder="Pega enlace de TikTok" required>
    <select id="mode" name="mode">
      <option value="info">Solo info (JSON)</option>
      <option value="mp4">Descargar MP4</option>
      <option value="mp3">Descargar MP3</option>
    </select>
    <button type="submit">Ejecutar</button>
  </form>
  <pre id="out">Listo para probar un enlace.</pre>
  <script>
    document.getElementById('dlForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const out = document.getElementById('out');
      out.textContent = 'Procesando...';
      const url = document.getElementById('url').value.trim();
      const mode = document.getElementById('mode').value;
      try {
        const res = await fetch('/api/download', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({url, mode})
        });
        const contentType = res.headers.get('content-type') || '';
        if (res.ok && !contentType.includes('application/json')) {
          const blob = await res.blob();
          const disp = res.headers.get('content-disposition') || '';
          const match = disp.match(/filename="?([^"]+)"?/i);
          const filename = match ? match[1] : (mode === 'mp3' ? 'tiktok.mp3' : 'tiktok.mp4');
          const a = document.createElement('a');
          a.href = URL.createObjectURL(blob);
          a.download = filename;
          document.body.appendChild(a);
          a.click();
          a.remove();
          URL.revokeObjectURL(a.href);
          out.textContent = JSON.stringify({ok: true, downloaded: filename}, null, 2);
          return;
        }
        const data = await res.json();
        out.textContent = JSON.stringify(data, null, 2);
      } catch (err) {
        out.textContent = JSON.stringify({ok: false, error: String(err)}, null, 2);
      }
    });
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
    if mode not in ("info", "mp4", "mp3"):
        return jsonify({"ok": False, "error": "Modo no valido. Usa info, mp4 o mp3."}), 400

    cookie_path = resolve_cookiefile()
    tmp_dir = tempfile.mkdtemp(prefix="tt_dl_")
    should_download = mode in ("mp4", "mp3")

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

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=should_download)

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
