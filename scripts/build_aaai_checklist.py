#!/usr/bin/env python3
"""Fill the official AAAI-27 reproducibility checklist without changing its text."""

from __future__ import annotations

import argparse
from pathlib import Path


ANSWERS = (
    "yes", "yes", "yes",
    "no", "no", "no", "no", "no", "no", "NA", "NA",
    "yes", "yes", "yes", "yes", "NA", "NA", "NA",
    "yes", "yes", "partial", "partial", "yes", "yes", "partial",
    "partial", "yes", "yes", "yes", "partial", "yes",
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    lines = args.template.read_text().splitlines(keepends=True)
    marker = next(
        index for index, line in enumerate(lines)
        if line.startswith(r"\question{Includes a conceptual outline")
    )
    placeholders = [
        index for index, line in enumerate(lines[marker:], start=marker)
        if line.strip() == "Type your response here"
    ]
    if len(placeholders) != len(ANSWERS):
        raise SystemExit(
            f"expected {len(ANSWERS)} checklist questions, found {len(placeholders)}"
        )
    for index, answer in zip(placeholders, ANSWERS):
        indent = lines[index][:len(lines[index]) - len(lines[index].lstrip())]
        lines[index] = f"{indent}{answer}\n"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(lines))
    print(f"wrote {args.output} ({len(ANSWERS)} official responses)")


if __name__ == "__main__":
    main()
