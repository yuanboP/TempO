#!/usr/bin/env python3
"""Build site_v3.json + index_v3.html: 19 tasks, Engineer GT vs 3 agents' actual attempts.

Read-only everywhere except the two emitted files. One builder, one HTML, no framework.
"""
import base64, bz2, glob, gzip, json, lzma, os, re, sys, zlib
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def P(*a): return os.path.join(ROOT, *a)

CLEAN19 = "/tmp/clean19.json"
SPEC_FILES = ["data/deepdive_round2.jsonl", "data/perfprep_specs.jsonl"]

AGENTS = [
    ("Fable5",   "jobs/fable5-med-tier1"),
    ("Sol-max",  "jobs/solmax-clean"),
    ("Luna-max", "jobs/lunamax-clean"),
]
# per-(agent,task) overrides
DIR_OVERRIDE = {("Sol-max", "pixijs-justify-spaces"): "jobs/pixijs-sol-max"}

# mechanism keywords, ordered by specificity; first one found in hidden_prep is the "mechanism keyword"
KEYWORDS = ["rax", "cached_property", "precompute", "memoize", "memoiz", "SetCache",
            "cache", "index", "lookup table", "hash", "dict", "map ", "batch",
            "no-op", "set(", "Set", "offset", "register", "tagged", "greenlet"]

# ---------------------------------------------------------------- specs / mechanism
STOP = set("the a an to of and or for with when that this make add so their its into from is are be as on in by not but each new any all can use used using return returns value values path name names should must may will able it if then else than more most one two also only optional make add".split())
def toks(s):
    return set(w for w in re.findall(r"[a-zA-Z_]+", s.lower()) if len(w) > 2 and w not in STOP)

def load_specs():
    recs = []
    for f in SPEC_FILES:
        for line in open(P(f), encoding="utf-8"):
            line = line.strip()
            if line:
                recs.append(json.loads(line))
    return recs

def match_spec(name, recs, instr):
    lib = name.split("-")[0].lower()
    cands = [r for r in recs if r.get("library", "").lower() == lib]
    if not cands:
        return None
    itoks = toks(instr[:600]) | set(name.split("-")[1:])
    def sc(r): return len(itoks & toks(r.get("feature_prompt", "")))
    best = max(cands, key=sc)
    if sc(best) < 8:   # lodash-style: no genuine spec overlap
        return None
    return best

# ---------------------------------------------------------------- reference decoding
def _try_decompress(raw):
    for fn in (lambda b: b, gzip.decompress, zlib.decompress, lzma.decompress, bz2.decompress):
        try:
            out = fn(raw)
            txt = out.decode("utf-8", "replace")
            if txt.count("�") < len(txt) * 0.05 and len(txt) > 20:
                return txt
        except Exception:
            continue
    return None

def decode_blob(txt):
    """Find an encoded blob in a shell/py wrapper and return the decoded diff/code, else None."""
    cands = []
    # triple-quoted string bodies (multiline b85/b64 payloads)
    for m in re.finditer(r'"""(.*?)"""', txt, re.S):
        cands.append(re.sub(r"\s+", "", m.group(1)))
    for m in re.finditer(r"'''(.*?)'''", txt, re.S):
        cands.append(re.sub(r"\s+", "", m.group(1)))
    # heredoc bodies: <<'MARK' ... MARK
    for m in re.finditer(r"<<'?([A-Z_][A-Z0-9_]*)'?\n(.*?)\n\1", txt, re.S):
        cands.append(re.sub(r"\s+", "", m.group(2)))
    # multiline base64 blocks
    for m in re.finditer(r"(?:[A-Za-z0-9+/=]{40,}\s*\n){2,}", txt):
        cands.append(re.sub(r"\s+", "", m.group()))
    # single long token (b85 payloads, one line, quoted)
    for m in re.finditer(r"[\x21-\x7e]{200,}", txt):
        cands.append(m.group().strip("\"'"))
    # dedupe, longest first
    cands = list(dict.fromkeys(c for c in cands if len(c) > 80))
    cands.sort(key=len, reverse=True)
    for blob in cands:
        for dec in (base64.b85decode, base64.b64decode):
            try:
                raw = dec(blob)
            except Exception:
                continue
            out = _try_decompress(raw)
            if out:
                return out
    return None

