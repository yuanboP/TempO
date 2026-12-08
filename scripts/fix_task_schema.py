"""Rewrite task.toml files harbor silently skips.

Builder agents emitted three different shapes: `[metadata]` with a top-level
`version` (what harbor wants), `[task]` under a `schema_version` header, and both
tables at once. Harbor does not raise on the other two -- it drops the task from the
dataset, so `--task-names` answers "no tasks matched the filter" while the directory
sits there looking complete. Forty-three tasks were invisible this way, nine of them
already calibrated and waiting to be evaluated.

Reads with tomllib and writes back, rather than patching text: the first text-level
attempt prepended a `version` key to files that already had one and broke 21 more.

    python3 scripts/fix_task_schema.py tasks_r7
"""
import glob, os, sys, tomllib


def dump(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, list):
        return "[" + ", ".join(dump(x) for x in v) + "]"
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"'


def write(doc):
    scalars = {k: v for k, v in doc.items() if not isinstance(v, dict)}
    out = [f"{k} = {dump(v)}" for k, v in scalars.items()]
    for table, body in doc.items():
        if not isinstance(body, dict):
            continue
        out += ["", f"[{table}]"] + [f"{k} = {dump(v)}" for k, v in body.items()
                                     if not isinstance(v, dict)]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else "tasks_r7"
    fixed = []
    for d in sorted(glob.glob(f"{root}/perfprep-*")):
        p = os.path.join(d, "task.toml")
        if not os.path.exists(p):
            continue
        doc = tomllib.load(open(p, "rb"))
        meta = dict(doc.get("metadata") or {})
        if doc.get("version") and meta.get("name"):
            continue
        # `[task]` holds what harbor reads out of `[metadata]`; keep both tables' keys
        # so nothing the builder recorded is lost.
        meta = {**dict(doc.pop("task", {})), **meta}
        meta.setdefault("name", os.path.basename(d))
        meta.setdefault("category", "software-engineering")
        doc.pop("schema_version", None)
        new = {"version": "1.0", "metadata": meta,
               **{k: v for k, v in doc.items() if k not in ("version", "metadata")}}
        open(p, "w").write(write(new))
        fixed.append(os.path.basename(d))
    print(f"rewrote {len(fixed)} task.toml files under {root}")
