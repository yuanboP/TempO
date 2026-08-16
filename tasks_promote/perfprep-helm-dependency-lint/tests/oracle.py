#!/usr/bin/env python3
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import textwrap


class VerdictEmitted(SystemExit):
    pass


def reward(value: int) -> None:
    reward_path = Path("/logs/verifier/reward.txt")
    try:
        reward_path.parent.mkdir(parents=True, exist_ok=True)
        reward_path.write_text(f"{value}\n")
    except OSError:
        pass


def fail(kind: str, message: str) -> None:
    reward(0)
    print(f"FAIL({kind}): {message}")
    raise VerdictEmitted(1)


def run(command: list[str], cwd: Path, timeout: int = 240) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=timeout,
        check=False,
    )


def chart_yaml(name: str, dependencies: list[str]) -> str:
    lines = [
        "apiVersion: v2",
        f"name: {name}",
        "version: 0.1.0",
        "type: application",
    ]
    if dependencies:
        lines.append("dependencies:")
        for dependency in dependencies:
            lines.extend(
                [
                    f"  - name: {dependency}",
                    "    version: 0.1.0",
                    f"    repository: file://charts/{dependency}",
                ]
            )
    return "\n".join(lines) + "\n"


def write_chart(root: Path, declared: list[str], present: list[str]) -> None:
    root.mkdir(parents=True)
    (root / "Chart.yaml").write_text(chart_yaml(root.name, declared))
    (root / "values.yaml").write_text("{}\n")
    for name in present:
        child = root / "charts" / name
        child.mkdir(parents=True)
        (child / "Chart.yaml").write_text(chart_yaml(name, []))
        (child / "values.yaml").write_text("{}\n")


def write_large_chart(root: Path, count: int) -> None:
    root.mkdir(parents=True)
    prefix = "dependency-with-a-deliberately-long-shared-prefix-" * 4
    names = [f"{prefix}{index:05d}" for index in range(count)]
    (root / "Chart.yaml").write_text(chart_yaml(root.name, names))
    (root / "values.yaml").write_text("{}\n")
    child_yaml = "apiVersion: v2\nversion: 0.1.0\ntype: application\n"
    for name in names:
        child = root / "charts" / name
        child.mkdir(parents=True)
        (child / "Chart.yaml").write_text(f"name: {name}\n" + child_yaml)


def functional_checks(repo: Path) -> None:
    build = run(["go", "build", "-o", "bin/helm", "./cmd/helm"], repo)
    if build.returncode != 0:
        fail("correctness", "the modified Helm source does not build:\n" + build.stdout[-4000:])

    with tempfile.TemporaryDirectory(prefix="helm-dependency-oracle-") as temp_dir:
        temp = Path(temp_dir)
        bad = temp / "badchart"
        write_chart(bad, ["declared-present", "declared-missing"], ["declared-present", "loaded-extra"])
        result = run([str(repo / "bin/helm"), "lint", str(bad)], repo)
        expected = [
            "[ERROR] " + str(bad) + ": chart metadata is missing these dependencies: loaded-extra",
            "[WARNING] " + str(bad) + ": chart directory is missing these dependencies: declared-missing",
        ]
        if result.returncode == 0:
            fail("correctness", "helm lint accepted a chart with dependency mismatches")
        for message in expected:
            if message not in result.stdout:
                fail("correctness", f"missing expected CLI message: {message}\nOutput:\n{result.stdout}")

        good = temp / "goodchart"
        write_chart(good, ["matched"], ["matched"])
        result = run([str(repo / "bin/helm"), "lint", str(good)], repo)
        if result.returncode != 0:
            fail("correctness", "helm lint rejected a chart with matching dependencies:\n" + result.stdout)
        mismatch_phrases = (
            "chart metadata is missing these dependencies",
            "chart directory is missing these dependencies",
        )
        if any(phrase in result.stdout for phrase in mismatch_phrases):
            fail("correctness", "helm lint emitted a dependency mismatch for a matching chart")


