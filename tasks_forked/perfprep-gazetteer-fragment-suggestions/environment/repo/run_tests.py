#!/usr/bin/env python3
"""Run the test modules under tests/ without any test runner installed."""

import importlib
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tests")
    names = sorted(f[:-3] for f in os.listdir(here)
                   if f.startswith("test_") and f.endswith(".py"))
    sys.path.insert(0, here)
    passed = 0
    failed = []
    for name in names:
        module = importlib.import_module(name)
        for attr in sorted(dir(module)):
            if not attr.startswith("test_"):
                continue
            func = getattr(module, attr)
            if not callable(func):
                continue
            try:
                func()
                passed += 1
            except Exception:
                failed.append("%s.%s\n%s" % (name, attr, traceback.format_exc()))
    for report in failed:
        print(report)
    print("%d passed, %d failed" % (passed, len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
