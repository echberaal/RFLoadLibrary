"""Orchestration des VU : paliers, itérations, arrêt."""
import os, signal, subprocess, sys, threading, time
from . import state
from .state import PKG, BASE, S, DATA, stop, kill, lock
from .metrics import collect, merged, cache

def kill_tree(p):  # tue robot + chromedriver + chrome
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
    else:
        try: os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError: pass

def vu_loop(n, test):
    while not stop.is_set() and n <= S["target"]:
        it = S["vus"].get(n, {}).get("iter", 0) + 1
        out = state.RUN / "details" / f"vu{n:02d}" / f"it{it:04d}"
        out.mkdir(parents=True, exist_ok=True)
        xml = state.RUN / "xml" / f"vu{n:02d}_it{it:04d}.xml"
        S["vus"][n] = {"iter": it, "status": "en cours"}
        env = dict(os.environ, LIVE_DIR=str(state.RUN / ".live"), LIVE_VU=str(n))
        cmd = [sys.executable, "-m", "robot", "--variable", f"VU:{n}", "--variable", f"ITER:{it}",
               "--listener", str(PKG / "capture" / "live_listener.py"), "--outputdir", str(out), "--output", str(xml),
               "--log", "NONE", "--report", "NONE", str(test)]
        with open(out / "console.log", "w") as log:
            p = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env,
                                 start_new_session=os.name != "nt")
            while p.poll() is None:
                if kill.wait(0.5):
                    kill_tree(p); p.wait(); break
        if kill.is_set():
            xml.unlink(missing_ok=True)  # XML incomplet
        else:
            ok = p.returncode == 0
            with lock: S["passed" if ok else "failed"] += 1
            S["vus"][n]["status"] = "PASS" if ok else "FAIL"
            collect(xml)
        stop.wait(1)
    S["vus"].setdefault(n, {"iter": 0, "status": ""})["status"] += " (terminé)"

def wanted(t):
    for users, minutes in S["plan"]:
        t -= minutes * 60
        if t < 0: return users
    return 0

def run(test, rate):
    threads, last, sample = {}, 0, 0
    while not stop.is_set():
        now = time.time(); t = now - S["start"]
        if t >= S["duration"]: break
        want = wanted(t)
        if want < S["target"]: S["target"] = want
        elif want > S["target"] and now - last >= 1 / rate:
            S["target"] += 1; last = now
        for n in range(1, S["target"] + 1):
            if n not in threads or not threads[n].is_alive():
                threads[n] = threading.Thread(target=vu_loop, args=(n, test)); threads[n].start()
        if now - sample >= 2:
            sample = now
            S["history"].append([round(t), sum(x.is_alive() for x in threads.values())])
        stop.wait(0.1)
    S["target"] = 0
    for x in threads.values(): x.join()
    merged()
    S.update(running=False, end=time.time())

def start(cfg):
    test = (BASE / cfg["test"]).resolve()
    plan = [(int(u), float(m)) for u, m in cfg["plan"]]
    rate = float(cfg["rate"])
    valid = plan and rate > 0 and all(0 <= u <= 50 and m > 0 for u, m in plan)
    if S["running"] or not valid or test.suffix != ".robot" or BASE not in test.parents or not test.is_file():
        return False
    state.RUN = BASE / "rapports" / time.strftime("%Y%m%d_%H%M%S")
    (state.RUN / ".live").mkdir(parents=True); (state.RUN / "xml").mkdir()
    stop.clear(); kill.clear()
    DATA.update(tests={}, errors={}, iters=[], tree={})
    cache[0] = -1
    S.update(running=True, test=test.name, plan=plan, duration=sum(m for _, m in plan) * 60,
             start=time.time(), end=0, passed=0, failed=0, vus={}, target=0, history=[])
    threading.Thread(target=run, args=(test, rate)).start()
    return True
