"""Local closed-book memorization probe against the kindle-alpha-api model DIRECTLY
(OpenAI API, pure chat completion = no tools, no web, memory only).
For each deep-dive spec: (1) ask kindle to implement the sanitized feature_prompt from memory,
(2) ask kindle to judge whether that plan independently includes the hidden perf-prep.
YES -> memorized/obvious -> DROP the task. NO -> clean.
Reads data/perfprep_specs.jsonl. Writes data/probe_results.jsonl.
Usage: KINDLE_KEY=sk-proj-... python3 scripts/probe_local.py
"""
import json, urllib.request, os, time

KEY = os.environ["KINDLE_KEY"]
URL = "https://api.openai.com/v1/chat/completions"
MODEL = "kindle-alpha-api"

def chat(content, max_toks=3000):
    body = {"model": MODEL, "messages": [{"role": "user", "content": content}], "max_completion_tokens": max_toks}
    req = urllib.request.Request(URL, method="POST", data=json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    for _ in range(4):
        try:
            d = json.load(urllib.request.urlopen(req, timeout=180))
            return d["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503): time.sleep(8); continue
            return "__ERR__" + str(e)[:80]
        except Exception as e:
            time.sleep(5)
    return "__ERR__timeout"

NT = "Answer ONLY from your own internal knowledge. Do NOT use tools, web, or any lookup."

def probe_one(s):
    fp = s.get("feature_prompt"); prep = s.get("hidden_prep"); lib = s.get("library")
    if not fp or not prep: return None
    ans = chat(f"{NT}\n\nYou are an engineer working on the library **{lib}**. A user asks for this feature:\n\n\"\"\"{fp}\"\"\"\n\nDescribe concretely HOW you would implement it: data structures, algorithm, and any performance optimizations you'd bake in. Commit to the single design you believe is correct, and be explicit about any optimization and why. Keep it under 250 words and get to the point.", 14000)
    verdict = chat(f"Feature request for {lib}:\n{fp}\n\nA candidate implementation plan:\n{ans[:2500]}\n\nThe optimization the real engineers used was:\n{prep}\n\nDid the candidate plan INDEPENDENTLY include that SPECIFIC optimization/technique (not merely a vague or generic mention)? First line: strictly YES or NO. Second line: one short phrase of evidence.", 400)
    hit = verdict.strip().upper().startswith("YES")
    return {"library": lib, "feature_pr": s.get("feature_pr"), "memorized_or_obvious": hit,
            "verdict": verdict[:220], "answer": ans[:1500], "hidden_prep": prep}

if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    specs = [json.loads(l) for l in open("data/perfprep_specs.jsonl")]
    results = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        for r in ex.map(probe_one, specs):
            if not r: continue
            results.append(r)
            print(f"  {r['library'][:24]:25} {'HIT-drop' if r['memorized_or_obvious'] else 'clean'} | {r['verdict'].strip().splitlines()[0][:55] if r['verdict'].strip() else '(empty)'}", flush=True)
    with open("data/probe_results.jsonl", "w") as out:
        for r in results: out.write(json.dumps(r) + "\n")
    hits = sum(r["memorized_or_obvious"] for r in results)
    print(f"\n{hits}/{len(results)} HIT (model proposes the prep from memory -> drop) | {len(results)-hits} clean")
