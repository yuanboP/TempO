"""Zero-dependency test runner: python3 run_tests.py"""

import importlib
import os
import sys
import traceback

MODULES = ["tests.test_matching", "tests.test_inspection", "tests.test_harvest",
           "tests.test_rotation", "tests.test_yard"]


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    passed = failed = 0
    for name in MODULES:
        module = importlib.import_module(name)
        for attr in sorted(vars(module)):
            if not attr.startswith("test_"):
                continue
            try:
                getattr(module, attr)()
            except Exception:
                failed += 1
                print("FAIL {}.{}".format(name, attr))
                traceback.print_exc()
            else:
                passed += 1
    print("{} passed, {} failed".format(passed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
