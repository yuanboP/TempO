#!/usr/bin/env python3
"""Build the minimal, anonymous, reproducible AAAI-27 supplement source ZIP."""

from __future__ import annotations

import hashlib
import re
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "paper/aaai-v9-strictframe"
FIGURES = SOURCE / "figs"
OUTPUT = ROOT / "output"
STAGING = OUTPUT / "overleaf-aaai-v9-strictframe"
ARCHIVE = OUTPUT / "overleaf-aaai-v9-strictframe.zip"
ARCHIVE_ROOT = "rotcodebench-supplement-source"

FIGURE_NAMES = (
    "oracle-calibration-frozen.pdf",
    "selected-patch-pairs-frozen.pdf",
)
STYLE_HASHES = {
    "aaai2027.sty": "391bce82815bf698b8e382dd3ae7e30c75d7ab46df140cb295b1266016bc8623",
    "aaai2027.bst": "5db7765ba99de5c1e4686f9b3940a0add9c5e702f2164514462bec130ccb6e3c",
}
FORBIDDEN = re.compile(
    r"(?i)(aaronpang|yuanbopang|pangyuanbo|equile\.tech|openludus|"
    r"kindle-alpha|\bndk_[a-z0-9]{12,}|sk-(?:proj|ant)-[a-z0-9_-]{16,}|"
    r"xai-[a-z0-9_-]{16,}|ghp_[a-z0-9]{30,}|github_pat_[a-z0-9_]{30,}|"
    r"glpat-[a-z0-9_-]{16,}|hf_[a-z0-9]{16,}|begin [a-z ]*private key|"
    r"bearer\s+eyj[a-z0-9_.-]{30,})"
)
FORBIDDEN_TEX = re.compile(
    r"\\usepackage(?:\[[^]]*\])?\{(?:authblk|balance|CJK|float|flushend|"
    r"fullpage|geometry|hyperref|navigator|indentfirst|layout|multicol|"
    r"nameref|savetrees|setspace|stfloats|tabu|titlesec|tocbibind|ulem|"
    r"wrapfig)\}|\\(?:nocopyright|addtolength|balance|baselinestretch|"
    r"clearpage|columnsep|newpage|pagebreak|pagestyle|tiny|onecolumn|"
    r"raggedbottom)\b|\\(?:vspace|vskip)\s*\{?-"
)

README = """# RotCodeBench AAAI-27 Supplement Source

This is the minimal anonymous source package for the technical supplement.
Set the Overleaf main file to `supplement.tex` and compile with pdfLaTeX.

The supplement is a static, standalone source: it has no generated table or
shared-number inputs. The two frozen PDF figures contain outlined text, so no
CID, Identity-H, or Type-3 figure fonts enter the compiled PDF.
`ReproducibilityChecklist.tex` is the separately compiled official checklist.

The sealed nine-page main-paper PDF is intentionally not rebuilt or replaced by
this package. The code/data archive is the separate
`rotcodebench-code-data.zip`.
"""


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def static_source() -> str:
    text = (SOURCE / "supplement.tex").read_text()
    if re.search(r"\\(?:input|include)\s*\{", text):
        raise SystemExit("static supplement must not contain an input/include")
    if FORBIDDEN_TEX.search(text):
        raise SystemExit("flattened supplement contains a prohibited AAAI command/package")
    graphics = set(re.findall(r"\\includegraphics(?:\[[^]]*\])?\{([^}]+)\}", text))
    if graphics != set(FIGURE_NAMES):
        raise SystemExit(f"figure roster drift: {sorted(graphics)}")
    return text


def files(root: Path) -> list[Path]:
    return sorted(path for path in root.rglob("*") if path.is_file())


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="supplement-source-", dir=OUTPUT) as temp:
        stage = Path(temp) / "source"
        (stage / "figs").mkdir(parents=True)
        shutil.copy2(SOURCE / "supplement.tex", stage / "supplement.tex")
        static_source()
        for name in ("aaai2027.sty", "aaai2027.bst", "refs.bib",
                     "ReproducibilityChecklist.tex"):
            shutil.copy2(SOURCE / name, stage / name)
        for name in FIGURE_NAMES:
            shutil.copy2(FIGURES / name, stage / "figs" / name)
        (stage / "README_OVERLEAF.md").write_text(README)

        for name, expected in STYLE_HASHES.items():
            if digest(stage / name) != expected:
                raise SystemExit(f"official style hash mismatch: {name}")
        for path in files(stage):
            if FORBIDDEN.search(path.read_text(errors="ignore")):
                raise SystemExit(f"anonymous source scan failed: {path.relative_to(stage)}")

        manifest = stage / "MANIFEST.sha256"
        manifest.write_text(
            "\n".join(
                f"{digest(path)}  {path.relative_to(stage).as_posix()}"
                for path in files(stage)
            ) + "\n"
        )
        staged = files(stage)
        with zipfile.ZipFile(ARCHIVE, "w", compression=zipfile.ZIP_DEFLATED,
                             compresslevel=9) as archive:
            for path in staged:
                rel = path.relative_to(stage).as_posix()
                info = zipfile.ZipInfo(
                    f"{ARCHIVE_ROOT}/{rel}", (1980, 1, 1, 0, 0, 0)
                )
                mode = stat.S_IMODE(path.stat().st_mode)
                info.external_attr = (stat.S_IFREG | mode) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, path.read_bytes(), compresslevel=9)
        with zipfile.ZipFile(ARCHIVE) as archive:
            bad = archive.testzip()
            if bad is not None:
                raise SystemExit(f"corrupt source ZIP member: {bad}")
            expected = {
                f"{ARCHIVE_ROOT}/{path.relative_to(stage).as_posix()}": digest(path)
                for path in staged
            }
            actual = {
                info.filename: hashlib.sha256(archive.read(info)).hexdigest()
                for info in archive.infolist()
            }
            if actual != expected:
                raise SystemExit("source ZIP payload differs from staging tree")
        if STAGING.exists():
            shutil.rmtree(STAGING)
        shutil.copytree(stage, STAGING)

    print(f"OK: {len(staged)} minimal supplement-source files")
    print(f"staging: {STAGING.relative_to(ROOT)}")
    print(f"zip: {ARCHIVE.relative_to(ROOT)} ({ARCHIVE.stat().st_size / 1e6:.2f} MB)")
    print(f"sha256: {digest(ARCHIVE)}")


if __name__ == "__main__":
    main()
