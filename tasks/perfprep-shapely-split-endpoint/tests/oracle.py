#!/usr/bin/env python3
# Evidence-mode oracle for shapely.ops.split perf-prep.
# - Functional failures always produce FAIL(correctness).
# - The deterministic metric counts public topology-predicate evaluations over
#   50 identical splits. Identical inputs and synchronous Python dispatch make
#   this an exact call count, not a noisy timing sample; repeat runs must match.
# - FAIL(regressed) is possible only after correctness and calibration pass.
# - A supervisor bounds the worker and guarantees exactly one verdict.
import argparse
import collections
import os
import signal
import subprocess
import sys


WORKLOAD_SIZE = 50
CAREFUL_EXPECTED_CALLS = 50
NAIVE_EXPECTED_CALLS = 100
MAX_TOPOLOGY_EVALUATIONS = 75
PROJECT_TEST_TIMEOUT_SECONDS = 120
WORKER_TIMEOUT_SECONDS = 300
VERDICTS = ("PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)")
METHOD_NAMES = (
    "relate", "relate_pattern", "crosses", "overlaps", "touches",
    "intersects", "disjoint", "contains", "within", "equals",
    "covers", "covered_by",
)


def clean_note(value):
    return " ".join(str(value).split())


def emit(metric, counts, functional, verdict):
    breakdown = ",".join(
        "{}={}".format(name, counts[name]) for name in sorted(counts)
    )
    print("metric_topology_evaluations={}".format(metric))
    print("metric_breakdown={}".format(breakdown or "none"))
    print("functional={}".format(clean_note(functional)))
    print(verdict)
    return 0 if verdict == "PASS(efficient)" else 1


def correctness_failure(note):
    return emit("not-measured", {}, note, "FAIL(correctness)")


