import os
from flask import Flask, jsonify, request, render_template_string
import yt_dlp

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOAD_DIR = os.path.join(BASE_DIR, 'downloads')
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

RENDER_URL = "https://bpss-tiktoks.onrender.com"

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


HTML_PAGE = """<!DOCTYPE html>
<html lang="es" data-theme="dark">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Bpss TikToks - Descargar video en alta definición</title>
<style>
  :root, [data-theme="dark"] {
    --bg: #08090d;
    --glow1: rgba(139, 92, 246, 0.24);
    --glow2: rgba(56, 189, 248, 0.14);
    --glass: rgba(18, 19, 29, 0.58);
    --glass-hi: rgba(34, 36, 54, 0.72);
    --border: rgba(255, 255, 255, 0.16);
    --shine: rgba(255, 255, 255, 0.25);
    --text: #f5f5fa;
    --muted: #a4a7be;
    --accent: #8b5cf6;
    --accent-hover: #7c3aed;
    --on-accent: #ffffff;
    --shadow: 0 22px 50px rgba(0, 0, 0, 0.55), inset 0 1px 0 var(--shine);
  }
  [data-theme="light"] {
    --bg: #eef1f8;
    --glow1: rgba(139, 92, 246, 0.20);
    --glow2: rgba(59, 130, 246, 0.16);
    --glass: rgba(255, 255, 255, 0.64);
    --glass-hi: rgba(255, 255, 255, 0.82);
    --border: rgba(255, 255, 255, 0.78);
    --shine: rgba(255, 255, 255, 0.95);
    --text: #11131b;
    --muted: #4b5068;
    --accent: #7c3aed;
    --accent-hover: #6d28d9;
    --on-accent: #ffffff;
    --shadow: 0 18px 40px rgba(20, 24, 52, 0.12), inset 0 1px 0 var(--shine);
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    min-height: 100vh;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    color: var(--text);
    background-color: var(--bg);
    background-image:
      radial-gradient(circle at 15% 15%, var(--glow1), transparent 45%),
      radial-gradient(circle at 85% 20%, var(--glow2), transparent 42%),
      radial-gradient(circle at 50% 92%, rgba(139, 92, 246, 0.12), transparent 50%);
    transition: background-color 0.25s ease, color 0.25s ease;
    padding: 24px 16px 48px;
  }
  .wrap { max-width: 720px; margin: 0 auto; display: flex; flex-direction: column; gap: 18px; }
  .glass {
    background: var(--glass);
    backdrop-filter: blur(20px) saturate(165%);
    -webkit-backdrop-filter: blur(20px) saturate(165%);
    border: 1px solid var(--border);
    border-radius: 22px;
    box-shadow: var(--shadow);
  }
  .topbar { display: flex; align-items: center; justify-content: space-between; padding: 16px 22px; gap: 12px; }
  .brand h1 { margin: 0; font-size: 1.45rem; letter-spacing: -0.02em; }
  .brand p { margin: 4px 0 0; font-size: 0.94rem; color: var(--muted); }
  .theme-btn {
    border: 1px solid var(--border);
    background: var(--glass-hi);
    color: var(--text);
    padding: 9px 15px;
    border-radius: 999px;
    font-size: 0.85rem;
    font-weight: 600;
    cursor: pointer;
  }
  .card { padding: 22px; }
  .modes { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 16px; }
  .mode-btn {
    padding: 11px 12px;
    border-radius: 14px;
    border: 1px solid var(--border);
    background: var(--glass-hi);
    color: var(--text);
    font-weight: 600;
    font-size: 0.92rem;
    cursor: pointer;
  }
  .mode-btn.active { background: var(--accent); color: var(--on-accent); border-color: transparent; }
  .form-row { display: flex; gap: 10px; flex-wrap: wrap; }
  .url-input {
    flex: 1 1 280px;
    padding: 13px 16px;
    border-radius: 14px;
    border: 1px solid var(--border);
    background: var(--glass-hi);
    color: var(--text);
    font-size: 0.96rem;
    outline: none;
  }
  .url-input:focus { border-color: var(--accent); }
  .dl-btn {
    padding: 13px 22px;
    border-radius: 14px;
    border: none;
    background: var(--accent);
    color: var(--on-accent);
    font-weight: 700;
    font-size: 0.96rem;
    cursor: pointer;
  }
  .dl-btn:hover { background: var(--accent-hover); }
  .platforms { margin-top: 12px; font-size: 0.82rem; color: var(--muted); }
  .chat-box { padding: 20px; }
  .chat-title { margin: 0 0 12px; font-size: 1rem; font-weight: 700; }
  .chat-msgs { max-height: 210px; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; margin-bottom: 12px; }
  .msg { margin: 0; padding: 10px 14px; border-radius: 14px; font-size: 0.9rem; line-height: 1.38; max-width: 88%; }
  .msg.bot { align-self: flex-start; background: var(--glass-hi); border: 1px solid var(--border); }
  .msg.user { align-self: flex-end; background: var(--accent); color: var(--on-accent); }
  .sug-list { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
  .sug-btn { border: 1px solid var(--border); background: var(--glass-hi); color: var(--text); border-radius: 999px; padding: 5px 11px; font-size: 0.78rem; cursor: pointer; }
  .chat-form { display: flex; gap: 8px; }
  .chat-input { flex: 1; padding: 10px 14px; border-radius: 12px; border: 1px solid var(--border); background: var(--glass-hi); color: var(--text); font-size: 0.9rem; outline: none; }
  .chat-send { padding: 10px 16px; border-radius: 12px; border: none; background: var(--accent); color: var(--on-accent); font-weight: 600; cursor: pointer; }
</style>
</head>
<body>
  <div class="wrap">
    <header class="topbar glass">
      <div class="brand">
        <h1>Bpss TikToks</h1>
        <p>Descargar video en alta definición</p>
      </div>
      <button type="button" id="themeToggle" class="theme-btn" onclick="toggleTheme()">Modo Claro</button>
    </header>
    <main class="card glass">
      <div class="modes" role="group" aria-label="Modo de descarga">
        <button type="button" class="mode-btn active" data-mode="video" onclick="setMode('video', this)">Video</button>
        <button type="button" class="mode-btn" data-mode="fotos" onclick="setMode('fotos', this)">Fotos</button>
        <button type="button" class="mode-btn" data-mode="audio" onclick="setMode('audio', this)">Audio</button>
      </div>
      <form id="dlForm" class="form-row" method="POST" action="/download">
        <input type="hidden" id="mediaTypeInput" name="media_type" value="video">
        <input type="hidden" id="modeInput" name="mode" value="video">
        <input type="url" id="urlInput" name="url" class="url-input" placeholder="Pega el enlace de TikTok, Facebook, Instagram o X..." required>
        <button type="submit" class="dl-btn">Descargar</button>
      </form>
      <div class="platforms">Compatible con TikTok, Facebook, Instagram y X sin marca de agua.</div>
    </main>
    <section class="chat-box glass" aria-label="Asistente">
      <h2 class="chat-title">Asistente Bpss TikToks</h2>
      <div id="chatMsgs" class="chat-msgs">
        <p class="msg bot">Listo. Pregúntame cómo usar Video, Fotos, Audio o enlaces de TikTok, Facebook, Instagram y X.</p>
      </div>
      <div id="sugArea"></div>
      <div class="chat-form">
        <input type="text" id="chatInput" class="chat-input" placeholder="Escribe tu consulta...">
        <button type="button" class="chat-send" onclick="sendChat()">Enviar</button>
      </div>
    </section>
  </div>
<script>
(function() {
  applyTheme(localStorage.getItem("bpss_theme") || "dark");
})();
function applyTheme(theme) {
  var next = (theme === "light") ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", next);
  document.body.setAttribute("data-theme", next);
  localStorage.setItem("bpss_theme", next);
  var btn = document.getElementById("themeToggle");
  if (btn) btn.textContent = (next === "dark") ? "Modo Claro" : "Modo Oscuro";
}
function toggleTheme() {
  var cur = document.documentElement.getAttribute("data-theme") || "dark";
  applyTheme(cur === "dark" ? "light" : "dark");
}
function setMode(mode, el) {
  document.querySelectorAll(".mode-btn").forEach(function(b) { b.classList.remove("active"); });
  if (el) el.classList.add("active");
  var mt = document.getElementById("mediaTypeInput");
  var md = document.getElementById("modeInput");
  if (mt) mt.value = mode;
  if (md) md.value = mode;
}
var chatHistory = [];
function sendChat() {
  var inp = document.getElementById("chatInput");
  var m = inp.value.trim();
  if (!m) return;
  inp.value = "";
  chatHistory.push({role: "user", content: m});
  addMsg(m, "user");
  fetch("/api/chat", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({message: m, history: chatHistory.slice(-10)})
  })
  .then(function(r) { return r.json(); })
  .then(function(d) {
    var reply = (d && d.reply) ? d.reply : "Solicitud procesada.";
    addMsg(reply, "bot");
    chatHistory.push({role: "assistant", content: reply});
    showSugs(d && d.suggestions ? d.suggestions : []);
  })
  .catch(function() {
    addMsg("El asistente está disponible; revisa la conexión con el servidor.", "bot");
  });
}
function addMsg(t, role) {
  var el = document.getElementById("chatMsgs");
  var p = document.createElement("p");
  p.className = "msg " + role;
  p.textContent = t;
  el.appendChild(p);
  el.scrollTop = el.scrollHeight;
}
function showSugs(s) {
  var a = document.getElementById("sugArea");
  if (!a) return;
  if (!s || !s.length) { a.innerHTML = ""; return; }
  a.innerHTML = '<div class="sug-list">' + s.map(function(x) {
    return '<button type="button" class="sug-btn" onclick="useSug(this)">' + x + '</button>';
  }).join("") + '</div>';
}
function useSug(b) {
  document.getElementById("chatInput").value = b.textContent;
  sendChat();
}
document.getElementById("chatInput").addEventListener("keydown", function(e) {
  if (e.key === "Enter") { e.preventDefault(); sendChat(); }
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
    url = (data.get('url') or '').strip()
    mode = (data.get('mode') or 'video').strip().lower()
    quality = (data.get('quality') or 'best').strip().lower()
    if not url:
        return jsonify({'ok': False, 'error': 'Falta el campo url'}), 400

    opts = build_ydl_opts(mode=mode, quality=quality)
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
        return jsonify({
            'ok': True,
            'title': info.get('title'),
            'saved_to': filename,
        })
    except Exception as exc:
        return jsonify({'ok': False, 'error': str(exc)}), 500



@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json(silent=True) or {}
    msg = (data.get("message") or "").strip()
    low = msg.lower()
    if not msg:
        return jsonify({
            "reply": "Escribe tu consulta o pega un enlace de TikTok, Facebook, Instagram o X.",
            "suggestions": ["Modo Video", "Modo Fotos", "Modo Audio", "TikTok / IG / FB / X"]
        })
    if any(k in low for k in ["foto", "fotos", "imagen", "carrusel", "slide"]):
        reply = "Elige el modo Fotos, pega el enlace y pulsa Descargar. El sistema procesa el contenido automaticamente."
    elif any(k in low for k in ["audio", "mp3", "musica", "sonido"]):
        reply = "Elige el modo Audio y pulsa Descargar. Las tareas pesadas se gestionan por detras sin alterar tu vista."
    elif any(k in low for k in ["facebook", "instagram", "twitter", "x.com", "tiktok", "marca de agua", "hd", "alta definicion"]):
        reply = "Admite enlaces de TikTok, Facebook, Instagram y X. Selecciona Video, Fotos o Audio y pulsa Descargar."
    elif any(k in low for k in ["error", "falla", "no descarga", "lento", "pesado"]):
        reply = "Revisa que el enlace sea publico. El procesamiento pesado se maneja en segundo plano sin mostrar rutas internas."
    else:
        reply = f"Recibido: '{msg}'. Usa Video, Fotos o Audio con enlaces de TikTok, Facebook, Instagram o X."
    return jsonify({
        "reply": reply,
        "suggestions": ["Modo Video", "Modo Fotos", "Modo Audio", "TikTok / IG / FB / X"]
    })


if __name__ == "__main__":
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
# --- ENRUTAMIENTO AUTOMATICO ENTRE SERVIDORES (LOCAL PESADO / RENDER LIVIANO) ---
import os
import urllib.request
import urllib.error

LOCAL_NODE_URL = os.environ.get("LOCAL_NODE_URL", "http://127.0.0.1:5000").rstrip("/")
RENDER_NODE_URL = os.environ.get("RENDER_NODE_URL", "https://bpss-tiktoks.onrender.com").rstrip("/")
IS_RENDER = bool(os.environ.get("RENDER"))

def _nodo_local_disponible(timeout=1.2):
    if IS_RENDER:
        return False
    try:
        with urllib.request.urlopen(f"{LOCAL_NODE_URL}/healthz", timeout=timeout) as resp:
            return resp.status == 200
    except Exception:
        return False

def elegir_servidor_automatico(media_type="video", es_pesada=True):
    """Elige automaticamente el nodo sin mostrarlo al usuario:
    - Peticiones pesadas (audio o descarga con FFmpeg/yt-dlp): prioriza PC Local si esta activa, con respaldo en Render.
    - Peticiones livianas: usa el nodo actual o Render si esta disponible.
    """
    local_ok = _nodo_local_disponible()
    if es_pesada or media_type == "audio":
        if local_ok:
            return "local", LOCAL_NODE_URL
        return "render", RENDER_NODE_URL
    if not IS_RENDER and local_ok:
        return "local", LOCAL_NODE_URL
    return "render", RENDER_NODE_URL
# --- FIN ENRUTAMIENTO AUTOMATICO ---
# === SELECCION AUTOMATICA DE SERVIDOR (SIN EXPONER EN LA UI) ===
import os as _os
import urllib.request as _urllib_request

_LOCAL_URL = _os.environ.get("LOCAL_NODE_URL", "http://127.0.0.1:5000").rstrip("/")
_RENDER_URL = _os.environ.get("RENDER_NODE_URL", "https://bpss-tiktoks.onrender.com").rstrip("/")
_IS_RENDER = bool(_os.environ.get("RENDER"))

def _local_esta_activo(timeout=1.0):
    if _IS_RENDER:
        return False
    try:
        with _urllib_request.urlopen(f"{_LOCAL_URL}/healthz", timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False

def seleccionar_nodo_automatico(modo="video", es_pesada=True):
    """Elige automaticamente entre PC local y Render segun el peso de la tarea y disponibilidad."""
    local_ok = _local_esta_activo()
    if es_pesada or modo == "audio":
        return ("local", _LOCAL_URL) if local_ok else ("render", _RENDER_URL)
    if (not _IS_RENDER) and local_ok:
        return ("local", _LOCAL_URL)
    return ("render", _RENDER_URL)
# === FIN SELECCION AUTOMATICA DE SERVIDOR ===
# === ENRUTAMIENTO AUTOMATICO ENTRE NODO LOCAL Y RENDER ===
import os as _os
import urllib.request as _urllib_req

_LOCAL_SERVER = _os.environ.get("LOCAL_NODE_URL", "http://127.0.0.1:5000").rstrip("/")
_RENDER_SERVER = _os.environ.get("RENDER_NODE_URL", "https://bpss-tiktoks.onrender.com").rstrip("/")
_RUNNING_IN_RENDER = bool(_os.environ.get("RENDER"))

def _local_disponible(timeout=1.0):
    if _RUNNING_IN_RENDER:
        return False
    try:
        with _urllib_req.urlopen(f"{_LOCAL_SERVER}/healthz", timeout=timeout) as resp:
            return resp.status == 200
    except Exception:
        return False

def resolver_servidor_destino(tipo_medio="video", carga_pesada=True):
    """Selecciona automaticamente el servidor sin exponerlo en la interfaz."""
    local_ok = _local_disponible()
    if carga_pesada or tipo_medio in ("audio", "video"):
        if local_ok:
            return "local", _LOCAL_SERVER
        return "render", _RENDER_SERVER
    if (not _RUNNING_IN_RENDER) and local_ok:
        return "local", _LOCAL_SERVER
    return "render", _RENDER_SERVER
# === FIN ENRUTAMIENTO AUTOMATICO ===