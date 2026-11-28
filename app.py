import os
from flask import Flask, jsonify, request, render_template_string, send_file
import yt_dlp

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOAD_DIR = os.path.join(BASE_DIR, 'downloads')
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

RENDER_URL = "https://bpss-tiktoks.onrender.com"


def _extract_request_url():
    data = request.get_json(silent=True)
    if isinstance(data, dict):
        for k in ("url", "link", "video_url", "media_url", "input_url"):
            v = data.get(k)
            if isinstance(v, str) and v.strip():
                return v.strip()
    for src_map in (request.form, request.values, request.args):
        if src_map:
            for k in ("url", "link", "video_url", "media_url", "input_url"):
                v = src_map.get(k)
                if isinstance(v, str) and v.strip():
                    return v.strip()
    raw = request.get_data(as_text=True) or ""
    raw = raw.strip()
    if raw.startswith("http://") or raw.startswith("https://"):
        return raw.split("&")[0].strip()
    return ""

@app.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    return response

def build_ydl_opts(mode='video', quality='best'):
    outtmpl = os.path.join(DOWNLOAD_DIR, '%(title)s [%(id)s].%(ext)s')
    if mode == 'audio':
        return {
            'outtmpl': outtmpl,
            'format': 'bestaudio/best',
            'noplaylist': True,
        }
    if quality == '1080p':
        fmt = 'bestvideo[height<=1080]+bestaudio/best[height<=1080]/best'
    elif quality == '720p':
        fmt = 'bestvideo[height<=720]+bestaudio/best[height<=720]/best'
    else:
        fmt = 'bestvideo+bestaudio/best'
    return {
        'outtmpl': outtmpl,
        'format': fmt,
        'merge_output_format': 'mp4',
        'noplaylist': True,
    }


HTML_PAGE = """<!doctype html>
<html lang="es" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Bpss TikToks</title>
<style>
:root[data-theme="dark"] {
  --bg: radial-gradient(circle at 18% 15%, #2b1452 0%, #0d0d14 55%, #07070b 100%);
  --card: rgba(24, 22, 36, 0.72);
  --border: rgba(168, 120, 255, 0.24);
  --text: #f4f2fa;
  --muted: #b6aecf;
  --accent: #8b5cf6;
  --accent-2: #6d28d9;
  --input-bg: rgba(12, 11, 20, 0.78);
  --btn-idle: rgba(255, 255, 255, 0.06);
}
:root[data-theme="light"] {
  --bg: radial-gradient(circle at 18% 15%, #e9ddff 0%, #f5f4fa 58%, #eceaf5 100%);
  --card: rgba(255, 255, 255, 0.78);
  --border: rgba(109, 40, 217, 0.18);
  --text: #161324;
  --muted: #585073;
  --accent: #7c3aed;
  --accent-2: #5b21b6;
  --input-bg: rgba(255, 255, 255, 0.92);
  --btn-idle: rgba(109, 40, 217, 0.07);
}
* { box-sizing: border-box; }
body {
  margin: 0;
  min-height: 100vh;
  font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  background: var(--bg);
  color: var(--text);
  display: grid;
  place-items: center;
  padding: 24px;
  transition: background 0.25s ease, color 0.25s ease;
}
.theme-corner {
  position: fixed;
  top: 16px;
  right: 16px;
  z-index: 50;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--card);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  color: var(--text);
  cursor: pointer;
  font-size: 14px;
  font-weight: 600;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.22);
}
.panel {
  width: 100%;
  max-width: 560px;
  padding: 28px;
  border-radius: 24px;
  background: var(--card);
  border: 1px solid var(--border);
  backdrop-filter: blur(22px);
  -webkit-backdrop-filter: blur(22px);
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.32);
}
h1 { margin: 0 0 6px; font-size: 26px; letter-spacing: -0.02em; }
.sub { margin: 0 0 20px; color: var(--muted); font-size: 14px; }
.modes {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
  margin-bottom: 16px;
}
.mode-btn {
  padding: 11px 12px;
  border-radius: 14px;
  border: 1px solid var(--border);
  background: var(--btn-idle);
  color: var(--text);
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
}
.mode-btn.active {
  background: linear-gradient(135deg, var(--accent), var(--accent-2));
  color: #fff;
  border-color: transparent;
}
.row { display: flex; gap: 10px; }
input[type="text"] {
  flex: 1;
  padding: 13px 15px;
  border-radius: 14px;
  border: 1px solid var(--border);
  background: var(--input-bg);
  color: var(--text);
  font-size: 15px;
  outline: none;
}
.go-btn {
  padding: 13px 20px;
  border-radius: 14px;
  border: 0;
  background: linear-gradient(135deg, var(--accent), var(--accent-2));
  color: #fff;
  font-weight: 700;
  cursor: pointer;
}
.platforms { margin-top: 14px; font-size: 12px; color: var(--muted); }
.status-box {
  margin-top: 16px;
  padding: 12px 14px;
  border-radius: 14px;
  border: 1px solid var(--border);
  background: var(--input-bg);
  font-size: 13px;
  display: none;
  word-break: break-word;
}
</style>
</head>
<body>
<button type="button" class="theme-corner" id="themeBtn" onclick="toggleTheme()" aria-label="Cambiar tema">
  <span id="themeIcon"></span>
  <span id="themeLabel">Claro</span>
</button>

<main class="panel">
  <h1>Bpss TikToks</h1>
  <p class="sub">Descarga limpia sin marca de agua en Video, Fotos o Audio.</p>

  <div class="modes" role="group" aria-label="Modo de descarga">
    <button type="button" class="mode-btn active" data-mode="video" onclick="setMode('video', this)">Video</button>
    <button type="button" class="mode-btn" data-mode="fotos" onclick="setMode('fotos', this)">Fotos</button>
    <button type="button" class="mode-btn" data-mode="audio" onclick="setMode('audio', this)">Audio</button>
  </div>

  <form id="dlForm" action="/download" method="post">
    <input type="hidden" name="mode" id="modeInput" value="video">
    <input type="hidden" name="media_type" id="mediaTypeInput" value="video">
    <div class="row">
      <input type="text" name="url" id="urlInput" placeholder="Pega enlace de TikTok, Facebook, Instagram o X..." required>
      <button type="submit" class="go-btn">Descargar</button>
    </div>
  </form>

  <div class="platforms">Plataformas compatibles: TikTok · Facebook · Instagram · X</div>
  <div class="status-box" id="statusBox"></div>
</main>

<script>
function applyTheme(theme) {
  var t = (theme === "light") ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", t);
  try { localStorage.setItem("bpss_theme", t); } catch (e) {}
  var icon = document.getElementById("themeIcon");
  var label = document.getElementById("themeLabel");
  if (t === "dark") {
    if (icon) icon.textContent = "";
    if (label) label.textContent = "Claro";
  } else {
    if (icon) icon.textContent = "";
    if (label) label.textContent = "Oscuro";
  }
}
function toggleTheme() {
  var cur = document.documentElement.getAttribute("data-theme") || "dark";
  applyTheme(cur === "dark" ? "light" : "dark");
}
function setMode(mode, el) {
  document.querySelectorAll(".mode-btn").forEach(function(b) { b.classList.remove("active"); });
  if (el) el.classList.add("active");
  var m1 = document.getElementById("modeInput");
  var m2 = document.getElementById("mediaTypeInput");
  if (m1) m1.value = mode;
  if (m2) m2.value = mode;
}
(function() {
  var saved = "dark";
  try { saved = localStorage.getItem("bpss_theme") || "dark"; } catch (e) {}
  applyTheme(saved);
})();

document.getElementById("dlForm").addEventListener("submit", function(e) {
  var u = document.getElementById("urlInput").value.trim();
  var box = document.getElementById("statusBox");
  if (!u) {
    e.preventDefault();
    box.style.display = "block";
    box.textContent = "Ingresa un enlace valido antes de descargar.";
    return;
  }
  box.style.display = "block";
  box.textContent = "Procesando enlace en modo " + (document.getElementById("modeInput").value || "video") + "...";
});
</script>
</body>
</html>"""

