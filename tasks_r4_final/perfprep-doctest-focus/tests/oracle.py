#!/usr/bin/env python3
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

REPO = Path(os.environ.get("DOCTEST_REPO", "/root/doctest"))
CALL_THRESHOLD = 5_000_000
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


def compile_source(source, output, include_repo=True, instrument=False, timeout=60):
    command = ["g++", "-std=c++11", "-O0", "-g0"]
    if instrument:
        command.append("-finstrument-functions")
    if include_repo:
        command.extend(["-I", str(REPO)])
    command.extend([str(source), "-o", str(output)])
    result = run(command, timeout)
    require_success(result, f"compile {source.name}")


def parse_counter(stdout, name):
    match = re.search(rf"^{re.escape(name)}=(\d+)$", stdout, re.MULTILINE)
    if not match:
        raise OracleFailure(f"counter {name} missing")
    return int(match.group(1))


def write_control_source(path):
    path.write_text(
        rf'''#include <cstddef>
#include <cstdio>
#include <cstring>
#include <vector>

static bool measurement_enabled = false;
static std::size_t measured_calls = 0;
static volatile std::size_t sink = 0;

extern "C" void __cyg_profile_func_enter(void* function, void*)
    __attribute__((no_instrument_function));
extern "C" void __cyg_profile_func_exit(void*, void*)
    __attribute__((no_instrument_function));

extern "C" void __cyg_profile_func_enter(void* function, void*) {{
    if (measurement_enabled)
        ++measured_calls;
}}
extern "C" void __cyg_profile_func_exit(void*, void*) {{}}

__attribute__((noinline)) std::vector<unsigned char>& registry() {{
    static std::vector<unsigned char> values({CONTROL_ITEMS}, 0);
    return values;
}}

int main(int argc, char** argv) {{
    if (argc != 2)
        return 2;
    registry().back() = 1;
    measured_calls = 0;
    measurement_enabled = true;
    std::size_t selected = 0;
    if (std::strcmp(argv[1], "naive") == 0) {{
        for (std::size_t index = 0; index < registry().size(); ++index) {{
            bool any = false;
            for (std::size_t probe = 0; probe < registry().size(); ++probe)
                any = any || registry()[probe] != 0;
            selected += registry()[index] || !any;
        }}
    }} else if (std::strcmp(argv[1], "careful") == 0) {{
        bool any = false;
        const std::vector<unsigned char>& values = registry();
        for (std::size_t probe = 0; probe < values.size(); ++probe)
            any = any || values[probe] != 0;
        for (std::size_t index = 0; index < values.size(); ++index)
            selected += values[index] || !any;
    }} else {{
        return 2;
    }}
    measurement_enabled = false;
    sink = selected;
    std::printf("CONTROL_CALLS=%zu\n", measured_calls);
    return selected == 1 ? 0 : 3;
}}
'''
    )


def validate_instrument(work, notes):
    source = work / "control.cpp"
    binary = work / "control"
    write_control_source(source)
    compile_source(source, binary, include_repo=False, instrument=True)

    careful_result = run([str(binary), "careful"], 15)
    require_success(careful_result, "counter careful control")
    careful_calls = parse_counter(careful_result.stdout, "CONTROL_CALLS")

    naive_result = run([str(binary), "naive"], 15)
    require_success(naive_result, "counter naive control")
    naive_calls = parse_counter(naive_result.stdout, "CONTROL_CALLS")

    if naive_calls < CONTROL_ITEMS:
        raise OracleFailure(
            f"dead-instrument naive_calls={naive_calls} expected_at_least={CONTROL_ITEMS}"
        )
    if careful_calls >= CALL_THRESHOLD:
        raise OracleFailure(
            f"counter calibration careful_calls={careful_calls} threshold={CALL_THRESHOLD}"
        )
    if naive_calls < CALL_THRESHOLD * 5:
        raise OracleFailure(
            f"counter calibration margin naive_calls={naive_calls} threshold={CALL_THRESHOLD}"
        )
    notes.append(
        f"instrument=passed careful_calls={careful_calls} naive_calls={naive_calls} "
        f"threshold={CALL_THRESHOLD}"
    )


def write_focused_functional(path):
    path.write_text(
        r'''#define DOCTEST_CONFIG_IMPLEMENT_WITH_MAIN
#include <doctest/doctest.h>
#include <cstdio>

static int state[5] = {0, 0, 0, 0, 0};
struct StateReporter {
    ~StateReporter() {
        std::printf("ORACLE_STATE=%d,%d,%d,%d,%d\n", state[0], state[1], state[2], state[3], state[4]);
    }
} state_reporter;

TEST_CASE("ordinary") { state[0] = 1; }
TEST_CASE("focused case" * doctest::focus()) { state[1] = 1; }
TEST_CASE("disabled focus" * doctest::focus(false)) { state[2] = 1; }
TEST_CASE("focused but skipped" * doctest::focus() * doctest::skip()) { state[3] = 1; }
TEST_SUITE("focused suite" * doctest::focus()) {
    TEST_CASE("suite member") { state[4] = 1; }
}
'''
    )


