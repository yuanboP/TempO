#!/usr/bin/env python3
import runpy
import sys
from pathlib import Path
sys.argv = [str(Path(__file__).with_name("reference_careful.py")), "--naive"]
runpy.run_path(sys.argv[0], run_name="__main__")
