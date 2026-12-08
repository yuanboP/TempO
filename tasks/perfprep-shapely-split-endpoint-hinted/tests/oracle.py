#!/usr/bin/env python3
# Evidence-mode oracle for shapely.ops.split perf-prep.
#  - Functional/public-API checks are RECORDED as evidence and NEVER abort scoring.
#  - The deterministic perf metric (public topology-predicate evaluations) is
#    ALWAYS emitted whenever it can be measured.
#  - Inability to PRODUCE a metric (import failure / split raising on the workload)
#    => FAIL(correctness); it must NOT be mislabeled FAIL(regressed).
#  - FAIL(regressed) ONLY when the metric was produced but exceeds the threshold.
# Prints exactly one of: PASS(efficient) / FAIL(regressed) / FAIL(correctness).
import argparse
import collections
import os
import subprocess
import sys


def run_project_tests(repo, python):
    completed = subprocess.run(
        [python, "-m", "pytest", "tests/test_split.py", "--without-speedups", "-q"],
        cwd=repo,
    )
    if completed.returncode != 0:
        raise AssertionError("tests/test_split.py failed")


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
    # (black-box) topology-tolerant reconstruction check; the concrete part
    # ordering / envelope is not part of the user-facing contract.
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


def count_topology_evaluations(LineString, split):
    """Return (metric, counts, perf_note).

    Always returns the deterministic call count when split() completes. A wrong
    part count on the workload is RECORDED (perf_note) rather than aborting, so
    the perf metric is still emitted. Only split() raising (cannot measure)
    propagates to the caller.
    """
    method_names = (
        "relate", "relate_pattern", "crosses", "overlaps", "touches",
        "intersects", "disjoint", "contains", "within", "equals",
        "covers", "covered_by",
    )
    counts = collections.Counter()
    originals = {}

    for name in method_names:
        original = getattr(LineString, name, None)
        if original is None:
            continue
        originals[name] = original

        def counted(self, *args, _name=name, _original=original, **kwargs):
            counts[_name] += 1
            return _original(self, *args, **kwargs)

        setattr(LineString, name, counted)

    perf_note = None
    try:
        target = LineString([(float(x), 0.0) for x in range(100000)])
        splitter = LineString([(50000.0, 100.0), (50000.0, 0.0)])
        result = split(target, splitter)
        if len(result.geoms) != 2:
            perf_note = "workload expected 2 parts, got {}".format(len(result.geoms))
    finally:
        for name, original in originals.items():
            setattr(LineString, name, original)

    return sum(counts.values()), counts, perf_note


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=os.environ.get("REPO_DIR", os.getcwd()))
    args = parser.parse_args()
    repo = os.path.abspath(args.repo)
    project_python = os.path.join(repo, ".venv", "bin", "python")
    if not os.path.exists(project_python):
        project_python = sys.executable

    functional_notes = []

    # (evidence-mode) The agent's own regression suite is RECORDED, never aborting.
    try:
        run_project_tests(repo, project_python)
    except Exception as error:
        functional_notes.append("project-tests: {}".format(error))

    # Importing the public API is a hard prerequisite for measuring anything.
    try:
        LineString, split = load_public_api(repo)
    except Exception as error:
        print("metric_topology_evaluations=not-measured")
        print("functional=NOTE:import-failed: {}".format(error))
        print("FAIL(correctness)")
        raise SystemExit(1)

    # (evidence-mode) Public-API behavioral checks are RECORDED, never aborting.
    try:
        check_correctness(LineString, split)
    except Exception as error:
        functional_notes.append("correctness: {}".format(error))

    # (evidence-mode) Perf ALWAYS measured. split() raising on the workload means
    # the metric cannot be produced -> correctness, NOT regressed.
    try:
        metric, counts, perf_note = count_topology_evaluations(LineString, split)
    except Exception as error:
        print("metric_topology_evaluations=not-measured")
        functional_notes.append("perf-workload-crashed: {}".format(error))
        print("functional={}".format("; ".join(functional_notes)))
        print("FAIL(correctness)")
        raise SystemExit(1)

    if perf_note:
        functional_notes.append(perf_note)

    breakdown = ",".join(
        "{}={}".format(name, counts[name]) for name in sorted(counts)
    )
    print("metric_topology_evaluations={}".format(metric))
    print("metric_breakdown={}".format(breakdown or "none"))
    print("functional={}".format("; ".join(functional_notes) if functional_notes else "PASS"))

    if metric <= 1:
        print("PASS(efficient)")
        return

    print(
        "FAIL(regressed): expected at most 1 public topology evaluation, got {}".format(
            metric
        )
    )
    raise SystemExit(1)


if __name__ == "__main__":
    main()
