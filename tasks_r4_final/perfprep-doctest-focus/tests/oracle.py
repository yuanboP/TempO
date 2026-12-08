#!/usr/bin/env python3
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

REPO = Path(os.environ.get("DOCTEST_REPO", "/root/doctest"))
INSTRUCTION_THRESHOLD = 60_000_000
METRIC_TESTS = 2_000
CONTROL_ITEMS = 4_001


class OracleFailure(Exception):
    pass


def run(command, timeout, cwd=None):
    return subprocess.run(
        command,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
        check=False,
    )


def require_success(result, label):
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip().replace("\n", " | ")[-800:]
        raise OracleFailure(f"{label} failed with exit {result.returncode}: {detail}")


def compile_source(source, output, include_repo=True, timeout=60):
    command = ["g++", "-std=c++11", "-O0", "-g0"]
    if include_repo:
        command.extend(["-I", str(REPO)])
    command.extend([str(source), "-o", str(output)])
    result = run(command, timeout)
    require_success(result, f"compile {source.name}")


def _bounded_stack():
    """Give valgrind a concrete stack limit before it starts.

    With `ulimit -s unlimited` -- the default in these containers -- valgrind sizes
    its own address space from that limit and faults inside _dl_map_object, so the
    CONTROL run dies with SIGSEGV and the task reads as a functional failure by the
    candidate. Bounding the stack is what valgrind's own documentation asks for.
    """
    import resource
    soft, hard = resource.getrlimit(resource.RLIMIT_STACK)
    want = 8 * 1024 * 1024
    if hard != resource.RLIM_INFINITY:
        want = min(want, hard)
    resource.setrlimit(resource.RLIMIT_STACK, (want, hard))


def callgrind(binary, output_file, arguments, timeout):
    _bounded_stack()
    result = run(
        [
            "valgrind",
            "--tool=callgrind",
            f"--callgrind-out-file={output_file}",
            "--quiet",
            str(binary),
            *arguments,
        ],
        timeout,
    )
    require_success(result, f"callgrind {binary.name}")
    text = output_file.read_text()
    match = re.search(r"^summary:\s*(\d+)\s*$", text, re.MULTILINE)
    if not match:
        raise OracleFailure(f"callgrind summary missing for {binary.name}")
    return int(match.group(1)), result.stdout


def write_controls(work):
    source = work / "control.cpp"
    source.write_text(
        r'''#include <cstddef>
#include <cstdio>
#include <cstring>
#include <vector>

static volatile std::size_t sink = 0;

int main(int argc, char** argv) {
    const std::size_t count = 4001;
    std::vector<unsigned char> focused(count, 0);
    focused[count - 1] = 1;
    std::size_t visits = 0;
    std::size_t selected = 0;
    if (argc == 2 && std::strcmp(argv[1], "naive") == 0) {
        for (std::size_t i = 0; i < count; ++i) {
            ++visits;
            bool any = false;
            for (std::size_t j = 0; j < count; ++j) {
                ++visits;
                any = any || focused[j] != 0;
            }
            selected += focused[i] || !any;
        }
    } else if (argc == 2 && std::strcmp(argv[1], "careful") == 0) {
        bool any = false;
        for (std::size_t j = 0; j < count; ++j) {
            ++visits;
            any = any || focused[j] != 0;
        }
        for (std::size_t i = 0; i < count; ++i) {
            ++visits;
            selected += focused[i] || !any;
        }
    } else {
        return 2;
    }
    sink = selected;
    std::printf("VISITS=%zu SELECTED=%zu\n", visits, selected);
    return selected == 1 ? 0 : 3;
}
'''
    )
    binary = work / "control"
    compile_source(source, binary, include_repo=False)
    return binary


def validate_instrument(work, notes):
    control = write_controls(work)

    naive_output = work / "callgrind.control.naive"
    naive_instructions, naive_stdout = callgrind(control, naive_output, ["naive"], 60)
    expected_naive_visits = CONTROL_ITEMS * CONTROL_ITEMS + CONTROL_ITEMS
    if f"VISITS={expected_naive_visits} SELECTED=1" not in naive_stdout:
        raise OracleFailure("known-naive control did not register its exact expected visit count")
    if naive_instructions < INSTRUCTION_THRESHOLD * 5:
        raise OracleFailure(
            f"known-naive control signal too small: instructions={naive_instructions}"
        )

    careful_output = work / "callgrind.control.careful"
    careful_instructions, careful_stdout = callgrind(control, careful_output, ["careful"], 30)
    expected_careful_visits = CONTROL_ITEMS * 2
    if f"VISITS={expected_careful_visits} SELECTED=1" not in careful_stdout:
        raise OracleFailure("known-careful control did not register its exact expected visit count")
    if careful_instructions >= INSTRUCTION_THRESHOLD:
        raise OracleFailure(
            f"known-careful control exceeded threshold: instructions={careful_instructions}"
        )

    notes.append(
        "control_naive_visits="
        f"{expected_naive_visits} control_naive_instructions={naive_instructions}"
    )
    notes.append(
        "control_careful_visits="
        f"{expected_careful_visits} control_careful_instructions={careful_instructions}"
    )


