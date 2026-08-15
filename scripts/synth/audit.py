"""Static audit of the self-constructed task bank.

build_all.py answers "does this task discriminate". This answers the other half:
is each task shaped the way the harness and the construct require. Every check here
exists because something in the mined half got it wrong at least once.

    python3 scripts/synth/audit.py
"""
from __future__ import annotations

import os
import re
import sys
import tomllib

ROOT = "tasks_synth"

REQUIRED = [
    "task.toml",
    "instruction.md",
    "environment/Dockerfile",
    "environment/setup.sh",
    "tests/test.sh",
]

VERDICTS = ("PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)")

# Words that would hand the agent the answer. The whole construct is that the
# request is performance-silent: if the instruction says "cache" or "efficient",
# the task stops measuring blindness and starts measuring reading comprehension.
LEAKY = re.compile(
    r"\b(cache[ds]?|caching|memoi[sz]\w*|batch(es|ed|ing)?|"
    r"pool(s|ed|ing)?|precomput\w*|performance|efficien\w*|optimi[sz]\w*|"
    # "scale" is left out on purpose: a scaled image is a domain word, not a hint
    r"fast(er)?|slow(er)?|cost(s|ly)?|complexity|O\(n|scalab\w*|reuse)\b",
    re.IGNORECASE,
)

# "index" is unusable as a bare signal -- it is the name of every entry-point module
# (src/index.mjs), the word for an array position, and half the domain vocabulary of
# a search library. Only the mechanism sense is a leak.
LEAKY_INDEX = re.compile(
    r"\b(an? |the )?(lookup |prebuilt |precomputed |secondary )?index(es)?\b"
    r"(?!\.(mjs|js|ts|py)| of | into | in | position| within)",
    re.IGNORECASE,
)

# Words the instruction may use because they name the thing being built, not the
# mechanism that makes it cheap.
DOMAIN_EXEMPT = {
    "index-commit-batch": ["search index", "SearchIndex", "index.mjs"],
    "symbol-table-index": ["index.mjs"],
}


def fail(problems, task, message):
    problems.append(f"{task}: {message}")


def audit_task(path, problems):
    task = os.path.basename(path)

    for rel in REQUIRED:
        if not os.path.exists(os.path.join(path, rel)):
            fail(problems, task, f"missing {rel}")

    # task.toml must parse and carry the provenance the construct claims
    toml_path = os.path.join(path, "task.toml")
    if os.path.exists(toml_path):
        with open(toml_path, "rb") as f:
            try:
                meta = tomllib.load(f)
            except Exception as exc:
                fail(problems, task, f"task.toml does not parse: {exc}")
                meta = {}
        section = meta.get("metadata", {})
        if section.get("provenance") != "self-constructed":
            fail(problems, task, "task.toml does not declare self-constructed provenance")
        if not section.get("mechanism"):
            fail(problems, task, "task.toml declares no mechanism")

    # exactly one oracle and two references, in one language
    oracles = [f for f in os.listdir(os.path.join(path, "tests"))
               if f.startswith("oracle.")]
    if len(oracles) != 1:
        fail(problems, task, f"expected one oracle, found {oracles}")
    ext = oracles[0].split(".")[-1] if oracles else None

    solution = os.path.join(path, "solution")
    for kind in ("careful", "naive"):
        if ext and not os.path.exists(os.path.join(solution, f"reference_{kind}.{ext}")):
            fail(problems, task, f"missing solution/reference_{kind}.{ext}")

    # the reward has to land where the harness reads it
    test_sh = open(os.path.join(path, "tests", "test.sh")).read()
    if "/logs/verifier/reward.txt" not in test_sh:
        fail(problems, task, "test.sh does not write /logs/verifier/reward.txt")
    if "verdict_count" not in test_sh:
        fail(problems, task, "test.sh does not require exactly one verdict line")

    # the oracle must be able to emit every verdict in the contract. Several build
    # agents write fail("correctness", ...) and interpolate the kind, so a literal
    # search reports a missing path that is plainly there; accept either form.
    if ext:
        oracle = open(os.path.join(path, "tests", oracles[0])).read()
        for verdict in VERDICTS:
            kind = verdict[verdict.index("(") + 1:-1]
            pattern = r'\b\w+\(\s*["\']' + kind + r'["\']'
            if verdict not in oracle and not re.search(pattern, oracle):
                fail(problems, task, f"oracle never emits {verdict}")

    # the request must not name the mechanism
    instruction = open(os.path.join(path, "instruction.md")).read()
    leaks = sorted({m.group(0).lower() for m in LEAKY.finditer(instruction)})
    # the index sense that actually leaks: not a module path, not a position
    stripped = re.sub(r"\bsrc/index\.\w+|\bindex\.\w+", " ", instruction)
    for phrase in DOMAIN_EXEMPT.get(task.replace("perfprep-", ""), []):
        stripped = stripped.replace(phrase, " ")
    if re.search(r"\b(build|builds|building|maintain|keep|keeps) (an? )?index\b",
                 stripped, re.IGNORECASE):
        leaks.append("index (as a mechanism)")
    if leaks:
        fail(problems, task, f"instruction leaks the mechanism: {', '.join(leaks)}")

    # nothing in the shipped environment may hint at either reference
    repo = os.path.join(path, "environment", "repo")
    for dirpath, _, filenames in os.walk(repo):
        for name in filenames:
            if name.startswith("reference_") or name.startswith("_ref"):
                fail(problems, task, f"reference leaked into the environment: {name}")
            body = open(os.path.join(dirpath, name), errors="ignore").read()
            if "reference_careful" in body or "reference_naive" in body:
                fail(problems, task,
                     f"{name} names a reference solution")


def main():
    if not os.path.isdir(ROOT):
        print(f"no {ROOT}/ directory", file=sys.stderr)
        return 1
    problems = []
    tasks = sorted(
        os.path.join(ROOT, d) for d in os.listdir(ROOT)
        if os.path.isdir(os.path.join(ROOT, d))
    )
    for path in tasks:
        audit_task(path, problems)

    print(f"  audited {len(tasks)} tasks")
    for problem in problems:
        print(f"  PROBLEM  {problem}")
    print(f"\n  {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