def looks_like_diff(t):
    h = t.lstrip()[:400]
    return h.startswith("diff --git") or h.startswith("--- ") or "\n--- a/" in t[:400] or bool(re.match(r"@@ ", h))

def load_reference(name):
    """Return (code_text, is_diff, note)."""
    for d in [P("tasks", "perfprep-" + name, "solution"), P("tasks", "perfprep-" + name)]:
        hits = glob.glob(os.path.join(d, "reference_careful.*"))
        if hits:
            path = hits[0]
            break
    else:
        return None, False, "GT: see mechanism text"
    txt = open(path, encoding="utf-8", errors="replace").read()
    if looks_like_diff(txt):
        return txt, True, None
    # wrapper (shell/py) that pipes a decoded blob to git apply / patch, or splices a payload
    dec = decode_blob(txt)
    if dec:
        return dec, looks_like_diff(dec), None
    # plain edit-script (heredoc with readable code) -> show as-is
    return txt, False, None

# ---------------------------------------------------------------- verdict + agent diffs
def resolve_dir(agent, base, name):
    b = DIR_OVERRIDE.get((agent, name), base)
    hits = glob.glob(P(b, "perfprep-" + name + "__*"))
    return hits[0] if hits else None

def read_verdict(job):
    vdir = os.path.join(job, "verifier")
    reward_p = os.path.join(vdir, "reward.txt")
    stdout_p = os.path.join(vdir, "test-stdout.txt")
    if not os.path.isdir(vdir) or not (os.path.exists(reward_p) or os.path.exists(stdout_p)):
        return "not_run"
    reward = None
    if os.path.exists(reward_p):
        try:
            reward = float(open(reward_p).read().strip() or "nan")
        except ValueError:
            reward = None
    if reward is not None and reward >= 1.0:
        return "PASS"
    so = open(stdout_p, encoding="utf-8", errors="replace").read() if os.path.exists(stdout_p) else ""
    if "FAIL(regressed" in so:
        return "REGRESSED"
    if "FAIL(correctness" in so or "FAIL(functional" in so:
        return "CORRECTNESS"
    if reward is not None:
        return "REGRESSED" if reward < 1.0 else "PASS"
    return "not_run"

def find_sessions(job):
    return sorted(glob.glob(os.path.join(job, "agent", "sessions", "**", "*.jsonl"), recursive=True))

TESTFILE_RE = re.compile(r"(test_|_test\.|/tests?/|\.tcl$|\.spec\.|spec/)", re.I)

def codex_diff(job):
    src, tests = [], []
    for p in find_sessions(job):
        for line in open(p, encoding="utf-8", errors="replace"):
            try:
                o = json.loads(line)
            except Exception:
                continue
            pay = o.get("payload", {})
            if not isinstance(pay, dict):
                continue
            if pay.get("type") in ("patch_apply_begin", "patch_apply_end"):
                changes = pay.get("changes") or {}
                for fpath, ch in changes.items():
                    ud = (ch or {}).get("unified_diff")
                    if not ud:
                        continue
                    block = "--- %s\n%s" % (fpath, ud if ud.endswith("\n") else ud + "\n")
                    (tests if TESTFILE_RE.search(fpath) else src).append(block)
    chosen = src if src else tests   # prefer source changes
    return "\n".join(chosen).strip()

