"""Un-hide SlopCodeBench tests: make the functional tests visible+runnable to the
agent (restore the write->test->fix dev loop), WITHOUT touching the grading path.

- tests copied to /dev_tests (OUTSIDE /app, so erosion/scb-check on /app is unaffected)
- a run.sh lets the agent self-check: `bash /dev_tests/run.sh checkpoint_N`
- each checkpoint instruction gets a short note telling the agent tests exist
- our metrics (erosion/verbosity) are NEVER mentioned; still the same checkpoint tasks
- plain terminus-2, no Tempo — we only remove the test-hiding, don't nudge the agent
"""
import sys, shutil, re
from pathlib import Path

RUN_SH = r'''#!/bin/bash
# Self-check runner: run the functional tests for a checkpoint against /app.
# Usage: bash /dev_tests/run.sh checkpoint_N
set +e
CP="${1:?usage: run.sh checkpoint_N}"
N="${CP#checkpoint_}"
PRIOR=()
for i in $(seq 1 $((N-1))); do PRIOR+=("/dev_tests/test_checkpoint_$i.py"); done
cd /dev_tests
uv run --with pytest==9.0.3 --with pytest-timeout==2.4.0 --with pyyaml \
  -m pytest --timeout=10.0 --timeout-method=signal \
  "${PRIOR[@]}" "/dev_tests/test_checkpoint_$N.py" \
  --checkpoint "$CP" \
  --entrypoint "uv run --project /app code_search.py" \
  -rA
'''

NOTE = """

---
## Checking your work
The functional tests for this checkpoint are available in the container. Run them
to see pass/fail before moving on:

```
bash /dev_tests/run.sh {cp}
```

They cover this checkpoint plus all prior checkpoints (regressions). Iterate against
them as you would in normal development.
"""

def transform(task_dir: Path):
    tests = task_dir / "tests"
    env = task_dir / "environment"
    devtests = env / "dev_tests"
    # 1. copy test files into the docker build context (env/dev_tests)
    if devtests.exists():
        shutil.rmtree(devtests)
    shutil.copytree(tests, devtests, ignore=shutil.ignore_patterns("_ctrf_to_reward.py"))
    (devtests / "run.sh").write_text(RUN_SH)
    (devtests / "run.sh").chmod(0o755)
    # 2. Dockerfile: COPY dev_tests /dev_tests (idempotent)
    df = env / "Dockerfile"
    text = df.read_text()
    if "/dev_tests" not in text:
        text = text.rstrip() + "\n\nCOPY dev_tests /dev_tests\nRUN chmod -R a+rX /dev_tests\n"
        df.write_text(text)
    # 3. append self-check note to every checkpoint instruction
    for step in sorted((task_dir / "steps").glob("checkpoint_*")):
        cp = step.name
        inst = step / "instruction.md"
        t = inst.read_text()
        if "/dev_tests/run.sh" not in t:
            inst.write_text(t.rstrip() + NOTE.format(cp=cp))
    print(f"un-hid tests for {task_dir.name}: {len(list(devtests.glob('test_checkpoint_*.py')))} test files, "
          f"{len(list((task_dir/'steps').glob('checkpoint_*')))} checkpoints noted")

if __name__ == "__main__":
    for name in sys.argv[1:]:
        transform(Path("slopcodebench") / name)
