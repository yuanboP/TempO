#!/usr/bin/env python3
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

PASS = "PASS(efficient)"
REGRESSED = "FAIL(regressed)"
CORRECTNESS = "FAIL(correctness)"
METRIC_LIMIT = 40_000_000
PERF_ENTRIES = 16_000


class CorrectnessError(Exception):
    pass


def run(command, *, cwd=None, env=None, input_text=None, timeout=120):
    try:
        return subprocess.run(
            command,
            cwd=cwd,
            env=env,
            input=input_text,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise CorrectnessError(f"command timed out: {command[0]}") from error
    except OSError as error:
        raise CorrectnessError(f"could not execute {command[0]}: {error}") from error


def require_success(result, label):
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip().splitlines()
        note = detail[-1] if detail else f"exit status {result.returncode}"
        raise CorrectnessError(f"{label} failed: {note}")


def normalize_text_output(output):
    lines = output.splitlines()
    if not lines:
        return ""
    return "\n".join(lines[1:]) + "\n"


def outline(binary, source, view, work_dir):
    source_path = work_dir / f"case-{view}.ts"
    source_path.write_text(source)
    result = run(
        [
            str(binary),
            "outline",
            "--lang",
            "ts",
            "--view",
            view,
            "--items",
            "all",
            "--color",
            "never",
            "--threads",
            "1",
            str(source_path),
        ],
        timeout=60,
    )
    require_success(result, f"outline {view}")
    return normalize_text_output(result.stdout)


def check_functionality(binary, work_dir):
    top_level = """\
export function parse(input: string): string { return input; }
export function print(): void {}
export function parse(input: Uint8Array): string { return ""; }
export function parse(input: number): string { return String(input); }
export class Parser {}
"""
    names = outline(binary, top_level, "names", work_dir)
    expected_names = "class: Parser\nfunction: parse ×3, print\n"
    if names != expected_names:
        raise CorrectnessError(f"names view mismatch: {names!r}")

    members = """\
export class Parser {
  parse(input: string): string { return input; }
  parse(input: Uint8Array): string { return \"\"; }
  parse(input: number): string { return String(input); }
  recover(): void {}
}
"""
    digest = outline(binary, members, "digest", work_dir)
    if "method: parse ×3, recover\n" not in digest:
        raise CorrectnessError(f"digest view did not merge member overloads: {digest!r}")

    separate_groups = """\
export class Shared {}
export function Shared(): void {}
"""
    grouped = outline(binary, separate_groups, "names", work_dir)
    if grouped != "class: Shared\nfunction: Shared\n":
        raise CorrectnessError(f"different symbol groups were combined: {grouped!r}")

    styled_path = work_dir / "case-styled.ts"
    styled_path.write_text(
        "function mixed(): void {}\nexport function mixed(value: number): void {}\n"
    )
    styled_result = run(
        [
            str(binary),
            "outline",
            "--lang",
            "ts",
            "--view",
            "names",
            "--items",
            "all",
            "--color",
            "ansi",
            "--threads",
            "1",
            str(styled_path),
        ],
        timeout=60,
    )
    require_success(styled_result, "styled outline names")
    styled = normalize_text_output(styled_result.stdout)
    if "\x1b[1mmixed\x1b[0m ×2" not in styled:
        raise CorrectnessError("duplicate styling flags were not combined")

    signatures = outline(binary, top_level, "signatures", work_dir)
    if signatures.count("function parse(") != 3 or "×" in signatures:
        raise CorrectnessError("signatures view no longer preserves duplicate entries")

    expanded = outline(binary, members, "expanded", work_dir)
    if expanded.count("parse(input:") != 3 or "×" in expanded:
        raise CorrectnessError("expanded view no longer preserves duplicate members")

    json_path = work_dir / "case-json.ts"
    json_path.write_text(top_level)
    json_result = run(
        [
            str(binary),
            "outline",
            "--lang",
            "ts",
            "--json=compact",
            "--items",
            "all",
            "--threads",
            "1",
            str(json_path),
        ],
        timeout=60,
    )
    require_success(json_result, "outline json")
    if json_result.stdout.count('"name":"parse"') != 3 or "×" in json_result.stdout:
        raise CorrectnessError("structured JSON output was collapsed or annotated")


def llvm_tools():
    """Where llvm-profdata is.

    The image pins it on PATH at build time. The sysroot search stays as a fallback,
    but it accepts the first match rather than insisting on exactly one: a toolchain
    carrying two targets is not a reason to refuse to measure.
    """
    pinned = shutil.which("llvm-profdata")
    if pinned:
        return Path(pinned)
    roots = []
    rustc = shutil.which("rustc")
    if rustc:
        sysroot = run([rustc, "--print", "sysroot"], timeout=30)
        if sysroot.returncode == 0 and sysroot.stdout.strip():
            roots.append(Path(sysroot.stdout.strip()))
    roots += [Path("/usr/local/rustup"), Path("/root/.rustup")]
    for root in roots:
        if not root.exists():
            continue
        for found in root.glob("**/bin/llvm-profdata"):
            return found
    raise CorrectnessError("llvm-profdata is unavailable")


def profile_metric(binary, arguments, profile_dir, label, profdata, timeout=120):
    for old in profile_dir.glob(f"{label}-*.profraw"):
        old.unlink()
    raw_pattern = profile_dir / f"{label}-%p.profraw"
    env = os.environ.copy()
    env["LLVM_PROFILE_FILE"] = str(raw_pattern)
    result = run([str(binary), *arguments], env=env, timeout=timeout)
    require_success(result, f"profiled {label} run")
    raw_files = list(profile_dir.glob(f"{label}-*.profraw"))
    if not raw_files:
        raise CorrectnessError(f"instrumentation produced no profile for {label}")
    merged = profile_dir / f"{label}.profdata"
    merge = run([str(profdata), "merge", "-sparse", *map(str, raw_files), "-o", str(merged)], timeout=60)
    require_success(merge, f"profile merge for {label}")
    shown = run([str(profdata), "show", "--counts", str(merged)], timeout=60)
    require_success(shown, f"profile read for {label}")
    match = re.search(r"^Total count: (\d+)$", shown.stdout, re.MULTILINE)
    if not match:
        raise CorrectnessError(f"profile for {label} had no total counter")
    metric = int(match.group(1))
    if metric <= 0:
        raise CorrectnessError(f"profile for {label} had a dead counter")
    return metric


def check_instrument_controls(work_dir, profdata):
    source = work_dir / "counter-control.rs"
    source.write_text(
        """
use std::hint::black_box;
fn main() {
    let mode = std::env::args().nth(1).unwrap();
    let mut total = 0u64;
    if mode == "careful" {
        for outer in 0..20_000u64 { total = black_box(total.wrapping_add(outer)); }
    } else {
        for outer in 0..2_000u64 {
            for inner in 0..2_000u64 { total = black_box(total.wrapping_add(outer ^ inner)); }
        }
    }
    println!("{total}");
}
""".strip()
    )
    control = work_dir / "counter-control"
    compiled = run(
        ["rustc", "-C", "opt-level=3", "-C", "instrument-coverage", str(source), "-o", str(control)],
        timeout=90,
    )
    require_success(compiled, "counter control build")
    careful = profile_metric(control, ["careful"], work_dir, "control-careful", profdata, timeout=60)
    naive = profile_metric(control, ["naive"], work_dir, "control-naive", profdata, timeout=60)
    if naive < careful * 20:
        raise CorrectnessError(f"instrument control separation was too small ({careful} vs {naive})")
    return careful, naive


def main():
    repo = Path(os.environ.get("REPO_DIR", "/workspace/ast-grep"))
    if not (repo / "Cargo.toml").is_file():
        raise CorrectnessError(f"repository not found at {repo}")

    env = os.environ.copy()
    env["CARGO_NET_OFFLINE"] = "true"
    env["RUSTFLAGS"] = "-C instrument-coverage"
    build = run(["cargo", "build", "--release", "-p", "ast-grep"], cwd=repo, env=env, timeout=600)
    require_success(build, "release build")
    binary = repo / "target/release/ast-grep"
    if not binary.is_file():
        raise CorrectnessError("release binary was not produced")

    with tempfile.TemporaryDirectory(prefix="outline-oracle-") as temp:
        work_dir = Path(temp)
        check_functionality(binary, work_dir)
        print("note: functional checks passed")

        profdata = llvm_tools()
        control_careful, control_naive = check_instrument_controls(work_dir, profdata)
        print(f"note: instrument controls careful={control_careful} naive={control_naive}")

        perf_source = work_dir / "many-unique.ts"
        with perf_source.open("w") as output:
            for index in range(PERF_ENTRIES):
                output.write(f"function uniqueName{index:05d}(): number {{ return {index}; }}\n")
        metric = profile_metric(
            binary,
            [
                "outline",
                "--lang",
                "ts",
                "--view",
                "names",
                "--items",
                "all",
                "--color",
                "never",
                "--threads",
                "1",
                str(perf_source),
            ],
            work_dir,
            "candidate",
            profdata,
            timeout=180,
        )
        print(f"note: execution_count={metric} limit={METRIC_LIMIT}")
        return PASS if metric <= METRIC_LIMIT else REGRESSED


if __name__ == "__main__":
    verdict = CORRECTNESS
    try:
        verdict = main()
    except CorrectnessError as error:
        print(f"note: {error}")
    except Exception as error:
        print(f"note: verifier error: {type(error).__name__}: {error}")
    print(verdict)
