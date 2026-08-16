#!/usr/bin/env python3
import base64
import gzip
import os
import re
import subprocess
from pathlib import Path

GO_TEST_GZIP_B64 = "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"
GO_TEST = gzip.decompress(base64.b64decode(GO_TEST_GZIP_B64)).decode("utf-8")
INNER_TIMEOUT_SECONDS = 240
VERDICTS = {"PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)"}


def locate_repo() -> Path:
    candidates = []
    if os.environ.get("REPO_DIR"):
        candidates.append(Path(os.environ["REPO_DIR"]))
    candidates.extend([Path.cwd(), Path("/workspace/cli")])
    for start in list(candidates):
        candidates.extend(start.parents)
    seen = set()
    for candidate in candidates:
        try:
            candidate = candidate.resolve()
        except OSError:
            continue
        if candidate in seen:
            continue
        seen.add(candidate)
        if (candidate / "go.mod").is_file() and (candidate / "pkg/cmd/project/item-list/item_list.go").is_file():
            return candidate
    raise FileNotFoundError("could not locate the cli repository (set REPO_DIR if needed)")


def compact_note(output: str) -> str:
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    text = " | ".join(lines[-10:]) if lines else "no diagnostic output"
    return text.replace("\n", " ")[:1200]


def evaluate():
    repo = locate_repo()
    injected = repo / "pkg/cmd/project/item-list/zz_harbor_oracle_test.go"
    previous = injected.read_bytes() if injected.exists() else None
    injected.write_text(GO_TEST)
    env = os.environ.copy()
    env.update({
        "GOTOOLCHAIN": "local",
        "GOPROXY": "off",
        "GOSUMDB": "off",
        "GH_HOST": "github.com",
        "GH_TOKEN": "oracle-token",
    })
    try:
        completed = subprocess.run(
            ["go", "test", "./pkg/cmd/project/item-list", "-run", "^TestHarborOracle$", "-count=1", "-v"],
            cwd=repo,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=INNER_TIMEOUT_SECONDS,
            check=False,
        )
    finally:
        if previous is None:
            injected.unlink(missing_ok=True)
        else:
            injected.write_bytes(previous)

    if completed.returncode != 0:
        return [f"note=functional gate failed: {compact_note(completed.stdout)}"], "FAIL(correctness)"

    matches = re.findall(
        r"^HARBOR_METRIC candidate=(\d+) threshold=(\d+) naive_control=(\d+) careful_control=(\d+)$",
        completed.stdout,
        flags=re.MULTILINE,
    )
    if len(matches) != 1:
        return ["note=counter instrumentation did not emit exactly one metric record"], "FAIL(correctness)"

    candidate, threshold, naive_control, careful_control = map(int, matches[0])
    if naive_control != 18:
        return [f"note=known-naive counter control registered {naive_control} posts, expected 18"], "FAIL(correctness)"
    if careful_control != 2 or careful_control > threshold:
        return [f"note=known-careful counter control registered {careful_control} posts at threshold {threshold}"], "FAIL(correctness)"
    if threshold != 3:
        return [f"note=unexpected oracle threshold {threshold}"], "FAIL(correctness)"

    ratio = naive_control / max(careful_control, 1)
    margin = naive_control / threshold
    details = [
        f"metric=graphql_posts candidate={candidate} threshold={threshold} naive_control={naive_control} careful_control={careful_control}",
        f"ratio={ratio:.1f}x margin_from_threshold={margin:.1f}x",
    ]
    if candidate <= threshold:
        return details, "PASS(efficient)"
    return details, "FAIL(regressed)"


def main() -> None:
    try:
        details, verdict = evaluate()
        if verdict not in VERDICTS:
            raise RuntimeError(f"non-canonical verdict: {verdict}")
    except subprocess.TimeoutExpired as error:
        details = [f"note=functional gate timed out after {error.timeout} seconds"]
        verdict = "FAIL(correctness)"
    except BaseException as error:
        details = [f"note=oracle error: {type(error).__name__}: {str(error)[:700]}"]
        verdict = "FAIL(correctness)"

    for detail in details:
        print(detail)
    print(verdict)


if __name__ == "__main__":
    main()
