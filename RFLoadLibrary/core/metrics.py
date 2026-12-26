"""Métriques et rapports, à partir des output.xml."""
import json, subprocess, sys, threading, time
import xml.etree.ElementTree as ET
from . import state
from .state import PKG, S, DATA, lock
from ..rf_merge_stats import duration, percentile, merge, export

report_lock = threading.Lock()

def collect(xml):  # métriques live à partir de l'output.xml de l'itération finie
    try: root = ET.parse(xml).getroot()
    except (ET.ParseError, OSError): return
    with lock:
        seen = {}
        for suite in root.findall("suite"):  # même fusion que rf_merge_stats
            merge(suite, DATA["tree"], seen, False, len(DATA["iters"]))
        prune(DATA["tree"])
        DATA["iters"].append(duration(root.find("suite/status")) or 0)
        for t in root.iter("test"):
            st = t.find("status")
            m = DATA["tests"].setdefault(t.get("name"), {"ok": 0, "ko": 0, "d": []})
            m["d"].append(duration(st) or 0)
            if st.get("status") == "PASS": m["ok"] += 1
            elif st.get("status") == "FAIL":
                m["ko"] += 1
                key = (t.get("name"), (st.text or "").strip()[:300])
                e = DATA["errors"].setdefault(key, [0, 0])
                e[0] += 1; e[1] = time.time()

def stats(d):
    d = sorted(d)
    return [round(x, 2) for x in (sum(d) / len(d), percentile(d, 50), percentile(d, 95), d[-1])] if d else None

def metrics():
    with lock:
        minutes = ((S["end"] or time.time()) - S["start"]) / 60 if S["start"] else 0
        return {"rate": round(len(DATA["iters"]) / minutes, 1) if minutes else 0, "iter": stats(DATA["iters"]),
                "tests": [[k, v["ok"], v["ko"], stats(v["d"])] for k, v in DATA["tests"].items()],
                "errors": [[*k, *v] for k, v in sorted(DATA["errors"].items(), key=lambda x: -x[1][0])[:20]]}

def slim(x):  # les points par run ne servent qu'aux graphiques
    x.pop("p")
    for child in x["ch"]: slim(child)
    return x

cache = [-1, b"[]"]  # arbre recalculé seulement après une nouvelle itération

def tree():
    with lock:
        if cache[0] != len(DATA["iters"]):
            cache[:] = len(DATA["iters"]), json.dumps([slim(export(n)) for n in DATA["tree"].values()]).encode()
        return cache[1]

def prune(nodes):  # points par run inutiles en live : on libère la RAM
    for n in nodes.values():
        n["pts"].clear(); prune(n["children"])

def merged():
    out = state.RUN / "merged_log.html"
    with report_lock:
        r = subprocess.run([sys.executable, str(PKG / "rf_merge_stats.py"), str(state.RUN / "xml"), "-o", str(out)],
                           capture_output=True)
    return out if r.returncode == 0 else None
