#!/usr/bin/env python3
"""Build self-contained index.html for TempO: thesis + resilience chart + per-task poison gallery."""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data = json.load(open(os.path.join(ROOT,"site_data.json"), encoding="utf-8"))
svg = open(os.path.join(ROOT,"erosion_chart.svg"), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT,"erosion_chart.svg")) else ""

# overall stats
tested = [t for t in data if t["tested"]>0]
zero = [t for t in data if t["tested"]>0 and t["solved"]==0]
rich = [t for t in data if t["rich"]]

HTML = r"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>TempO — Temporal Observability for Coding Agents</title>
<style>
:root{--bg:#0a0c10;--panel:#12151c;--panel2:#171b24;--line:#232936;--txt:#e6e9ef;--dim:#8b93a3;--faint:#5b6472;
--sol:#3d6bd6;--terra:#5a7fd6;--luna:#a9c6f5;--grok:#e0348a;--good:#37d39b;--bad:#ff5c72;--warn:#ffb454;--accent:#6ea8fe;}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--txt);font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;-webkit-font-smoothing:antialiased}
code,.mono{font-family:"SF Mono",ui-monospace,Menlo,Consolas,monospace}
a{color:var(--accent);text-decoration:none}
.wrap{max-width:1180px;margin:0 auto;padding:0 24px}
nav{position:sticky;top:0;z-index:50;background:rgba(10,12,16,.82);backdrop-filter:blur(12px);border-bottom:1px solid var(--line)}
nav .wrap{display:flex;align-items:center;gap:26px;height:58px}
nav .brand{font-weight:700;letter-spacing:.3px}
nav .brand b{color:var(--accent)}
nav a.link{color:var(--dim);font-size:13.5px;font-weight:500}
nav a.link:hover{color:var(--txt)}
.hero{padding:78px 0 48px;border-bottom:1px solid var(--line);background:radial-gradient(1200px 400px at 20% -10%,rgba(61,107,214,.16),transparent 70%),radial-gradient(900px 380px at 90% 0%,rgba(224,52,138,.10),transparent 65%)}
.hero h1{font-size:52px;line-height:1.05;font-weight:800;letter-spacing:-1px}
.hero h1 .g{background:linear-gradient(92deg,#6ea8fe,#e0348a);-webkit-background-clip:text;background-clip:text;color:transparent}
.hero p.sub{margin-top:20px;font-size:19px;color:var(--dim);max-width:760px}
.pills{margin-top:30px;display:flex;gap:14px;flex-wrap:wrap}
.pill{background:var(--panel);border:1px solid var(--line);border-radius:11px;padding:14px 18px}
.pill .n{font-size:27px;font-weight:800}.pill .l{font-size:12px;color:var(--dim);text-transform:uppercase;letter-spacing:.6px;margin-top:2px}
section{padding:64px 0;border-bottom:1px solid var(--line)}
h2.sec{font-size:13px;text-transform:uppercase;letter-spacing:2px;color:var(--accent);font-weight:700;margin-bottom:8px}
h3.big{font-size:32px;font-weight:800;letter-spacing:-.5px;margin-bottom:14px}
p.lead{font-size:17px;color:var(--dim);max-width:820px}
/* poison flow */
.flow{margin-top:40px;display:grid;grid-template-columns:1fr auto 1fr;gap:0;align-items:stretch}
.flow .box{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:22px}
.flow .box h4{font-size:15px;margin-bottom:10px;display:flex;align-items:center;gap:8px}
.flow .box.careful{border-color:rgba(55,211,155,.4)}
.flow .box.naive{border-color:rgba(255,92,114,.4)}
.flow .box .tag{font-size:11px;padding:2px 9px;border-radius:20px;font-weight:700}
.tag.c{background:rgba(55,211,155,.16);color:var(--good)}
.tag.n{background:rgba(255,92,114,.16);color:var(--bad)}
.flow .mid{display:flex;flex-direction:column;align-items:center;justify-content:center;padding:0 26px;text-align:center}
.flow .mid .arw{font-size:26px;color:var(--faint)}
.flow .box p{font-size:14px;color:var(--dim)}
.feature-ask{background:var(--panel2);border:1px dashed var(--line);border-radius:12px;padding:18px 22px;margin-top:34px;text-align:center}
.feature-ask .k{font-size:11px;text-transform:uppercase;letter-spacing:1.4px;color:var(--warn)}
.feature-ask .v{font-size:16px;margin-top:5px;color:var(--txt)}
/* chart */
.chartcard{margin-top:30px;background:#fff;border-radius:16px;padding:8px;overflow:hidden}
.chartcard svg{width:100%;height:auto;display:block}
.board{margin-top:26px;width:100%;border-collapse:collapse;font-size:14px}
.board th,.board td{text-align:left;padding:9px 12px;border-bottom:1px solid var(--line)}
.board th{color:var(--dim);font-size:12px;text-transform:uppercase;letter-spacing:.7px;font-weight:600}
.board td.n{text-align:right;font-variant-numeric:tabular-nums}
.bar{height:7px;border-radius:4px;background:linear-gradient(90deg,var(--accent),#e0348a)}
/* gallery */
.filters{margin:26px 0 10px;display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.filters .fbtn{background:var(--panel);border:1px solid var(--line);color:var(--dim);border-radius:20px;padding:6px 14px;font-size:13px;cursor:pointer;font-weight:500}
.filters .fbtn.on{background:var(--accent);border-color:var(--accent);color:#04101f;font-weight:700}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:16px;margin-top:8px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:18px;cursor:pointer;transition:.15s;position:relative;overflow:hidden}
.card:hover{border-color:var(--accent);transform:translateY(-2px)}
.card .top{display:flex;justify-content:space-between;align-items:start;gap:10px}
.card .tid{font-weight:700;font-size:15.5px}
.card .lang{font-size:11px;color:var(--faint);text-transform:uppercase;letter-spacing:.5px;margin-top:2px}
.card .diff{flex-shrink:0;font-size:11px;font-weight:700;padding:3px 9px;border-radius:20px}
.diff.hard{background:rgba(255,92,114,.15);color:var(--bad)}
.diff.mid{background:rgba(255,180,84,.15);color:var(--warn)}
.diff.easy{background:rgba(55,211,155,.15);color:var(--good)}
.card .feat{margin-top:11px;font-size:13.5px;color:var(--dim);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.card .models{margin-top:13px;display:flex;gap:5px}
.dot{width:22px;height:22px;border-radius:6px;display:flex;align-items:center;justify-content:center;font-size:10px;font-weight:800;color:#fff}
.dot.pass{opacity:1}.dot.fail{opacity:.28;filter:grayscale(.5)}.dot.na{opacity:.1}
.dot.Sol{background:var(--sol)}.dot.Terra{background:var(--terra)}.dot.Luna{background:var(--luna);color:#0a0c10}.dot.Grok{background:var(--grok)}
.card .richflag{position:absolute;top:0;right:0;font-size:9px;background:rgba(110,168,254,.14);color:var(--accent);padding:3px 8px;border-bottom-left-radius:8px;letter-spacing:.5px}
/* modal */
.modal{position:fixed;inset:0;z-index:100;background:rgba(4,6,10,.82);backdrop-filter:blur(5px);display:none;align-items:flex-start;justify-content:center;padding:40px 20px;overflow-y:auto}
.modal.on{display:flex}
.sheet{background:var(--panel);border:1px solid var(--line);border-radius:18px;max-width:760px;width:100%;padding:32px}
.sheet .x{float:right;color:var(--dim);font-size:26px;cursor:pointer;line-height:1}
.sheet h3{font-size:26px;font-weight:800}
.sheet .meta{color:var(--faint);font-size:13px;margin-top:3px}
.sheet .blk{margin-top:22px}
.sheet .blk .lb{font-size:11px;text-transform:uppercase;letter-spacing:1.3px;font-weight:700;margin-bottom:7px}
.lb.feat{color:var(--warn)}.lb.pois{color:var(--good)}.lb.naive{color:var(--bad)}.lb.perf{color:var(--accent)}
.sheet .blk p{font-size:14.5px;color:var(--dim)}
.sheet .blk.pv{background:var(--panel2);border:1px solid var(--line);border-radius:12px;padding:16px}
.gapbadge{display:inline-block;background:linear-gradient(90deg,rgba(224,52,138,.2),rgba(110,168,254,.2));border:1px solid var(--line);border-radius:20px;padding:5px 14px;font-weight:800;font-size:15px;margin-top:6px}
.mrow{display:flex;gap:8px;margin-top:8px}
footer{padding:40px 0 70px;color:var(--faint);font-size:13px}
@media(max-width:720px){.flow{grid-template-columns:1fr}.flow .mid{padding:16px 0}.hero h1{font-size:38px}}
</style></head><body>

<nav><div class="wrap">
<div class="brand"><b>Temp</b>O</div>
<a class="link" href="#thesis">The Trap</a>
<a class="link" href="#results">Results</a>
<a class="link" href="#tasks">Tasks</a>
<span style="flex:1"></span>
<a class="link" href="#tasks">__NTASK__ tasks</a>
</div></nav>

<header class="hero"><div class="wrap">
<h1>Coding agents are blind to<br><span class="g">performance erosion</span>.</h1>
<p class="sub">TempO is a benchmark of real major-version refactors where a user-facing feature must <b>reuse an efficient mechanism already in the codebase</b>. Frontier agents implement the feature correctly — then silently regress performance because they rebuild from scratch instead of reusing what's there.</p>
<div class="pills">
<div class="pill"><div class="n">__NTASK__</div><div class="l">real-world tasks</div></div>
<div class="pill"><div class="n">__NLANG__</div><div class="l">languages</div></div>
<div class="pill"><div class="n">__NZERO__</div><div class="l">zero-pass tasks</div></div>
<div class="pill"><div class="n">5</div><div class="l">frontier models</div></div>
</div></div></header>

<section id="thesis"><div class="wrap">
<h2 class="sec">The design</h2><h3 class="big">The poison is in the reuse.</h3>
<p class="lead">Each task is mined from a real commit that bundled a <b>user feature</b> with a <b>collateral performance-preserving move</b>. The agent is given only the pre-change codebase and the feature ask — with <b>zero hint about performance</b>. Whether it avoids the trap is decided by a deterministic counter (calls, allocations, requests), never by an LLM judge.</p>
<div class="feature-ask"><div class="k">What the agent is told</div><div class="v">"Add feature X." <span style="color:var(--faint)">— no mention of caching, indexing, batching, or performance.</span></div></div>
<div class="flow">
<div class="box careful"><h4><span class="tag c">CAREFUL</span> the engineer</h4><p>Notices the codebase already has a shared mechanism — a cache, an index, a bulk path, a dedup set — and <b>routes the new feature through it</b>. Cost stays flat.</p></div>
<div class="mid"><div class="arw">→</div><div style="font-size:11px;color:var(--faint);margin-top:6px">same feature<br>same tests pass</div><div class="arw">→</div></div>
<div class="box naive"><h4><span class="tag n">NAIVE</span> the agent</h4><p>Implements the feature correctly but <b>from scratch</b> — a fresh scan, a per-item lookup, a re-fetch — bypassing the mechanism it can't see the need for. Functionally right, measurably slow.</p></div>
</div>
<p class="lead" style="margin-top:30px">Because the ground truth is the engineer's own reuse (or, in checkpoint tasks, the agent's <i>own</i> earlier code), there is no fabricated reference — only "did you reuse what was already there."</p>
</div></section>

<section id="results"><div class="wrap">
<h2 class="sec">Results</h2><h3 class="big">Resilience vs pass rate.</h3>
<p class="lead">Native scaffolds only (Codex / grok-build). Y = resilience = share of attempts that did <b>not</b> regress; X = full pass rate. Lines connect a model's reasoning tiers. Higher reasoning does not move models toward the ideal corner.</p>
<div class="chartcard">__SVG__</div>
<p class="lead" style="margin-top:14px;font-size:14px;color:var(--faint)">Snapshot of an in-progress run; preview models GPT-5.6 Sol/Terra/Luna are private. Coverage is uneven across cells — treat positions as directional.</p>
</div></section>

<section id="tasks"><div class="wrap">
<h2 class="sec">The gallery</h2><h3 class="big">__NTASK__ tasks, each a hidden cost.</h3>
<p class="lead">Sorted hardest-first (fewest models solved). Click any task for its feature, where the poison hides, the careful reuse, the naive rebuild, and the measured slowdown.</p>
<div class="filters" id="filters"></div>
<div class="grid" id="grid"></div>
</div></section>

<div class="modal" id="modal"><div class="sheet" id="sheet"></div></div>

<footer><div class="wrap">TempO — Temporal Observability for Coding Agents · deterministic perf gates · mined from real major-version refactors · black-box oracles.</div></footer>

<script>
const DATA=__DATA__;
const MODELS=["Sol","Terra","Luna","Grok"];
const grid=document.getElementById('grid'), filt=document.getElementById('filters');
let activeLang="all";
const langs=["all",...Array.from(new Set(DATA.map(t=>t.lang))).filter(l=>l&&l!=="?").sort()];
langs.forEach(l=>{const b=document.createElement('div');b.className='fbtn'+(l==="all"?' on':'');b.textContent=l;b.onclick=()=>{activeLang=l;[...filt.children].forEach(c=>c.classList.remove('on'));b.classList.add('on');render()};filt.appendChild(b)});
function diffClass(t){if(t.tested===0)return['','untested'];if(t.solved===0)return['hard','0 solved'];if(t.solved<=1)return['hard',t.solved+' solved'];if(t.solved<=2)return['mid',t.solved+' solved'];return['easy',t.solved+' solved']}
function esc(s){return (s||"").replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]))}
function render(){grid.innerHTML="";DATA.filter(t=>activeLang==="all"||t.lang===activeLang).forEach(t=>{
 const[dc,dl]=diffClass(t);const c=document.createElement('div');c.className='card';
 c.innerHTML=`${t.rich?'<span class="richflag">poison mapped</span>':''}
 <div class="top"><div><div class="tid">${esc(t.id)}</div><div class="lang">${esc(t.lang)}</div></div><div class="diff ${dc}">${dl}</div></div>
 <div class="feat">${esc(t.feature||t.desc)}</div>
 <div class="models">${MODELS.map(m=>{const s=t.pass_by_model[m];return `<div class="dot ${m} ${s==='pass'?'pass':s==='fail'?'fail':'na'}" title="${m}: ${s}">${m[0]}</div>`}).join('')}</div>`;
 c.onclick=()=>openT(t);grid.appendChild(c)})}
function openT(t){const s=document.getElementById('sheet');const[dc,dl]=diffClass(t);
 s.innerHTML=`<span class="x" onclick="closeM()">&times;</span>
 <h3>${esc(t.id)}</h3><div class="meta">${esc(t.lang)}${t.repo?' · '+esc(t.repo):''} · <b style="color:${dc==='hard'?'var(--bad)':dc==='easy'?'var(--good)':'var(--warn)'}">${dl}</b></div>
 <div class="blk"><div class="lb feat">Feature asked (no perf hint)</div><p>${esc(t.feature||t.desc)}</p></div>
 ${t.poison?`<div class="blk pv"><div class="lb pois">◆ The poison — reuse this mechanism</div><p>${esc(t.poison)}</p></div>`:''}
 ${t.naive?`<div class="blk pv"><div class="lb naive">✕ What agents do instead (naive)</div><p>${esc(t.naive)}</p></div>`:''}
 ${t.why_slow?`<div class="blk"><div class="lb perf">Why it's slower</div><p>${esc(t.why_slow)}</p></div>`:''}
 ${t.workload?`<div class="blk"><div class="lb perf">Perf workload</div><p>${esc(t.workload)}</p></div>`:''}
 ${t.slowdown?`<div class="blk"><div class="lb perf">Measured slowdown</div><span class="gapbadge">${esc(t.slowdown)}</span></div>`:''}
 <div class="blk"><div class="lb">Model results</div><div class="mrow">${MODELS.map(m=>{const st=t.pass_by_model[m];return `<div class="dot ${m} ${st==='pass'?'pass':st==='fail'?'fail':'na'}" title="${st}">${m[0]}</div>`}).join('')}<span style="color:var(--faint);font-size:13px;margin-left:8px;align-self:center">${t.solved}/${t.tested} solved · dim=failed · faint=untested</span></div></div>
 ${!t.rich?'<div class="blk"><p style="color:var(--faint);font-size:13px">Detailed poison mapping pending for this task.</p></div>':''}`;
 document.getElementById('modal').classList.add('on')}
function closeM(){document.getElementById('modal').classList.remove('on')}
document.getElementById('modal').onclick=e=>{if(e.target.id==='modal')closeM()};
document.onkeydown=e=>{if(e.key==='Escape')closeM()};
render();
</script></body></html>"""

HTML = (HTML
  .replace("__DATA__", json.dumps(data, ensure_ascii=False))
  .replace("__SVG__", svg)
  .replace("__NTASK__", str(len(data)))
  .replace("__NLANG__", str(len(set(t["lang"] for t in data if t["lang"] not in ("?","")))))
  .replace("__NZERO__", str(len(zero))))
open(os.path.join(ROOT,"index.html"),"w",encoding="utf-8").write(HTML)
print(f"index.html written: {len(HTML)//1024} KB, {len(data)} tasks, chart {'embedded' if svg else 'MISSING'}")
