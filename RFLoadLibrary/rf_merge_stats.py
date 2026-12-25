#!/usr/bin/env python3
"""Fusionne N output.xml Robot Framework en un seul log HTML avec stats par élément.

Usage : python rf_merge_stats.py DOSSIER_OU_FICHIERS... [-o merged_log.html] [--pass-only]
"""
import argparse, json, statistics, sys, xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path


def duration(st):
    """Durée en secondes (RF 7 : elapsed ; RF < 7 : starttime/endtime)."""
    if st.get("elapsed") is not None:
        return float(st.get("elapsed"))
    a, b = st.get("starttime"), st.get("endtime")
    if not a or not b or "N/A" in (a, b):
        return None
    fmt = "%Y%m%d %H:%M:%S.%f"
    return (datetime.strptime(b, fmt) - datetime.strptime(a, fmt)).total_seconds()


def identity(el):
    """(type, nom affiché) : sert à retrouver le même élément d'un run à l'autre."""
    tag, typ = el.tag, el.get("type")
    if tag in ("suite", "test"):
        return tag.upper(), el.get("name", "")
    if tag == "kw":
        lib = el.get("owner") or el.get("library")
        name = el.get("name", "")
        return typ or "KEYWORD", f"{lib}.{name}" if lib else name
    if tag == "for":
        variables = [v.text or "" for v in el.findall("var")]
        return "FOR", f"{' '.join(variables)} {el.get('flavor', 'IN')}"
    if tag == "while":
        return "WHILE", el.get("condition", "")
    if tag == "iter":
        return "ITERATION", ""
    if tag == "branch":
        detail = el.get("condition") or " ".join(p.text or "" for p in el.findall("pattern"))
        return typ or "BRANCH", detail
    return tag.upper(), el.get("name", "")


def new_node(kind, name):
    return {"kind": kind, "name": name, "d": [], "PASS": 0, "FAIL": 0,
            "SKIP": 0, "NOTRUN": 0, "errors": {}, "children": {}, "pts": []}


def merge(el, siblings, seen, pass_only, run):
    st = el.find("status")
    if st is None:
        return
    key = identity(el)
    seen[key] = seen.get(key, 0) + 1          # 2e appel du même kw = 2e ligne
    node = siblings.setdefault((*key, seen[key]), new_node(*key))
    status = st.get("status", "").replace(" ", "")
    if status in ("PASS", "FAIL", "SKIP", "NOTRUN"):
        node[status] += 1
    d = duration(st)
    if d is not None and status != "NOTRUN" and (not pass_only or status == "PASS"):
        node["d"].append(d)
    if d is not None and status != "NOTRUN":
        node["pts"].append([run, round(d, 3), int(status == "FAIL")])
    if status == "FAIL":
        msg = (st.text or "").strip()
        if not msg:
            msg = next((m.text or "" for m in el.findall("msg") if m.get("level") == "FAIL"), "")
        if msg:
            msg = msg[:300]
            node["errors"][msg] = node["errors"].get(msg, 0) + 1
    child_seen = {}
    for child in el:
        merge(child, node["children"], child_seen, pass_only, run)


def percentile(values, p):
    """Interpolation linéaire (comme PERCENTILE d'Excel). values doit être trié."""
    k = (len(values) - 1) * p / 100
    i = int(k)
    j = min(i + 1, len(values) - 1)
    return values[i] + (values[j] - values[i]) * (k - i)


def export(node):
    d = sorted(node["d"])
    stats = None
    if d:
        stats = [d[0], statistics.fmean(d), percentile(d, 50), percentile(d, 80),
                 percentile(d, 90), percentile(d, 95), d[-1]]
        stats = [round(x, 3) for x in stats]
    return {"k": node["kind"], "n": node["name"],
            "c": [node["PASS"], node["FAIL"], node["SKIP"], node["NOTRUN"]],
            "s": stats, "p": node["pts"],
            "e": sorted(node["errors"].items(), key=lambda x: -x[1])[:5],
            "ch": [export(c) for c in node["children"].values()]}


