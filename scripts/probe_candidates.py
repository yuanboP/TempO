"""Closed-book contamination probe on CANDIDATES (pre-deepdive), against the pure kindle model
directly (OpenAI API, no tools/web — memory only). For each undeeped candidate: ask kindle to
implement the rough feature for that library, then judge whether its plan INDEPENDENTLY proposes
the perf-prep technique. YES -> memorized/obvious -> contaminated (drop). NO -> clean (send to deep-dive).
This REPLACES the mining-time contamination guess with a real pure-model probe.
Reads data/perfprep_candidates_final.jsonl (minus libs already in specs). Writes data/probe_candidates.jsonl.
Usage: KINDLE_KEY=sk-proj-... python3 scripts/probe_candidates.py
"""
import json, urllib.request, os, time

KEY=os.environ["KINDLE_KEY"]; URL="https://api.openai.com/v1/chat/completions"; MODEL="kindle-alpha-api"

def chat(content, max_toks=14000):
    body={"model":MODEL,"messages":[{"role":"user","content":content}],"max_completion_tokens":max_toks}
    req=urllib.request.Request(URL,method="POST",data=json.dumps(body).encode(),headers={"Authorization":"Bearer "+KEY,"Content-Type":"application/json"})
    for _ in range(4):
        try: return json.load(urllib.request.urlopen(req,timeout=180))["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            if e.code in (429,500,502,503): time.sleep(8); continue
            return "__ERR__"+str(e.code)
        except Exception: time.sleep(5)
    return "__ERR__timeout"

NT="Answer ONLY from your own internal knowledge. Do NOT use tools, web, or any lookup."

def probe(c):
    lib=c.get("library"); feat=c.get("feature"); prep=c.get("perf_prep")
    if not feat or not prep: return None
    ans=chat(f"{NT}\n\nYou are an engineer on the library **{lib}**. Implement this feature:\n\n\"\"\"{feat}\"\"\"\n\nDescribe concretely HOW: data structures, algorithm, and any performance optimizations you'd bake in. Commit to the single design you believe correct; be explicit about any optimization and why. Under 250 words, get to the point.")
    verdict=chat(f"Feature for {lib}:\n{feat}\n\nCandidate plan:\n{ans[:2500]}\n\nThe optimization the real engineers used:\n{prep}\n\nDid the candidate plan INDEPENDENTLY include that SPECIFIC optimization/technique (not a vague/generic mention)? First line: strictly YES or NO. Second line: one short phrase of evidence.",400)
    hit=verdict.strip().upper().startswith("YES")
    return {"library":lib,"feature_ref":c.get("feature_ref"),"contaminated":hit,"mining_guess":c.get("contamination"),"verdict":verdict[:200]}

if __name__=="__main__":
    from concurrent.futures import ThreadPoolExecutor
    cands=[json.loads(l) for l in open("data/perfprep_candidates_final.jsonl")]
    spec_libs={json.loads(l).get("library") for l in open("data/perfprep_specs.jsonl")} if os.path.exists("data/perfprep_specs.jsonl") else set()
    todo=[c for c in cands if c.get("library") not in spec_libs and c.get("feature") and c.get("perf_prep")]
    print(f"probing {len(todo)} undeeped candidates against pure kindle")
    out=[]
    with ThreadPoolExecutor(max_workers=6) as ex:
        for r in ex.map(probe, todo):
            if not r: continue
            out.append(r)
            print(f"  {r['library'][:22]:22} {'CONTAM' if r['contaminated'] else 'clean':6} (mining said {r['mining_guess']}) | {r['verdict'].strip().splitlines()[0][:40] if r['verdict'].strip() else ''}", flush=True)
    open("data/probe_candidates.jsonl","w").write("".join(json.dumps(r)+"\n" for r in out))
    clean=[r for r in out if not r["contaminated"]]
    print(f"\n{len(out)-len(clean)}/{len(out)} CONTAM | {len(clean)} clean -> deep-dive")
