"""Harvest new-key buildtask runs. New format: each file is a SEPARATE artifact (not one JSON).
Downloads artifacts -> tasks_newkey_round2/<task_name>/ (staging). task_name from task.toml.
Usage: NODUS_API_KEY=... python3 scripts/harvest_buildtask_newkey.py
"""
import json, subprocess, os, urllib.request, time, re

def getrun(rid):
    for _ in range(3):
        r=subprocess.run(["nodus","runs","get","--run",rid],capture_output=True,text=True,timeout=40,env={**os.environ})
        if r.stdout.strip():
            try: return json.loads(r.stdout).get("run",{})
            except Exception: pass
        time.sleep(1)
    return {}

def dl(rid, aid):
    r=subprocess.run(["nodus","runs","artifact","--run",rid,"--artifact",aid],capture_output=True,text=True,timeout=60,env={**os.environ})
    url=json.loads(r.stdout).get("url")
    return urllib.request.urlopen(url).read()

os.makedirs(os.environ.get("OUTDIR","tasks_newkey_round2"), exist_ok=True)
ok=pending=nopkg=0
for l in open(os.environ.get("MANIFEST","data/manifest_buildtask_newkey.jsonl")):
    m=json.loads(l)
    rid=m.get("run_id")
    if not rid: continue
    lbl=(m.get("repo","?"))
    run=getrun(rid); st=run.get("status")
    arts=run.get("artifacts") or []
    if st not in ("completed","failed"):
        print(f"  {lbl:24} {st}"); pending+=1; continue
    if not arts:
        print(f"  {lbl:24} {st} — no artifacts"); nopkg+=1; continue
    # download all, keyed by path; find task.toml to get the name
    files={}
    for a in arts:
        p=a.get("path") or a.get("name")
        try: files[p]=dl(rid,a["id"])
        except Exception as e: print(f"    dl fail {p}: {e}")
    toml=files.get("task.toml",b"").decode("utf-8","ignore")
    mnm=re.search(r'name\s*=\s*"(?:nodus/)?(perfprep-[a-z0-9-]+)"',toml)
    name=mnm.group(1) if mnm else ("perfprep-"+lbl.split("/")[-1])
    tdir=os.path.join(os.environ.get("OUTDIR","tasks_newkey_round2"),name); os.makedirs(tdir,exist_ok=True)
    for p,content in files.items():
        fp=os.path.join(tdir,p); os.makedirs(os.path.dirname(fp) or tdir,exist_ok=True)
        open(fp,"wb").write(content)
    print(f"  {lbl:24} ✓ {name}  ({len(files)} files: {', '.join(sorted(files))})")
    ok+=1
print(f"\n收割: 成功={ok} 无产物={nopkg} 未完={pending}  → tasks_newkey_round2/")
