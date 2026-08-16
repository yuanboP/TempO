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
