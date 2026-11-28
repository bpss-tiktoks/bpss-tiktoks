import base64
import os
import tempfile
from flask import Flask, jsonify, render_template_string, request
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
    body { font-family: Arial, sans-serif; max-width: 680px; margin: 40px auto; padding: 0 16px; background: #111; color: #f5f5f5; }
    input, button { padding: 10px; font-size: 15px; border-radius: 6px; border: 1px solid #444; }
    input { width: 70%; background: #1c1c1c; color: #fff; }
    button { background: #7c3aed; color: #fff; border: none; cursor: pointer; }
    pre { background: #1a1a1a; padding: 14px; border-radius: 8px; overflow-x: auto; white-space: pre-wrap; }
  </style>
</head>
<body>
  <h2>Bpss TikToks</h2>
  <form id="dlForm">
    <input type="url" id="url" name="url" placeholder="Pega enlace de TikTok" required>
    <button type="submit">Extraer / Descargar</button>
  </form>
  <pre id="out">Listo para probar un enlace.</pre>
  <script>
    document.getElementById('dlForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const out = document.getElementById('out');
      out.textContent = 'Consultando...';
      const url = document.getElementById('url').value.trim();
      try {
        const res = await fetch('/api/download', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({url})
        });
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
    if not url:
        return jsonify({"ok": False, "error": "Falta el enlace de TikTok."}), 400

    cookie_path = resolve_cookiefile()
    ydl_opts = {
        "skip_download": True,
        "quiet": True,
        "no_warnings": True,
        "http_headers": {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        },
    }
    if cookie_path:
        ydl_opts["cookiefile"] = cookie_path

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return jsonify({
                "ok": True,
                "id": info.get("id"),
                "title": info.get("title"),
                "uploader": info.get("uploader"),
                "duration": info.get("duration"),
                "used_cookies": bool(cookie_path)
            })
    except Exception as exc:
        msg = str(exc)
        hint = None
        if "Unexpected response from webpage request" in msg and not cookie_path:
            hint = "TikTok bloqueo la peticion desde la IP del servidor. Configura TIKTOK_COOKIES_B64 en Render o prueba con cookies."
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
