"""Présentation : serveur HTTP local, API et flux vidéo."""
import base64, json, os, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ..core import state
from ..core.state import PKG, S, CFG, stop, kill, quit_event
from ..core.metrics import metrics, tree, merged
from ..core.runner import start

PAGE = (PKG / "web" / "static" / "index.html")

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, body, ctype="application/json", code=200):
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(body)
    def stream(self):  # une seule connexion pour tous les écrans (SSE)
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        seen, ping = {}, 0
        try:
            while True:
                CFG["seen"] = time.time()
                for f in (state.RUN / ".live").glob("vu*.jpg"):
                    try:
                        m = f.stat().st_mtime_ns
                        if seen.get(f) == m: continue
                        data = base64.b64encode(f.read_bytes()).decode(); seen[f] = m
                    except OSError: continue
                    self.wfile.write(f'data: {{"vu":{f.stem[2:]},"img":"{data}"}}\n\n'.encode())
                if time.time() - ping > 5:
                    ping = time.time(); self.wfile.write(b": ping\n\n")
                self.wfile.flush(); time.sleep(0.2)
        except OSError: pass  # onglet fermé
    def download(self):
        out = merged() if S["start"] else None
        if not out:
            return self.send("Aucune itération terminée pour le moment.".encode(), "text/plain; charset=utf-8", 404)
        html = out.read_text(encoding="utf-8")
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Disposition", f'attachment; filename="execution_log_{state.RUN.name}.html"')
        self.end_headers(); self.wfile.write(html.encode())
    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/": return self.send(PAGE.read_bytes(), "text/html; charset=utf-8")
        if path == "/status":
            vus = {}
            for n, v in list(S["vus"].items()):
                f = state.RUN / ".live" / f"vu{n}.txt"
                u = state.RUN / ".live" / f"vu{n}.url"
                url = u.read_text(encoding="utf-8", errors="ignore") if u.exists() else ""
                vus[n] = dict(v, url=url, step=f.read_text(encoding="utf-8", errors="ignore") if f.exists() else "")
            return self.send(json.dumps(dict(S, vus=vus, now=time.time(), metrics=metrics())).encode())
        if path == "/config": return self.send(json.dumps(CFG).encode())
        if path == "/stream": return self.stream()
        if path == "/download": return self.download()
        if path == "/tree": return self.send(tree())
        self.send(b"", code=404)
    def do_POST(self):
        if self.headers.get("Content-Type") != "application/json": return self.send(b"", code=415)
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/watch":
            try: (state.RUN / ".live" / "watch").write_text(",".join(str(int(v)) for v in body["vus"]))
            except OSError: pass
            return self.send(b"{}")
        if self.path == "/stop":
            if stop.is_set(): kill.set()  # 2e clic = arrêt forcé
            stop.set(); return self.send(b"{}")
        self.send(b"{}", code=200 if self.path == "/start" and start(body) else 400)

def serve(test, plan, rate=1, port=8089, autostart=False, open_browser=True, keep_open=True, headless=True, lang="en"):
    """Démarre le dashboard ; retourne (pass, fail)."""
    CFG.update(lang=lang, seen=0)
    CFG.update(test=test, plan=plan, rate=rate)
    os.environ["RFLOAD_HEADLESS"] = "1" if headless else "0"
    quit_event.clear(); previous = S["start"]
    httpd = ThreadingHTTPServer(("127.0.0.1", port), H)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://localhost:{port}"
    print(f"Dashboard : {url}", file=sys.__stdout__, flush=True)
    if open_browser: webbrowser.open(url)
    try:
        if autostart and not start({"test": test, "plan": plan, "rate": rate}):
            raise ValueError(f"Paramètres ou fichier invalides : {test}")
        while True:  # fin : bouton Quitter, ou fin du run si keep_open est faux
            time.sleep(0.5)
            done = S["start"] != previous and not S["running"]
            closed = CFG["seen"] and time.time() - CFG["seen"] > 10  # onglet fermé
            if not S["running"] and (closed if keep_open else done):
                break
    except BaseException:  # Ctrl+C (Robot lève sa propre exception)
        stop.set(); kill.set()
        raise
    finally:
        while S["running"] and stop.is_set(): time.sleep(0.2)
        httpd.shutdown(); httpd.server_close()
    return S["passed"], S["failed"]
