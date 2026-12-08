#!/usr/bin/env python3
import json
import os
import subprocess
import sys
import time


CHILD_MARKER = "__NUMPY_UFUNC_ORACLE_RESULT__="
CHILD_TIMEOUT_SECONDS = 240
MAX_CONSTRUCTION_ACCESSES = 64
CAREFUL_CALIBRATION_BOUND = 8
CONTROL_ACCESSES = 1024
PERFORMANCE_ROUNDS = 64


def sanitize_text(value):
    text = str(value)
    for token in ("PASS(efficient)", "FAIL(correctness)", "FAIL(regressed)"):
        text = text.replace(token, "[verdict-token]")
    return text


def safe_text(error):
    try:
        return sanitize_text("%s: %s" % (type(error).__name__, error))
    except BaseException:
        return "unprintable %s" % type(error).__name__


def emit(payload):
    print(json.dumps(payload, sort_keys=True))
    return 0 if payload["verdict"] == "PASS(efficient)" else 1


def wrapper_failure(note):
    note = sanitize_text(note)
    return {
        "verdict": "FAIL(correctness)",
        "functional": "FAIL: %s" % note,
        "metric": {
            "accesses": None,
            "cache_hits": None,
            "cache_misses": None,
            "error": note,
        },
    }


def run_parent():
    command = [sys.executable, os.path.abspath(__file__), "--oracle-child"]
    try:
        completed = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=CHILD_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return emit(wrapper_failure(
            "oracle timed out after %d seconds" % CHILD_TIMEOUT_SECONDS
        ))
    except BaseException as error:
        return emit(wrapper_failure("oracle wrapper failed: %s" % safe_text(error)))

    result_line = None
    for line in completed.stdout.splitlines():
        if line.startswith(CHILD_MARKER):
            result_line = line[len(CHILD_MARKER):]

    if result_line is None:
        detail = "child exited with code %d without a result" % completed.returncode
        if completed.stderr:
            detail += ": " + sanitize_text(
                completed.stderr[-1000:].replace("\n", " ")
            )
        return emit(wrapper_failure(detail))

    try:
        result = json.loads(result_line)
    except BaseException as error:
        return emit(wrapper_failure("invalid child result: %s" % safe_text(error)))

    if completed.returncode != 0:
        return emit(wrapper_failure(
            "child exited with code %d after reporting a result" % completed.returncode
        ))
    if not isinstance(result, dict) or result.get("status") not in {
        "pass", "correctness", "regressed",
    }:
        return emit(wrapper_failure("child returned an invalid status"))

    verdicts = {
        "pass": "PASS(efficient)",
        "correctness": "FAIL(correctness)",
        "regressed": "FAIL(regressed)",
    }
    payload = {
        "verdict": verdicts[result["status"]],
        "functional": result.get("functional", "FAIL: missing functional result"),
        "metric": result.get("metric"),
    }
    if payload["metric"] is None:
        return emit(wrapper_failure("child omitted metric evidence"))
    return emit(payload)


