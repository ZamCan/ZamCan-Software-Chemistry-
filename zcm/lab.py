"""Local-only scientific testing interface. Run python -m zcm.lab."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from urllib.parse import urlparse, parse_qs
from zcm.neural_gas import evaluate_trained
HTML = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ZCM Lab</title><style>body{font:16px system-ui;background:#101c22;color:#e8f4ef;max-width:760px;margin:40px auto;padding:20px}input,button{font:inherit;padding:10px;border-radius:8px;border:1px solid #577}label{display:block;margin:12px 0}button{background:#a7e5c4;color:#102820}pre{white-space:pre-wrap;background:#20343b;padding:20px;border-radius:12px}</style><h1>ZCM Scientific Intelligence Laboratory</h1><p>Live local engine: ideal gas law and experimental neural surrogate.</p><form id="f"><label>Amount (mol) <input name="n" type="number" step="any" value="1" required></label><label>Temperature (K) <input name="temperature" type="number" step="any" value="298.15" required></label><label>Volume (m³) <input name="volume" type="number" step="any" value="0.024" required></label><button>Execute actual engine</button></form><p>Neural output is withheld outside its narrow training domain. Try 1 mol, 2 K, 1 m³ to inspect the synthetic surrogate; this is not a physical validity claim.</p><pre id="out" aria-live="polite">Awaiting experiment.</pre><script>document.getElementById('f').onsubmit=async e=>{e.preventDefault();const out=document.getElementById('out');try{const r=await fetch('/api/gas?'+new URLSearchParams(new FormData(e.target)));out.textContent=JSON.stringify(await r.json(),null,2)}catch(err){out.textContent=String(err)}};</script></html>"""
def calculate(query):
    q = parse_qs(query)
    return evaluate_trained(*(float(q[k][0]) for k in ("n","temperature","volume")))
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            self.respond(200, HTML.encode(), "text/html; charset=utf-8")
        elif u.path == "/api/gas":
            try:
                self.respond(200, json.dumps(calculate(u.query), allow_nan=False).encode(), "application/json")
            except (ValueError, KeyError, IndexError, OverflowError):
                self.respond(400, b'{"error":"Invalid or unsupported inputs"}', "application/json")
            except Exception:
                self.respond(500, b'{"error":"Engine execution failed"}', "application/json")
        else:
            self.respond(404,b"Not found","text/plain")
    def respond(self,status,data,mime):
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(data)
if __name__ == "__main__":
    print("ZCM Lab: http://127.0.0.1:8765")
    HTTPServer(("127.0.0.1",8765),Handler).serve_forever()
