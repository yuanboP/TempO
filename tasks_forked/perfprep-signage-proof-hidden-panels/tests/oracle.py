"""Oracle for signage-proof-hidden-panels.

Run from the repository root:  python3 oracle.py
Prints exactly one verdict line.
"""

import os
import subprocess
import sys

WORKLOAD_CALLS = 150
THRESHOLD = 4

GATE = r'''
import sys

from signworks import catalog, grammar, prepared, render
from signworks.errors import MissingSlot, UnknownPanel, UnknownSheet

try:
    from signworks.proof import proof_sign
except Exception as exc:
    print("proof_sign is not importable from signworks.proof: %r" % (exc,))
    sys.exit(1)

ROW = {
    "campus": "Kelso",
    "level": "3",
    "wing": "Maple",
    "room_range": "300-348",
    "code": "AN-7",
}
CLINIC = {
    "campus": "Kelso",
    "department": "Dermatology",
    "level": "2",
    "room_range": "210-224",
    "hours": "08-17",
    "code": "CW-2",
}

failures = []


def expected(name, values, hide):
    tree = grammar.parse_stencil(catalog.stencil_source(name))
    hidden = set(hide)
    kept = [p for p in tree.panels if p.name not in hidden]
    return render.render_panels(kept, values)


def check(label, got, want):
    if got != want:
        failures.append("%s: expected %r, got %r" % (label, want, got))


check("no hide", proof_sign("atrium-north", ROW), render.render_sign("atrium-north", ROW))
check("hide foot", proof_sign("atrium-north", ROW, hide=("foot",)),
      expected("atrium-north", ROW, ("foot",)))
check("hide two as list", proof_sign("atrium-north", ROW, hide=["crest", "foot"]),
      expected("atrium-north", ROW, ("crest", "foot")))
check("hide middle as set", proof_sign("clinic-west", CLINIC, hide={"notice"}),
      expected("clinic-west", CLINIC, ("notice",)))
check("hide repeated name", proof_sign("clinic-west", CLINIC, hide=["notice", "notice"]),
      expected("clinic-west", CLINIC, ("notice",)))
check("hide everything", proof_sign("dock-east",
                                    {"campus": "K", "bay": "4", "hours": "9-5",
                                     "warden": "Ivo", "code": "DE-1"},
                                    hide=("crest", "body", "foot")), "")
check("repeat is stable", proof_sign("atrium-north", ROW, hide=("crest",)),
      expected("atrium-north", ROW, ("crest",)))
check("full render still intact", proof_sign("atrium-north", ROW),
      render.render_sign("atrium-north", ROW))
check("other sheet untouched", proof_sign("clinic-west", CLINIC),
      render.render_sign("clinic-west", CLINIC))

try:
    proof_sign("atrium-north", ROW, hide=("banner",))
    failures.append("unknown panel: no UnknownPanel raised")
except UnknownPanel:
    pass
except Exception as exc:
    failures.append("unknown panel: raised %r" % (exc,))

try:
    proof_sign("nowhere", ROW)
    failures.append("unknown sheet: no UnknownSheet raised")
except UnknownSheet:
    pass
except Exception as exc:
    failures.append("unknown sheet: raised %r" % (exc,))

try:
    proof_sign("atrium-north", {"campus": "Kelso"})
    failures.append("missing slot: no MissingSlot raised")
except MissingSlot:
    pass
except Exception as exc:
    failures.append("missing slot: raised %r" % (exc,))

original = catalog.stencil_source("dock-east")
catalog.file_sheet("dock-east", 'panel only width=10\n  line "bay {bay}"\n')
try:
    check("re-filed source", proof_sign("dock-east", {"bay": "9"}), "bay 9")
    check("re-filed source hides", proof_sign("dock-east", {"bay": "9"}, hide=("only",)), "")
finally:
    catalog.file_sheet("dock-east", original)
    prepared.forget("dock-east")

if failures:
    for line in failures:
        print(line)
    sys.exit(1)
print("gate ok")
'''

MEASURE = r'''
import sys

import signworks
import signworks.grammar as grammar
import signworks.proof as proof

real = grammar.parse_stencil
count = [0]


def counted(text):
    count[0] += 1
    return real(text)


grammar.parse_stencil = counted
for module in list(sys.modules.values()):
    if module is None:
        continue
    try:
        if getattr(module, "parse_stencil", None) is real:
            setattr(module, "parse_stencil", counted)
    except Exception:
        pass

CALLS = %d
for index in range(CALLS):
    row = {
        "campus": "Kelso",
        "level": str(index %% 9),
        "wing": "Maple",
        "room_range": "%%d-%%d" %% (index, index + 40),
        "code": "AN-%%d" %% index,
    }
    hide = ("foot",) if index %% 3 == 0 else ()
    proof.proof_sign("atrium-north", row, hide=hide)

print(count[0])
''' % WORKLOAD_CALLS


def run(script):
    env = dict(os.environ)
    env["PYTHONPATH"] = os.getcwd() + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run(
        [sys.executable, "-c", script],
        cwd=os.getcwd(),
        env=env,
        capture_output=True,
        text=True,
    )


def main():
    gate = run(GATE)
    if gate.returncode != 0:
        detail = (gate.stdout + gate.stderr).strip().splitlines()
        for line in detail[-12:]:
            print(line)
        print("FAIL(correctness)")
        return

    measured = run(MEASURE)
    if measured.returncode != 0:
        detail = (measured.stdout + measured.stderr).strip().splitlines()
        for line in detail[-12:]:
            print(line)
        print("FAIL(correctness)")
        return

    try:
        observed = int(measured.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        print("could not read the instrumented count")
        print("FAIL(correctness)")
        return

    print("workload: %d proof_sign calls on one sheet" % WORKLOAD_CALLS)
    print("parse_stencil invocations: %d (threshold <= %d)" % (observed, THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