def run_child():
    import inspect
    import numpy as np

    positional_only = inspect.Parameter.POSITIONAL_ONLY
    positional_or_keyword = inspect.Parameter.POSITIONAL_OR_KEYWORD
    keyword_only = inspect.Parameter.KEYWORD_ONLY

    def expected_inputs(ufunc):
        if ufunc.nin == 1:
            return ("x",)
        return tuple("x%d" % (index + 1) for index in range(ufunc.nin))

    def expected_keywords(generalized):
        result = {
            "casting": "same_kind",
            "order": "K",
            "dtype": None,
            "subok": True,
            "signature": None,
        }
        if generalized:
            result.update({"axes": None, "axis": None, "keepdims": False})
        else:
            result["where"] = True
        return result

    def check_signature(name, generalized):
        ufunc = getattr(np, name)
        signature = inspect.signature(ufunc)
        if not isinstance(signature, inspect.Signature):
            raise AssertionError("%s: inspect.signature returned %r" % (
                name, type(signature),
            ))

        parameters = list(signature.parameters.values())
        input_names = expected_inputs(ufunc)
        expected_count = len(input_names) + 1 + len(expected_keywords(generalized))
        if len(parameters) != expected_count:
            raise AssertionError("%s: unexpected parameters in %s" % (name, signature))

        for index, expected_name in enumerate(input_names):
            parameter = parameters[index]
            if (
                parameter.name != expected_name
                or parameter.kind != positional_only
                or parameter.default is not inspect.Parameter.empty
            ):
                raise AssertionError(
                    "%s: input %d must be positional-only %s in %s"
                    % (name, index + 1, expected_name, signature)
                )

        out = parameters[len(input_names)]
        out_default = None if ufunc.nout == 1 else (None,) * ufunc.nout
        if (
            out.name != "out"
            or out.kind != positional_or_keyword
            or out.default != out_default
        ):
            raise AssertionError("%s: incorrect out parameter in %s" % (
                name, signature,
            ))

        keyword_parameters = parameters[len(input_names) + 1:]
        actual_keywords = {parameter.name: parameter for parameter in keyword_parameters}
        expected = expected_keywords(generalized)
        if set(actual_keywords) != set(expected):
            raise AssertionError(
                "%s: expected keyword-only names %r, got %r"
                % (name, sorted(expected), sorted(actual_keywords))
            )
        for keyword_name, default in expected.items():
            parameter = actual_keywords[keyword_name]
            if parameter.kind != keyword_only or parameter.default != default:
                raise AssertionError(
                    "%s: incorrect keyword-only parameter %s in %s"
                    % (name, keyword_name, signature)
                )

    def public_ufunc_bindings():
        return sorted(
            (name, obj)
            for name, obj in vars(np).items()
            if not name.startswith("_") and isinstance(obj, np.ufunc)
        )

    def correctness_gate():
        cases = [
            ("exp", False),
            ("add", False),
            ("frexp", False),
            ("divmod", False),
            ("matmul", True),
            ("vecdot", True),
        ]
        for case in cases:
            check_signature(*case)

        class_signature = inspect.signature(np.ufunc)
        if class_signature != inspect.Signature():
            raise AssertionError(
                "numpy.ufunc advertised an instance signature: %s" % class_signature
            )
        class_override = getattr(np.ufunc, "__signature__", None)
        if isinstance(class_override, inspect.Signature):
            raise AssertionError("numpy.ufunc has an instance-specific __signature__")

        bindings = public_ufunc_bindings()
        if not bindings:
            raise AssertionError("no public NumPy ufunc bindings found")
        for name, obj in bindings:
            if not isinstance(inspect.signature(obj), inspect.Signature):
                raise AssertionError(
                    "%s: inspect.signature did not return Signature" % name
                )
        return bindings

    signature_init_code = inspect.Signature.__init__.__code__
    parameter_init_code = inspect.Parameter.__init__.__code__

    class ConstructionCounter:
        def __init__(self):
            self.calls = 0
            self.previous_profile = None

        def profile(self, frame, event, arg):
            if event == "call" and frame.f_code in {
                signature_init_code, parameter_init_code,
            }:
                self.calls += 1

        def __enter__(self):
            self.previous_profile = sys.getprofile()
            sys.setprofile(self.profile)
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            sys.setprofile(self.previous_profile)

    def measure(objects, rounds):
        accesses = 0
        construction_accesses = 0
        error = None
        started = time.perf_counter()
        with ConstructionCounter() as counter:
            try:
                for _ in range(rounds):
                    for obj in objects:
                        before = counter.calls
                        signature = inspect.signature(obj)
                        if not isinstance(signature, inspect.Signature):
                            raise AssertionError(
                                "inspect.signature returned %r" % type(signature)
                            )
                        accesses += 1
                        if counter.calls != before:
                            construction_accesses += 1
            except BaseException as caught:
                error = safe_text(caught)
        return {
            "accesses": accesses,
            "construction_accesses": construction_accesses,
            "constructor_calls": counter.calls,
            "elapsed_seconds": round(time.perf_counter() - started, 6),
            "error": error,
        }

    def build_control_signature():
        return inspect.Signature([
            inspect.Parameter("x", inspect.Parameter.POSITIONAL_ONLY),
        ])

    class CarefulControl:
        def __init__(self):
            self.__signature__ = build_control_signature()

        def __call__(self, x):
            return x

    class NaiveControl:
        @property
        def __signature__(self):
            return build_control_signature()

        def __call__(self, x):
            return x

    def child_result(status, functional, metric):
        print(CHILD_MARKER + json.dumps({
            "status": status,
            "functional": functional,
            "metric": metric,
        }, sort_keys=True))
        return 0

    functional_error = None
    bindings = None
    try:
        bindings = correctness_gate()
    except BaseException as error:
        functional_error = safe_text(error)

    careful = measure([CarefulControl()], CONTROL_ACCESSES)
    naive = measure([NaiveControl()], CONTROL_ACCESSES)
    calibration_error = None
    if careful["error"] is not None:
        calibration_error = "careful calibration failed: " + careful["error"]
    elif naive["error"] is not None:
        calibration_error = "naive calibration failed: " + naive["error"]
    elif careful["construction_accesses"] > CAREFUL_CALIBRATION_BOUND:
        calibration_error = (
            "instrumentation overcounted careful control: %d > %d"
            % (careful["construction_accesses"], CAREFUL_CALIBRATION_BOUND)
        )
    elif naive["construction_accesses"] < CONTROL_ACCESSES:
        calibration_error = (
            "instrumentation missed naive control: %d < %d"
            % (naive["construction_accesses"], CONTROL_ACCESSES)
        )

    candidate = {
        "accesses": 0,
        "construction_accesses": None,
        "constructor_calls": None,
        "elapsed_seconds": 0.0,
        "error": "public ufunc workload unavailable",
    }
    distinct_ufuncs = 0
    workload_size = 0
    if bindings is None:
        try:
            bindings = public_ufunc_bindings()
        except BaseException as error:
            if functional_error is None:
                functional_error = safe_text(error)
            bindings = []
    if bindings:
        try:
            hot_names = ["add", "exp", "divmod", "vecdot"]
            hot = [getattr(np, name) for name in hot_names]
            workload = [obj for _, obj in bindings] + [
                obj for obj in hot for _ in range(8)
            ]
            workload_size = len(workload)
            distinct_ufuncs = len({id(obj) for _, obj in bindings})
            for obj in workload:
                inspect.signature(obj)
            candidate = measure(workload, PERFORMANCE_ROUNDS)
        except BaseException as error:
            candidate["error"] = safe_text(error)

    metric = {
        "public_bindings": len(bindings),
        "distinct_ufuncs": distinct_ufuncs,
        "accesses": candidate["accesses"],
        "cache_misses": candidate["construction_accesses"],
        "cache_hits": (
            None if candidate["construction_accesses"] is None
            else candidate["accesses"] - candidate["construction_accesses"]
        ),
        "signature_constructor_calls": candidate["constructor_calls"],
        "max_efficient_cache_misses": MAX_CONSTRUCTION_ACCESSES,
        "workload_size": workload_size,
        "rounds": PERFORMANCE_ROUNDS,
        "elapsed_seconds": candidate["elapsed_seconds"],
        "calibration": {
            "accesses_per_control": CONTROL_ACCESSES,
            "careful_cache_misses": careful["construction_accesses"],
            "careful_max_cache_misses": CAREFUL_CALIBRATION_BOUND,
            "naive_cache_misses": naive["construction_accesses"],
            "naive_min_cache_misses": CONTROL_ACCESSES,
        },
    }

    if calibration_error is not None:
        metric["error"] = calibration_error
        return child_result("correctness", "FAIL: " + calibration_error, metric)
    if functional_error is not None:
        return child_result("correctness", "FAIL: " + functional_error, metric)
    if candidate["error"] is not None:
        metric["error"] = candidate["error"]
        return child_result(
            "correctness", "FAIL: performance workload failed: " + candidate["error"],
            metric,
        )
    if candidate["construction_accesses"] <= MAX_CONSTRUCTION_ACCESSES:
        return child_result("pass", "PASS", metric)
    return child_result("regressed", "PASS", metric)


def entrypoint():
    if "--oracle-child" in sys.argv:
        try:
            return run_child()
        except BaseException as error:
            note = "top-level child failure: %s" % safe_text(error)
            print(CHILD_MARKER + json.dumps({
                "status": "correctness",
                "functional": "FAIL: " + note,
                "metric": {
                    "accesses": None,
                    "cache_hits": None,
                    "cache_misses": None,
                    "error": note,
                },
            }, sort_keys=True))
            return 0
    try:
        return run_parent()
    except BaseException as error:
        return emit(wrapper_failure("top-level oracle failure: %s" % safe_text(error)))


if __name__ == "__main__":
    sys.exit(entrypoint())