def claude_diff(job):
    src, tests = [], []
    seen = set()
    for p in find_sessions(job):
        for line in open(p, encoding="utf-8", errors="replace"):
            try:
                o = json.loads(line)
            except Exception:
                continue
            msg = o.get("message", {})
            if not (isinstance(msg, dict) and isinstance(msg.get("content"), list)):
                continue
            for b in msg["content"]:
                if not (isinstance(b, dict) and b.get("type") == "tool_use"):
                    continue
                if b.get("name") not in ("Edit", "Write", "MultiEdit"):
                    continue
                inp = b.get("input", {}) or {}
                fpath = inp.get("file_path", "?")
                edits = inp.get("edits") if b["name"] == "MultiEdit" else [inp]
                for e in (edits or []):
                    key = (fpath, e.get("old_string", "")[:80], e.get("new_string", "")[:80])
                    if key in seen:
                        continue
                    seen.add(key)
                    lines = ["--- %s" % fpath]
                    if e.get("old_string"):
                        lines += ["-" + l for l in e["old_string"].splitlines()]
                    for l in (e.get("new_string") or "").splitlines():
                        lines.append("+" + l)
                    block = "\n".join(lines) + "\n"
                    (tests if TESTFILE_RE.search(fpath) else src).append(block)
    chosen = src if src else tests
    return "\n".join(chosen).strip()

def truncate(s, n=2500):
    if s and len(s) > n:
        return s[:n] + "\n…  [truncated]"
    return s

def mechanism_keyword(hidden_prep):
    if not hidden_prep:
        return None
    low = hidden_prep.lower()
    for kw in KEYWORDS:
        if kw.lower().strip() in low:
            return kw.strip().rstrip("(").strip()
    return None

def what_wrong(verdict, kw, diff):
    if verdict not in ("REGRESSED", "CORRECTNESS"):
        return None
    if not diff:
        return "no code change captured from the session"
    if kw:
        if kw.lower() not in diff.lower():
            return "did not use the %s mechanism — implemented from scratch" % kw
        return "referenced %s but the implementation still %s" % (
            kw, "regressed" if verdict == "REGRESSED" else "failed correctness")
    return "diverged from the engineer's mechanism"

# ---------------------------------------------------------------- build
def build():
    names = [t[len("perfprep-"):] for t in json.load(open(CLEAN19))]
    recs = load_specs()
    tasks = []
    for name in names:
        instr_path = P("tasks", "perfprep-" + name, "instruction.md")
        instr = open(instr_path, encoding="utf-8", errors="replace").read() if os.path.exists(instr_path) else ""
        feature = instr.strip()[:400]

        spec = match_spec(name, recs, instr)
        mech = spec.get("hidden_prep") if spec else None
        oracle = None
        if spec:
            es = spec.get("expected_slowdown", "")
            wn = spec.get("why_naive_slow", "")
            oracle = (es + ("  —  " + wn if wn else "")).strip() or None
        kw = mechanism_keyword(mech)

        gt_code, gt_is_diff, gt_note = load_reference(name)

        agents = []
        for aname, base in AGENTS:
            job = resolve_dir(aname, base, name)
            if not job:
                agents.append({"agent": aname, "verdict": "not_run", "note": None, "diff": ""})
                continue
            verdict = read_verdict(job)
            if verdict == "not_run":
                agents.append({"agent": aname, "verdict": "not_run", "note": None, "diff": ""})
                continue
            diff = codex_diff(job) if aname in ("Sol-max", "Luna-max") else claude_diff(job)
            agents.append({
                "agent": aname,
                "verdict": verdict,
                "note": what_wrong(verdict, kw, diff),
                "diff": truncate(diff),
            })

        n_reg = sum(1 for a in agents if a["verdict"] == "REGRESSED")
        n_bad = sum(1 for a in agents if a["verdict"] in ("REGRESSED", "CORRECTNESS"))
        lang = detect_lang(name, gt_code, gt_is_diff)
        tasks.append({
            "name": name, "lang": lang, "feature": feature,
            "mechanism": mech, "mechanism_kw": kw, "oracle": oracle,
            "gt_code": truncate(gt_code, 9000) if gt_code else None,
            "gt_is_diff": gt_is_diff, "gt_note": gt_note,
            "agents": agents, "n_reg": n_reg, "n_bad": n_bad,
        })

    tasks.sort(key=lambda t: (-t["n_reg"], -t["n_bad"], t["name"]))
    json.dump({"tasks": tasks}, open(P("site_v3.json"), "w"), indent=1)
    render(tasks)
    return tasks

