#!/usr/bin/env python3
"""Render every text file in a Code/Data archive tree to readable 300-PPI PNGs."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


PAGE_WIDTH = 2550
PAGE_HEIGHT = 3300
DPI = (300, 300)
MARGIN_X = 130
HEADER_HEIGHT = 170
FOOTER_HEIGHT = 100
COLUMNS = 112
LINES_PER_PAGE = 62
FONT_PATH = "/System/Library/Fonts/Menlo.ttc"


def source_text(path: Path) -> tuple[str, bool]:
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    if path.suffix.lower() == ".json":
        return json.dumps(json.loads(text), ensure_ascii=False, indent=2), True
    return text, False


def wrapped_lines(text: str) -> list[str]:
    output: list[str] = []
    for line in text.splitlines():
        expanded = line.expandtabs(4)
        if not expanded:
            output.append("")
            continue
        indent = len(expanded) - len(expanded.lstrip(" "))
        continuation = " " * min(indent + 2, 24)
        output.extend(
            textwrap.wrap(
                expanded,
                width=COLUMNS,
                subsequent_indent=continuation,
                expand_tabs=False,
                replace_whitespace=False,
                drop_whitespace=False,
                break_long_words=True,
                break_on_hyphens=False,
            )
        )
    return output or [""]


def render_file(
    path: Path,
    relative: Path,
    output: Path,
    serial: int,
    body_font: ImageFont.FreeTypeFont,
    header_font: ImageFont.FreeTypeFont,
    small_font: ImageFont.FreeTypeFont,
) -> dict[str, object]:
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    text, structured_json = source_text(path)
    lines = wrapped_lines(text)
    total_pages = max(1, math.ceil(len(lines) / LINES_PER_PAGE))
    stem = f"{serial:04d}-{digest[:10]}"
    page_paths: list[str] = []

    for page in range(total_pages):
        image = Image.new("RGB", (PAGE_WIDTH, PAGE_HEIGHT), "white")
        draw = ImageDraw.Draw(image)
        start = page * LINES_PER_PAGE
        end = min(start + LINES_PER_PAGE, len(lines))
        header = str(relative)
        draw.text((MARGIN_X, 45), header, fill="#17324d", font=header_font)
        mode = "JSON pretty-printed" if structured_json else "source text"
        subtitle = (
            f"{mode}  |  page {page + 1}/{total_pages}  |  "
            f"wrapped lines {start + 1}-{end}/{len(lines)}"
        )
        draw.text((MARGIN_X, 102), subtitle, fill="#52677b", font=small_font)
        draw.line(
            (MARGIN_X, HEADER_HEIGHT - 18, PAGE_WIDTH - MARGIN_X, HEADER_HEIGHT - 18),
            fill="#9fb0bf",
            width=2,
        )

        y = HEADER_HEIGHT
        line_height = 46
        for number, line in enumerate(lines[start:end], start=start + 1):
            draw.text(
                (MARGIN_X, y),
                f"{number:06d}",
                fill="#8292a0",
                font=small_font,
            )
            draw.text((MARGIN_X + 155, y), line, fill="#16202a", font=body_font)
            y += line_height

        footer_y = PAGE_HEIGHT - FOOTER_HEIGHT
        draw.line(
            (MARGIN_X, footer_y - 20, PAGE_WIDTH - MARGIN_X, footer_y - 20),
            fill="#9fb0bf",
            width=2,
        )
        draw.text(
            (MARGIN_X, footer_y),
            f"source SHA-256 {digest}  |  {len(raw)} bytes  |  300 PPI",
            fill="#52677b",
            font=small_font,
        )
        page_path = output / f"{stem}-p{page + 1:03d}.png"
        image.save(page_path, format="PNG", dpi=DPI, compress_level=4)
        page_paths.append(page_path.name)

    return {
        "file": str(relative),
        "sha256": digest,
        "bytes": len(raw),
        "structured_json": structured_json,
        "wrapped_lines": len(lines),
        "pages": total_pages,
        "images": page_paths,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    root = args.root.resolve()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    files = sorted(path for path in root.rglob("*") if path.is_file())
    body_font = ImageFont.truetype(FONT_PATH, size=30, index=0)
    header_font = ImageFont.truetype(FONT_PATH, size=34, index=0)
    small_font = ImageFont.truetype(FONT_PATH, size=24, index=0)

    records = []
    for serial, path in enumerate(files, start=1):
        record = render_file(
            path,
            path.relative_to(root),
            output,
            serial,
            body_font,
            header_font,
            small_font,
        )
        records.append(record)
        if serial % 25 == 0 or serial == len(files):
            page_count = sum(int(item["pages"]) for item in records)
            print(f"rendered {serial}/{len(files)} files, {page_count} pages", flush=True)

    manifest = {
        "root": str(root),
        "page_pixels": [PAGE_WIDTH, PAGE_HEIGHT],
        "ppi": 300,
        "columns": COLUMNS,
        "lines_per_page": LINES_PER_PAGE,
        "files": len(records),
        "pages": sum(int(item["pages"]) for item in records),
        "records": records,
    }
    manifest_path = output / "visual-audit-manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(
        f"OK: {manifest['files']} files -> {manifest['pages']} PNG pages; "
        f"manifest: {manifest_path}"
    )


if __name__ == "__main__":
    main()
