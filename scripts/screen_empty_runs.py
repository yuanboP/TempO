"""Separate trials where the agent never ran from trials where the agent was wrong.

Five times tonight a trial reported FAIL(correctness) because the agent produced
nothing at all -- a 401 on the model endpoint, an api_error before the first turn, a
revoked credential -- and each time the verdict looked like the model failing the task.
The tell is in the agent log, not the verifier output: zero output tokens, zero cost,
one turn, or a terminal_reason that is not "success".

    python3 scripts/screen_empty_runs.py jobs/<job-name> [...]

Anything it lists as EMPTY must be re-run before its verdict is counted.
"""
import glob, json, os, re, sys

VERDICT = re.compile(r"(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))")
BAD_REASON = ("api_error", "auth_error", "credit", "rate_limit", "cancelled")


def agent_health(trial_dir):
    """What the agent log says actually happened. None when there is nothing to read."""
    for name in ("claude-code.txt", "codex.txt", "grok-build.txt",
                 "kimi-code.jsonl"):
        path = os.path.join(trial_dir, "agent", name)
        if not os.path.exists(path):
            continue
        text = open(path, errors="ignore").read()
        if "401 Unauthorized" in text:
            return "EMPTY", "401 on the model endpoint"
        # grok-build: an expired device-code login leaves the CLI unauthenticated and
        # the trial then reads as the model failing the task.
        # Kimi: a suspended or unfunded account answers 429 to every attempt, so the
        # agent never writes a line and the verifier reports a functional failure.
        if "insufficient balance" in text or "APIProviderRateLimitError" in text \
                or "provider.rate_limit" in text:
            return "EMPTY", "kimi account suspended / rate limited (429)"
        if "Not signed in" in text or "Device code expired" in text:
            return "EMPTY", "grok CLI not signed in (device code expired)"
        # grok reaches its model through cli-chat-proxy; a missing allowlist entry
        # looks identical to a model that produced nothing.
        if "cli-chat-proxy.grok.com" in text and "error sending request" in text:
            return "EMPTY", "grok endpoint unreachable -- check allowed_hosts"
        # Codex writes JSONL: a failed turn with no assistant output is an empty run,
        # however ordinary the verifier's FAIL(correctness) looks afterwards.
        # A failed turn means the agent stopped before finishing, whatever partial items
        # the stream carried -- the one item.completed in these logs holds an error.
        if '"type":"turn.failed"' in text:
            why = re.search(r'"turn\.failed".*?"message":"([^"]{0,90})', text)
            return "EMPTY", "codex turn.failed: " + (why.group(1) if why else "")
        last = None
        for line in text.splitlines():
            if '"total_cost_usd"' in line or '"terminal_reason"' in line:
                try:
                    last = json.loads(line)
                except Exception:
                    pass
        if last is None:
            return None, ""
        cost = last.get("total_cost_usd")
        reason = str(last.get("terminal_reason") or "")
        turns = last.get("num_turns")
        out = ((last.get("usage") or {}).get("output_tokens"))
        if reason and any(b in reason for b in BAD_REASON):
            return "EMPTY", f"terminal_reason={reason}"
        if cost == 0 and (out in (0, None)):
            return "EMPTY", f"cost=0 output_tokens={out} turns={turns}"
        return "RAN", f"cost=${cost} turns={turns}"
    return None, ""


def main(jobs):
    empty, ran, unknown = [], [], []
    for job in jobs:
        for d in sorted(glob.glob(os.path.join(job, "perfprep-*/"))):
            name = os.path.basename(d.rstrip("/")).rsplit("__", 1)[0]
            vpath = os.path.join(d, "verifier", "test-stdout.txt")
            verdict = "-"
            if os.path.exists(vpath):
                m = VERDICT.findall(open(vpath, errors="ignore").read())
                verdict = m[-1] if m else "no-verdict"
            state, why = agent_health(d)
            row = (os.path.basename(job.rstrip("/")), name, verdict, why)
            (empty if state == "EMPTY" else ran if state == "RAN" else unknown).append(row)
    if empty:
        print(f"EMPTY -- the agent never ran; these verdicts mean nothing ({len(empty)}):")
        for job, name, verdict, why in empty:
            print(f"   {verdict:<18} {name:<44} {why}   [{job}]")
    print(f"\nRAN {len(ran)}   EMPTY {len(empty)}   UNREADABLE {len(unknown)}")
    return 1 if empty else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["jobs/r6-opus5", "jobs/r6-sol-med"]))
