#!/usr/bin/env python3
import os
import re
import shutil
import subprocess
from pathlib import Path

TESTS = Path(__file__).resolve().parent
REPO = Path(os.environ.get("HARBOR_REPO", "/workspace/arrow-rs"))
if not REPO.is_dir():
    REPO = TESTS.parent / "arrow-rs"
SOURCE = TESTS / "harbor_delta_oracle.rs"
TARGET = REPO / "arrow-ipc" / "tests" / "harbor_delta_oracle.rs"


def verdict(value: str, note: str | None = None) -> None:
    if note:
        print(f"note={note}")
    print(value)


def main() -> None:
    try:
        if not REPO.is_dir():
            verdict("FAIL(correctness)", "repository missing")
            return
        TARGET.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SOURCE, TARGET)
        completed = subprocess.run(
            ["cargo", "test", "--offline", "-p", "arrow-ipc", "--test", "harbor_delta_oracle", "--", "--nocapture"],
            cwd=REPO,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=840,
            check=False,
        )
        output = completed.stdout
        correctness = re.findall(r"HARBOR_CORRECTNESS_ERROR=([^\n]+)", output)
        metrics = re.findall(r"HARBOR_METRIC resend_bytes=(\d+) delta_bytes=(\d+) required_ratio=(\d+)", output)
        efficient = output.count("HARBOR_EFFICIENT")
        regressed = output.count("HARBOR_REGRESSED")

        if completed.returncode != 0:
            tail = " | ".join(output.splitlines()[-8:])
            verdict("FAIL(correctness)", f"build or test failed: {tail}")
        elif correctness:
            verdict("FAIL(correctness)", correctness[-1])
        elif len(metrics) != 1 or efficient + regressed != 1:
            verdict("FAIL(correctness)", "oracle markers missing or ambiguous")
        else:
            resend, delta, required = map(int, metrics[0])
            print(f"metric=resend_bytes:{resend},delta_bytes:{delta},required_ratio:{required}")
            verdict("PASS(efficient)" if efficient == 1 else "FAIL(regressed)")
    except subprocess.TimeoutExpired:
        verdict("FAIL(correctness)", "oracle cargo test timed out")
    except Exception as error:
        verdict("FAIL(correctness)", f"verifier error: {type(error).__name__}: {error}")
    finally:
        try:
            TARGET.unlink(missing_ok=True)
        except Exception:
            pass


if __name__ == "__main__":
    main()
