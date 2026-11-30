import os
from flask import Flask, jsonify, request
import yt_dlp

app = Flask(__name__)

@app.route("/", methods=["GET"])
def index():
    return jsonify({
        "status": "ok",
        "service": "bpss-hdy",
        "port": int(os.environ.get("PORT", 5000))
    })

@app.route("/bpss-hdy", methods=["GET", "POST"])
def bpss_hdy():
    payload = request.get_json(silent=True) or request.form.to_dict() or request.args.to_dict() or {}
    url = payload.get("url")
    audio_only = str(payload.get("audio", "false")).lower() in ("1", "true", "yes", "mp3")

    if not url:
        return jsonify({
            "ok": True,
            "endpoint": "/bpss-hdy",
            "message": "Envía 'url' por GET o POST para consultar o descargar.",
            "received": payload
        })

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "format": "bestaudio/best" if audio_only else "best"
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return jsonify({
                "ok": True,
                "endpoint": "/bpss-hdy",
                "title": info.get("title"),
                "ext": info.get("ext"),
                "webpage_url": info.get("webpage_url"),
                "stream_url": info.get("url")
            })
    except Exception as exc:
        return jsonify({
            "ok": False,
            "endpoint": "/bpss-hdy",
            "error": str(exc)
        }), 400

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
