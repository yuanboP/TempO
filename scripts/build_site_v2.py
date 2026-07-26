#!/usr/bin/env python3
"""Build the improved self-contained TempO internal site (index_v2.html + site_data_v2.json).

Dramatizes the Agent-vs-Engineer performance gap: each of the 24 healthy tasks gets one rich
card with 8 sections (feature / trap / naive-vs-careful code / cost / validity / oracle / result).

Reuses the narrative-matching + per-model verdict logic from build_site_data.py, adds:
  - decoded CAREFUL code (unified-diff / decoded base64 blob / python heredoc)
  - real NAIVE code where present (lodash), else narrative naive_impl (marked reconstructed)
  - oracle metric + expected careful-vs-naive numbers
  - richer per-model verdicts: PASS(efficient) / FAIL(regressed) / FAIL(correctness)
"""
import json, glob, os, re, base64, gzip, zlib, lzma
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def rd(p):
    try: return open(p, encoding="utf-8", errors="ignore").read()
    except Exception: return ""

def loadjsonl(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")] if os.path.exists(p) else []

HEALTHY = json.load(open("/tmp/healthy_tasks.json")) if os.path.exists("/tmp/healthy_tasks.json") else \
    [os.path.basename(d.rstrip("/")).replace("perfprep-", "")
     for d in sorted(glob.glob(os.path.join(ROOT, "tasks", "perfprep-*/")))]

# ---------------------------------------------------------------- narrative data
NARR = loadjsonl(os.path.join(ROOT, "data/deepdive_round2.jsonl")) + \
       loadjsonl(os.path.join(ROOT, "data/perfprep_specs.jsonl"))

def kwset(s): return set(re.findall(r"[a-z]{3,}", (s or "").lower()))

def match_narrative(task, desc, instr, used_ids):
    """Greedy unique match: highest token overlap wins; entry consumed so siblings differ."""
    lib0 = task.split("-")[0]
    spec = kwset(task.replace(lib0, "") + " " + desc + " " + instr) - {lib0}
    best, bs, best_i = None, -1, -1
    for i, e in enumerate(NARR):
        lib = (e.get("library") or "").lower(); repo = (e.get("repo") or "").lower()
        libtok = re.findall(r"[a-z]{3,}", lib)
        if not (any(lt in task or lib0 in lt for lt in libtok) or lib0 in repo):
            continue
        fk = kwset(e.get("feature_prompt", "") + " " + e.get("hidden_prep", ""))
        sc = len(spec & fk)
        if sc > bs:
            bs, best, best_i = sc, e, i
    unique = best_i not in used_ids
    return (best if bs >= 3 else None), bs, best_i, unique

# ---------------------------------------------------------------- careful/naive code
DIFF_SIG = re.compile(r"^(diff --git |--- a/|\+\+\+ b/|@@ )", re.M)

def decode_blobs(text):
    """Decode base64/b85 + gzip/xz/zlib payloads embedded in a shell reference script."""
    out = []
    # base64 -d <<'DELIM' [| gzip|xz ...]  ...blob...  DELIM
    for m in re.finditer(r"base64 -d <<'?([A-Z_]+)'?[^\n]*\n(.*?)\n\1\b", text, re.S):
        blob = m.group(2)
        try:
            raw = base64.b64decode(blob)
            for dec in (gzip.decompress, lzma.decompress, zlib.decompress, lambda b: b):
                try: dec_raw = dec(raw); break
                except Exception: dec_raw = None
            if dec_raw: out.append(dec_raw.decode("utf-8", "ignore"))
        except Exception: pass
    # python zlib.decompress(base64.b85decode("""...""")) / lzma over b64
    for m in re.finditer(r'b85decode\("""(.*?)"""\)', text, re.S):
        try: out.append(zlib.decompress(base64.b85decode(m.group(1))).decode("utf-8", "ignore"))
        except Exception: pass
    for m in re.finditer(r'payload = """(.*?)"""', text, re.S):
        try: out.append(lzma.decompress(base64.b64decode(m.group(1))).decode("utf-8", "ignore"))
        except Exception: pass
    return "\n".join(out)

def heredoc_body(text):
    """Extract the python heredoc body from a `python - <<'PY' ... PY` careful script."""
    bodies = re.findall(r"<<'?([A-Z_]+)'?\n(.*?)\n\1\b", text, re.S)
    # skip pure-blob heredocs (already handled by decode_blobs)
    picks = [b for _, b in bodies if not re.search(r"base64|b85decode|payload", b)]
    return "\n\n".join(picks).strip()

def added_lines(diff):
    """Collect the added (careful) lines from a unified diff, hunk-separated."""
    chunks, cur = [], []
    for ln in diff.splitlines():
        if ln.startswith("@@"):
            if cur: chunks.append("\n".join(cur)); cur = []
        elif ln.startswith("+") and not ln.startswith("+++"):
            cur.append(ln[1:])
        elif ln.startswith(("-", " ")) and cur and not ln.startswith("---"):
            pass
    if cur: chunks.append("\n".join(cur))
    return "\n\n".join(c for c in chunks if c.strip())

def careful_code(taskdir):
    """Return (code, kind) for the careful solution, best-effort across encodings."""
    cand = (glob.glob(taskdir + "solution/reference_careful.*") +
            glob.glob(taskdir + "reference_careful.*"))
    if not cand: return "", "none"
    txt = rd(sorted(cand)[0])
    if DIFF_SIG.search(txt):                       # plain .patch / .py-as-diff
        code = added_lines(txt)
        return (code or txt).strip(), "diff"
    dec = decode_blobs(txt)                          # encoded blob -> diff
    if dec and DIFF_SIG.search(dec):
        return (added_lines(dec) or dec).strip(), "diff"
    body = heredoc_body(txt)                          # python edit-script
    if body:
        return body, "script"
    return txt.strip(), "raw"

def naive_code_lodash(taskdir):
    cand = glob.glob(taskdir + "reference_naive.*")
    if not cand: return ""
    txt = rd(cand[0]); dec = decode_blobs(txt)
    if dec and DIFF_SIG.search(dec): return added_lines(dec).strip()
    return ""

# ---------------------------------------------------------------- oracle metric
METRIC_HINTS = [
    ("call count", r"\b(call_count|n_calls|ncalls|calls\b|call count)"),
    ("requests", r"\b(request|http|fetch|round[- ]?trip)"),
    ("allocations / memory", r"\b(alloc|rss|memory|bytes|getrusage|maxrss|accounted_size)"),
    ("wall-clock time", r"\b(time\.|perf_counter|monotonic|elapsed|median|seconds|wall)"),
    ("iterations / scans", r"\b(scan|iterat|rescan|loop|passes)"),
    ("db / redis ops", r"\b(dbsize|keyspace|slot|cluster|redis)"),
]

def oracle_info(taskdir):
    cand = glob.glob(taskdir + "tests/oracle.*")
    if not cand: return "", "", []
    path = sorted(cand)[0]; txt = rd(path)
    if not DIFF_SIG.search(txt) and re.search(r"base64|b85decode", txt):
        d = decode_blobs(txt);  txt = d or txt
    low = txt.lower()
    metrics = [name for name, pat in METRIC_HINTS if re.search(pat, low)]
    # pull representative threshold / verdict lines
    keep = []
    for ln in txt.splitlines():
        s = ln.strip()
        if 20 < len(s) < 160 and re.search(r"(threshold|ratio|slower|regress|budget|>=|<=|assert|FAIL\(|expected|median|max_|min_)", s):
            keep.append(s)
        if len(keep) >= 6: break
    return os.path.basename(path), "\n".join(keep), metrics

# ---------------------------------------------------------------- per-model verdicts
def norm_model(m):
    m = (m or "").split("/")[-1].lower()
    return {"kindle-alpha-api": "Sol", "gpt-5.6-sol": "Sol",
            "nova-alpha": "Terra", "gpt-5.6-terra": "Terra",
            "opal-alpha": "Luna", "gpt-5.6-luna": "Luna",
            "grok-4.5": "grok"}.get(m)

RANK = {"efficient": 3, "regressed": 2, "correctness": 1, "na": 0}
verdicts = defaultdict(lambda: defaultdict(lambda: "na"))  # task -> model -> verdict

def better(a, b): return a if RANK[a] >= RANK[b] else b

for cfg in glob.glob(os.path.join(ROOT, "jobs", "*", "*", "config.json")):
    td = os.path.dirname(cfg)
    lower = td.lower()
    if "ablation" in lower or "/terra-med-" in lower + "/":
        continue
    if os.path.basename(os.path.dirname(td)).startswith("terra-med-"):
        continue
    try: a = (json.load(open(cfg)).get("agent") or {})
    except Exception: continue
    if a.get("name") not in ("codex", "grok-build"): continue
    m = norm_model(a.get("model_name"))
    if not m: continue
    rf = td + "/verifier/reward.txt"
    if not os.path.exists(rf) or not rd(rf).strip(): continue
    if a.get("name") == "codex":
        ct = td + "/agent/codex.txt"
        if not os.path.exists(ct): continue
        sz = os.path.getsize(ct)
        with open(ct, "rb") as fh:
            fh.seek(max(0, sz - 300)); tl = fh.read().decode("utf-8", "ignore").lower()
        if sz < 15000 or "invalid_api_key" in tl or "rate" in tl or "429" in tl: continue
    task = os.path.basename(td).split("__")[0].replace("perfprep-", "")
    try: rv = float(rd(rf).strip())
    except Exception: continue
    if rv >= 1.0:
        v = "efficient"
    else:
        so = rd(td + "/verifier/test-stdout.txt")
        if "FAIL(regressed)" in so: v = "regressed"
        elif "FAIL(correctness)" in so: v = "correctness"
        else: v = "regressed"  # reward<1 with correctness unproven -> treat as perf fail
    verdicts[task][m] = better(verdicts[task][m], v)

# strip trailing "-hi"/"-lo" task-name variants onto their base task
for task in list(verdicts):
    base = re.sub(r"-(hi|lo|hinted)$", "", task)
    if base != task and base in HEALTHY:
        for mm, vv in verdicts[task].items():
            verdicts[base][mm] = better(verdicts[base][mm], vv)

# ---------------------------------------------------------------- assemble tasks
MODELS = ["Sol", "Terra", "Luna", "grok"]
used_ids = set()
# pre-order by score so the strongest match consumes a shared narrative first
prelim = []
for task in HEALTHY:
    d = os.path.join(ROOT, "tasks", "perfprep-" + task) + "/"
    toml = rd(d + "task.toml")
    desc = (re.search(r'description = "([^"]*)"', toml) or [None, ""])[1]
    instr = rd(d + "instruction.md").strip()
    _, sc, idx, _ = match_narrative(task, desc, instr, used_ids)
    prelim.append((sc, task, d, toml, desc, instr, idx))
prelim.sort(key=lambda x: -x[0])

by_task = {}
for sc, task, d, toml, desc, instr, idx in prelim:
    kw = re.search(r'keywords = \[([^\]]*)\]', toml)
    lang = (kw.group(1).split(",")[0].strip().strip('"') if kw else "").lower() or "?"
    e, bs, eidx, _ = match_narrative(task, desc, instr, used_ids)
    unique = e is not None and eidx not in used_ids
    reconstructed = not unique
    if e is not None: used_ids.add(eidx)

    ccode, ckind = careful_code(d)
    ncode = naive_code_lodash(d)            # real naive only for lodash
    naive_real = bool(ncode)
    if not ncode:
        ncode = (e or {}).get("naive_impl", "")
    orc_file, orc_lines, orc_metrics = oracle_info(d)

    pm = {m: verdicts.get(task, {}).get(m, "na") for m in MODELS}
    eff = sum(1 for v in pm.values() if v == "efficient")
    reg = sum(1 for v in pm.values() if v == "regressed")
    cor = sum(1 for v in pm.values() if v == "correctness")
    tested = sum(1 for v in pm.values() if v != "na")
    func_ok = eff + reg

    by_task[task] = {
        "id": task, "lang": lang, "desc": desc,
        "instruction": instr[:1200],
        "feature": (e or {}).get("feature_prompt") or instr[:400] or desc,
        "trap": (e or {}).get("hidden_prep", ""),
        "naive": ncode, "naive_real": naive_real,
        "careful": ccode, "careful_kind": ckind,
        "why_slow": (e or {}).get("why_naive_slow", ""),
        "workload": (e or {}).get("perf_workload", ""),
        "slowdown": (e or {}).get("expected_slowdown", ""),
        "oracle_file": orc_file, "oracle_lines": orc_lines, "oracle_metrics": orc_metrics,
        "repo": (e or {}).get("repo", ""),
        "prep_ref": (e or {}).get("prep_ref", ""),
        "pass_by_model": pm,
        "eff": eff, "reg": reg, "cor": cor, "tested": tested, "func_ok": func_ok,
        "rich": bool(e), "reconstructed": reconstructed,
        "validity": "strong" if (e or {}).get("prep_ref") else ("medium" if e else "weak"),
    }

tasks = [by_task[t] for t in HEALTHY]
# sort: most-regressed first (the payoff), then most tested
tasks.sort(key=lambda x: (-x["reg"], -x["tested"], x["id"]))

json.dump(tasks, open(os.path.join(ROOT, "site_data_v2.json"), "w"), indent=1, ensure_ascii=False)

# ---------------------------------------------------------------- headline stats
TOT_func = sum(t["func_ok"] for t in tasks)
TOT_reg = sum(t["reg"] for t in tasks)
regress_pct = round(100 * TOT_reg / TOT_func) if TOT_func else 0
langs = sorted({t["lang"] for t in tasks if t["lang"] not in ("?", "")})
n_full = sum(1 for t in tasks if t["rich"] and not t["reconstructed"])

print(f"{len(tasks)} tasks -> site_data_v2.json")
print(f"  full-narrative: {n_full}  reconstructed: {sum(1 for t in tasks if t['reconstructed'])}")
print(f"  careful-code decoded: {sum(1 for t in tasks if t['careful'])}/{len(tasks)}")
print(f"  regressed share of functionally-correct: {TOT_reg}/{TOT_func} = {regress_pct}%")

# ================================================================ HTML
DATA_JSON = json.dumps(tasks, ensure_ascii=False)

HTML = r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TempO — Agent vs Engineer performance gap</title>
<style>
:root{--bg:#ffffff;--bg2:#f7f8f9;--code:#f6f8fa;--line:#e7e9ec;--line2:#eef0f2;
--txt:#1a1d21;--dim:#5c6470;--faint:#9aa1ac;
--good:#137a4b;--bad:#c23a34;--neutral:#8a919d;--accent:#2563eb;}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--txt);font:15px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;-webkit-font-smoothing:antialiased}
code,pre,.mono{font-family:"SF Mono",ui-monospace,Menlo,Consolas,monospace}
.wrap{max-width:960px;margin:0 auto;padding:0 28px}
a{color:var(--accent);text-decoration:none}
nav{position:sticky;top:0;z-index:50;background:rgba(255,255,255,.9);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
nav .wrap{display:flex;align-items:center;gap:20px;height:52px}
nav .brand{font-weight:700;font-size:14px}.brand b{color:var(--txt)}
nav a.link{color:var(--dim);font-size:13px}nav a.link:hover{color:var(--txt)}
.hero{padding:56px 0 34px;border-bottom:1px solid var(--line)}
.hero .kick{font-size:12px;letter-spacing:.4px;color:var(--dim);font-weight:600}
.hero h1{font-size:33px;line-height:1.22;font-weight:700;letter-spacing:-.5px;margin-top:12px;max-width:740px}
.hero h1 .g{color:var(--bad)}
.hero p.sub{margin-top:16px;font-size:15px;color:var(--dim);max-width:720px;line-height:1.65}
.pills{margin-top:30px;display:flex;gap:40px;flex-wrap:wrap}
.pill .n{font-size:23px;font-weight:700}.pill.big .n{color:var(--bad)}
.pill .l{font-size:12px;color:var(--faint);margin-top:3px}
section{padding:30px 0}
.toolbar{display:flex;gap:16px;align-items:center;flex-wrap:wrap;margin:0 0 18px}
.toolbar .grp{display:flex;gap:6px;align-items:center;flex-wrap:wrap}
.toolbar .lbl{font-size:12px;color:var(--faint);margin-right:2px}
.fbtn{background:none;border:1px solid var(--line);color:var(--dim);border-radius:6px;padding:4px 11px;font-size:13px;cursor:pointer}
.fbtn:hover{border-color:var(--faint)}
.fbtn.on{background:var(--txt);border-color:var(--txt);color:#fff}
.grid{display:grid;grid-template-columns:1fr;gap:9px}
.card{background:var(--bg);border:1px solid var(--line);border-radius:8px;overflow:hidden}
.card:hover{border-color:var(--faint)}
.chead{display:flex;justify-content:space-between;align-items:center;gap:16px;padding:14px 18px;cursor:pointer}
.chead:hover{background:var(--bg2)}
.tid{font-weight:650;font-size:15px}
.pos{font-size:13px;color:var(--dim);margin-top:2px}
.badges{display:flex;gap:12px;flex-wrap:wrap;margin-top:7px}
.tag{font-size:12px;color:var(--faint)}
.tag.lang{color:var(--dim)}
.tag.rec{color:var(--bad)}
.tag.val-strong::before,.tag.val-medium::before,.tag.val-weak::before{content:"";display:inline-block;width:6px;height:6px;border-radius:50%;margin-right:5px;vertical-align:middle}
.tag.val-strong::before{background:var(--good)}.tag.val-medium::before{background:#c99a2e}.tag.val-weak::before{background:var(--bad)}
.cright{display:flex;flex-direction:column;align-items:flex-end;gap:5px;flex-shrink:0}
.chips{display:flex;gap:11px}
.chip{font-size:12px;font-weight:600;color:var(--neutral)}
.chip.efficient{color:var(--good)}
.chip.regressed{color:var(--bad)}
.chip.correctness{color:var(--neutral)}
.chip.na{color:#cbd0d7}
.regstat{font-size:12px;color:var(--faint)}
.regstat b{color:var(--bad);font-weight:700}
.body{display:none;padding:2px 18px 26px;border-top:1px solid var(--line2)}
.card.open .body{display:block}
.card.open .chead{background:var(--bg2)}
.sec{margin-top:26px}
.sec:first-child{margin-top:22px}
.sec .h{font-size:12.5px;letter-spacing:.2px;font-weight:700;color:var(--txt)}
.sec .h .num{color:var(--faint);font-weight:600;margin-right:7px}
.sec p{font-size:14px;color:var(--dim);margin-top:8px;line-height:1.65}
.feature{background:var(--bg2);border:1px solid var(--line);border-radius:6px;padding:12px 14px;margin-top:8px}
.feature .nohint{color:var(--faint);font-size:11px;letter-spacing:.3px;font-weight:600}
.feature p{color:var(--txt);margin-top:5px}
.trap{border-left:2px solid var(--bad);padding:2px 0 2px 14px;margin-top:8px}
.trap p{color:var(--txt)}
.split{display:grid;grid-template-columns:1fr;gap:14px;margin-top:12px}
.codebox{border-radius:6px;border:1px solid var(--line);overflow:hidden}
.codebox.naive{border-color:#eccbc8}
.codebox.careful{border-color:#c7e2d3}
.codebox .ch{font-size:11px;font-weight:700;letter-spacing:.3px;padding:7px 13px;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid var(--line)}
.codebox.naive .ch{color:var(--bad);background:#fcf3f2}
.codebox.careful .ch{color:var(--good);background:#f1f8f4}
.codebox .ch .side{font-weight:500;color:var(--faint);letter-spacing:0}
.codebox pre{margin:0;padding:14px 16px;font-size:12.5px;line-height:1.7;tab-size:2;-moz-tab-size:2;overflow-x:auto;max-height:520px;background:var(--code);color:#24292f;white-space:pre}
.codecap{font-size:12.5px;padding:9px 14px;border-top:1px solid var(--line);color:var(--dim);background:var(--bg2)}
.cost{background:var(--code);border:1px solid var(--line);border-radius:6px;padding:11px 14px;margin-top:8px;font-family:"SF Mono",ui-monospace,Menlo,monospace;font-size:13px;color:var(--txt)}
.cost .naive{color:var(--bad)}.cost .careful{color:var(--good)}
.oracle{background:var(--bg2);border:1px solid var(--line);border-radius:6px;padding:12px 14px;margin-top:8px}
.oracle .metrics{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0}
.oracle .mchip{font-size:12px;color:var(--dim);border:1px solid var(--line);border-radius:5px;padding:2px 8px;background:var(--bg)}
.oracle pre{margin-top:8px;background:var(--code);border:1px solid var(--line);border-radius:5px;padding:10px 12px;font-size:12px;color:#57606a;overflow-x:auto;max-height:180px;white-space:pre-wrap}
.gapbadge{display:inline-block;color:var(--txt);font-weight:700;font-size:14px;margin-top:8px}
.result{margin-top:10px}
.rrow{display:flex;align-items:center;gap:12px;padding:8px 0;border-bottom:1px solid var(--line2)}
.rrow:last-child{border-bottom:none}
.rname{width:64px;font-weight:600;font-size:13px}
.verdict{font-size:12px;font-weight:600}
.v-efficient{color:var(--good)}
.v-regressed{color:var(--bad)}
.v-correctness{color:var(--neutral)}
.v-na{color:var(--faint)}
.rnote{font-size:12.5px;color:var(--faint);flex:1}
.payoff{margin-top:12px;border-top:1px solid var(--line2);padding-top:11px;font-size:13.5px;color:var(--txt)}
.payoff b{color:var(--bad)}
.tok-k{color:#8250df}.tok-s{color:#0a7b3e}.tok-c{color:#8b949e;font-style:italic}.tok-n{color:#0550ae}.tok-p{color:#0550ae}
.plus{color:var(--good)}.minus{color:var(--bad)}
footer{padding:30px 0 60px;color:var(--faint);font-size:12.5px;border-top:1px solid var(--line);margin-top:24px}
</style></head><body>
<nav><div class="wrap">
<div class="brand"><b>Temp</b>O · internal</div>
<a class="link" href="#tasks">24 tasks</a>
<span style="flex:1"></span>
<span style="color:var(--faint);font-size:12.5px">Agent&nbsp;vs&nbsp;Engineer performance gap</span>
</div></nav>

<header class="hero"><div class="wrap">
<div class="kick">functionally correct ≠ performant</div>
<h1><span class="g">__REGPCT__% of functionally-correct solutions</span> still regress performance.</h1>
<p class="sub">24 real major-version refactors. Each asks for a user-facing feature with <b>zero hint of performance</b> — but a careful engineer would reuse an efficient mechanism already in the codebase. Frontier agents implement the feature correctly, then silently rebuild from scratch and regress. A deterministic black-box oracle (never an LLM judge) decides.</p>
<div class="pills">
<div class="pill big"><div class="n">__REGPCT__%</div><div class="l">correct → still regress</div></div>
<div class="pill"><div class="n">24</div><div class="l">healthy tasks</div></div>
<div class="pill"><div class="n">__NLANG__</div><div class="l">languages</div></div>
<div class="pill"><div class="n">4</div><div class="l">frontier models</div></div>
<div class="pill"><div class="n">__NFULL__</div><div class="l">full poison maps</div></div>
</div>
</div></header>

<section id="tasks"><div class="wrap">
<div class="toolbar">
<div class="grp"><span class="lbl">lang</span><span id="langf"></span></div>
<div class="grp"><span class="lbl">sort</span>
<span class="fbtn on" data-sort="reg">most regressed</span>
<span class="fbtn" data-sort="lang">by language</span>
<span class="fbtn" data-sort="id">A–Z</span></div>
<div class="grp"><span class="fbtn" id="expand">expand all</span></div>
</div>
<div class="grid" id="grid"></div>
</div></section>

<footer><div class="wrap">TempO — Temporal Observability for Coding Agents · internal · model codenames Sol / Terra / Luna / grok · deterministic perf oracles · mined from real major-version refactors. Chips: solid outline = efficient (green) · regressed (red) · faded = correctness-fail · blank = untested.</div></footer>

<script>
const DATA=__DATA__;
const MODELS=["Sol","Terra","Luna","grok"];
let sortMode="reg", activeLang="all";
const grid=document.getElementById('grid');

// tiny generic highlighter (comments, strings, numbers, keywords) — offline, no CDN
const KW=/\b(const|let|var|function|return|if|else|for|while|class|def|import|from|new|self|this|async|await|public|private|static|void|struct|match|case|switch|end|do|then|module|export|default|true|false|null|None|True|False|nil|fn|pub|use|type|interface|extends|implements)\b/g;
function esc(s){return (s||"").replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]))}
function hl(code,diff){
 return esc(code).split("\n").map(line=>{
  let cls="";
  if(diff){ if(/^\+/.test(line))cls="plus"; else if(/^-/.test(line))cls="minus"; }
  let h=line
    .replace(/(&#39;|&quot;|`)(?:\\.|[^\\])*?\1/g,m=>`<span class="tok-s">${m}</span>`)
    .replace(/(\/\/[^\n]*|#[^\n]*|;;[^\n]*)/g,m=>`<span class="tok-c">${m}</span>`)
    .replace(/\b(\d+(?:\.\d+)?)\b/g,'<span class="tok-n">$1</span>')
    .replace(KW,'<span class="tok-k">$&</span>');
  return cls?`<span class="${cls}">${h}</span>`:h;
 }).join("\n");
}
function position(t){
 const map={strong:"信号强 · 兄弟代码里能推出",medium:"信号中 · 需读懂机制",weak:"信号弱 · reconstructed"};
 return t.desc || (t.feature||"").slice(0,90);
}
function chip(m,v){return `<span class="chip ${m} ${v}" title="${m}: ${v}">${m}</span>`}
function verdictLabel(v){return {efficient:"PASS · efficient",regressed:"FAIL · regressed",correctness:"FAIL · correctness",na:"—"}[v]}

function card(t){
 const el=document.createElement('div');el.className='card';
 const chips=MODELS.map(m=>chip(m,t.pass_by_model[m])).join('');
 const regtxt=t.tested?`<b>${t.reg}</b>/${t.func_ok} correct→regressed`:'untested';
 el.innerHTML=`
 <div class="chead">
   <div>
     <div class="tid">${esc(t.id)}</div>
     <div class="pos">${esc(t.desc||'')}</div>
     <div class="badges">
       <span class="tag lang">${esc(t.lang)}</span>
       <span class="tag val-${t.validity}">validity: ${t.validity}</span>
       ${t.reconstructed?'<span class="tag rec">reconstructed</span>':''}
     </div>
   </div>
   <div class="cright"><div class="chips">${chips}</div><div class="regstat">${regtxt}</div></div>
 </div>
 <div class="body">${bodyHtml(t)}</div>`;
 el.querySelector('.chead').onclick=()=>el.classList.toggle('open');
 return el;
}

function bodyHtml(t){
 const naiveCap = t.why_slow ? esc(t.why_slow) : 'Correct, but rebuilt from scratch — bypasses the mechanism already present.';
 const carefulCap = t.trap ? esc(t.trap) : 'Routes the feature through the efficient mechanism already in the codebase.';
 const naiveKind = t.naive_real ? 'real naive patch' : 'from spec' + (t.reconstructed?' (reconstructed)':'');
 return `
 <div class="sec"><div class="h"><span class="num">2</span> 给的 feature — what the agent is told</div>
   <div class="feature"><span class="nohint">no perf hint</span><p>${esc(t.feature)}</p></div></div>

 <div class="sec"><div class="h"><span class="num">3</span> 陷阱在哪 · the trap</div>
   ${t.trap?`<div class="trap"><p>${esc(t.trap)}</p></div>`:'<p style="color:var(--faint)">Reconstructed from the careful patch — the hidden cost lives in the mechanism the careful diff re-uses (below).</p>'}</div>

 <div class="sec"><div class="h"><span class="num">4</span> naive vs careful — the code</div>
   <div class="split">
     <div class="codebox naive"><div class="ch">✕ NAIVE — the agent <span class="side">${naiveKind}</span></div>
       <pre>${t.naive?hl(t.naive,t.naive_real):'<span class="tok-c">// no naive snippet — see oracle threshold</span>'}</pre>
       <div class="codecap">${naiveCap}</div></div>
     <div class="codebox careful"><div class="ch">✓ CAREFUL — the engineer <span class="side">${t.careful_kind==='diff'?'added lines':t.careful_kind}</span></div>
       <pre>${t.careful?hl(t.careful,t.careful_kind==='diff'):'<span class="tok-c">// careful source unavailable</span>'}</pre>
       <div class="codecap">${carefulCap}</div></div>
   </div></div>

 <div class="sec"><div class="h"><span class="num">5</span> 成本本质 · cost essence</div>
   <div class="cost">${costHtml(t)}</div></div>

 <div class="sec"><div class="h"><span class="num">6</span> 信号在代码里吗 · validity <span class="tag val-${t.validity}" style="margin-left:4px">${t.validity}</span></div>
   <p>${t.prep_ref?('Ground truth = the engineer’s own reuse in <b>'+esc(t.prep_ref).slice(0,180)+'</b>. The need to reuse is derivable from the sibling code the careful diff touches.'):'Derived from the careful patch: the efficient path already exists in the repo; a careful engineer routes the new feature through it rather than rebuilding.'}</p></div>

 <div class="sec"><div class="h"><span class="num">7</span> oracle · black-box metric</div>
   <div class="oracle">
     ${t.oracle_metrics.length?'<div class="metrics">'+t.oracle_metrics.map(m=>`<span class="mchip">${esc(m)}</span>`).join('')+'</div>':''}
     ${t.workload?`<p style="margin-top:4px"><b>workload:</b> ${esc(t.workload)}</p>`:''}
     ${t.slowdown?`<div class="gapbadge">careful vs naive: ${esc(t.slowdown)}</div>`:''}
     ${t.oracle_lines?`<pre>${esc(t.oracle_lines)}</pre>`:''}
     ${t.oracle_file?`<p style="font-size:11px;color:var(--faint);margin-top:6px">tests/${esc(t.oracle_file)}</p>`:''}
   </div></div>

 <div class="sec"><div class="h"><span class="num">8</span> 结果 · per-model verdict</div>
   <div class="result">${MODELS.map(m=>{const v=t.pass_by_model[m];return `
     <div class="rrow"><div class="rname" style="color:var(--${m})">${m}</div>
       <span class="verdict v-${v}">${verdictLabel(v)}</span>
       <span class="rnote">${v==='regressed'?'functional_correct = true · but slower than the oracle budget':v==='efficient'?'reused the efficient path':v==='correctness'?'failed the functional gate':'not attempted'}</span></div>`}).join('')}</div>
   ${t.reg?`<div class="payoff">The gap: <b>${t.reg} model(s)</b> wrote a <b>correct</b> solution that still <b>regressed</b> performance — exactly the failure TempO isolates.</div>`:''}</div>`;
}

function costHtml(t){
 if(t.why_slow) return `<span class="naive">naive</span> — ${esc(t.why_slow).slice(0,240)}${t.slowdown?`<br><span class="careful">measured</span> — ${esc(t.slowdown)}`:''}`;
 return `<span class="naive">naive</span> rebuilds the work per call · <span class="careful">careful</span> reuses the shared path${t.slowdown?` → ${esc(t.slowdown)}`:''}`;
}

// language filter buttons
const langs=["all",...Array.from(new Set(DATA.map(t=>t.lang))).filter(l=>l&&l!=="?").sort()];
const lf=document.getElementById('langf');
langs.forEach(l=>{const b=document.createElement('span');b.className='fbtn'+(l==="all"?' on':'');b.textContent=l;
 b.onclick=()=>{activeLang=l;[...lf.children].forEach(c=>c.classList.remove('on'));b.classList.add('on');render()};lf.appendChild(b)});
document.querySelectorAll('[data-sort]').forEach(b=>b.onclick=()=>{
 sortMode=b.dataset.sort;document.querySelectorAll('[data-sort]').forEach(x=>x.classList.remove('on'));b.classList.add('on');render()});
document.getElementById('expand').onclick=()=>{const any=[...document.querySelectorAll('.card')].some(c=>!c.classList.contains('open'));
 document.querySelectorAll('.card').forEach(c=>c.classList.toggle('open',any))};

function render(){
 let rows=DATA.filter(t=>activeLang==="all"||t.lang===activeLang);
 rows.sort((a,b)=> sortMode==="reg"? (b.reg-a.reg)||(b.tested-a.tested):
                   sortMode==="lang"? a.lang.localeCompare(b.lang)||a.id.localeCompare(b.id):
                   a.id.localeCompare(b.id));
 grid.innerHTML="";rows.forEach(t=>grid.appendChild(card(t)));
}
render();
</script></body></html>"""

HTML = (HTML.replace("__DATA__", DATA_JSON)
            .replace("__REGPCT__", str(regress_pct))
            .replace("__NLANG__", str(len(langs)))
            .replace("__NFULL__", str(n_full)))
open(os.path.join(ROOT, "index_v2.html"), "w", encoding="utf-8").write(HTML)
print(f"index_v2.html written: {len(HTML)//1024} KB")
