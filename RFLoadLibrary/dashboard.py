"""python dashboard.py  ->  http://localhost:8089"""
import html, webbrowser, base64, json, os, signal, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import xml.etree.ElementTree as ET
from .rf_merge_stats import duration, percentile, merge, export

PKG = Path(__file__).resolve().parent
BASE = Path.cwd().resolve()  # le projet de l'utilisateur
stop, kill, lock = threading.Event(), threading.Event(), threading.Lock()
S = {"running": False, "test": "", "users": 0, "duration": 0, "plan": [], "target": 0, "history": [], "start": 0, "end": 0,
     "passed": 0, "failed": 0, "vus": {}}
RUN = BASE / "rapports"

def kill_tree(p):  # tue robot + chromedriver + chrome
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
    else:
        try: os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError: pass

DATA = {"tests": {}, "errors": {}, "iters": [], "tree": {}}
report_lock = threading.Lock()

def collect(xml):  # métriques live à partir de l'output.xml de l'itération finie
    try: root = ET.parse(xml).getroot()
    except (ET.ParseError, OSError): return
    with lock:
        seen = {}
        for suite in root.findall("suite"):  # même fusion que rf_merge_stats
            merge(suite, DATA["tree"], seen, False, len(DATA["iters"]))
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

def tree():
    with lock: return [slim(export(n)) for n in DATA["tree"].values()]

def merged():
    out = RUN / "merged_log.html"
    with report_lock:
        r = subprocess.run([sys.executable, str(PKG / "rf_merge_stats.py"), str(RUN / "xml"), "-o", str(out)],
                           capture_output=True)
    return out if r.returncode == 0 else None