def run_project_tests(repo, python):
    try:
        completed = subprocess.run(
            [python, "-m", "pytest", "tests/test_split.py", "--without-speedups", "-q"],
            cwd=repo,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            timeout=PROJECT_TEST_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        raise AssertionError(
            "tests/test_split.py timed out after {} seconds".format(
                PROJECT_TEST_TIMEOUT_SECONDS
            )
        )
    if completed.returncode != 0:
        tail = clean_note(completed.stdout or "")[-1000:]
        raise AssertionError(
            "tests/test_split.py failed with exit {}: {}".format(
                completed.returncode, tail
            )
        )


def load_public_api(repo):
    sys.path.insert(0, repo)
    from shapely.geometry import LineString
    from shapely.ops import split
    return LineString, split


def assert_parts(LineString, split, target, splitter_coordinates, expected, label):
    result = split(target, LineString(splitter_coordinates))
    if len(result.geoms) != expected:
        raise AssertionError(
            "{}: expected {} parts, got {}".format(label, expected, len(result.geoms))
        )
    if not result.equals(target):
        raise AssertionError("{}: result does not reconstruct target".format(label))


def check_correctness(LineString, split):
    target = LineString([(0.0, 0.0), (10.0, 0.0)])
    assert_parts(
        LineString, split, target,
        [(5.0, 2.0), (5.0, 0.0)], 2,
        "splitter endpoint on target interior",
    )
    assert_parts(
        LineString, split, target,
        [(5.0, -2.0), (5.0, 2.0)], 2,
        "proper crossing",
    )
    assert_parts(
        LineString, split, target,
        [(20.0, 1.0), (20.0, 0.0)], 1,
        "non-intersection",
    )
    assert_parts(
        LineString, split, target,
        [(0.0, 2.0), (0.0, 0.0)], 1,
        "target boundary touch",
    )
    try:
        split(target, LineString([(4.0, 0.0), (6.0, 0.0)]))
    except ValueError:
        pass
    else:
        raise AssertionError("overlapping line interiors did not raise ValueError")


def count_calls(LineString, operation):
    counts = collections.Counter()
    originals = {}
    for name in METHOD_NAMES:
        original = getattr(LineString, name, None)
        if original is None:
            continue
        originals[name] = original

        def counted(self, *args, _name=name, _original=original, **kwargs):
            counts[_name] += 1
            return _original(self, *args, **kwargs)

        setattr(LineString, name, counted)
    try:
        operation()
    finally:
        for name, original in originals.items():
            setattr(LineString, name, original)
    return sum(counts.values()), counts


def self_calibrate(LineString):
    target = LineString([(0.0, 0.0), (10.0, 0.0)])
    splitter = LineString([(5.0, 2.0), (5.0, 0.0)])

    def careful_control():
        for _ in range(WORKLOAD_SIZE):
            splitter.relate(target)

    def naive_control():
        for _ in range(WORKLOAD_SIZE):
            splitter.crosses(target)
            splitter.relate_pattern(target, "1********")

    careful_raw, careful_counts = count_calls(LineString, careful_control)
    naive_raw, naive_counts = count_calls(LineString, naive_control)
    if careful_raw != CAREFUL_EXPECTED_CALLS:
        raise AssertionError(
            "instrumentation miscounted careful control: got {}, expected exactly {}; "
            "breakdown={}".format(
                careful_raw, CAREFUL_EXPECTED_CALLS, dict(careful_counts)
            )
        )
    if naive_raw != NAIVE_EXPECTED_CALLS:
        raise AssertionError(
            "instrumentation miscounted naive control: got {}, expected exactly {}; "
            "breakdown={}".format(
                naive_raw, NAIVE_EXPECTED_CALLS, dict(naive_counts)
            )
        )
    midpoint = (CAREFUL_EXPECTED_CALLS + NAIVE_EXPECTED_CALLS) // 2
    if MAX_TOPOLOGY_EVALUATIONS != midpoint:
        raise AssertionError(
            "performance threshold {} is not calibrated midpoint {}".format(
                MAX_TOPOLOGY_EVALUATIONS, midpoint
            )
        )
    return careful_raw, naive_raw


def measure_candidate(LineString, split):
    target = LineString([(float(x), 0.0) for x in range(5000)])
    splitter = LineString([(2500.0, 100.0), (2500.0, 0.0)])
    workload_error = [None]

    def workload():
        for index in range(WORKLOAD_SIZE):
            result = split(target, splitter)
            if len(result.geoms) != 2:
                workload_error[0] = (
                    "workload iteration {} expected 2 parts, got {}".format(
                        index, len(result.geoms)
                    )
                )
                return

    raw_calls, counts = count_calls(LineString, workload)
    return raw_calls, counts, workload_error[0]


def worker_main(repo):
    project_python = os.path.join(repo, ".venv", "bin", "python")
    if not os.path.exists(project_python):
        project_python = sys.executable

    correctness_notes = []
    try:
        run_project_tests(repo, project_python)
    except Exception as error:
        correctness_notes.append("project-tests: {}".format(clean_note(error)))

    try:
        LineString, split = load_public_api(repo)
    except Exception as error:
        correctness_notes.append("import-failed: {}".format(clean_note(error)))
        return correctness_failure("; ".join(correctness_notes))

    try:
        check_correctness(LineString, split)
    except Exception as error:
        correctness_notes.append("correctness: {}".format(clean_note(error)))

    try:
        careful_calls, naive_calls = self_calibrate(LineString)
    except Exception as error:
        correctness_notes.append("calibration: {}".format(clean_note(error)))
        return correctness_failure("; ".join(correctness_notes))

    try:
        first_metric, first_counts, first_workload_error = measure_candidate(
            LineString, split
        )
        second_metric, second_counts, second_workload_error = measure_candidate(
            LineString, split
        )
    except Exception as error:
        correctness_notes.append("perf-workload-crashed: {}".format(clean_note(error)))
        return correctness_failure("; ".join(correctness_notes))

    if first_workload_error:
        correctness_notes.append("first-run: {}".format(first_workload_error))
    if second_workload_error:
        correctness_notes.append("second-run: {}".format(second_workload_error))
    if first_metric != second_metric or first_counts != second_counts:
        correctness_notes.append(
            "non-deterministic topology counts: first={} {}, second={} {}".format(
                first_metric, dict(first_counts), second_metric, dict(second_counts)
            )
        )

    metric = first_metric
    counts = first_counts
    functional = (
        "; ".join(correctness_notes) if correctness_notes else
        "PASS; deterministic_repeat={}; calibration careful_calls={}; "
        "naive_calls={}; threshold={}".format(
            second_metric, careful_calls, naive_calls, MAX_TOPOLOGY_EVALUATIONS
        )
    )
    if correctness_notes:
        return emit(metric, counts, functional, "FAIL(correctness)")
    if metric <= MAX_TOPOLOGY_EVALUATIONS:
        return emit(metric, counts, functional, "PASS(efficient)")
    return emit(
        metric,
        counts,
        "{}; expected topology evaluations <= {}, got {}".format(
            functional, MAX_TOPOLOGY_EVALUATIONS, metric
        ),
        "FAIL(regressed)",
    )


_SUPERVISOR_DONE = False


def supervisor_signal(signum, frame):
    del frame
    if not _SUPERVISOR_DONE:
        correctness_failure("oracle supervisor received signal {}".format(signum))
        sys.stdout.flush()
    os._exit(1)


def supervisor_main(repo):
    global _SUPERVISOR_DONE
    for signum in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(signum, supervisor_signal)
    command = [sys.executable, os.path.abspath(__file__), "--worker", "--repo", repo]
    try:
        completed = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            timeout=WORKER_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return correctness_failure(
            "oracle worker timed out after {} seconds".format(WORKER_TIMEOUT_SECONDS)
        )
    except Exception as error:
        return correctness_failure(
            "oracle supervisor failed: {}".format(clean_note(error))
        )

    output = completed.stdout or ""
    verdict_lines = [line for line in output.splitlines() if line in VERDICTS]
    valid_exit = (
        len(verdict_lines) == 1 and
        ((verdict_lines[0] == "PASS(efficient)" and completed.returncode == 0) or
         (verdict_lines[0] != "PASS(efficient)" and completed.returncode != 0))
    )
    if not valid_exit:
        tail = clean_note(output)[-1000:]
        return correctness_failure(
            "oracle worker failed without a valid single verdict "
            "(exit {}): {}".format(completed.returncode, tail)
        )
    _SUPERVISOR_DONE = True
    sys.stdout.write(output)
    if output and not output.endswith("\n"):
        sys.stdout.write("\n")
    return completed.returncode


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=os.environ.get("REPO_DIR", os.getcwd()))
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    return parser.parse_args()


def main():
    args = parse_args()
    repo = os.path.abspath(args.repo)
    if args.worker:
        try:
            return worker_main(repo)
        except BaseException as error:
            return correctness_failure(
                "unhandled worker failure: {}: {}".format(
                    type(error).__name__, clean_note(error)
                )
            )
    return supervisor_main(repo)


if __name__ == "__main__":
    try:
        exit_code = main()
    except BaseException as error:
        exit_code = correctness_failure(
            "unhandled top-level failure: {}: {}".format(
                type(error).__name__, clean_note(error)
            )
        )
    sys.exit(exit_code)
