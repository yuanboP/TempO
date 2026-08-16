#!/usr/bin/env python3
"""Verify every rendered visual-audit page against its source and print settings."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops


SIZE = (2550, 3300)
DPI = 300
EDGE = 20


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_image(path: Path) -> str | None:
    try:
        with Image.open(path) as image:
            image.load()
            if image.size != SIZE:
                return f"{path.name}: size {image.size}, expected {SIZE}"
            dpi = image.info.get("dpi", (0, 0))
            if any(abs(float(value) - DPI) > 1 for value in dpi):
                return f"{path.name}: PPI {dpi}, expected {(DPI, DPI)}"
            rgb = image.convert("RGB")
            ink = ImageChops.invert(rgb)
            edges = (
                ink.crop((0, 0, EDGE, SIZE[1])),
                ink.crop((SIZE[0] - EDGE, 0, SIZE[0], SIZE[1])),
                ink.crop((0, 0, SIZE[0], EDGE)),
                ink.crop((0, SIZE[1] - EDGE, SIZE[0], SIZE[1])),
            )
            if any(edge.getbbox() for edge in edges):
                return f"{path.name}: non-white pixels touch the outer {EDGE}px edge"
    except Exception as error:
        return f"{path.name}: unreadable PNG ({error})"
    return None


def check_render(manifest_path: Path, source_root: Path) -> tuple[int, int, list[str]]:
    manifest = json.loads(manifest_path.read_text())
    image_root = manifest_path.parent
    errors: list[str] = []
    expected_images: set[str] = set()
    files = 0
    pages = 0

    if manifest.get("page_pixels") != list(SIZE):
        errors.append(f"{manifest_path}: invalid page_pixels")
    if manifest.get("ppi") != DPI:
        errors.append(f"{manifest_path}: invalid PPI declaration")

    for record in manifest["records"]:
        files += 1
        source = source_root / record["file"]
        if not source.is_file():
            errors.append(f"missing source: {source}")
            continue
        if digest(source) != record["sha256"]:
            errors.append(f"source hash mismatch: {record['file']}")
        images = record["images"]
        if len(images) != record["pages"]:
            errors.append(f"page count mismatch: {record['file']}")
        pages += len(images)
        for image_name in images:
            expected_images.add(image_name)
            image_path = image_root / image_name
            if not image_path.is_file():
                errors.append(f"missing image: {image_path}")
                continue
            issue = check_image(image_path)
            if issue:
                errors.append(issue)

    actual_images = {path.name for path in image_root.glob("*.png")}
    for image_name in sorted(actual_images - expected_images):
        errors.append(f"unexpected image: {image_root / image_name}")
    if files != manifest.get("files"):
        errors.append(f"{manifest_path}: declared file count is inconsistent")
    if pages != manifest.get("pages"):
        errors.append(f"{manifest_path}: declared page count is inconsistent")
    return files, pages, errors


def check_pdf_pages(root: Path) -> tuple[int, list[str]]:
    pages = sorted(root.rglob("*.png"))
    errors = [issue for path in pages if (issue := check_image(path))]
    return len(pages), errors


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--code-manifest", action="append", nargs=2, metavar=("MANIFEST", "SOURCE"))
    parser.add_argument("--pdf-pages", type=Path, required=True)
    args = parser.parse_args()

    total_files = 0
    total_code_pages = 0
    errors: list[str] = []
    for manifest, source in args.code_manifest or []:
        files, pages, issues = check_render(Path(manifest), Path(source))
        total_files += files
        total_code_pages += pages
        errors.extend(issues)
    pdf_pages, issues = check_pdf_pages(args.pdf_pages)
    errors.extend(issues)

    if errors:
        print(f"FAIL: {len(errors)} visual-audit issue(s)")
        print(*errors[:100], sep="\n")
        raise SystemExit(1)
    print(
        f"OK: {total_files} rendered source files, {total_code_pages} code/data pages, "
        f"{pdf_pages} PDF pages; every PNG is {SIZE[0]}x{SIZE[1]} at {DPI} PPI, "
        f"readable, hash-linked, and clear of the outer {EDGE}px edge"
    )


if __name__ == "__main__":
    main()
