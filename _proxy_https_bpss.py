import http.server
import socketserver
import ssl
import urllib.error
import urllib.request
from pathlib import Path

BASE = Path(r"C:\tiktok-dl")
CERT_PEM = BASE / "ssl_local" / "bpss-download-tiktok.com.crt.pem"
KEY_PEM = BASE / "ssl_local" / "bpss-download-tiktok.com.key.pem"
TARGET = "http://127.0.0.1:5000"

class ProxyHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _forward(self, method):
        url = TARGET + self.path
        length = int(self.headers.get("Content-Length", "0") or "0")
        body = self.rfile.read(length) if length > 0 else None
        req = urllib.request.Request(url, data=body, method=method)
        for k, v in self.headers.items():
            if k.lower() not in ("host", "content-length", "connection"):
                req.add_header(k, v)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = resp.read()
                self.send_response(resp.status)
                for hk, hv in resp.headers.items():
                    if hk.lower() not in ("transfer-encoding", "connection"):
                        self.send_header(hk, hv)
                self.end_headers()
                self.wfile.write(data)
        except urllib.error.HTTPError as e:
            data = e.read()
            self.send_response(e.code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(data)
        except Exception as exc:
            msg = f'{{"ok":false,"error":"{str(exc)}"}}'.encode("utf-8")
            self.send_response(502)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(msg)

    def do_GET(self): self._forward("GET")
    def do_POST(self): self._forward("POST")
    def do_HEAD(self): self._forward("HEAD")

class ThreadingHTTPS(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True

ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain(certfile=str(CERT_PEM), keyfile=str(KEY_PEM))

srv = ThreadingHTTPS(("0.0.0.0", 8443), ProxyHandler)
srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
srv.serve_forever()
