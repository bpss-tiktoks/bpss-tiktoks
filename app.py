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

.replace("__RENDER_URL__", RENDER_URL)

HTML_PAGE = """﻿<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Bpss TikToks - Descargar video en alta definición</title>
<meta name="description" content="Descargar video en alta definición sin marca de agua de TikTok, Instagram, Facebook y X. Gratis y sin registro.">
<meta property="og:title" content="Bpss TikToks">
<meta property="og:description" content="Descargar video en alta definición sin marca de agua.">
<meta property="og:image" content="https://bpss-tiktoks.onrender.com/static/logo.png">
<meta property="og:url" content="https://bpss-tiktoks.onrender.com">
<meta property="og:type" content="website">
<meta property="og:locale" content="es_ES">
<meta property="og:site_name" content="Bpss TikToks">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="Bpss TikToks - Descargar video en alta definición">
<meta name="twitter:description" content="Descargar video en alta definición sin marca de agua.">
<meta name="twitter:image" content="https://bpss-tiktoks.onrender.com/static/logo.png">
<link rel="icon" type="image/png" href="/static/logo.png">
<link rel="apple-touch-icon" href="/static/logo.png">
<link rel="canonical" href="https://bpss-tiktoks.onrender.com/">
<link rel="stylesheet" href="/static/style.css">
<style>
.mode-group{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:10px;}
.mode-btn{padding:10px 8px;border-radius:10px;border:1px solid var(--border);background:transparent;color:inherit;font-weight:600;cursor:pointer;transition:.15s;}
.mode-btn.active{background:rgba(168,85,247,0.22);border-color:#a855f7;color:#fff;}
.submit-main{width:100%;padding:12px 16px;border-radius:10px;border:none;background:#9333ea;color:#fff;font-weight:700;font-size:1rem;cursor:pointer;}
.submit-main:hover{background:#7e22ce;}
</style>
</head>
<body>
<button class="theme-toggle" id="themeToggle" title="Tema">&#9789;</button>
<div class="container">
<a href="/" style="text-decoration:none;color:inherit;"><img src="/static/logo.png" alt="Bpss TikToks" style="width:52px;height:52px;border-radius:12px;object-fit:cover;margin:0 auto 8px;display:block;border:1px solid rgba(168,85,247,0.45);"><h1>Bpss TikToks</h1></a>
<p class="sub">Descargar video en alta definición</p>
<p class="desc">TikTok &middot; Instagram &middot; Facebook &middot; X sin marca de agua. Gratis y sin registro.</p>
<div style="text-align:left;margin-bottom:1rem;font-size:.7rem;color:var(--muted)"><p style="margin-bottom:.3rem"><strong>Como funciona:</strong></p><p>1. Pega el enlace del contenido</p><p>2. Elige Video, Fotos o Audio</p><p>3. Pulsa Descargar</p></div>
<p class="counter" id="counter"></p>
{% if error %}<div class="error">{{ error }}</div>{% endif %}
<form id="dlForm" method="POST" action="/">
<input type="text" id="urlInput" name="url" placeholder="Pega aquí el enlace de video, foto o audio..." required>
<input type="hidden" id="modeInput" name="type" value="video">
<div class="mode-group" role="group" aria-label="Tipo de descarga">
<button type="button" class="mode-btn active" data-mode="video" onclick="selectMode('video',this)">Video</button>
<button type="button" class="mode-btn" data-mode="photo" onclick="selectMode('photo',this)">Fotos</button>
<button type="button" class="mode-btn" data-mode="audio" onclick="selectMode('audio',this)">Audio</button>
</div>
<button type="submit" class="submit-main">Descargar</button>
</form>
<div id="history"></div>
<div class="chat-box">
<div class="chat-header"><span class="chat-title"><span style="display:inline-flex;align-items:center;gap:8px;"><img src="/static/bot.png" alt="Bot" style="width:26px;height:26px;border-radius:50%;object-fit:cover;border:1px solid rgba(192,132,252,0.6);">ChatBot</span></span></div>
<div id="chatMsgs"></div>
<div class="suggestions" id="sugArea"></div>
<div class="chat-input"><input type="text" id="chatInput" placeholder="Escribe aquí..."><button onclick="sendChat()">Enviar</button></div>
</div>

<div style="margin-top:1rem;text-align:center"><span style="font-size:.65rem;color:var(--muted)">Compartir:</span> <a href="https://wa.me/?text=Descarga%20videos%20en%20alta%20definici%C3%B3n%3A%20https%3A%2F%2Fbpss-tiktoks.onrender.com" target="_blank" class="btn-action" style="margin:.2rem">WhatsApp</a><a href="https://t.me/share/url?url=https%3A%2F%2Fbpss-tiktoks.onrender.com" target="_blank" class="btn-action" style="margin:.2rem">Telegram</a></div>
<div style="margin-top:1rem;padding-top:.5rem;border-top:1px solid var(--border);text-align:center;font-size:.6rem;color:var(--muted)"><a href="/" style="color:var(--muted);text-decoration:none">Inicio</a> &middot; <a href="/sobre" style="color:var(--muted);text-decoration:none">Sobre</a> &middot; <a href="/sitemap.xml" style="color:var(--muted);text-decoration:none">Sitemap</a></div>
</div>
<script>
function selectMode(mode,btn){
  document.getElementById("modeInput").value=mode;
  var buttons=document.querySelectorAll(".mode-btn");
  for(var i=0;i<buttons.length;i++){buttons[i].classList.remove("active");}
  if(btn){btn.classList.add("active");}
}
var isDark=localStorage.getItem("bpss_dark")==="1";
function applyTheme(){document.body.classList.toggle("dark",isDark);document.getElementById("themeToggle").textContent=isDark?String.fromCharCode(9728):String.fromCharCode(9790);}
applyTheme();
document.getElementById("themeToggle").onclick=function(){isDark=!isDark;localStorage.setItem("bpss_dark",isDark?"1":"0");applyTheme();};
var dlCount=parseInt(localStorage.getItem("bpss_dl_count")||"0");
document.getElementById("counter").textContent=dlCount>0?dlCount+" descargas":"";
window.addEventListener("DOMContentLoaded",function(){var h=JSON.parse(localStorage.getItem("bpss_h")||"[]");if(h.length)document.getElementById("history").innerHTML="<div class=\"history\"><div class=\"history-header\"><p class=\"history-title\">Recientes</p><button class=\"clear-history\" onclick=\"clearHistory()\">Limpiar</button></div>"+h.slice(0,4).map(function(u){return "<p class=\"history-item\">"+u+"</p>"}).join("")+"</div>";});
function clearHistory(){localStorage.removeItem("bpss_h");document.getElementById("history").innerHTML="";}
document.getElementById("dlForm").addEventListener("submit",function(){var u=document.getElementById("urlInput").value;if(u){var h=JSON.parse(localStorage.getItem("bpss_h")||"[]");h.unshift(u);localStorage.setItem("bpss_h",JSON.stringify(h.slice(0,10)));}});
var chatHistory=[];var lastError=null;
function sendChat(){var inp=document.getElementById("chatInput");var m=inp.value.trim();if(!m)return;inp.value="";chatHistory.push({role:"user",content:m});addMsg(m,"user");fetch("/api/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:m,history:chatHistory.slice(-10),last_error:lastError})}).then(function(r){return r.json()}).then(function(d){addMsg(d.reply,"bot");chatHistory.push({role:"assistant",content:d.reply});showSugs(d.suggestions)});}
function addMsg(t,role){var el=document.getElementById("chatMsgs");var p=document.createElement("p");p.className="msg "+role;p.textContent=t;el.appendChild(p);el.scrollTop=el.scrollHeight;}
function showSugs(s){var a=document.getElementById("sugArea");if(!s||!s.length){a.innerHTML="";return;}a.innerHTML="<div class=\"sug-list\">"+s.map(function(x){return "<button class=\"sug-btn\" onclick=\"useSug(this)\">"+x+"</button>"}).join("")+"</div>";}
function useSug(b){document.getElementById("chatInput").value=b.textContent;sendChat();}
function clearChat(){chatHistory=[];document.getElementById("chatMsgs").innerHTML="";document.getElementById("sugArea").innerHTML="";}
document.getElementById("chatInput").addEventListener("keydown",function(e){if(e.key==="Enter")sendChat();});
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

if __name__ == '__main__':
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