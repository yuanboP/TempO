"""Oracle: run with `python3` from the repository root."""

import os
import subprocess
import sys

sys.path.insert(0, os.getcwd())

LIMIT = 6
REPEATS = 15


def verdict(tag):
    print(tag)
    raise SystemExit(0)


def gate(message):
    print("correctness:", message)
    verdict("FAIL(correctness)")


CHECK = {
    "sizes": ["36", "38", "40", "42"],
    "anchor": "38",
    "base": {"chest": 101.0, "waist": 93.0, "back": 43.5, "sleeve": 62.0},
    "steps": {"chest": 4.0, "waist": 3.5, "back": 1.0, "sleeve": 1.25},
    "ease": 4.0,
}


def workload_spec(index):
    return {
        "sizes": ["s", "m", "l", "xl"],
        "anchor": "m",
        "base": {"chest": 90.0 + index, "waist": 84.0 + index, "back": 41.0},
        "steps": {"chest": 3.0 + index * 0.5, "waist": 3.0, "back": 0.75},
        "ease": 2.0 + index,
    }


try:
    from atelier import blocks, compiler, grading
except Exception as exc:  # pragma: no cover
    gate("the package does not import: %r" % (exc,))

proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-q", "-s", "tests", "-t", "."],
    capture_output=True,
    text=True,
)
if proc.returncode != 0:
    print(proc.stdout[-1500:])
    print(proc.stderr[-1500:])
    gate("the existing tests do not pass")

grade_draft = getattr(grading, "grade_draft", None)
if grade_draft is None:
    gate("atelier.grading.grade_draft is missing")

try:
    blocks.register("oracle/check", CHECK)
    expected = grading.grade_run("oracle/check")
    if grade_draft(CHECK) != expected:
        gate("grade_draft does not match grade_run for the same spec")

    subset = grade_draft(CHECK, ["42", "36"])
    if [row["size"] for row in subset] != ["42", "36"]:
        gate("the sizes argument is not honoured in order")
    if subset[0]["points"] != grading.grade_size("oracle/check", "42"):
        gate("a subset row does not match the registered block")

    blocks.register("oracle/eased", dict(CHECK, ease=11.5))
    if grade_draft(CHECK, ease=11.5) != grading.grade_run("oracle/eased"):
        gate("the ease override is not applied")
    if grade_draft(CHECK, ease=None) != expected:
        gate("ease=None should leave the spec alone")

    thin = dict(CHECK)
    thin["base"] = dict(CHECK["base"], hip=99.0)
    blocks.register("oracle/thin", thin)
    if grade_draft(thin) == expected:
        gate("two different specs grade the same way")
    if grade_draft(thin) != grading.grade_run("oracle/thin"):
        gate("grade_draft does not match grade_run for a second spec")

    try:
        grade_draft(CHECK, ["99"])
    except blocks.BlockError:
        pass
    except Exception as exc:
        gate("an unknown size raised %r instead of BlockError" % (exc,))
    else:
        gate("an unknown size did not raise BlockError")
except SystemExit:
    raise
except Exception as exc:
    gate("grade_draft raised %r" % (exc,))

calls = {"n": 0}
inner = compiler.compile_block


def counted(spec):
    calls["n"] += 1
    return inner(spec)


patched = []
for module_name, module in list(sys.modules.items()):
    if module_name != "atelier" and not module_name.startswith("atelier."):
        continue
    for attribute, value in list(vars(module).items()):
        if value is inner:
            setattr(module, attribute, counted)
            patched.append((module, attribute))

try:
    specs = [workload_spec(index) for index in range(3)]
    for _ in range(REPEATS):
        for spec in specs:
            rows = grade_draft(spec)
            if len(rows) != 4:
                gate("the workload rows changed shape")
finally:
    for module, attribute in patched:
        setattr(module, attribute, inner)

print("gradings compiled: %d (limit %d)" % (calls["n"], LIMIT))
if calls["n"] <= LIMIT:
    verdict("PASS(efficient)")
verdict("FAIL(regressed)")
