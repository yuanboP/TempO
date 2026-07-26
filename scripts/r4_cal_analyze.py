"""Analyze r4-cal results: pair careful/naive per base via namemap, report which tasks
DISCRIMINATE (careful=PASS, naive=REG). Writes data/r4_graduated.json (list of clean bases).
"""
import json, glob, re, os, collections

nm = json.load(open("data/r4_cal_namemap.json"))
def verdict(td):
    try:
        s = open(td+"/verifier/test-stdout.txt", errors="replace").read()
        m = re.search(r"PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)", s)
        note = re.search(r"note=([^\n]{0,80})", s)
        return (m.group(0) if m else "NV"), (note.group(1) if note else "")
    except OSError:
        return "PENDING", ""

res = {}
for td in glob.glob("jobs/r4-cal/r4cal-*__*"):
    short = os.path.basename(td).split("__")[0]
    if short not in nm: continue
    base = nm[short]["base"]; side = nm[short]["side"]
    v, note = verdict(td)
    res.setdefault(base, {})[side] = (v, note)

grad, brokenc, brokenn, pending = [], [], [], []
for base, d in res.items():
    if "careful" not in d or "naive" not in d:
        pending.append(base); continue
    cv = d["careful"][0]; nv = d["naive"][0]
    if cv == "PENDING" or nv == "PENDING": pending.append(base); continue
    if cv == "PASS(efficient)" and nv == "FAIL(regressed)":
        grad.append(base)
    elif cv != "PASS(efficient)":
        brokenc.append((base, cv, d["careful"][1]))
    else:  # careful passed but naive didn't regress
        brokenn.append((base, nv))

print(f"tasks with both sides done: {len(res)-len(pending)}  pending: {len(pending)}")
print(f"GRADUATED (careful=PASS, naive=REG): {len(grad)}")
print(f"careful-not-pass (oracle/apply issue): {len(brokenc)}")
print(f"naive-not-reg (weak discrimination): {len(brokenn)}")
_locked=__import__("json").load(open("data/r4_graduated_locked.json")) if __import__("os").path.exists("data/r4_graduated_locked.json") else []
import json as _j; _j.dump(sorted(set(grad)|set(_locked)), open("data/r4_graduated.json","w"), indent=1)
if brokenc:
    print("\ncareful-fail reasons (top):")
    reasons = collections.Counter(v for _,v,_ in brokenc)
    for r, n in reasons.most_common(): print(f"  {n:3} {r}")
    for base, cv, note in brokenc[:8]: print(f"    {base}: {cv} {note[:50]}")
if brokenn:
    print("\nnaive-not-reg:")
    for base, nv in brokenn[:8]: print(f"  {base}: naive={nv}")
