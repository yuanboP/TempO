"""Package graduated R4 tasks into tasks_r4_final/ + write a summary.
Graduated = careful->PASS, naive->REG in calibration (data/r4_graduated.json).
Also emits data/r4_final_summary.json with per-task language/oracle metadata.
"""
import json, os, glob, re, shutil, collections

grad = json.load(open("data/r4_graduated.json")) if os.path.exists("data/r4_graduated.json") else []
OUT = "tasks_r4_final"
if os.path.exists(OUT): shutil.rmtree(OUT)
os.makedirs(OUT)

report = json.load(open("data/r4_build_report.json")) if os.path.exists("data/r4_build_report.json") else []
lang_by_task = {}
for r in report:
    if r.get("task"): lang_by_task[r["task"]] = r.get("language")

summary = []
for base in grad:
    src = f"tasks_r4/{base}"
    if not os.path.isdir(src): continue
    shutil.copytree(src, f"{OUT}/{base}")
    # language from tags
    toml = open(f"{src}/task.toml", errors="replace").read()
    m = re.search(r'tags = \[([^\]]*)\]', toml)
    tags = m.group(1) if m else ""
    lang = lang_by_task.get(base) or (re.search(r'"([a-z+#]+)"', tags).group(1) if re.search(r'"([a-z+#]+)"', tags) else "?")
    oracle = (glob.glob(f"{src}/tests/oracle.*") or ["?"])[0].split("/")[-1]
    summary.append({"task": base, "language": lang, "oracle": oracle})

by_lang = collections.Counter(s["language"] for s in summary)
json.dump({"n_graduated": len(summary), "by_language": dict(by_lang), "tasks": summary},
          open("data/r4_final_summary.json", "w"), indent=1)
print(f"packaged {len(summary)} graduated R4 tasks -> {OUT}/")
print("by language:", dict(by_lang))
