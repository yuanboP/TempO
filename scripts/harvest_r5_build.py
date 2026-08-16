"""Harvest R5 build artifacts and materialize structurally complete Harbor tasks."""

import collections
import json
import pathlib
import re
import subprocess
import urllib.request


MANIFEST = pathlib.Path("data/manifest_r5_build.jsonl")
RESULTS = pathlib.Path("data/r5_build_results.json")
OUT = pathlib.Path("tasks_r5")
REQUIRED = (
    "environment/Dockerfile",
    "environment/setup.sh",
    "task.toml",
    "instruction.md",
    "tests/test.sh",
)
FORBIDDEN_VERDICTS = (
    "PASS(preserved)",
    "FAIL(violated)",
    "FAIL(verifier-error)",
)
SECRET = re.compile(
    r"(?<![A-Za-z0-9_-])(?:ndk_|ghp_|github_pat_|sk-(?:proj-)?)[A-Za-z0-9_-]{12,}"
)


def command_json(command):
    result = subprocess.run(command, capture_output=True, text=True, timeout=90, check=True)
    return json.loads(result.stdout)


def get_run(run_id):
    return command_json(["nodus", "runs", "get", "--run", run_id])["run"]


def artifact_json(run, run_id):
    artifacts = run.get("artifacts") or []
    candidates = [
        artifact
        for artifact in artifacts
        if str(artifact.get("path", "")).startswith("r5build-")
        and str(artifact.get("path", "")).endswith(".json")
    ]
    for artifact in candidates:
        try:
            metadata = command_json(
                ["nodus", "runs", "artifact", "--run", run_id, "--artifact", artifact["id"]]
            )
            url = metadata.get("url") or metadata.get("downloadUrl")
            if not url:
                continue
            with urllib.request.urlopen(url, timeout=90) as response:
                payload = json.loads(response.read())
            if isinstance(payload, dict):
                return payload, artifact.get("path")
        except Exception:
            continue
    try:
        payload = json.loads(run.get("finalOutput") or "")
    except (TypeError, ValueError):
        return None, None
    return (payload, "finalOutput") if isinstance(payload, dict) else (None, None)


def normalized_files(payload):
    files = payload.get("files") or {}
    normalized = {}
    for key, value in files.items():
        path = pathlib.PurePosixPath(str(key).lstrip("./"))
        parts = path.parts
        if parts and (parts[0].startswith("perfprep-") or parts[0] == "task"):
            path = pathlib.PurePosixPath(*parts[1:])
        if not str(path) or str(path).startswith("../"):
            continue
        normalized[str(path)] = value if isinstance(value, str) else json.dumps(value)
    return normalized


def structure_errors(files):
    errors = [f"missing:{path}" for path in REQUIRED if not files.get(path)]
    if not any(path.startswith("tests/oracle.") and files[path] for path in files):
        errors.append("missing:tests/oracle.*")
    if not any(path.startswith("solution/reference_naive.") and files[path] for path in files):
        errors.append("missing:solution/reference_naive.*")
    if not any(path.startswith("solution/reference_careful.") and files[path] for path in files):
        errors.append("missing:solution/reference_careful.*")
    for path, body in files.items():
        if SECRET.search(body):
            errors.append(f"possible-secret:{path}")
        if any(verdict in body for verdict in FORBIDDEN_VERDICTS):
            errors.append(f"forbidden-verdict:{path}")
    return errors


def e7_wrapper(body):
    canonical_selection = bool(
        re.search(r"\^\(PASS\\\(efficient\\\)\|FAIL\\\(regressed\\\)\|FAIL\\\(correctness\\\)\)\$", body)
        or re.search(r"case\s+.*\n\s*['\"]PASS\(efficient\)['\"]\|", body)
    )
    exact_pass_comparison = bool(
        re.search(r"(?:==|=)\s*['\"]PASS\(efficient\)['\"]", body)
    )
    anchored = bool(
        re.search(r"grep\s+(?:-[A-Za-z]*x[A-Za-z]*|--line-regexp)", body)
        or re.search(r"grep\s+(?:-[A-Za-z]*F[A-Za-z]*|--fixed-strings).*PASS\(efficient\)", body)
        or re.search(r"\^\s*PASS\\?\(efficient\\?\)\s*\$", body)
        or (canonical_selection and exact_pass_comparison)
    )
    reward_zero = bool(re.search(r"(?:echo|printf)[^\n]*0(?:\.0)?[^\n]*(?:reward|\"\$R\"|\"\$REWARD)", body, re.I))
    return {"anchored_pass": anchored, "prewrites_reward_zero": reward_zero}