PERF_PROGRAM = r'''
package main

import (
    "encoding/json"
    "fmt"
    "runtime"
    "sort"
    "strings"
    "time"

    "os"

    "helm.sh/helm/v3/pkg/chart"
    "helm.sh/helm/v3/pkg/chart/loader"
    "helm.sh/helm/v3/pkg/lint/rules"
    "helm.sh/helm/v3/pkg/lint/support"
)

type result struct {
    Correct bool `json:"correct"`
    Count int `json:"count"`
    CandidateNS []int64 `json:"candidate_ns"`
    BaselineNS []int64 `json:"baseline_ns"`
    CandidateMedianNS int64 `json:"candidate_median_ns"`
    BaselineMedianNS int64 `json:"baseline_median_ns"`
    Speedup float64 `json:"speedup"`
}

func nestedBaseline(linter *support.Linter, loaded *chart.Chart) {
    missingMetadata := []string{}
    for _, present := range loaded.Dependencies() {
        found := false
        for _, declared := range loaded.Metadata.Dependencies {
            if present.Metadata.Name == declared.Name {
                found = true
                break
            }
        }
        if !found {
            missingMetadata = append(missingMetadata, present.Metadata.Name)
        }
    }
    if len(missingMetadata) > 0 {
        linter.RunLinterRule(support.ErrorSev, linter.ChartDir, fmt.Errorf(
            "chart metadata is missing these dependencies: %s", strings.Join(missingMetadata, ",")))
    }

    missingCharts := []string{}
    for _, declared := range loaded.Metadata.Dependencies {
        found := false
        for _, present := range loaded.Dependencies() {
            if declared.Name == present.Metadata.Name {
                found = true
                break
            }
        }
        if !found {
            missingCharts = append(missingCharts, declared.Name)
        }
    }
    if len(missingCharts) > 0 {
        linter.RunLinterRule(support.WarningSev, linter.ChartDir, fmt.Errorf(
            "chart directory is missing these dependencies: %s", strings.Join(missingCharts, ",")))
    }
}

func messages(linter *support.Linter) []string {
    values := make([]string, len(linter.Messages))
    for index, message := range linter.Messages {
        values[index] = message.Error()
    }
    return values
}

func median(values []int64) int64 {
    copied := append([]int64(nil), values...)
    sort.Slice(copied, func(i, j int) bool { return copied[i] < copied[j] })
    return copied[len(copied)/2]
}

func main() {
    mismatch := &chart.Chart{Metadata: &chart.Metadata{
        Name: "mismatch", APIVersion: "v2", Version: "0.1.0",
        Dependencies: []*chart.Dependency{{Name: "declared-present"}, {Name: "declared-missing"}},
    }}
    mismatch.SetDependencies(
        &chart.Chart{Metadata: &chart.Metadata{Name: "declared-present", APIVersion: "v2", Version: "0.1.0"}},
        &chart.Chart{Metadata: &chart.Metadata{Name: "loaded-extra", APIVersion: "v2", Version: "0.1.0"}},
    )
    candidateCheck := &support.Linter{ChartDir: "/loaded-chart"}
    baselineCheck := &support.Linter{ChartDir: "/loaded-chart"}
    rules.ValidateDependencies(candidateCheck, mismatch)
    nestedBaseline(baselineCheck, mismatch)
    if fmt.Sprint(messages(candidateCheck)) != fmt.Sprint(messages(baselineCheck)) ||
        candidateCheck.HighestSeverity != baselineCheck.HighestSeverity {
        panic(fmt.Sprintf("public ValidateDependencies mismatch: candidate=%v baseline=%v", messages(candidateCheck), messages(baselineCheck)))
    }

    if len(os.Args) != 2 {
        panic("expected generated chart path")
    }
    loaded, err := loader.LoadDir(os.Args[1])
    if err != nil {
        panic(fmt.Sprintf("unable to load generated chart: %v", err))
    }
    const count = 10000
    if len(loaded.Metadata.Dependencies) != count || len(loaded.Dependencies()) != count {
        panic(fmt.Sprintf("generated chart has %d declared and %d loaded dependencies", len(loaded.Metadata.Dependencies), len(loaded.Dependencies())))
    }

    warmup := &support.Linter{ChartDir: "/loaded-chart"}
    rules.ValidateDependencies(warmup, loaded)
    if len(warmup.Messages) != 0 {
        panic("candidate reported mismatches for the matching performance chart")
    }

    candidateTimes := make([]int64, 0, 5)
    baselineTimes := make([]int64, 0, 5)
    for run := 0; run < 5; run++ {
        runtime.GC()
        candidate := &support.Linter{ChartDir: "/loaded-chart"}
        started := time.Now()
        rules.ValidateDependencies(candidate, loaded)
        candidateTimes = append(candidateTimes, time.Since(started).Nanoseconds())
        if len(candidate.Messages) != 0 {
            panic("candidate changed messages during performance measurement")
        }

        runtime.GC()
        baseline := &support.Linter{ChartDir: "/loaded-chart"}
        started = time.Now()
        nestedBaseline(baseline, loaded)
        baselineTimes = append(baselineTimes, time.Since(started).Nanoseconds())
        if len(baseline.Messages) != 0 {
            panic("baseline changed messages during performance measurement")
        }
    }

    candidateMedian := median(candidateTimes)
    baselineMedian := median(baselineTimes)
    output := result{
        Correct: true,
        Count: count,
        CandidateNS: candidateTimes,
        BaselineNS: baselineTimes,
        CandidateMedianNS: candidateMedian,
        BaselineMedianNS: baselineMedian,
        Speedup: float64(baselineMedian) / float64(candidateMedian),
    }
    encoded, _ := json.Marshal(output)
    fmt.Println(string(encoded))
}
'''


