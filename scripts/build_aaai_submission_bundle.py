#!/usr/bin/env python3
"""Assemble and validate the final AAAI-27 submission deliverables."""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"
BUNDLE = OUTPUT / "aaai27-ready-to-submit"
FROZEN_MAIN_SHA256 = "030c4641d3a59709a235a11085ab8ca75ca2a656d40c8ff8b472c6ff23fbebdd"
SUPPLEMENT_LIMIT = 10 * 1024 * 1024
CODE_DATA_LIMIT = 50 * 1024 * 1024
SUPPLEMENT_PAGES = 5


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def command(*args: str) -> str:
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


def pdf_info(path: Path) -> dict[str, str]:
    return dict(
        line.split(":", 1)
        for line in command("pdfinfo", str(path)).splitlines()
        if ":" in line
    )


def check_pdf(path: Path, pages: int, forbid_cid: bool) -> int:
    info = pdf_info(path)
    actual_pages = int(info["Pages"].strip())
    size = info["Page size"].strip()
    if actual_pages != pages:
        raise SystemExit(f"{path.name}: expected {pages} pages, found {actual_pages}")
    if not size.startswith("612 x 792 pts"):
        raise SystemExit(f"{path.name}: expected US letter, found {size}")
    fonts = command("pdffonts", str(path)).splitlines()[2:]
    unembedded = [line for line in fonts if not re.search(r"\s+yes\s+yes\s+", line)]
    forbidden = [
        line for line in fonts
        if "Identity-H" in line or "CID" in line or "Type 3" in line
    ]
    if unembedded:
        raise SystemExit(f"{path.name}: found an unembedded PDF font")
    if forbid_cid and forbidden:
        raise SystemExit(f"{path.name}: found CID, Identity-H, or Type-3 fonts")
    return len(forbidden)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--main", type=Path, required=True)
    parser.add_argument("--supplement", type=Path, required=True)
    parser.add_argument("--checklist", type=Path, required=True)
    args = parser.parse_args()

    code_data = OUTPUT / "rotcodebench-code-data.zip"
    source = OUTPUT / "overleaf-aaai-v9-strictframe.zip"
    inputs = (args.main, args.supplement, args.checklist, code_data, source)
    missing = [str(path) for path in inputs if not path.is_file()]
    if missing:
        raise SystemExit(f"missing deliverables: {missing}")
    if digest(args.main) != FROZEN_MAIN_SHA256:
        raise SystemExit("the supplied main PDF does not match the sealed submission hash")
    main_forbidden = check_pdf(args.main, 9, forbid_cid=False)
    check_pdf(args.supplement, SUPPLEMENT_PAGES, forbid_cid=True)
    check_pdf(args.checklist, 2, forbid_cid=True)
    if args.supplement.stat().st_size > SUPPLEMENT_LIMIT:
        raise SystemExit("technical supplement exceeds the 10 MB limit")
    if code_data.stat().st_size > CODE_DATA_LIMIT:
        raise SystemExit("code/data archive exceeds the 50 MB limit")
    subprocess.run(["unzip", "-tq", str(code_data)], check=True)
    subprocess.run(["unzip", "-tq", str(source)], check=True)

    OUTPUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="aaai27-bundle-", dir=OUTPUT) as temp:
        stage = Path(temp) / "ready"
        stage.mkdir()
        targets = {
            "main-submitted.pdf": args.main,
            "technical-supplement.pdf": args.supplement,
            "reproducibility-checklist.pdf": args.checklist,
            "rotcodebench-code-data.zip": code_data,
            "rotcodebench-supplement-source.zip": source,
        }
        for name, path in targets.items():
            shutil.copy2(path, stage / name)
        notes = f"""AAAI-27 RotCodeBench submission deliverables

The sealed nine-page main paper is included only as a reference copy:
  main-submitted.pdf
  SHA-256 {FROZEN_MAIN_SHA256}

The supplementary upload files are:
  technical-supplement.pdf          {SUPPLEMENT_PAGES} pages, US letter, under 10 MB
  reproducibility-checklist.pdf      2 pages, official AAAI-27 checklist
  rotcodebench-code-data.zip         anonymous code/data archive, under 50 MB

The optional source package is:
  rotcodebench-supplement-source.zip minimal, flattened Overleaf source

The supplement and checklist contain only embedded Type-1 fonts. Both
supplement figures use outlined text. The sealed main is byte-for-byte
unchanged; its {main_forbidden} pre-existing CID/Identity-H figure-font entries are
reported here for the format audit and are not introduced by this supplement.
"""
        (stage / "SUBMISSION-NOTES.txt").write_text(notes)
        payload = sorted(path for path in stage.iterdir() if path.is_file())
        (stage / "SHA256SUMS").write_text(
            "\n".join(f"{digest(path)}  {path.name}" for path in payload) + "\n"
        )
        if BUNDLE.exists():
            shutil.rmtree(BUNDLE)
        shutil.copytree(stage, BUNDLE)

    subprocess.run(["shasum", "-a", "256", "-c", "SHA256SUMS"],
                   cwd=BUNDLE, check=True)
    print(f"OK: final deliverables staged in {BUNDLE.relative_to(ROOT)}")
    print(f"sealed main CID/Identity-H entries (pre-existing): {main_forbidden}")
    print(f"technical supplement: {args.supplement.stat().st_size / 1e6:.2f} MB")
    print(f"code/data archive: {code_data.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
