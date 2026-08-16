"""Check final-paper headline claims against their analysis sources.

Run with:
    ROTCODEBENCH_MAIN_PDF=/path/to/sealed-main.pdf \
      uv run --with pypdf python scripts/check_paper_vs_data.py
"""

import ast
import json
import os
import re
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
PDF = Path(
    os.environ.get(
        "ROTCODEBENCH_MAIN_PDF",
        ROOT / "paper/aaai-v9-strictframe/main.pdf",
    )
)
SUPPLEMENT = ROOT / "paper/aaai-v9-strictframe/supplement.pdf"


def load_task_meta():
    module = ast.parse((ROOT / "scripts/build_supplement_tables.py").read_text())
    for node in module.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "TASK_META"
            for target in node.targets
        ):
            return ast.literal_eval(node.value)
    raise RuntimeError("TASK_META not found in build_supplement_tables.py")


def load_records(path):
    text = path.read_text(errors="ignore").strip()
    if not text:
        return []
    if path.suffix == ".json":
        value = json.loads(text)
        return value if isinstance(value, list) else [value]
    rows = []
    for line in text.splitlines():
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        rows.extend(value if isinstance(value, list) else [value])
    return rows


def candidate_key(row):
    project = next(
        (
            str(row[key])
            for key in ("repo", "_repo", "library", "_lib")
            if isinstance(row.get(key), str) and row[key].strip()
        ),
        "?",
    )
    url = str(row.get("source_url") or row.get("url") or "")
    match = re.search(r"github\.com/([\w.\-]+/[\w.\-]+)", url)
    project = (match.group(1) if match else project).lower()
    episode = str(
        row.get("commit_or_pr")
        or row.get("feature_pr")
        or row.get("sha")
        or row.get("ref")
        or row.get("title")
        or ""
    )[:70]
    return project, episode


def pdf_body(path):
    text = " ".join((page.extract_text() or "") for page in PdfReader(path).pages)
    text = re.sub(r"\s+", " ", text).replace("- ", "")
    return text.split("References", 1)[0]


paper = " ".join((pdf_body(PDF), pdf_body(SUPPLEMENT)))

summary = json.loads((ROOT / "data/table_merged_standard.json").read_text())
cells = json.loads((ROOT / "data/canonical_cell_index.json").read_text())
task_meta = load_task_meta()
tasks = {row["task"] for row in cells}
configs = {(row["model"], row["tier"]) for row in cells}

model_counts = {}
for row in summary:
    count = model_counts.setdefault(row["model"], [0, 0])
    count[0] += row["P"]
    count[1] += row["R"]
model_rot = [r / (p + r) for p, r in model_counts.values()]

total_p = sum(row["P"] for row in summary)
total_r = sum(row["R"] for row in summary)
total_c = sum(row["C"] for row in summary)
rot_floor = min(row["R"] / (row["P"] + row["R"]) for row in summary)

per_task = {}
for row in cells:
    counts = per_task.setdefault(row["task"], {"P": 0, "R": 0, "C": 0})
    code = {
        "PASS(efficient)": "P",
        "FAIL(regressed)": "R",
        "FAIL(correctness)": "C",
    }[row["verdict"]]
    counts[code] += 1

candidate_files = [
    "commithunt_candidates.jsonl",
    "libhunt_candidates.jsonl",
    "perfhunt_candidates.jsonl",
    "perfprep_candidates.jsonl",
    "perfprep_candidates_final.jsonl",
    "probe_candidates.jsonl",
    "perfprep_candidates_wave2.jsonl",
    "round2_candidates.jsonl",
    "round3_candidates.jsonl",
    "r4_candidates.json",
    "r4_candidates_filtered.json",
]
candidate_rows = [
    row
    for name in candidate_files
    for row in load_records(ROOT / "data" / name)
]
candidate_keys = {candidate_key(row) for row in candidate_rows}
lanes = {
    str(row[key]).strip()
    for row in candidate_rows
    for key in ("lane", "_lane")
    if row.get(key)
}

verified_rows = [
    row
    for name in (
        "commithunt_candidates.jsonl",
        "perfhunt_candidates.jsonl",
        "round2_candidates.jsonl",
        "r4_candidates.json",
    )
    for row in load_records(ROOT / "data" / name)
]
verified_urls = set()
verified_repos = set()
for row in verified_rows:
    url = str(row.get("source_url") or row.get("url") or "")
    match = re.search(r"https?://github\.com/([\w.\-]+/[\w.\-]+)/(?:pull|commit)/[^ ]+", url)
    if match:
        verified_urls.add(match.group(0).rstrip(".,);]"))
        verified_repos.add(match.group(1).lower())

checks = [
    ("scored grid", len(cells) == 442 and len(tasks) == 17 and len(configs) == 26,
     (r"442 configuration", r"17-task", r"26 distinct settings")),
    ("model rot range", (round(100 * min(model_rot)), round(100 * max(model_rot))) == (23, 51),
     (r"23%--51%|23%–51%",)),
    ("failure composition", round(100 * total_r / (total_r + total_c)) == 61,
     (r"61% of failures",)),
    ("task extremes",
     (sum(v["R"] == 0 for v in per_task.values()),
      sum(v["P"] == 0 and v["R"] > 0 for v in per_task.values())) == (6, 4),
     (r"four are rotted by every correct solution and six by none",)),
    ("configuration floor", round(100 * rot_floor) == 14, (r"rotting 14%",)),
    ("languages", len({task_meta[task][1] for task in tasks}) == 7,
     (r"spans seven languages",)),
    ("candidate index",
     len(candidate_keys) == 651 and len(lanes) == 43,
     (r"43\s*ecosystem\s*lanes", r"651\s*deduplicated")),
    ("verified GitHub provenance",
     len(verified_urls) == 318 and len(verified_repos) == 131,
     (r"318\s*distinct", r"131\s*repositories")),
]

bad = []
for name, data_ok, patterns in checks:
    stated = all(re.search(pattern, paper, flags=re.IGNORECASE) for pattern in patterns)
    ok = data_ok and stated
    print(f'{"OK  " if ok else "FAIL"} {name:28} data={data_ok} stated={stated}')
    if not ok:
        bad.append(name)

if bad:
    print("\nDRIFT in:", ", ".join(bad))
    raise SystemExit(1)
print("\nEvery checked headline claim matches its source and appears in the PDF.")