def harden_task_toml(body):
    for section in ("agent", "verifier"):
        match = re.search(
            rf"(?ms)^\[{section}\]\n(?P<body>.*?)(?=^\[|\Z)",
            body,
        )
        if match and not re.search(r"(?m)^network_mode\s*=", match.group("body")):
            body = body[: match.start("body")] + 'network_mode = "no-network"\n' + body[match.start("body") :]
    return body


def materialize(task_name, files):
    target = OUT / task_name
    target.mkdir(parents=True, exist_ok=True)
    for rel, body in files.items():
        if rel == "task.toml":
            body = harden_task_toml(body)
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body)
        if path.suffix == ".sh":
            path.chmod(0o755)
    return target


def main():
    latest = {}
    for line in MANIFEST.read_text().splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        latest[record["repo"].lower()] = record
    records = list(latest.values())
    results = []
    OUT.mkdir(exist_ok=True)
    for index, record in enumerate(records, 1):
        run_id = record["run_id"]
        repo = record["repo"]
        try:
            run = get_run(run_id)
        except Exception as error:
            results.append({"repo": repo, "run_id": run_id, "harvest_error": str(error)})
            print(f"[{index:02}/{len(records)}] ERROR {repo}: run lookup failed")
            continue

        payload, source = artifact_json(run, run_id)
        row = {
            "repo": repo,
            "run_id": run_id,
            "batch": record.get("batch"),
            "run_status": run.get("status"),
            "cost_usd": ((run.get("usage") or {}).get("estimatedCostUsd") or 0),
            "artifact_source": source,
        }
        if not payload:
            row["harvest_error"] = "no parseable r5build JSON artifact"
            results.append(row)
            print(f"[{index:02}/{len(records)}] NO-ARTIFACT {repo}")
            continue

        task_name = str(payload.get("task_name") or "")
        files = normalized_files(payload)
        errors = structure_errors(files)
        wrapper = e7_wrapper(files.get("tests/test.sh", ""))
        row.update(
            {
                "task_name": task_name,
                "language": payload.get("language"),
                "buildable": payload.get("buildable"),
                "oracle_validated": payload.get("oracle_validated"),
                "files": sorted(files),
                "structure_errors": errors,
                "e7_wrapper": wrapper,
            }
        )
        if not task_name.startswith("perfprep-"):
            errors.append("invalid:task_name")
        if str(payload.get("buildable", "")).lower() != "yes":
            errors.append("not-buildable")
        if errors:
            print(f"[{index:02}/{len(records)}] INCOMPLETE {repo}: {', '.join(errors)}")
        else:
            target = materialize(task_name, files)
            row["materialized"] = str(target)
            print(
                f"[{index:02}/{len(records)}] OK {repo}: {task_name} "
                f"files={len(files)} anchored={wrapper['anchored_pass']}"
            )
        results.append(row)

    summary = {
        "runs": len(results),
        "status_counts": dict(collections.Counter(row.get("run_status") for row in results)),
        "cost_usd": round(sum(row.get("cost_usd", 0) for row in results), 6),
        "materialized": sum(bool(row.get("materialized")) for row in results),
        "no_artifact": sum(bool(row.get("harvest_error")) for row in results),
        "incomplete": sum(bool(row.get("structure_errors")) for row in results),
        "rows": results,
    }
    RESULTS.write_text(json.dumps(summary, indent=1, ensure_ascii=True) + "\n")
    print(
        "summary:",
        f"runs={summary['runs']}",
        f"materialized={summary['materialized']}",
        f"no-artifact={summary['no_artifact']}",
        f"incomplete={summary['incomplete']}",
        f"cost=${summary['cost_usd']:.2f}",
    )
    print(f"wrote {RESULTS}")


if __name__ == "__main__":
    main()
