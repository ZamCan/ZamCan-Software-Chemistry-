"""Local-only scientific testing interface. Run python -m zcm.lab."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from urllib.parse import urlparse, parse_qs
from zcm.neural_gas import evaluate_trained
from zcm.lab_reference import molarity, decay, dna_properties, photon_energy
from zcm.multiscience_v5 import predict
OPERATIONS = {"v5": (predict, ("a","b","c"), None),"molarity": (molarity, ("moles","litres"), "mol/L"), "decay": (decay, ("initial","elapsed","half_life"), "initial quantity units"), "dna": (dna_properties, ("sequence",), None), "photon": (photon_energy, ("wavelength_m",), "J")}
def reference(name, query):
    fn, keys, unit = OPERATIONS[name]
    q = parse_qs(query)
    args = [q[k][0] if k=="sequence" else float(q[k][0]) for k in keys]
    return {"status":"calculated","operation":name,"result":fn(*args),"unit":unit}
HTML = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ZCM Lab</title><style>body{font:16px system-ui;background:#101c22;color:#e8f4ef;max-width:760px;margin:40px auto;padding:20px}input,button{font:inherit;padding:10px;border-radius:8px;border:1px solid #577}label{display:block;margin:12px 0}button{background:#a7e5c4;color:#102820}pre{white-space:pre-wrap;background:#20343b;padding:20px;border-radius:12px}</style><h1>ZCM Scientific Intelligence Laboratory</h1><p>Live local engine: ideal gas law and experimental neural surrogate.</p><form id="f"><label>Amount (mol) <input name="n" type="number" step="any" value="1" required></label><label>Temperature (K) <input name="temperature" type="number" step="any" value="298.15" required></label><label>Volume (m³) <input name="volume" type="number" step="any" value="0.024" required></label><button>Execute actual engine</button></form><p>Neural output is withheld outside its narrow training domain. Try 1 mol, 2 K, 1 m³ to inspect the synthetic surrogate; this is not a physical validity claim.</p><h2>Cross-domain experiments</h2><select id="op"><option>molarity</option><option>decay</option><option>dna</option><option>photon</option><option>v5</option></select><form id="ref"><div id="fields"></div><button>Run reference engine</button></form><script>const schemas={v5:{a:0.5,b:0.5,c:0.5},molarity:{moles:0.5,litres:0.25},decay:{initial:100,elapsed:20,half_life:10},dna:{sequence:'AGTC'},photon:{wavelength_m:5e-7}};const op=document.getElementById('op');function fields(){const f=document.getElementById('fields');f.replaceChildren();for(const [k,v] of Object.entries(schemas[op.value])){const l=document.createElement('label');l.textContent=k+' ';const i=document.createElement('input');i.name=k;i.value=v;i.required=true;l.append(i);f.append(l)}}op.onchange=fields;fields();document.getElementById('ref').onsubmit=async e=>{e.preventDefault();try{const r=await fetch('/api/'+op.value+'?'+new URLSearchParams(new FormData(e.target)));document.getElementById('out').textContent=JSON.stringify(await r.json(),null,2)}catch(err){document.getElementById('out').textContent=String(err)}};</script><pre id="out" aria-live="polite">Awaiting experiment.</pre><script>document.getElementById('f').onsubmit=async e=>{e.preventDefault();const out=document.getElementById('out');try{const r=await fetch('/api/gas?'+new URLSearchParams(new FormData(e.target)));out.textContent=JSON.stringify(await r.json(),null,2)}catch(err){out.textContent=String(err)}};</script></html>"""
def calculate(query):
    q = parse_qs(query)
    return evaluate_trained(*(float(q[k][0]) for k in ("n","temperature","volume")))
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            self.respond(200, HTML.encode(), "text/html; charset=utf-8")
        elif u.path == "/api/gas" or u.path.removeprefix("/api/") in OPERATIONS and u.path.startswith("/api/"):
            try:
                self.respond(200, json.dumps(calculate(u.query) if u.path == "/api/gas" else reference(u.path.removeprefix("/api/"),u.query), allow_nan=False).encode(), "application/json")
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