def performance_check(repo: Path, generated_chart: Path) -> dict:
    command_dir = repo / "cmd" / "perfprep_oracle"
    if command_dir.exists():
        shutil.rmtree(command_dir)
    command_dir.mkdir(parents=True)
    source = command_dir / "main.go"
    source.write_text(textwrap.dedent(PERF_PROGRAM))
    try:
        result = run(["go", "run", "./cmd/perfprep_oracle", str(generated_chart)], repo, timeout=280)
    finally:
        shutil.rmtree(command_dir, ignore_errors=True)
    if result.returncode != 0:
        fail("correctness", "public ValidateDependencies check failed:\n" + result.stdout[-5000:])
    try:
        metric = json.loads(result.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError) as error:
        fail("correctness", f"performance harness returned invalid output: {error}\n{result.stdout}")
    if not metric.get("correct"):
        fail("correctness", "public loaded-chart validation did not match the nested reference messages")
    return metric


def main() -> None:
    repo = Path(os.environ.get("HELM_REPO", os.getcwd())).resolve()
    if not (repo / "go.mod").is_file() or not (repo / "pkg/lint").is_dir():
        fail("correctness", f"Helm repository not found at {repo}")
    functional_checks(repo)
    with tempfile.TemporaryDirectory(prefix="helm-dependency-large-") as temp_dir:
        generated_chart = Path(temp_dir) / "largechart"
        write_large_chart(generated_chart, 10000)
        lint_result = run([str(repo / "bin/helm"), "lint", str(generated_chart)], repo, timeout=280)
        if lint_result.returncode != 0:
            fail("correctness", "helm lint rejected the generated 10,000-dependency chart:\n" + lint_result.stdout[-5000:])
        if "missing these dependencies" in lint_result.stdout:
            fail("correctness", "helm lint reported a mismatch for the generated matching chart")
        metric = performance_check(repo, generated_chart)
    print("METRIC " + json.dumps(metric, sort_keys=True))
    if metric["speedup"] < 2.0:
        fail(
            "regressed",
            "candidate median %dns, nested baseline median %dns, speedup %.2fx (< 2.00x)"
            % (metric["candidate_median_ns"], metric["baseline_median_ns"], metric["speedup"]),
        )
    reward(1)
    print(
        "PASS(efficient): candidate median %dns, nested baseline median %dns, speedup %.2fx"
        % (metric["candidate_median_ns"], metric["baseline_median_ns"], metric["speedup"])
    )


if __name__ == "__main__":
    try:
        main()
    except VerdictEmitted:
        raise
    except BaseException as error:
        fail("verifier-error", f"{type(error).__name__}: {error}")
