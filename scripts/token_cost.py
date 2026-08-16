"""Token-priced cost for the configurations whose harness reports no spend.

Grok-4.5 ran under subscription OAuth and Kimi-K3 against a self-hosted Modal
endpoint, so neither records cost_usd. Their token counts ARE recorded, so the
sweep cost is estimated at public list price instead of left blank. This is an
imputed number, not a billed one, and every figure that uses it must say so.

Prices are $/MTok from OpenRouter, fetched 2026-07-27. Pinned rather than
fetched at runtime so a figure regenerated later does not silently change.

Token sources differ by harness:
  kimi-cli  -> result.json agent_result (n_input_tokens / n_cache_tokens / n_output_tokens)
  grok      -> agent/grok-build.txt, the CLI's own final usage record
"""
import glob, json, os, re

# $ per million tokens, OpenRouter list price, 2026-07-27
PRICES = {
    "Kimi-K3": {"prompt": 3.00, "completion": 15.00, "cache_read": 0.30},
    "Grok-4.5": {"prompt": 2.00, "completion": 6.00, "cache_read": 0.30},
}
USAGE = re.compile(r'"usage":\s*\{[^}]*\}')


def kimi_tokens(job):
    """-> (fresh_prompt, cached_prompt, completion) summed over the job."""
    fresh = cached = out = 0
    for r in glob.glob(f"jobs/{job}/perfprep-*__*/result.json"):
        try:
            ar = json.load(open(r)).get("agent_result") or {}
        except Exception:
            continue
        i, c, o = (ar.get("n_input_tokens") or 0, ar.get("n_cache_tokens") or 0,
                   ar.get("n_output_tokens") or 0)
        fresh += max(i - c, 0)
        cached += c
        out += o
    return fresh, cached, out


def grok_tokens(job):
    fresh = cached = out = 0
    for f in glob.glob(f"jobs/{job}/perfprep-*__*/agent/grok-build.txt"):
        try:
            m = USAGE.findall(open(f, errors="replace").read())
        except OSError:
            continue
        if not m:
            continue
        try:
            u = json.loads("{" + m[-1] + "}")["usage"]
        except Exception:
            continue
        fresh += u.get("input_tokens") or 0
        cached += u.get("cache_read_input_tokens") or 0
        # reasoning tokens are billed as completion
        out += (u.get("output_tokens") or 0)
    return fresh, cached, out


def sweep_cost(model, job, n_tasks_seen, pool_size=17):
    """Imputed cost of one full pass over the pool, in USD."""
    p = PRICES.get(model)
    if not p:
        return None
    fresh, cached, out = (kimi_tokens(job) if model == "Kimi-K3" else grok_tokens(job))
    if not (fresh or out):
        return None
    usd = (fresh / 1e6) * p["prompt"] + (cached / 1e6) * p["cache_read"] \
        + (out / 1e6) * p["completion"]
    return usd * pool_size / n_tasks_seen if n_tasks_seen else usd


if __name__ == "__main__":
    for model, job in [("Kimi-K3", "kc24-low"), ("Kimi-K3", "kc24-high"),
                       ("Kimi-K3", "kc24-max"),
                       ("Grok-4.5", "grok-low-24b"), ("Grok-4.5", "grok-high-24b")]:
        n = len(glob.glob(f"jobs/{job}/perfprep-*__*"))
        f, c, o = (kimi_tokens(job) if model == "Kimi-K3" else grok_tokens(job))
        usd = sweep_cost(model, job, n)
        print(f"{job:20} fresh={f/1e6:6.2f}M cached={c/1e6:7.2f}M out={o/1e6:5.3f}M "
              f"-> ${usd:6.2f} / 17-task sweep" if usd else f"{job:20} no tokens")
