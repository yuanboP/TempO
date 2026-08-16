"""Materialize the 22 post-cutoff control verdicts from their raw jobs."""

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
JOBS = {
    "GPT-5.6 Luna max": Path("/Volumes/SSD/tempo-jobs/luna-max-ctrl26"),
    "GPT-5.5 medium": Path("/Volumes/SSD/tempo-jobs/gpt55-med-ctrl26"),
}
TASKS = {
    "celery-chord-chain": "perfprep-celery-chord-chain-c26",
    "cement-lazydeps": "perfprep-cement-lazydeps-c26",
    "cement-logfile": "perfprep-cement-logfile-c26",
    "ibis-databricks-volume": "perfprep-ibis-databricks-volume-c26",
    "lodash-template": "perfprep-lodash-template-c26",
    "okhttp-header-limits": "perfprep-okhttp-header-limits-c26",
    "pixijs": "perfprep-pixijs",
    "redis-sdiffcard": "perfprep-redis-sdiffcard-c26",
    "shapely-empty-distance": "perfprep-shapely-empty-distance-c26",
    "svelte-boundary": "perfprep-svelte-boundary-c26",
    "vue-interop-slots": "perfprep-vue-interop-slots-c26",
}
VERDICT = re.compile(r"PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)")


def main() -> None:
    rows = []
    for model, root in JOBS.items():
        if not root.is_dir():
            raise SystemExit(f"missing control job: {root}")
        found = {}
        for trial in root.glob("perfprep-*__*"):
            raw_name = trial.name.rsplit("__", 1)[0].removeprefix("perfprep-")
            task = next((canonical for prefix, canonical in TASKS.items()
                         if raw_name.startswith(prefix)), None)
            if task is None:
                continue
            matches = VERDICT.findall(
                (trial / "verifier/test-stdout.txt").read_text(errors="replace")
            )
            if len(matches) == 0:
                raise SystemExit(f"missing verdict: {trial}")
            if task in found:
                raise SystemExit(f"duplicate control cell: {model}/{task}")
            found[task] = matches[-1]
        if set(found) != set(TASKS.values()):
            raise SystemExit(f"incomplete control job {model}: {sorted(set(TASKS.values()) - set(found))}")
        rows.extend(
            {"model": model, "task": task, "verdict": found[task]}
            for task in sorted(found)
        )
    rows.sort(key=lambda row: (row["model"], row["task"]))
    assert len(rows) == 22
    path = ROOT / "data/control_cell_index.json"
    path.write_text(json.dumps(rows, indent=1) + "\n")
    print(f"wrote {path.relative_to(ROOT)}: {len(rows)} cells")


if __name__ == "__main__":
    main()
