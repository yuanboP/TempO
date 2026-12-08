"""Catch the structural defects that made six of eleven builds fail calibration.

Every one of these cost a Modal calibration round to discover, and each is visible by
reading the task. Run this before dispatching a calibration job.

    python3 scripts/precheck_r6.py [tasks_r6]
"""
import glob, os, re, sys

CHECKS = []


def check(name):
    def wrap(fn):
        CHECKS.append((name, fn))
        return fn
    return wrap


@check("oracle loads the reference from solution/")
def solution_dep(task):
    """solution/ is not mounted at verify time; an oracle that reads it always fails.

    This is what `Cannot find module '/app/solution/reference_careful.mts'` was, and it
    took both references down with it -- which reads as the task being broken rather
    than the oracle being wrong.
    """
    bad = []
    for f in glob.glob(os.path.join(task, "tests", "*")):
        if not os.path.isfile(f):
            continue
        body = open(f, errors="replace").read()
        if re.search(r"solution/reference|/app/solution|\$\{?SOLUTION_DIR", body):
            bad.append(os.path.basename(f))
    return f"tests/{', '.join(bad)} reach into solution/" if bad else None


@check("agent allowlist has no hosts")
def empty_allowlist(task):
    """An allowlist with no allowed_hosts blocks the agent's own model endpoint."""
    p = os.path.join(task, "task.toml")
    if not os.path.exists(p):
        return "no task.toml"
    t = open(p, errors="replace").read()
    m = re.search(r"\[agent\](.*?)(?=\n\[|\Z)", t, re.S)
    if not m:
        return None
    if 'network_mode = "allowlist"' in m.group(1) and "allowed_hosts" not in m.group(1):
        return "agent allowlist declared with no allowed_hosts"
    return None


@check("environment declared no-network under an agent allowlist")
def env_no_network(task):
    """A sandbox created without domains cannot have filtering enabled later."""
    p = os.path.join(task, "task.toml")
    if not os.path.exists(p):
        return None
    t = open(p, errors="replace").read()
    env = re.search(r"\[environment\](.*?)(?=\n\[|\Z)", t, re.S)
    agent = re.search(r"\[agent\](.*?)(?=\n\[|\Z)", t, re.S)
    if env and agent and 'network_mode = "no-network"' in env.group(1) \
            and 'network_mode = "allowlist"' in agent.group(1):
        return "environment no-network + agent allowlist = ConflictError"
    return None


@check("verifier phase left with network")
def verifier_network(task):
    p = os.path.join(task, "task.toml")
    if not os.path.exists(p):
        return None
    t = open(p, errors="replace").read()
    m = re.search(r"\[verifier\](.*?)(?=\n\[|\Z)", t, re.S)
    if m and "no-network" not in m.group(1):
        return "verifier is not no-network"
    return None


@check("no reference pair")
def refs(task):
    have = {os.path.basename(p).split(".")[0]
            for p in glob.glob(os.path.join(task, "solution", "reference_*"))}
    missing = {"reference_careful", "reference_naive"} - have
    return f"missing {sorted(missing)}" if missing else None


@check("test.sh does not prewrite reward 0")
def reward(task):
    p = os.path.join(task, "tests", "test.sh")
    if not os.path.exists(p):
        return "no tests/test.sh"
    body = open(p, errors="replace").read()
    if "reward" not in body:
        return "test.sh never mentions reward"
    if not re.search(r"0\.0", body):
        return "test.sh does not prewrite 0.0"
    return None


@check("instruction states the cost requirement")
def cost_in_request(task):
    """P2: the request must be performance-silent.

    Three tasks shipped with the constraint written into instruction.md -- "schema()
    must be a cheap operation on the first call", "must not run the whole suite" --
    so the oracle graded whether the agent followed an instruction, not whether it
    noticed a cost nobody mentioned. An auditor caught these only after they had been
    built, calibrated and evaluated.
    """
    import re as _re
    # The `-loc` variants say "Performance" on purpose: they are the located-hint arm
    # of the hint-specificity experiment, where the hint IS the manipulation.
    if os.path.basename(task.rstrip("/")).endswith("-loc"):
        return None
    p = os.path.join(task, "instruction.md")
    if not os.path.exists(p):
        return None
    body = open(p, errors="replace").read()
    PAT = _re.compile(
        # "stay quick on large surveys" is the same instruction as "must be cheap",
        # and it shipped: an auditor found it in a task grok had already rotted on,
        # because the pattern only knew the formal words.
        r"\b(quick(?:ly)?|fast|snappy|responsive|slow(?:er|ly)?|scal(?:e|es|able)"
        r"\s+(?:to|with)|on large|for large|overhead|latency|"
        r"cheap|inexpensive|efficient|performance|must not (?:re-?)?(?:scan|walk|"
        r"iterate|re-?parse|re-?compute|reload|refetch|run the whole)|"
        r"without (?:re-?)?(?:scanning|walking|iterating|re-?parsing|re-?computing)|"
        r"only once|at most once|exactly once per|O\(1\)|O\(n\)|"
        r"avoid.{0,20}(?:scan|walk|copy|allocation|request)|"
        r"single (?:pass|query|request|call)\b)", _re.I)
    # Prose only. `fast-xml-parser` is a package name, not a hint about cost, and
    # matching it inside code fences and import lines flagged clean tasks.
    hits = []
    fenced = False
    for i, line in enumerate(body.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced or _re.match(r"\s{4,}\S", line):
            continue
        prose = _re.sub(r"`[^`]*`", " ", line)
        m = PAT.search(prose)
        if m and not _re.search(r"[-\w]" + _re.escape(m.group(0)) + r"|"
                                + _re.escape(m.group(0)) + r"[-\w]", prose):
            hits.append(f"{i}:{m.group(0)}")
    return f"cost language in instruction.md -- {', '.join(hits[:3])}" if hits else None


def main(root):
    tasks = sorted(glob.glob(os.path.join(root, "perfprep-*")))
    clean, dirty = [], []
    for task in tasks:
        found = [(name, why) for name, fn in CHECKS if (why := fn(task))]
        if found:
            dirty.append((os.path.basename(task), found))
        else:
            clean.append(os.path.basename(task))
    for name, found in dirty:
        print(f"  FAIL {name}")
        for check_name, why in found:
            print(f"        {check_name}: {why}")
    print(f"\n  {len(clean)}/{len(tasks)} clean; {len(dirty)} would waste a calibration round")
    return len(dirty)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "tasks_r6") and 0)
