#!/usr/bin/env python3
import gc
import json
import math
import os
import statistics
import sys
import time
import traceback

import numpy as np
import shapely
from shapely.geometry import GeometryCollection, LineString, Point, Polygon

LOOPS = 200_000
REPEATS = 7
MAX_METHOD_TO_AREA_RATIO = 6.0


def publish_reward(value):
    log_dir = "/logs/verifier"
    if os.path.isdir("/logs") or os.path.isdir(log_dir):
        os.makedirs(log_dir, exist_ok=True)
        with open(os.path.join(log_dir, "reward.txt"), "w", encoding="utf-8") as stream:
            stream.write(f"{value}\n")


def assert_nan(value, label):
    if not math.isnan(float(value)):
        raise AssertionError(f"{label}: expected NaN, got {value!r}")


def check_correctness():
    origin = Point(0, 0)
    target = Point(3, 4)
    empty_geometries = [Point(), LineString(), Polygon(), GeometryCollection()]

    operations = [
        ("distance", shapely.distance),
        ("hausdorff_distance", shapely.hausdorff_distance),
    ]

    for method_name, function in operations:
        method = getattr(origin, method_name)

        scalar = method(target)
        if type(scalar) is not float:
            raise AssertionError(
                f"{method_name}: scalar method result must be float, got {type(scalar)!r}"
            )
        if scalar != 5.0 or float(function(origin, target)) != 5.0:
            raise AssertionError(f"{method_name}: non-empty point result changed")

        for empty in empty_geometries:
            assert_nan(method(empty), f"{method_name}(nonempty, empty)")
            assert_nan(function(origin, empty), f"{method_name} function(nonempty, empty)")
            assert_nan(function(empty, origin), f"{method_name} function(empty, nonempty)")
            assert_nan(getattr(empty, method_name)(origin), f"{method_name}(empty, nonempty)")

        assert_nan(method(None), f"{method_name}(None)")
        assert_nan(function(origin, None), f"{method_name} function(nonempty, None)")
        assert_nan(function(None, origin), f"{method_name} function(None, nonempty)")

        values = np.array([target, Point(), None], dtype=object)
        expected = np.array([5.0, np.nan, np.nan])
        method_result = method(values)
        function_result = function(origin, values)
        if not isinstance(method_result, np.ndarray) or method_result.shape != (3,):
            raise AssertionError(f"{method_name}: array-valued method behavior changed")
        if not isinstance(function_result, np.ndarray) or function_result.shape != (3,):
            raise AssertionError(f"{method_name}: array-valued function behavior changed")
        np.testing.assert_allclose(method_result, expected, equal_nan=True)
        np.testing.assert_allclose(function_result, expected, equal_nan=True)

        matrix = values.reshape(1, 3)
        matrix_result = method(matrix)
        if matrix_result.shape != (1, 3):
            raise AssertionError(f"{method_name}: ndarray shape was not preserved")

        left = np.array([[origin], [target]], dtype=object)
        right = np.array([[target, Point()]], dtype=object)
        broadcast = function(left, right)
        if broadcast.shape != (2, 2):
            raise AssertionError(f"{method_name}: broadcasting behavior changed")
        if not math.isnan(float(broadcast[0, 1])) or not math.isnan(float(broadcast[1, 1])):
            raise AssertionError(f"{method_name}: empty broadcast values must be NaN")


def elapsed_per_call(call, loops):
    start = time.perf_counter_ns()
    for _ in range(loops):
        call()
    return (time.perf_counter_ns() - start) / loops


def measure_performance():
    point = Point(0, 0)
    other = shapely.points(np.arange(1000), np.arange(1000))[0]
    calls = {
        "distance": lambda: point.distance(other),
        "hausdorff_distance": lambda: point.hausdorff_distance(other),
        "area": lambda: point.area,
        "top_level_distance": lambda: shapely.distance(point, other),
    }

    for call in calls.values():
        elapsed_per_call(call, 20_000)

    was_enabled = gc.isenabled()
    gc.disable()
    try:
        samples = {name: [] for name in calls}
        ratios = {"distance": [], "hausdorff_distance": []}
        for _ in range(REPEATS):
            area_ns = elapsed_per_call(calls["area"], LOOPS)
            distance_ns = elapsed_per_call(calls["distance"], LOOPS)
            hausdorff_ns = elapsed_per_call(calls["hausdorff_distance"], LOOPS)
            top_level_ns = elapsed_per_call(calls["top_level_distance"], LOOPS)
            samples["area"].append(area_ns)
            samples["distance"].append(distance_ns)
            samples["hausdorff_distance"].append(hausdorff_ns)
            samples["top_level_distance"].append(top_level_ns)
            ratios["distance"].append(distance_ns / area_ns)
            ratios["hausdorff_distance"].append(hausdorff_ns / area_ns)
    finally:
        if was_enabled:
            gc.enable()

    medians = {name: statistics.median(values) for name, values in samples.items()}
    distance_ratio = statistics.median(ratios["distance"])
    hausdorff_ratio = statistics.median(ratios["hausdorff_distance"])
    metric = {
        "loops_per_repeat": LOOPS,
        "repeats": REPEATS,
        "distance_ns": round(medians["distance"], 1),
        "hausdorff_distance_ns": round(medians["hausdorff_distance"], 1),
        "area_ns": round(medians["area"], 1),
        "top_level_distance_ns": round(medians["top_level_distance"], 1),
        "distance_to_area_ratio": round(distance_ratio, 3),
        "hausdorff_to_area_ratio": round(hausdorff_ratio, 3),
        "threshold": MAX_METHOD_TO_AREA_RATIO,
    }
    efficient = (
        distance_ratio <= MAX_METHOD_TO_AREA_RATIO
        and hausdorff_ratio <= MAX_METHOD_TO_AREA_RATIO
    )
    return metric, efficient


def main():
    try:
        check_correctness()
    except Exception:
        print("CORRECTNESS: FAIL")
        traceback.print_exc()
        print("VERDICT: FAIL(correctness)")
        publish_reward(0)
        return 1

    print("CORRECTNESS: PASS")
    try:
        metric, efficient = measure_performance()
    except Exception:
        print("PERFORMANCE: ERROR")
        traceback.print_exc()
        print("VERDICT: FAIL(verifier-error)")
        publish_reward(0)
        return 2

    print("METRIC: " + json.dumps(metric, sort_keys=True))
    if efficient:
        print("VERDICT: PASS(efficient)")
        publish_reward(1)
        return 0

    print("VERDICT: FAIL(regressed)")
    publish_reward(0)
    return 1


if __name__ == "__main__":
    sys.exit(main())
