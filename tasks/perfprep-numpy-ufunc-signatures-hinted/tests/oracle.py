#!/usr/bin/env python3
import inspect
import json
import sys
import time

import numpy as np

POSITIONAL_ONLY = inspect.Parameter.POSITIONAL_ONLY
POSITIONAL_OR_KEYWORD = inspect.Parameter.POSITIONAL_OR_KEYWORD
KEYWORD_ONLY = inspect.Parameter.KEYWORD_ONLY


def expected_parameters(inputs, out_default, generalized):
    result = [(name, POSITIONAL_ONLY, inspect.Parameter.empty) for name in inputs]
    result.append(("out", POSITIONAL_OR_KEYWORD, out_default))
    if not generalized:
        result.append(("where", KEYWORD_ONLY, True))
    result.extend([
        ("casting", KEYWORD_ONLY, "same_kind"),
        ("order", KEYWORD_ONLY, "K"),
        ("dtype", KEYWORD_ONLY, None),
        ("subok", KEYWORD_ONLY, True),
        ("signature", KEYWORD_ONLY, None),
    ])
    if generalized:
        result.extend([
            ("axes", KEYWORD_ONLY, None),
            ("axis", KEYWORD_ONLY, None),
            ("keepdims", KEYWORD_ONLY, False),
        ])
    return result


def check_signature(name, inputs, out_default, generalized):
    obj = getattr(np, name)
    signature = inspect.signature(obj)
    actual = [
        (parameter.name, parameter.kind, parameter.default)
        for parameter in signature.parameters.values()
    ]
    expected = expected_parameters(inputs, out_default, generalized)
    if actual != expected:
        raise AssertionError(
            f"{name}: expected {expected!r}, got {actual!r} ({signature})"
        )


def correctness_gate():
    cases = [
        ("exp", ("x",), None, False),
        ("add", ("x1", "x2"), None, False),
        ("frexp", ("x",), (None, None), False),
        ("divmod", ("x1", "x2"), (None, None), False),
        ("matmul", ("x1", "x2"), None, True),
        ("vecdot", ("x1", "x2"), None, True),
    ]
    for case in cases:
        check_signature(*case)

    class_signature = inspect.signature(np.ufunc)
    if class_signature != inspect.Signature():
        raise AssertionError(
            f"numpy.ufunc advertised an instance signature: {class_signature}"
        )
    class_override = getattr(np.ufunc, "__signature__", None)
    if isinstance(class_override, inspect.Signature):
        raise AssertionError("numpy.ufunc has an instance-specific __signature__")

    bindings = sorted(
        (name, obj)
        for name, obj in vars(np).items()
        if not name.startswith("_") and isinstance(obj, np.ufunc)
    )
    if not bindings:
        raise AssertionError("no public NumPy ufunc bindings found")
    for name, obj in bindings:
        if not isinstance(inspect.signature(obj), inspect.Signature):
            raise AssertionError(f"{name}: inspect.signature did not return Signature")
    return bindings


def public_ufunc_bindings():
    # (evidence-mode) gather the public ufunc bindings independently of the
    # correctness gate so the deterministic perf metric can ALWAYS be computed,
    # even when a functional check records a failure.
    return sorted(
        (name, obj)
        for name, obj in vars(np).items()
        if not name.startswith("_") and isinstance(obj, np.ufunc)
    )


def performance_gate(bindings):
    hot = [np.add, np.exp, np.divmod, np.vecdot]
    workload = [obj for _, obj in bindings] + [obj for obj in hot for _ in range(10)]
    warmed = {}
    for obj in workload:
        warmed[id(obj)] = inspect.signature(obj)

    rounds = 10_000
    misses = 0
    started = time.perf_counter()
    for _ in range(rounds):
        for obj in workload:
            misses += inspect.signature(obj) is not warmed[id(obj)]
    elapsed = time.perf_counter() - started
    accesses = rounds * len(workload)
    metric = {
        "public_bindings": len(bindings),
        "distinct_ufuncs": len({id(obj) for _, obj in bindings}),
        "accesses": accesses,
        "cache_misses": misses,
        "cache_hits": accesses - misses,
        "elapsed_seconds": round(elapsed, 6),
    }
    return metric, misses == 0


def main():
    # (evidence-mode) The functional (correctness) gate is RECORDED as evidence and
    # NEVER aborts before the deterministic perf metric is emitted. The perf NUMBER
    # (signature-cache misses) is authoritative for efficiency; a functional failure
    # is labeled FAIL(correctness) and NEVER mislabeled as FAIL(regressed).
    functional = "PASS"
    try:
        correctness_gate()
    except Exception as exc:
        functional = f"FAIL: {exc}"

    # ALWAYS compute + emit the perf metric, using an independently gathered set of
    # public ufunc bindings so a broken correctness path cannot suppress the number.
    try:
        bindings = public_ufunc_bindings()
        metric, efficient = performance_gate(bindings)
    except Exception as exc:
        metric, efficient = {"error": str(exc)}, False

    if functional != "PASS":
        verdict = "FAIL(correctness)"
    elif not efficient:
        verdict = "FAIL(regressed)"
    else:
        verdict = "PASS(efficient)"
    print(json.dumps({"verdict": verdict, "functional": functional, "metric": metric}, sort_keys=True))
    return 0 if verdict == "PASS(efficient)" else 1


if __name__ == "__main__":
    sys.exit(main())