@app.route('/')
def index():
    return render_template_string(HTML_PAGE)

@app.route('/healthz')
def healthz():
    return jsonify({'ok': True, 'status': 'Servidor operativo', 'render_url': RENDER_URL})

@app.route('/info', methods=['POST', 'OPTIONS'])
def get_info():
    if request.method == 'OPTIONS':
        return ('', 204)
    data = request.get_json(silent=True) or {}

    url_val = (request.values.get("url") or data.get("url") or "").strip()
    url = (data.get('url') or '').strip()
    if not url:
        return jsonify({'ok': False, 'error': 'Falta el campo url'}), 400
    try:
        with yt_dlp.YoutubeDL({'quiet': True, 'noplaylist': True}) as ydl:
            info = ydl.extract_info(url, download=False)
        entries = info.get('entries')
        items = []
        if entries:
            for e in entries:
                if e:
                    items.append({
                        'id': e.get('id'),
                        'title': e.get('title'),
                        'url': e.get('webpage_url') or e.get('url'),
                        'ext': e.get('ext'),
                    })
        return jsonify({
            'ok': True,
            'title': info.get('title'),
            'is_carousel_or_list': bool(items),
            'items': items,
            'formats_count': len(info.get('formats') or []),
        })
    except Exception as exc:
        return jsonify({'ok': False, 'error': str(exc)}), 500

@app.route('/download', methods=['POST', 'OPTIONS'])
def download_media():
    if request.method == 'OPTIONS':
        return ('', 204)
    data = request.get_json(silent=True) or {}
    url = (
        request.form.get('url')
        or request.values.get('url')
        or data.get('url')
        or data.get('link')
        or ''
    ).strip()
    if not url:
        return jsonify({"ok": False, "error": "Falta el campo url"}), 400
    mode = (request.form.get('mode') or request.values.get('mode') or data.get('mode') or 'video').strip().lower()
    quality = (request.form.get('quality') or request.values.get('quality') or data.get('quality') or 'best').strip().lower()

    opts = build_ydl_opts(mode=mode, quality=quality)
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)

        # Resolver ruta real del archivo (por ejemplo .mp3 en modo audio o extensi?n ajustada por yt-dlp)
        resolved = filename
        if mode == "audio":
            mp3_path = os.path.splitext(resolved)[0] + ".mp3"
            if os.path.exists(mp3_path):
                resolved = mp3_path

        if not os.path.exists(resolved):
            stem = os.path.splitext(resolved)[0]
            parent = Path(resolved).parent
            candidates = sorted(
                [str(f) for f in parent.glob(Path(stem).name + ".*")],
                key=lambda x: os.path.getmtime(x),
                reverse=True
            )
            if candidates:
                resolved = candidates[0]

        if os.path.exists(resolved):
            return send_file(resolved, as_attachment=True)

        return jsonify({
            'ok': True,
            'title': info.get('title'),
            'saved_to': resolved,
        })
    except Exception as exc:
        return jsonify({'ok': False, 'error': str(exc)}), 500


if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