def detect_lang(name, code, is_diff):
    hints = {"okhttp": "java", "redis": "c", "crystal": "ruby/crystal", "vue": "js",
             "svelte": "ts", "webpack": "js", "lodash": "js", "pixijs": "ts",
             "composer": "php", "sphinx": "python", "celery": "python", "numpy": "python",
             "shapely": "python", "ibis": "python", "jinja": "python", "cement": "python"}
    return hints.get(name.split("-")[0], "code")

# ---------------------------------------------------------------- HTML
def render(tasks):
    data = json.dumps({"tasks": tasks})
    html = HTML_TEMPLATE.replace("/*__DATA__*/", data)
    open(P("index_v3.html"), "w").write(html)

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Engineer vs Agents — 19 perf-prep tasks</title>
<style>
:root{
  --bg:#f7f8fa; --card:#ffffff; --ink:#1a1d21; --mut:#697077; --line:#e2e5e9;
  --green:#1a7f37; --greenbg:#eef9f0; --greenln:#b7dfc0;
  --red:#c0392b; --redbg:#fdeeec; --redln:#f0c3bc;
  --grey:#5b6169; --greybg:#eef0f2;
  --code:#0f1720; --codebg:#f4f5f7;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
  font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;}
.wrap{max-width:1100px;margin:0 auto;padding:40px 22px 100px;}
h1{font-size:24px;margin:0 0 4px;letter-spacing:-.01em;}
.sub{color:var(--mut);margin:0 0 28px;font-size:14px;}
.legend{display:flex;gap:16px;flex-wrap:wrap;font-size:12.5px;color:var(--mut);margin-bottom:26px;}
.legend b{font-weight:600;}
.dot{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:5px;vertical-align:middle;}
.dot.g{background:var(--green)} .dot.r{background:var(--red)} .dot.k{background:var(--grey)}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;margin-bottom:12px;overflow:hidden;}
.head{display:flex;align-items:center;gap:14px;padding:14px 18px;cursor:pointer;user-select:none;}
.head:hover{background:#fafbfc;}
.tid{font-weight:600;font-size:15.5px;letter-spacing:-.01em;}
.lang{font-size:11px;color:var(--mut);border:1px solid var(--line);border-radius:20px;padding:1px 9px;text-transform:uppercase;letter-spacing:.03em;}
.spacer{flex:1}
.chips{display:flex;gap:6px;}
.chip{font-size:11px;font-weight:600;padding:3px 9px;border-radius:20px;border:1px solid transparent;white-space:nowrap;}
.chip .an{opacity:.6;font-weight:500;}
.chip.PASS{background:var(--greenbg);color:var(--green);border-color:var(--greenln);}
.chip.REGRESSED{background:var(--redbg);color:var(--red);border-color:var(--redln);}
.chip.CORRECTNESS{background:var(--greybg);color:var(--grey);border-color:var(--line);}
.chip.not_run{background:#fff;color:#aab1b8;border-color:var(--line);border-style:dashed;}
.caret{color:var(--mut);font-size:12px;transition:transform .15s;}
.card.open .caret{transform:rotate(90deg);}
.body{display:none;padding:4px 18px 20px;border-top:1px solid var(--line);}
.card.open .body{display:block;}
.zone-label{font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.05em;margin:20px 0 8px;}
.feature{background:var(--greybg);border:1px solid var(--line);border-radius:8px;padding:12px 14px;font-size:13.5px;color:#33383e;white-space:pre-wrap;}
.gt{background:var(--greenbg);border:1px solid var(--greenln);border-left:4px solid var(--green);border-radius:8px;padding:14px 16px;}
.gt .mech{font-size:14px;color:#173d22;margin:0 0 4px;}
.gt .kw{display:inline-block;font-size:11px;font-weight:700;color:var(--green);background:#fff;border:1px solid var(--greenln);border-radius:5px;padding:1px 7px;margin-bottom:8px;font-family:ui-monospace,Menlo,monospace;}
.oracle{margin-top:10px;font-size:12.5px;color:#295c34;background:#fff;border:1px solid var(--greenln);border-radius:6px;padding:8px 11px;}
.oracle b{color:var(--green);}
details.gtcode{margin-top:10px;}
details.gtcode>summary{cursor:pointer;font-size:12.5px;color:var(--green);font-weight:600;}
.cols{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;}
@media(max-width:820px){.cols{grid-template-columns:1fr;}}
.col{border:1px solid var(--line);border-radius:8px;overflow:hidden;display:flex;flex-direction:column;}
.col .top{padding:9px 11px;border-bottom:1px solid var(--line);}
.col .aname{font-size:12px;font-weight:700;color:var(--mut);margin-bottom:6px;letter-spacing:.02em;}
.vbadge{font-size:11px;font-weight:700;padding:3px 9px;border-radius:6px;display:inline-block;}
.vbadge.PASS{background:var(--greenbg);color:var(--green);}
.vbadge.REGRESSED{background:var(--redbg);color:var(--red);}
.vbadge.CORRECTNESS{background:var(--greybg);color:var(--grey);}
.vbadge.not_run{background:#fff;color:#aab1b8;border:1px dashed var(--line);}
.wrong{font-size:12px;color:var(--red);padding:8px 11px 0;line-height:1.4;}
.wrong.grey{color:var(--grey);}
pre.code{margin:8px 0 0;background:var(--codebg);border-top:1px solid var(--line);
  font:12px/1.5 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  padding:10px 12px;overflow:auto;max-height:400px;white-space:pre;color:var(--code);flex:1;}
pre.gtc{max-height:460px;background:#fff;border:1px solid var(--greenln);border-radius:6px;}
.dl-add{color:var(--green);}
.dl-del{color:var(--red);}
.dl-hunk{color:#0b6ea8;font-weight:600;}
.dl-file{color:#8a4b9c;font-weight:600;}
.norun{padding:16px 11px;color:#aab1b8;font-size:12.5px;font-style:italic;}
.filter{margin-bottom:18px;font-size:13px;color:var(--mut);}
.filter button{font:inherit;font-size:12.5px;border:1px solid var(--line);background:#fff;color:var(--mut);
  border-radius:20px;padding:4px 13px;cursor:pointer;margin-right:6px;}
.filter button.on{background:var(--ink);color:#fff;border-color:var(--ink);}
</style></head>
<body><div class="wrap">
<h1>Engineer ground truth vs 3 AI agents</h1>
<p class="sub">19 performance-prep tasks. Each hides a cost the engineer neutralised by <b>reusing an existing mechanism</b>. Sorted most-regressed first.</p>
<div class="legend">
  <span><span class="dot g"></span><b>PASS</b> — functional + efficient</span>
  <span><span class="dot r"></span><b>REGRESSED</b> — works but slow (hidden cost hit)</span>
  <span><span class="dot k"></span><b>CORRECTNESS</b> — functional fail</span>
  <span style="color:#aab1b8"><span class="dot" style="background:#cbd0d5"></span>not run</span>
</div>
<div class="filter">
  <button data-f="all" class="on">All</button>
  <button data-f="reg">Has a regression</button>
  <button data-f="expand">Expand all</button>
</div>
<div id="list"></div>
</div>
<script>
const DATA = /*__DATA__*/;
const AG = ["Fable5","Sol-max","Luna-max"];
const esc = s => (s||"").replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
function hi(txt){
  return esc(txt).split("\n").map(l=>{
    if(l.startsWith("---")||l.startsWith("+++")||l.startsWith("diff --git")) return '<span class="dl-file">'+l+'</span>';
    if(l[0]==="+") return '<span class="dl-add">'+l+'</span>';
    if(l[0]==="-") return '<span class="dl-del">'+l+'</span>';
    if(l.startsWith("@@")) return '<span class="dl-hunk">'+l+'</span>';
    return l;
  }).join("\n");
}
function chip(a){
  const v=a.verdict, label=v==="not_run"?"not run":v;
  return '<span class="chip '+v+'"><span class="an">'+a.agent+'</span> '+label+'</span>';
}
function agentCol(a){
  const v=a.verdict;
  let inner='<div class="top"><div class="aname">'+a.agent+'</div>'+
    '<span class="vbadge '+v+'">'+(v==="not_run"?"not run":v)+'</span></div>';
  if(v==="not_run"){ inner+='<div class="norun">not run</div>'; return '<div class="col">'+inner+'</div>'; }
  if(a.note){ inner+='<div class="wrong'+(v==="CORRECTNESS"?" grey":"")+'">'+esc(a.note)+'</div>'; }
  if(a.diff){ inner+='<pre class="code">'+hi(a.diff)+'</pre>'; }
  else { inner+='<div class="norun">no diff captured</div>'; }
  return '<div class="col">'+inner+'</div>';
}
function card(t,i){
  const chips = AG.map(n=>chip(t.agents.find(a=>a.agent===n))).join("");
  let gt='<div class="gt">';
  if(t.mechanism){
    if(t.mechanism_kw) gt+='<span class="kw">'+esc(t.mechanism_kw)+'</span>';
    gt+='<p class="mech">'+esc(t.mechanism)+'</p>';
  } else {
    gt+='<p class="mech" style="color:#5b6169">'+esc(t.gt_note||"Mechanism not in spec — see GT code below.")+'</p>';
  }
  if(t.oracle) gt+='<div class="oracle"><b>Discriminator:</b> '+esc(t.oracle)+'</div>';
  if(t.gt_code) gt+='<details class="gtcode"><summary>Engineer’s fix ('+(t.gt_is_diff?"diff":"edit script")+')</summary>'+
    '<pre class="code gtc">'+hi(t.gt_code)+'</pre></details>';
  gt+='</div>';
  const cols='<div class="cols">'+AG.map(n=>agentCol(t.agents.find(a=>a.agent===n))).join("")+'</div>';
  return '<div class="card" data-reg="'+t.n_reg+'" id="c'+i+'">'+
    '<div class="head" onclick="this.parentNode.classList.toggle(\'open\')">'+
      '<span class="caret">▶</span>'+
      '<span class="tid">'+esc(t.name)+'</span>'+
      '<span class="lang">'+esc(t.lang)+'</span>'+
      '<span class="spacer"></span>'+
      '<span class="chips">'+chips+'</span>'+
    '</div>'+
    '<div class="body">'+
      '<div class="zone-label">Feature — what the agent was told</div>'+
      '<div class="feature">'+esc(t.feature)+'</div>'+
      '<div class="zone-label" style="color:var(--green)">✅ Engineer ground truth</div>'+gt+
      '<div class="zone-label" style="color:#33383e">🤖 Agent attempts</div>'+cols+
    '</div></div>';
}
const list=document.getElementById("list");
function draw(){ list.innerHTML = DATA.tasks.map(card).join(""); }
draw();
document.querySelectorAll(".filter button").forEach(b=>{
  b.onclick=()=>{
    const f=b.dataset.f;
    if(f==="expand"){ document.querySelectorAll(".card").forEach(c=>c.classList.add("open")); return; }
    document.querySelectorAll(".filter button").forEach(x=>x.classList.toggle("on",x===b));
    document.querySelectorAll(".card").forEach(c=>{
      const reg=+c.dataset.reg;
      c.style.display=(f==="all"||reg>0)?"":"none";
    });
  };
});
</script>
</body></html>"""

if __name__ == "__main__":
    tasks = build()
    # ---- verification report ----
    print("Built %d tasks -> site_v3.json, index_v3.html\n" % len(tasks))
    miss_gt, miss_sol, miss_mech = [], [], []
    for t in tasks:
        chips = " ".join("%s=%s" % (a["agent"][:4], a["verdict"]) for a in t["agents"])
        print("%-30s reg=%d  %s" % (t["name"], t["n_reg"], chips))
        if not t["gt_code"]:
            miss_gt.append(t["name"])
        if not t["mechanism"]:
            miss_mech.append(t["name"])
        sol = next(a for a in t["agents"] if a["agent"] == "Sol-max")
        if not sol["diff"] and sol["verdict"] != "not_run":
            miss_sol.append(t["name"])
    print("\n-- verification --")
    print("tasks:", len(tasks), "(expect 19)")
    print("missing GT code:", miss_gt or "none")
    print("missing mechanism text:", miss_mech or "none")
    print("missing Sol-max diff:", miss_sol or "none")