def vu_loop(n, test):
    while not stop.is_set() and n <= S["target"]:
        it = S["vus"].get(n, {}).get("iter", 0) + 1
        out = RUN / "details" / f"vu{n:02d}" / f"it{it:04d}"
        out.mkdir(parents=True, exist_ok=True)
        xml = RUN / "xml" / f"vu{n:02d}_it{it:04d}.xml"
        S["vus"][n] = {"iter": it, "status": "en cours"}
        env = dict(os.environ, LIVE_DIR=str(RUN / ".live"), LIVE_VU=str(n))
        cmd = [sys.executable, "-m", "robot", "--variable", f"VU:{n}", "--variable", f"ITER:{it}",
               "--listener", str(PKG / "live_listener.py"), "--outputdir", str(out), "--output", str(xml),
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
    if any((RUN / "xml").glob("*.xml")):  # rapport global
        subprocess.run([sys.executable, "-m", "robot.rebot", "--name", "Run", "--outputdir", str(RUN),
                        str(RUN / "xml" / "*.xml")], capture_output=True)
    merged()
    S.update(running=False, end=time.time())

def start(cfg):
    global RUN
    test = (BASE / cfg["test"]).resolve()
    plan = [(int(u), float(m)) for u, m in cfg["plan"]]
    rate = float(cfg["rate"])
    valid = plan and rate > 0 and all(0 <= u <= 50 and m > 0 for u, m in plan)
    if S["running"] or not valid or test.suffix != ".robot" or BASE not in test.parents or not test.is_file():
        return False
    RUN = BASE / "rapports" / time.strftime("%Y%m%d_%H%M%S")
    (RUN / ".live").mkdir(parents=True); (RUN / "xml").mkdir()
    stop.clear(); kill.clear()
    DATA.update(tests={}, errors={}, iters=[], tree={})
    S.update(running=True, test=test.name, plan=plan, duration=sum(m for _, m in plan) * 60,
             start=time.time(), end=0, passed=0, failed=0, vus={}, target=0, history=[])
    threading.Thread(target=run, args=(test, rate)).start()
    return True

PAGE = """<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RF Load</title><style>
:root{color-scheme:light dark;--bg:#eef2f9;--card:#fff;--line:#dbe2ef;--text:#14213a;--mute:#66758f;--blue:#3d6bff;--ok:#16a34a;--ko:#e5484d}
@media(prefers-color-scheme:dark){:root{--bg:#0e1626;--card:#172238;--line:#263553;--text:#eaf0fb;--mute:#8d9cb8;--blue:#6690ff;--ok:#34d399;--ko:#ff6b73}}
*{box-sizing:border-box;margin:0}html,body{height:100%;overflow:hidden}
body{display:flex;flex-direction:column;gap:8px;padding:8px;background:var(--bg);color:var(--text);font:13px system-ui;font-variant-numeric:tabular-nums}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px}
header{display:flex;flex-wrap:wrap;gap:16px;align-items:center;padding:8px 14px}header h1{font-size:18px}b{font-size:17px}
#ok{color:var(--ok)}#ko{color:var(--ko)}.ctl{margin-left:auto;display:flex;gap:8px;align-items:center}
input{padding:6px 8px;font:inherit;color:var(--text);background:var(--bg);border:1px solid var(--line);border-radius:8px}
button{font:600 13px system-ui;padding:7px 14px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--text);cursor:pointer}
button:disabled{opacity:.35;cursor:default}#start{background:var(--blue);border-color:var(--blue);color:#fff}#stop{color:var(--ko);border-color:var(--ko)}
#work{flex:1;min-height:0;display:grid;grid-template-columns:minmax(0,1fr) 320px;gap:8px}
main{display:flex;flex-direction:column;gap:6px;min-height:0;min-width:0}
#grid{flex:1;min-height:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));grid-template-rows:repeat(3,minmax(0,1fr));gap:6px}
figure{display:flex;flex-direction:column;min-height:0;min-width:0;overflow:hidden;cursor:zoom-in}figure[hidden]{display:none}
figure.PASS{border-color:var(--ok)}figure.FAIL{border-color:var(--ko)}
figcaption{display:flex;gap:8px;padding:3px 8px;white-space:nowrap}figcaption span:last-child{margin-left:auto;color:var(--mute);overflow:hidden;text-overflow:ellipsis}
figure img{flex:1;min-height:0;width:100%;height:0;object-fit:contain;background:var(--bg)}
figure.zoom{position:fixed;inset:3vh 3vw;z-index:2;cursor:zoom-out;box-shadow:0 0 0 100vmax #000c}
#pager{display:flex;justify-content:center;gap:6px;min-height:30px}#pager .on{background:var(--blue);color:#fff}
aside{min-height:0;overflow-y:auto;padding:12px;display:flex;flex-direction:column;gap:10px}
.stage{display:flex;gap:6px;align-items:center;padding:6px 8px;margin-bottom:6px;background:var(--bg);border:1px solid var(--line);border-left:4px solid var(--ok);border-radius:8px}.stage input{width:62px}
.del{margin-left:auto;padding:5px 7px;color:var(--ko);border-color:transparent;background:transparent;transition:.2s}
.del:hover{background:var(--ko);color:#fff;transform:scale(1.1)}.del .lid{transition:.2s;transform-origin:20px 6px}.del:hover .lid{transform:rotate(18deg) translateY(-2px)}
#add{border:1px dashed var(--ok);color:var(--ok)}#chart{width:100%;flex:none;fill:var(--mute);font-size:10px}
@media(max-width:900px){#work{grid-template-columns:1fr;grid-template-rows:2fr 1fr}}[hidden]{display:none!important}.btn{padding:7px 12px;border:1px solid var(--blue);border-radius:8px;color:var(--blue);text-decoration:none;font-weight:600}
.tabs{display:flex;gap:6px}.tabs .on{background:var(--blue);color:#fff}
#metrics{flex:1;min-height:0;overflow:auto;padding:14px}#metrics table{width:100%;border-collapse:collapse;margin:8px 0 18px}
#metrics th,#metrics td{padding:6px;border-bottom:1px solid var(--line);text-align:right}#metrics td:first-child,#metrics th:first-child{text-align:left}#tree{overflow-x:auto}#tree td,#tree th{white-space:nowrap}#tree tr[data-k]{cursor:pointer}#tree tbody tr:hover{background:var(--bg)}
.kind{font-size:10px;font-weight:700;color:#fff;border-radius:3px;padding:1px 5px;margin:0 6px;background:var(--ok)}.kind.ko{background:var(--ko)}.kpis{display:grid;grid-template-columns:repeat(7,minmax(105px,1fr));gap:8px;overflow-x:auto;margin-bottom:14px}
.kpi{display:grid;gap:4px;padding:12px;border:1px solid var(--line);border-radius:12px;color:var(--blue)}.kpi b{font-size:22px;color:var(--text)}.kpi span{color:var(--mute);font-size:12px}
.kpi.pass,.kpi.fail{color:#fff;border:0}.kpi.pass{background:linear-gradient(135deg,#15803d,#22c55e)}.kpi.fail{background:linear-gradient(135deg,#b91c1c,#ef4444)}
.kpi.pass b,.kpi.fail b,.kpi.pass span,.kpi.fail span{color:#fff}
#errors{flex:1;min-height:0;overflow:auto}#errors table{width:100%;border-collapse:collapse}#errors th,#errors td{padding:10px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
#errors th{position:sticky;top:0;background:var(--card);color:var(--mute)}#errors tbody tr:hover{background:var(--bg)}.msg{color:var(--ko);width:55%;overflow-wrap:anywhere}
.count{background:var(--ko);color:#fff;border-radius:20px;padding:2px 10px;font-weight:700}.share{width:80px;height:6px;border-radius:6px;background:var(--line)}.share i{display:block;height:100%;border-radius:6px;background:var(--ko)}.empty{padding:30px;text-align:center;color:var(--mute)}.bar{display:flex;align-items:center;gap:4px;padding:3px 8px;background:var(--line)}.bar i{width:8px;height:8px;border-radius:50%;background:#ff5f57}.bar i:nth-child(2){background:#febc2e}.bar i:nth-child(3){background:#28c840}
.bar span{flex:1;min-width:0;margin-left:6px;padding:1px 10px;border-radius:20px;background:var(--card);font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.round{display:grid;place-items:center;width:38px;height:38px;padding:0;border-radius:50%;transition:.2s}
.round:not(:disabled):hover{transform:scale(1.12);box-shadow:0 4px 14px #0004}.round:active{transform:scale(.95)}
#stop:not(:disabled){animation:pulse 1.6s infinite}#stop.force{background:var(--ko);color:#fff}@keyframes pulse{0%{box-shadow:0 0 0 0 #e5484d66}100%{box-shadow:0 0 0 9px #e5484d00}}
.btn{display:inline-flex;align-items:center;gap:6px}
.ghost{border:0;background:none;padding:4px 6px;vertical-align:middle;color:var(--blue);transition:.2s}.ghost:hover{transform:scale(1.25)}.ghost.fail{color:var(--ko)}
#ring{position:relative;width:40px;height:40px;border-radius:50%;background:conic-gradient(var(--ok) calc(var(--p,0)*1%),var(--line) 0)}
#ring::before{content:"";position:absolute;inset:4px;border-radius:50%;background:var(--card)}
#ring::after{content:attr(data-p);position:absolute;inset:0;display:grid;place-items:center;font:700 10px Helvetica,Arial,sans-serif}
#ring.run{box-shadow:0 0 0 0 #16a34a55;animation:beat 1.4s infinite}@keyframes beat{100%{box-shadow:0 0 0 8px #16a34a00}}
#pager{align-items:center}#pager button{display:grid;place-items:center;min-width:30px;height:30px;padding:0 8px;border-radius:50%}
figcaption span:last-child{font:700 13px Helvetica,Arial,sans-serif}
@media(prefers-reduced-motion:reduce){#stop,#ring{animation:none!important}}</style>
<header class="card"><h1>RF Load</h1><span id="name">Prêt</span><i id="ring" data-p="0%"></i><b id="time">00:00:00</b>
<div class="ctl"><input id="test" value="Tests/Main.robot" aria-label="Test"><label>VU/s <input id="rate" type="number" value="1" style="width:60px"></label>
<a class="btn" href="/download"><svg class="" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12M7 11l5 5 5-5M4 21h16"/></svg> Télécharger le log</a>
<button class="round" onclick="if(!this.dataset.sure){this.dataset.sure=1;this.style.background='var(--ko)';this.title='Cliquer encore pour quitter';return}post('/quit')" title="Quitter le dashboard" aria-label="Quitter le dashboard">⏻</button>
<button id="start" class="round" onclick="go()" title="Démarrer" aria-label="Démarrer"><svg class="" width="18" height="18" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 4l13 8-13 8z"/></svg></button><button id="stop" class="round" onclick="halt()" title="Arrêter" aria-label="Arrêter" disabled><svg class="" width="18" height="18" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 6h12v12H6z"/></svg></button></div></header>
<div id="work"><main><nav class="tabs"><button id="t0" class="on" onclick="tab(0)">Écrans</button><button id="t1" onclick="tab(1)">Métriques</button><button id="t2" onclick="tab(2)">Erreurs</button></nav>
<section id="errors" class="card" hidden></section>
<section id="metrics" class="card" hidden><div id="sum"></div>
<strong>Test Execution Log</strong> <button class="ghost all" onclick="fold('all')" title="Tout déplier" aria-label="Tout déplier"><svg class="" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 6l5 5 5-5M7 13l5 5 5-5"/></svg></button> <button class="ghost none" onclick="fold('none')" title="Tout replier" aria-label="Tout replier"><svg class="" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 11l5-5 5 5M7 18l5-5 5 5"/></svg></button> <button class="ghost fail" onclick="fold('fail')" title="Déplier les FAIL" aria-label="Déplier les FAIL"><svg class="" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3L2 21h20zM12 10v5M12 18h.01"/></svg></button>
<div id="tree"></div></section><div id="grid"></div><nav id="pager"></nav></main>
<aside class="card"><strong>Paliers de charge</strong><div id="plan"></div><button id="add" onclick="addStage(5,10)">+ Ajouter un palier</button>
<strong>VU dans le temps</strong><svg id="chart" viewBox="0 0 300 180"></svg></aside></div>
<script>
const $=id=>document.getElementById(id), fmt=s=>new Date(Math.max(0,s)*1000).toISOString().slice(11,19);
const post=(u,b={})=>fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});
const TRASH='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path class="lid" d="M4 6h16M9 6V3h6v3"/><path d="M6 9l1 12h10l1-12M10 11v7M14 11v7"/></svg>';
let page=0, stopping=false, last, at=0;
async function go(){const r=await post('/start',{test:$('test').value,plan:plan(),rate:$('rate').value});
 if(r.ok){$('grid').replaceChildren();opened.clear();page=0;stopping=false;paginate()}else alert('Refusé : run déjà en cours ou paramètres invalides')}
function tab(i){$('grid').hidden=$('pager').hidden=i!==0;$('metrics').hidden=i!==1;$('errors').hidden=i!==2;
 [0,1,2].forEach(k=>$('t'+k).className=k===i?'on':'')}
const esc=x=>String(x).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const icon=d=>`<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="${d}"/></svg>`;
const ICONS={rate:'M13 2L4 14h7l-1 8 9-12h-7z',runs:'M4 12a8 8 0 0114-5l2 2M20 4v5h-5M20 12a8 8 0 01-14 5l-2-2M4 20v-5h5',pass:'M22 12a10 10 0 11-20 0 10 10 0 0120 0M8 12l3 3 5-6',fail:'M22 12a10 10 0 11-20 0 10 10 0 0120 0M9 9l6 6M15 9l-6 6',pct:'M19 5L5 19M7 5a2 2 0 100 4 2 2 0 000-4M17 15a2 2 0 100 4 2 2 0 000-4',med:'M12 7v5l3 2M22 12a10 10 0 11-20 0 10 10 0 0120 0',p95:'M3 20h18M6 16v-4M11 16V8M16 16V4'};
function showMetrics(s){const m=s.metrics, total=s.passed+s.failed;
 $('sum').innerHTML='<div class="kpis">'+[['rate','Débit (itérations/min)',m.rate],['runs','Total runs',total],['pass','Pass',s.passed],['fail','Fails',s.failed],
 ['pct','Taux de réussite',total?(100*s.passed/total).toFixed(1)+' %':'–'],['med','Durée médiane d’un run',m.iter?m.iter[1]+' s':'–'],['p95','P95 d’un run',m.iter?m.iter[2]+' s':'–']]
 .map(([k,l,v])=>`<div class="kpi ${k}">${icon(ICONS[k])}<b>${v}</b><span>${l}</span></div>`).join('')+'</div>'
 +`<table><tr><th>Test case</th><th>Pass</th><th>Fail</th><th>% erreur</th><th>Moyenne</th><th>P50</th><th>P95</th><th>Max</th></tr>${m.tests.map(([n,ok,ko,d])=>`<tr><td>${esc(n)}</td><td>${ok}</td><td>${ko}</td><td>${Math.round(100*ko/(ok+ko||1))} %</td>${d?d.map(v=>`<td>${v} s</td>`).join(''):'<td>–</td>'.repeat(4)}</tr>`).join('')}</table>`;
 const all=m.errors.reduce((a,e)=>a+e[2],0);
 $('t2').textContent=all?`Erreurs (${all})`:'Erreurs';
 $('errors').innerHTML=all?`<table><thead><tr><th>Test case</th><th>Message</th><th>Occurrences</th><th>Part</th><th>Dernière</th></tr></thead><tbody>${m.errors.map(([t,msg,c,at])=>`<tr><td><strong>${esc(t)}</strong></td><td class="msg">${esc(msg)}</td><td><span class="count">${c}</span></td>
 <td><div class="share"><i style="width:${100*c/all}%"></i></div>${Math.round(100*c/all)} %</td><td>${new Date(at*1000).toLocaleTimeString('fr-FR')}</td></tr>`).join('')}</tbody></table>`:'<p class="empty">✅ Aucune erreur pour le moment</p>'}
let nodes=[], opened=new Map();
const secs=v=>v<60?v.toFixed(2)+' s':Math.floor(v/60)+' min '+(v%60).toFixed(0)+' s';
const hasFail=n=>n.c[1]>0||n.ch.some(hasFail);
function renderTree(){let h='';
 const walk=(n,depth,key)=>{const open=opened.has(key)?opened.get(key):n.k==='SUITE', [ok,ko]=n.c;
  h+=`<tr ${n.ch.length?`data-k="${key}" data-o="${open?1:''}"`:''}><td style="padding-left:${6+depth*18}px">${n.ch.length?(open?'▼':'▶'):'&nbsp;&nbsp;'}<span class="kind ${ko?'ko':''}">${esc(n.k)}</span>${esc(n.n)}</td><td>${ok}</td><td>${ko}</td>`
  +(n.s?[1,0,6,2,3,4,5].map(i=>`<td>${secs(n.s[i])}</td>`).join(''):'<td>–</td>'.repeat(7))+'</tr>';
  if(open)n.ch.forEach((c,i)=>walk(c,depth+1,key+'.'+i))};
 nodes.forEach((n,i)=>walk(n,0,''+i));
 $('tree').innerHTML=nodes.length?`<table><thead><tr>${['Élément','Pass','Fail','Moyenne','Min','Max','Médiane','P80','P90','P95'].map(t=>`<th>${t}</th>`).join('')}</tr></thead><tbody>${h}</tbody></table>`:'<p>En attente de la première itération terminée</p>'}
function fold(mode){const walk=(n,key)=>{opened.set(key,mode==='all'||(mode==='fail'&&hasFail(n)));n.ch.forEach((c,i)=>walk(c,key+'.'+i))};nodes.forEach((n,i)=>walk(n,''+i));renderTree()}
$('tree').onclick=e=>{const r=e.target.closest('tr[data-k]');if(r){opened.set(r.dataset.k,!r.dataset.o);renderTree()}};
let seen=-1;
async function loadTree(){try{const t=await(await fetch('/tree')).text();if(t!==seen){seen=t;nodes=JSON.parse(t);renderTree()}}catch(e){}setTimeout(loadTree,2000)}
loadTree();
function halt(){post('/stop');stopping=true;$('stop').classList.add('force');$('stop').title='Forcer l’arrêt'}
function paginate(){const all=[...$('grid').children], n=Math.max(1,Math.ceil(Math.max(0,...all.map(f=>+f.style.order))/9));
 page=Math.max(0,Math.min(page,n-1));all.forEach(f=>f.hidden=Math.floor((f.style.order-1)/9)!==page);
 const shown=all.filter(f=>!f.hidden).length, cols=shown<2?1:shown<5?2:3, rows=shown<3?1:shown<7?2:3;
 $('grid').style.gridTemplateColumns=`repeat(${cols},minmax(0,1fr))`;$('grid').style.gridTemplateRows=`repeat(${rows},minmax(0,1fr))`;
 const key=n+':'+page;if($('pager').dataset.key===key)return;$('pager').dataset.key=key;$('pager').replaceChildren();
 if(n>1){const add=(html,to,cls,label)=>{const b=document.createElement('button');b.innerHTML=html;b.className=cls;b.title=label;b.disabled=to<0||to>=n;b.onclick=()=>{page=to;paginate()};$('pager').append(b)};
  const arrow=d=>`<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="${d}"/></svg>`;
  add(arrow('M15 5l-7 7 7 7'),page-1,'','Page précédente');for(let i=0;i<n;i++)add(i+1,i,i===page?'on':'',`Page ${i+1}`);add(arrow('M9 5l7 7-7 7'),page+1,'','Page suivante')}}
let wheel=0;$('grid').onwheel=e=>{if(Date.now()-wheel>400){wheel=Date.now();page+=Math.sign(e.deltaY);paginate()}};
addEventListener('keydown',e=>{if(e.key==='Escape')document.querySelector('.zoom')?.classList.remove('zoom')});
function tile(n){const f=document.createElement('figure');f.id='vu'+n;f.style.order=n;f.className='card';
 f.innerHTML='<figcaption><strong></strong><span></span><span></span></figcaption><div class="bar"><i></i><i></i><i></i><span></span></div><img alt="En attente du navigateur">';
 f.onclick=()=>f.classList.toggle('zoom');$('grid').append(f);paginate();return f}
function addStage(u,m){const d=document.createElement('div');d.className='stage';
 d.innerHTML=`<input type="number" min="0" max="50" value="${u}">VU<input type="number" min="0.5" step="0.5" value="${m}">min<button class="del" title="Supprimer ce palier">${TRASH}</button>`;
 d.querySelector('.del').onclick=()=>{d.remove();draw()};d.oninput=()=>draw();$('plan').append(d);draw()}
const plan=()=>[...$('plan').children].map(d=>[...d.querySelectorAll('input')].map(i=>+i.value));
function draw(){const st=last&&last.test?last:null, live=st&&st.running, p=live?st.plan:plan();
 const total=p.reduce((a,x)=>a+x[1]*60,0)||1, max=Math.max(1,...p.map(x=>x[0]));
 const X=t=>25+t/total*265, Y=u=>155-u/max*140;let t=0,pts=[];
 for(const[u,m]of p){pts.push([X(t),Y(u)]);t+=m*60;pts.push([X(t),Y(u)])}
 let s=`<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#22c55e" stop-opacity=".95"/><stop offset="1" stop-color="#22c55e" stop-opacity=".35"/></linearGradient></defs>`;
 for(let i=0;i<=4;i++)s+=`<path d="M25 ${15+i*35}H290" stroke="var(--line)"/>`;
 s+=`<text x="4" y="18">${max}</text><text x="10" y="158">0</text><text x="245" y="172">${Math.round(total/60)} min</text>`;
 if(st){const el=Math.min(total,live?st.now-st.start+(performance.now()-at)/1000:st.end-st.start), h=st.history.filter(x=>x[0]<=el);
  const u=live?Object.values(st.vus).filter(v=>!v.status.includes('terminé')).length:(h.at(-1)?.[1]||0);
  const real=[...h,[el,u]].map(([a,b])=>[X(a),Y(b)]), x=X(el);
  s+=`<rect x="25" y="15" width="${x-25}" height="140" fill="#22c55e" opacity=".18"/><polygon points="25,155 ${real.join(' ')} ${x},155" fill="url(#g)" stroke="#16a34a" stroke-width="2"/>
  <path d="M${x} 15V155" stroke="#22c55e" stroke-width="6" opacity=".3"/><path d="M${x} 15V155" stroke="#16a34a" stroke-width="2"/><text x="25" y="11">${Math.round(el/total*100)} % écoulé</text>`}
 s+=`<polyline points="${pts.join(' ')}" fill="none" stroke="var(--blue)" stroke-width="1.5" stroke-dasharray="4 3"/>`;$('chart').innerHTML=s}
async function tick(){try{const s=await(await fetch('/status')).json();last=s;at=performance.now();
 $('name').textContent=s.test?(s.running?'En cours':'Terminé'):'Prêt';
 $('time').textContent=s.test?`${fmt((s.end||s.now)-s.start)} / ${fmt(s.duration)}`:'00:00:00';
 const pc=s.duration?Math.min(100,100*((s.end||s.now)-s.start)/s.duration):0, ring=$('ring');
 ring.style.setProperty('--p',pc);ring.dataset.p=Math.floor(pc)+'%';ring.classList.toggle('run',s.running);
 $('start').disabled=$('add').disabled=s.running;$('stop').disabled=!s.running;
 document.querySelectorAll('.stage input,.del').forEach(e=>e.disabled=s.running);
 if(!s.running)stopping=false;if(!stopping){$('stop').classList.remove('force');$('stop').title='Arrêter'}
 for(const[n,v]of Object.entries(s.vus)){const f=$('vu'+n)||tile(n);
  f.className='card '+v.status.split(' ')[0]+(f.classList.contains('zoom')?' zoom':'');
  const[a,b,c]=f.firstChild.children;a.textContent='VU '+n;b.textContent=`it. ${v.iter}, ${v.status}`;c.textContent=v.step;const u=f.children[1].lastChild;u.textContent=v.url||'about:blank';u.title=v.url}
 showMetrics(s);draw()}catch(e){$('name').textContent='Serveur injoignable'}setTimeout(tick,1000)}
new EventSource('/stream').onmessage=e=>{const d=JSON.parse(e.data), f=$('vu'+d.vu)||tile(d.vu);f.lastChild.src='data:image/jpeg;base64,'+d.img};
setInterval(()=>{if(last&&last.running)draw()},100);
addStage(2,10);addStage(5,10);addStage(10,10);tick()</script>"""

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
                for f in (RUN / ".live").glob("vu*.jpg"):
                    try:
                        m = f.stat().st_mtime_ns
                        if seen.get(f) == m: continue
                        data = base64.b64encode(f.read_bytes()).decode(); seen[f] = m
                    except OSError: continue
                    self.wfile.write(f'data: {{"vu":{f.stem[2:]},"img":"{data}"}}\n\n'.encode())
                if time.time() - ping > 5:
                    ping = time.time(); self.wfile.write(b": ping\n\n")
                self.wfile.flush(); time.sleep(0.05)
        except OSError: pass  # onglet fermé
    def download(self):
        out = merged() if S["start"] else None
        if not out:
            return self.send("Aucune itération terminée pour le moment.".encode(), "text/plain; charset=utf-8", 404)
        html = out.read_text(encoding="utf-8")
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Disposition", f'attachment; filename="execution_log_{RUN.name}.html"')
        self.end_headers(); self.wfile.write(html.encode())
    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/": return self.send(render().encode(), "text/html; charset=utf-8")
        if path == "/status":
            vus = {}
            for n, v in list(S["vus"].items()):
                f = RUN / ".live" / f"vu{n}.txt"
                u = RUN / ".live" / f"vu{n}.url"
                url = u.read_text(encoding="utf-8", errors="ignore") if u.exists() else ""
                vus[n] = dict(v, url=url, step=f.read_text(encoding="utf-8", errors="ignore") if f.exists() else "")
            return self.send(json.dumps(dict(S, vus=vus, now=time.time(), metrics=metrics())).encode())
        if path == "/stream": return self.stream()
        if path == "/download": return self.download()
        if path == "/tree": return self.send(json.dumps(tree()).encode())
        self.send(b"", code=404)
    def do_POST(self):
        if self.headers.get("Content-Type") != "application/json": return self.send(b"", code=415)
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/quit":
            quit_event.set(); stop.set(); return self.send(b"{}")
        if self.path == "/stop":
            if stop.is_set(): kill.set()  # 2e clic = arrêt forcé
            stop.set(); return self.send(b"{}")
        self.send(b"{}", code=200 if self.path == "/start" and start(body) else 400)

CFG = {"test": "", "plan": [], "rate": 1}

def render():
    stages = "".join(f"addStage({u},{m});" for u, m in CFG["plan"])
    return (PAGE.replace('value="Tests/Main.robot"', f'value="{html.escape(CFG["test"])}"')
                .replace('value="1" style="width:60px"', f'value="{CFG["rate"]}" style="width:60px"')
                .replace("addStage(2,10);addStage(5,10);addStage(10,10);", stages))

quit_event = threading.Event()

def serve(test, plan, rate=1, port=8089, autostart=False, open_browser=True, keep_open=True, headless=True):
    """Démarre le dashboard ; retourne (pass, fail)."""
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
            if not S["running"] and (quit_event.is_set() or (done and not keep_open)):
                break
    except BaseException:  # Ctrl+C (Robot lève sa propre exception)
        stop.set(); kill.set()
        raise
    finally:
        while S["running"] and stop.is_set(): time.sleep(0.2)
        httpd.shutdown(); httpd.server_close()
    return S["passed"], S["failed"]