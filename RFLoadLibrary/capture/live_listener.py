"""Capture l'écran de chaque Chrome via CDP, sans toucher au driver Selenium."""
import base64, json, os, threading, time, urllib.request
from pathlib import Path
import websocket  # installé avec selenium (websocket-client)
from robot.libraries.BuiltIn import BuiltIn

ROBOT_LISTENER_API_VERSION = 2

def force_headless():
    """Aucune fenêtre Chrome, même si le test ne demande pas le headless."""
    from selenium import webdriver
    original = webdriver.Chrome.__init__
    def init(self, options=None, *args, **kwargs):
        options = options or webdriver.ChromeOptions()
        for arg in ("--headless=new", "--window-size=1280,720", "--disable-gpu", "--disable-extensions",
                    "--disable-background-networking", "--disable-sync", "--mute-audio",
                    "--renderer-process-limit=1", "--disable-site-isolation-trials"):
            if not any(a.startswith(arg.split("=")[0]) for a in options.arguments):
                options.add_argument(arg)
        original(self, options, *args, **kwargs)
    webdriver.Chrome.__init__ = init

if os.environ.get("RFLOAD_HEADLESS", "1") == "1":
    force_headless()
DIR, VU = Path(os.environ.get("LIVE_DIR", ".")), os.environ.get("LIVE_VU", "1")
session = None

def save_url(url):
    try: (DIR / f"vu{VU}.url").write_text(url, encoding="utf-8")
    except OSError: pass

def watched():  # ce VU est-il affiché en ce moment ?
    try:
        f = DIR / "watch"
        return time.time() - f.stat().st_mtime < 5 and VU in f.read_text().split(",")
    except OSError:
        return False

def capture(addr):
    global session
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        pages = json.load(opener.open(f"http://{addr}/json", timeout=5))
        target = next(p for p in pages if p["type"] == "page")
        save_url(target["url"])
        url = target["webSocketDebuggerUrl"]
        ws = websocket.create_connection(url, suppress_origin=True, timeout=10)
        ws.settimeout(1)  # page immobile = pas de frame, c'est normal
        ids = iter(range(1, 10**9))
        def send(method, **params):
            i = next(ids)
            ws.send(json.dumps({"id": i, "method": method, "params": params}))
            return i
        def measure():
            return send("Runtime.evaluate", expression="document.body.scrollHeight", returnByValue=True)
        send("Page.enable")
        send("Page.startScreencast", format="jpeg", quality=45, maxWidth=800, maxHeight=1500)
        pending = None  # frame non acquittée : Chrome arrête d'en envoyer
        asked = measure()
        while True:
            if pending is not None and watched():
                send("Page.screencastFrameAck", sessionId=pending); pending = None
            try: msg = json.loads(ws.recv())
            except websocket.WebSocketTimeoutException: continue
            event, params = msg.get("method"), msg.get("params", {})
            if event == "Page.frameNavigated" and not params["frame"].get("parentId"):
                save_url(params["frame"]["url"])  # page principale, pas les iframes
            if event == "Page.navigatedWithinDocument" and params["frameId"] == target["id"]:
                save_url(params["url"])
            if event == "Page.loadEventFired": asked = measure()
            if msg.get("id") == asked:  # fenêtre aussi haute que la page (0 = largeur inchangée)
                h = msg.get("result", {}).get("result", {}).get("value")
                if h: send("Emulation.setDeviceMetricsOverride", width=0, height=max(720, min(int(h), 2400)),
                           deviceScaleFactor=1, mobile=False)
            if event != "Page.screencastFrame": continue
            tmp = DIR / f"vu{VU}.tmp"
            tmp.write_bytes(base64.b64decode(msg["params"]["data"]))
            try: os.replace(tmp, DIR / f"vu{VU}.jpg")
            except PermissionError: pass  # Windows : image en cours de lecture
            time.sleep(0.2)  # 5 images/s max
            pending = msg["params"]["sessionId"]
    except Exception:
        session = None  # navigateur fermé : on se reconnectera au besoin

def start_keyword(name, attrs):
    try: (DIR / f"vu{VU}.txt").write_text("\t".join([attrs["kwname"], *attrs["args"]]), encoding="utf-8")
    except OSError: pass

def end_keyword(name, attrs):
    global session
    try:
        driver = BuiltIn().get_library_instance("SeleniumLibrary").driver
        if driver.session_id != session:
            session = driver.session_id
            addr = driver.capabilities["goog:chromeOptions"]["debuggerAddress"]
            threading.Thread(target=capture, args=(addr,), daemon=True).start()
    except Exception:
        pass  # pas encore de navigateur