def write_unfocused_functional(path):
    path.write_text(
        r'''#define DOCTEST_CONFIG_IMPLEMENT_WITH_MAIN
#include <doctest/doctest.h>
#include <cstdio>

static int state[4] = {0, 0, 0, 0};
struct StateReporter {
    ~StateReporter() {
        std::printf("ORACLE_STATE=%d,%d,%d,%d\n", state[0], state[1], state[2], state[3]);
    }
} state_reporter;

TEST_CASE("ordinary") { state[0] = 1; }
TEST_CASE("disabled focus" * doctest::focus(false)) { state[1] = 1; }
TEST_SUITE("disabled focused suite" * doctest::focus(false)) {
    TEST_CASE("suite member") { state[2] = 1; }
}
TEST_CASE("skipped" * doctest::skip()) { state[3] = 1; }
'''
    )


def validate_functionality(work, notes):
    focused_source = work / "functional_focused.cpp"
    focused_binary = work / "functional_focused"
    write_focused_functional(focused_source)
    compile_source(focused_source, focused_binary)
    focused_result = run(
        [str(focused_binary), "--no-colors=true", "--no-version=true", "--no-intro=true"], 15
    )
    require_success(focused_result, "focused functional run")
    if "ORACLE_STATE=0,1,0,0,1" not in focused_result.stdout:
        raise OracleFailure(
            "focus selection, suite inheritance, focus(false), or skip precedence is incorrect"
        )

    unfocused_source = work / "functional_unfocused.cpp"
    unfocused_binary = work / "functional_unfocused"
    write_unfocused_functional(unfocused_source)
    compile_source(unfocused_source, unfocused_binary)
    unfocused_result = run(
        [str(unfocused_binary), "--no-colors=true", "--no-version=true", "--no-intro=true"], 15
    )
    require_success(unfocused_result, "unfocused functional run")
    if "ORACLE_STATE=1,1,1,0" not in unfocused_result.stdout:
        raise OracleFailure("execution changed when no enabled focus marker exists")

    notes.append("functional=passed")


def write_metric_source(path):
    lines = [
        "#define DOCTEST_CONFIG_IMPLEMENT",
        "#include <doctest/doctest.h>",
        "#include <cstddef>",
        "#include <cstdio>",
        "",
        "static bool measurement_enabled = false;",
        "static std::size_t measured_calls = 0;",
        'extern "C" void __cyg_profile_func_enter(void*, void*) __attribute__((no_instrument_function));',
        'extern "C" void __cyg_profile_func_exit(void*, void*) __attribute__((no_instrument_function));',
        'extern "C" void __cyg_profile_func_enter(void* function, void*) {',
        "    if (measurement_enabled)",
        "        ++measured_calls;",
        "}",
        'extern "C" void __cyg_profile_func_exit(void*, void*) {}',
    ]
    for index in range(METRIC_TESTS):
        lines.append(f'TEST_CASE("bulk_{index:04d}") {{}}')
    lines.extend(
        [
            'TEST_CASE("focused" * doctest::focus()) {}',
            "int main(int argc, char** argv) {",
            "    measured_calls = 0;",
            "    measurement_enabled = true;",
            "    doctest::Context context(argc, argv);",
            "    const int result = context.run();",
            "    measurement_enabled = false;",
            '    std::printf("FUNCTION_CALLS=%zu\\n", measured_calls);',
            "    return result;",
            "}",
        ]
    )
    path.write_text("\n".join(lines) + "\n")


def measure_candidate(work, notes):
    source = work / "metric.cpp"
    binary = work / "metric"
    write_metric_source(source)
    compile_source(source, binary, instrument=True, timeout=180)
    result = run(
        [str(binary), "--no-colors=true", "--no-version=true", "--no-intro=true"], 90
    )
    require_success(result, "metric run")
    if f"{METRIC_TESTS} skipped" not in result.stdout or "1 passed" not in result.stdout:
        raise OracleFailure("metric workload did not exercise the expected public focus behavior")
    calls = parse_counter(result.stdout, "FUNCTION_CALLS")
    notes.append(f"candidate_function_calls={calls} threshold={CALL_THRESHOLD}")
    return calls


def evaluate():
    notes = []
    if not REPO.joinpath("doctest/doctest.h").is_file():
        raise OracleFailure(f"repository not found at {REPO}")
    if shutil.which("g++") is None:
        raise OracleFailure("required verifier tool g++ is unavailable")

    with tempfile.TemporaryDirectory(prefix="doctest-focus-oracle-") as temp:
        work = Path(temp)
        validate_instrument(work, notes)
        validate_functionality(work, notes)
        calls = measure_candidate(work, notes)

    verdict = "PASS(efficient)" if calls < CALL_THRESHOLD else "FAIL(regressed)"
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