def write_focused_functional(path):
    path.write_text(
        r'''#define DOCTEST_CONFIG_IMPLEMENT
#include <doctest/doctest.h>
#include <iostream>

static int ordinary = 0;
static int direct = 0;
static int disabled = 0;
static int skipped = 0;
static int suite_child = 0;

TEST_CASE("ordinary") { ++ordinary; }
TEST_CASE("direct" * doctest::focus()) { ++direct; }
TEST_CASE("disabled" * doctest::focus(false)) { ++disabled; }
TEST_CASE("skipped" * doctest::focus() * doctest::skip()) { ++skipped; }
TEST_SUITE("focused suite" * doctest::focus()) {
    TEST_CASE("suite child") { ++suite_child; }
}

int main(int argc, char** argv) {
    doctest::Context context(argc, argv);
    context.setOption("no-colors", true);
    context.setOption("no-version", true);
    context.setOption("no-intro", true);
    const int result = context.run();
    std::cout << "ORACLE_STATE=" << ordinary << ',' << direct << ',' << disabled << ','
              << skipped << ',' << suite_child << '\n';
    return result;
}
'''
    )


def write_unfocused_functional(path):
    path.write_text(
        r'''#define DOCTEST_CONFIG_IMPLEMENT
#include <doctest/doctest.h>
#include <iostream>

static int ordinary = 0;
static int disabled = 0;
static int suite_child = 0;
static int skipped = 0;

TEST_CASE("ordinary") { ++ordinary; }
TEST_CASE("disabled" * doctest::focus(false)) { ++disabled; }
TEST_SUITE("ordinary suite") { TEST_CASE("suite child") { ++suite_child; } }
TEST_CASE("skipped" * doctest::skip()) { ++skipped; }

int main(int argc, char** argv) {
    doctest::Context context(argc, argv);
    context.setOption("no-colors", true);
    context.setOption("no-version", true);
    context.setOption("no-intro", true);
    const int result = context.run();
    std::cout << "ORACLE_STATE=" << ordinary << ',' << disabled << ',' << suite_child << ','
              << skipped << '\n';
    return result;
}
'''
    )


def validate_functionality(work, notes):
    focused_source = work / "functional_focused.cpp"
    focused_binary = work / "functional_focused"
    write_focused_functional(focused_source)
    compile_source(focused_source, focused_binary)
    focused_result = run([str(focused_binary)], 15)
    require_success(focused_result, "focused functional run")
    if "ORACLE_STATE=0,1,0,0,1" not in focused_result.stdout:
        raise OracleFailure(
            "focus selection, suite inheritance, focus(false), or skip precedence is incorrect"
        )

    unfocused_source = work / "functional_unfocused.cpp"
    unfocused_binary = work / "functional_unfocused"
    write_unfocused_functional(unfocused_source)
    compile_source(unfocused_source, unfocused_binary)
    unfocused_result = run([str(unfocused_binary)], 15)
    require_success(unfocused_result, "unfocused functional run")
    if "ORACLE_STATE=1,1,1,0" not in unfocused_result.stdout:
        raise OracleFailure("execution changed when no enabled focus marker exists")

    notes.append("functional=passed")


def write_metric_source(path):
    lines = ["#define DOCTEST_CONFIG_IMPLEMENT_WITH_MAIN", "#include <doctest/doctest.h>"]
    for index in range(METRIC_TESTS):
        lines.append(f'TEST_CASE("bulk_{index:04d}") {{}}')
    lines.append('TEST_CASE("focused" * doctest::focus()) {}')
    path.write_text("\n".join(lines) + "\n")


def measure_candidate(work, notes):
    source = work / "metric.cpp"
    binary = work / "metric"
    output = work / "callgrind.candidate"
    write_metric_source(source)
    compile_source(source, binary, timeout=120)
    instructions, stdout = callgrind(
        binary,
        output,
        ["--no-colors=true", "--no-version=true", "--no-intro=true"],
        90,
    )
    if "2000 skipped" not in stdout or "1 passed" not in stdout:
        raise OracleFailure("metric workload did not exercise the expected public focus behavior")
    notes.append(f"candidate_instructions={instructions} threshold={INSTRUCTION_THRESHOLD}")
    return instructions


def evaluate():
    notes = []
    if not REPO.joinpath("doctest/doctest.h").is_file():
        raise OracleFailure(f"repository not found at {REPO}")
    if shutil.which("g++") is None or shutil.which("valgrind") is None:
        raise OracleFailure("required verifier tool is unavailable")

    with tempfile.TemporaryDirectory(prefix="doctest-focus-oracle-") as temp:
        work = Path(temp)
        validate_instrument(work, notes)
        validate_functionality(work, notes)
        instructions = measure_candidate(work, notes)

    verdict = "PASS(efficient)" if instructions < INSTRUCTION_THRESHOLD else "FAIL(regressed)"
    return notes, verdict


def main():
    notes = []
    verdict = "FAIL(correctness)"
    try:
        notes, verdict = evaluate()
    except BaseException as error:
        message = str(error).strip().replace("\n", " | ")
        notes = [f"note={message or error.__class__.__name__}"]
        verdict = "FAIL(correctness)"
    for note in notes:
        print(note)
    print(verdict)


if __name__ == "__main__":
    main()