HTML = r"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>Test Execution Log (fusionné)</title>
<style>
:root{--bg:#f3f6f9;--card:#fff;--fg:#17263a;--line:#dbe3ec;--head:#e8eef5;--acc:#2f6fdb;--pass:#12876f;--fail:#d64550;--skip:#b58900;color-scheme:light dark}
@media(prefers-color-scheme:dark){:root{--bg:#0f1824;--card:#172333;--fg:#e4ecf5;--line:#2b3b50;--head:#1f2f44;--acc:#6ea3ff;--pass:#3fc1a3;--fail:#ff7b72;--skip:#e3b341}}
body{margin:auto;max-width:1400px;padding:20px;background:var(--bg);color:var(--fg);font:13px Helvetica,Arial,sans-serif}
h1{font-size:26px;margin:0}h2{font-size:14px;margin:0 0 10px}
.grid{display:grid;gap:12px;margin:14px 0;grid-template-columns:repeat(auto-fit,minmax(150px,1fr))}
.two{grid-template-columns:repeat(auto-fit,minmax(340px,1fr))}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px;min-width:0}
.kpi b{display:block;font-size:24px;margin-top:4px}
.chart{display:flex;align-items:flex-end;gap:2px;height:130px}
.chart i{flex:1;min-width:2px;background:var(--acc);border-radius:3px 3px 0 0;cursor:pointer}
.chart i:hover{opacity:.6}.chart i.f{background:var(--fail)}
.hbar{display:grid;grid-template-columns:minmax(0,1fr) 90px;gap:8px;margin:6px 0;cursor:pointer}
.hbar span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.hbar u{display:block;height:5px;border-radius:3px;background:var(--acc);text-decoration:none}
.name{cursor:pointer}.name:hover{color:var(--acc);text-decoration:underline}
tbody tr:hover{background:var(--head)}
button,input{border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--fg);cursor:pointer}
.bar{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}
button,input{font:inherit;padding:4px 10px}
.wrap{overflow:auto;max-height:80vh;background:var(--card);border:1px solid var(--line);border-radius:10px}
table{border-collapse:collapse;width:100%;white-space:nowrap}
th,td{border-bottom:1px solid var(--line);padding:4px 8px;text-align:right;font-variant-numeric:tabular-nums}
th{position:sticky;top:0;background:var(--head)}
th:first-child,td:first-child{text-align:left}
.tg{display:inline-block;width:16px;cursor:pointer}
.badge{display:inline-block;color:var(--bg);border-radius:3px;padding:1px 5px;margin-right:6px;font-size:11px;font-weight:bold}
.PASS{background:var(--pass)}.FAIL{background:var(--fail)}.SKIP{background:var(--skip)}.NOTRUN{background:#888}
.ok{color:var(--pass)}.ko{color:var(--fail);font-weight:bold}
.err td{text-align:left;color:var(--fail);white-space:pre-wrap}
</style></head><body>
<h1>Test Execution Log</h1><div id="info"></div>
<div class="grid" id="kpis"></div>
<div class="card"><h2>Durée par run (rouge : au moins un test en échec)</h2><div class="chart" id="trend"></div></div>
<div class="grid two"><div class="card"><h2>Keywords les plus lents (P95)</h2><div id="slow"></div></div>
<div class="card"><h2>Keywords qui échouent le plus</h2><div id="failing"></div></div></div>
<div class="card" id="detail" hidden><h2 id="dt"></h2><div class="chart" id="dc"></div></div>
<div class="bar"><button id="all">Tout déplier</button><button id="none">Tout replier</button>
<button id="tests">Jusqu’aux tests</button><button id="fails">Déplier les FAIL</button>
<input id="q" placeholder="Rechercher un élément"></div>
<div class="wrap"><table><thead><tr><th>Élément</th><th>Pass</th><th>Fail</th><th>Skip</th><th>Not run</th>
<th>Min</th><th>Moyenne</th><th>Médiane (P50)</th><th>P80</th><th>P90</th><th>P95</th><th>Max</th></tr></thead>
<tbody id="b"></tbody></table></div>
<script>
const DATA=__DATA__, INFO=__INFO__;
document.getElementById('info').textContent=INFO;
const rows=[], body=document.getElementById('b');
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const fmt=s=>{const m=Math.floor(s/60);return (m?m+' min ':'')+(s-m*60).toFixed(3)+' s'};
function build(n,depth,parent){
  const r={n,depth,parent,open:n.k==='SUITE',kids:[]};rows.push(r);
  r.bad=n.c[1]>0; n.ch.forEach(c=>{const k=build(c,depth+1,r);r.kids.push(k);r.bad=r.bad||k.bad});
  return r}
DATA.forEach(n=>build(n,0,null));
const RUNS=__RUNS__, $=i=>document.getElementById(i);
const pct=(a,p)=>{const k=(a.length-1)*p/100,i=Math.floor(k),j=Math.min(i+1,a.length-1);return a[i]+(a[j]-a[i])*(k-i)};
const chart=list=>{const m=Math.max(...list.map(x=>x.v),0.001);return list.map(x=>`<i class="${x.f?'f':''}" style="height:${Math.max(2,x.v/m*100)}%" title="${esc(x.t)}"></i>`).join('')};
const total=k=>RUNS.reduce((a,r)=>a+r[k],0), times=RUNS.map(r=>r.d).sort((a,b)=>a-b);
const flaky=rows.filter(r=>r.n.k==='TEST'&&r.n.c[0]&&r.n.c[1]).length, nt=total('ok')+total('ko')+total('sk');
const dates=RUNS.map(r=>r.date).filter(Boolean).sort(), day=d=>d.slice(0,10);
$('kpis').innerHTML=[['Runs',RUNS.length],['Runs sans échec',RUNS.filter(r=>!r.ko).length],['Exécutions de tests',nt],
['Taux de réussite',(nt?100*total('ok')/nt:0).toFixed(1)+' %'],['Tests instables',flaky],
['Durée médiane d’un run',fmt(pct(times,50))],['P95 d’un run',fmt(pct(times,95))],
['Période',dates.length?(day(dates[0])===day(dates.at(-1))?day(dates[0]):day(dates[0])+' au '+day(dates.at(-1))):'–']]
.map(([l,v])=>`<div class="card kpi">${l}<b>${v}</b></div>`).join('');
$('trend').innerHTML=chart(RUNS.map(r=>({v:r.d,f:r.ko>0,t:`${r.f} : ${fmt(r.d)}, ${r.ok} pass, ${r.ko} fail`})));
const kw={};rows.forEach((r,i)=>{if(['KEYWORD','SETUP','TEARDOWN'].includes(r.n.k)){const k=kw[r.n.n]||(kw[r.n.n]={n:r.n.n,i,d:[],ko:0});k.d.push(...r.n.p.map(p=>p[1]));k.ko+=r.n.c[1]}});
const list=Object.values(kw).filter(k=>k.d.length);list.forEach(k=>k.p95=pct(k.d.sort((a,b)=>a-b),95));
const topList=(key,label)=>{const l=list.filter(k=>k[key]>0).sort((a,b)=>b[key]-a[key]).slice(0,6);return l.map(k=>`<div class="hbar" data-d="${k.i}"><span>${esc(k.n)}<u style="width:${k[key]/l[0][key]*100}%"></u></span><span>${label(k)}</span></div>`).join('')||'Aucun échec'};
$('slow').innerHTML=topList('p95',k=>fmt(k.p95));$('failing').innerHTML=topList('ko',k=>k.ko+' fail');
function show(i){const n=rows[i].n;$('detail').hidden=false;$('dt').textContent=`${n.n||n.k} : durée à chaque exécution`;
 $('dc').innerHTML=chart(n.p.map(([r,d,f])=>({v:d,f,t:`${RUNS[r].f} : ${fmt(d)}${f?' (FAIL)':''}`})));$('detail').scrollIntoView({block:'nearest',behavior:'smooth'})}
document.addEventListener('click',e=>{const t=e.target.closest('[data-d]');if(t)show(+t.dataset.d)});
function draw(){
  const q=document.getElementById('q').value.toLowerCase();let keep=null;
  if(q){keep=new Set();rows.forEach(r=>{if(r.n.n.toLowerCase().includes(q))for(let p=r;p;p=p.parent)keep.add(p)})}
  let h='';rows.forEach((r,i)=>{
    if(keep){if(!keep.has(r))return}else for(let p=r.parent;p;p=p.parent)if(!p.open)return;
    const [ok,ko,sk,nr]=r.n.c, st=ko?'FAIL':ok?'PASS':sk?'SKIP':'NOTRUN';
    h+=`<tr><td style="padding-left:${8+r.depth*20}px"><span class="tg" data-i="${i}">${r.kids.length||r.n.e.length?(r.open?'▼':'▶'):''}</span><span class="badge ${st}">${esc(r.n.k)}</span><span class="name" data-d="${i}">${esc(r.n.n)}</span></td>`
     +`<td class="ok">${ok}</td><td class="${ko?'ko':''}">${ko}</td><td>${sk}</td><td>${nr}</td>`
     +(r.n.s?r.n.s.map(v=>`<td>${fmt(v)}</td>`).join(''):'<td>–</td>'.repeat(7))+'</tr>';
    if(r.open)r.n.e.forEach(([m,c])=>h+=`<tr class="err"><td colspan="12" style="padding-left:${30+r.depth*20}px">${c}× ${esc(m)}</td></tr>`)});
  body.innerHTML=h}
body.onclick=e=>{const i=e.target.closest('tr')?.querySelector('.tg')?.dataset.i;if(i!==undefined){rows[i].open=!rows[i].open;draw()}};
const set=f=>()=>{rows.forEach(r=>r.open=f(r));draw()};
document.getElementById('all').onclick=set(()=>true);
document.getElementById('none').onclick=set(()=>false);
document.getElementById('tests').onclick=set(r=>r.n.k==='SUITE');
document.getElementById('fails').onclick=set(r=>r.bad);
document.getElementById('q').oninput=draw;
draw();
</script></body></html>"""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("inputs", nargs="+", help="dossiers et/ou fichiers output.xml")
    ap.add_argument("-o", "--out", default="merged_log.html")
    ap.add_argument("--pass-only", action="store_true", help="durées calculées sur les PASS uniquement")
    args = ap.parse_args()

    files = []
    for p in map(Path, args.inputs):
        files += sorted(p.rglob("*.xml")) if p.is_dir() else [p]

    tree, count, runs = {}, 0, []
    for f in dict.fromkeys(files):
        try:
            root = ET.parse(f).getroot()
        except (ET.ParseError, OSError) as e:
            print(f"IGNORÉ {f} : {e}", file=sys.stderr)
            continue
        if root.tag != "robot":                 # xunit, etc.
            continue
        seen = {}
        for suite in root.findall("suite"):
            merge(suite, tree, seen, args.pass_only, count)
        sts = [x.find("status") for x in root.findall("suite")]
        tests = [t.find("status").get("status") for t in root.iter("test")]
        runs.append({"f": f"{f.parent.name}/{f.name}", "date": root.get("generated", "")[:19],
                     "d": round(sum(duration(x) or 0 for x in sts), 3),
                     "ok": tests.count("PASS"), "ko": tests.count("FAIL"), "sk": tests.count("SKIP")})
        count += 1
    if not count:
        sys.exit("Aucun output.xml Robot Framework trouvé.")

    info = f"{count} rapports fusionnés" + (" (durées : PASS uniquement)" if args.pass_only else "")
    data = json.dumps([export(n) for n in tree.values()], ensure_ascii=False).replace("<", "\\u003c")
    html = HTML.replace("__INFO__", json.dumps(info, ensure_ascii=False)).replace("__RUNS__", json.dumps(runs).replace("<", "\\u003c")).replace("__DATA__", data)
    Path(args.out).write_text(html, encoding="utf-8")
    print(f"{info} -> {args.out}")


if __name__ == "__main__":
    main()
