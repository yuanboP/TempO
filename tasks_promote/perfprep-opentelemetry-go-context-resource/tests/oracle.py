#!/usr/bin/env python3
from __future__ import annotations

import os
from pathlib import Path
import re
import subprocess
import sys

CANONICAL = {"PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)"}
CALLS = 30
THRESHOLD = 12
INNER_TIMEOUT_SECONDS = 180

TEST_SOURCE = r'''package resource

import (
    "context"
    "fmt"
    "os"
    "sync"
    "sync/atomic"
    "testing"

    "go.opentelemetry.io/otel/attribute"
    semconv "go.opentelemetry.io/otel/semconv/v1.40.0"
)

type harborContextKey struct{}
type harborCountingDetector struct{ calls *atomic.Int64 }

func (d harborCountingDetector) Detect(context.Context) (*Resource, error) {
    d.calls.Add(1)
    return Empty(), nil
}

var harborDetectorCalls atomic.Int64
var harborDefaultContextMatches atomic.Int64
var harborEnvironmentContextMatches atomic.Int64

func harborRecordDetector(ctx context.Context) {
    harborDetectorCalls.Add(1)
    if ctx.Value(harborContextKey{}) == "default-marker" {
        harborDefaultContextMatches.Add(1)
    }
}

func harborRecordEnvironmentContext(ctx context.Context) {
    if ctx.Value(harborContextKey{}) == "environment-marker" {
        harborEnvironmentContextMatches.Add(1)
    }
}

func TestHarborControls(t *testing.T) {
    ctx := context.Background()
    harborDetectorCalls.Store(0)
    var naiveCalls atomic.Int64
    detectors := []Detector{
        harborCountingDetector{calls: &naiveCalls},
        harborCountingDetector{calls: &naiveCalls},
        harborCountingDetector{calls: &naiveCalls},
    }
    for range 30 {
        if _, err := Detect(ctx, detectors...); err != nil {
            t.Fatalf("known-naive Detect: %v", err)
        }
    }
    if got := naiveCalls.Load(); got != 90 {
        t.Fatalf("dead control detector: known-naive=%d want=90", got)
    }
    if got := harborDetectorCalls.Load(); got != 90 {
        t.Fatalf("dead grading counter: known-naive=%d want=90", got)
    }

    harborDetectorCalls.Store(0)
    var carefulCalls atomic.Int64
    carefulDetectors := []Detector{
        harborCountingDetector{calls: &carefulCalls},
        harborCountingDetector{calls: &carefulCalls},
        harborCountingDetector{calls: &carefulCalls},
    }
    var once sync.Once
    for range 30 {
        once.Do(func() {
            if _, err := Detect(ctx, carefulDetectors...); err != nil {
                t.Errorf("known-careful Detect: %v", err)
            }
        })
    }
    if got := carefulCalls.Load(); got != 3 {
        t.Fatalf("dead control detector: known-careful=%d want=3", got)
    }
    if got := harborDetectorCalls.Load(); got != 3 {
        t.Fatalf("dead grading counter: known-careful=%d want=3", got)
    }
    fmt.Printf("HARBOR_CONTROLS=naive:%d,careful:%d\n", naiveCalls.Load(), carefulCalls.Load())
}

func TestHarborEnvironmentFunctional(t *testing.T) {
    t.Setenv("OTEL_RESOURCE_ATTRIBUTES", "harbor.key=harbor-value")
    t.Setenv("OTEL_SERVICE_NAME", "harbor-service")
    harborEnvironmentContextMatches.Store(0)
    ctx := context.WithValue(context.Background(), harborContextKey{}, "environment-marker")
    got := EnvironmentWithContext(ctx)
    attrs := got.Set()
    value, ok := attrs.Value(attribute.Key("harbor.key"))
    if !ok || value.AsString() != "harbor-value" {
        t.Fatalf("EnvironmentWithContext missing environment attribute: %v", got.Attributes())
    }
    value, ok = attrs.Value(semconv.ServiceNameKey)
    if !ok || value.AsString() != "harbor-service" {
        t.Fatalf("EnvironmentWithContext missing service name: %v", got.Attributes())
    }
    if harborEnvironmentContextMatches.Load() != 1 {
        t.Fatalf("EnvironmentWithContext did not forward supplied context")
    }

    background := Environment()
    if value, ok := background.Set().Value(attribute.Key("harbor.key")); !ok || value.AsString() != "harbor-value" {
        t.Fatalf("Environment compatibility failed: %v", background.Attributes())
    }
}

func TestHarborDefaultFunctional(t *testing.T) {
    os.Unsetenv("OTEL_RESOURCE_ATTRIBUTES")
    os.Unsetenv("OTEL_SERVICE_NAME")
    t.Setenv("OTEL_GO_X_RESOURCE", "false")
    harborDefaultContextMatches.Store(0)
    ctx := context.WithValue(context.Background(), harborContextKey{}, "default-marker")
    first := DefaultWithContext(ctx)
    if first == nil {
        t.Fatal("DefaultWithContext returned nil")
    }
    attrs := first.Set()
    if value, ok := attrs.Value(semconv.TelemetrySDKNameKey); !ok || value.AsString() != "opentelemetry" {
        t.Fatalf("DefaultWithContext missing telemetry SDK name: %v", first.Attributes())
    }
    if _, ok := attrs.Value(semconv.ServiceNameKey); !ok {
        t.Fatalf("DefaultWithContext missing service name: %v", first.Attributes())
    }
    if harborDefaultContextMatches.Load() == 0 {
        t.Fatal("DefaultWithContext did not forward supplied context")
    }
    if second := Default(); second != first {
        t.Fatal("Default compatibility did not return the initialized default resource")
    }
}

func TestHarborMetric(t *testing.T) {
    os.Unsetenv("OTEL_RESOURCE_ATTRIBUTES")
    os.Unsetenv("OTEL_SERVICE_NAME")
    t.Setenv("OTEL_GO_X_RESOURCE", "false")
    harborDetectorCalls.Store(0)
    for range 30 {
        if got := DefaultWithContext(context.Background()); got == nil {
            t.Fatal("DefaultWithContext returned nil")
        }
    }
    fmt.Printf("HARBOR_METRIC=%d\n", harborDetectorCalls.Load())
}
'''

class CorrectnessFailure(Exception):
    pass


def run_test(repo: Path, name: str) -> str:
    env = os.environ.copy()
    env.update({
        "GOTOOLCHAIN": "local",
        "OTEL_GO_X_RESOURCE": "false",
        "OTEL_RESOURCE_ATTRIBUTES": "",
        "OTEL_SERVICE_NAME": "",
    })
    try:
        completed = subprocess.run(
            ["go", "test", "./resource", "-run", f"^{name}$", "-count=1", "-v"],
            cwd=repo / "sdk",
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=INNER_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise CorrectnessFailure(f"{name} timed out after {INNER_TIMEOUT_SECONDS}s") from exc
    if completed.returncode != 0:
        tail = " | ".join(completed.stdout.strip().splitlines()[-8:])
        raise CorrectnessFailure(f"{name} failed: {tail}")
    return completed.stdout


def extract_int(output: str, label: str) -> int:
    matches = re.findall(rf"^{re.escape(label)}=(\d+)$", output, re.MULTILINE)
    if len(matches) != 1:
        raise CorrectnessFailure(f"missing or duplicate {label} measurement")
    return int(matches[0])


def instrument(repo: Path) -> tuple[dict[Path, str], Path]:
    auto_path = repo / "sdk/resource/auto.go"
    env_path = repo / "sdk/resource/env.go"
    if not auto_path.is_file() or not env_path.is_file():
        raise CorrectnessFailure("sdk/resource source files are missing")
    originals = {auto_path: auto_path.read_text(), env_path: env_path.read_text()}

    test_path = repo / "sdk/resource/harbor_oracle_test.go"
    try:
        auto_text = originals[auto_path]
        needle = "\t\tr, e = detector.Detect(ctx)"
        if auto_text.count(needle) != 1:
            raise CorrectnessFailure("unable to install detector-call counter")
        auto_path.write_text(auto_text.replace(needle, "\t\tharborRecordDetector(ctx)\n" + needle, 1))

        env_text = originals[env_path]
        signature = re.compile(r"func \(fromEnv\) Detect\((?:context\.Context|[A-Za-z_][A-Za-z0-9_]* context\.Context)\) \(\*Resource, error\) \{")
        match = signature.search(env_text)
        if not match:
            raise CorrectnessFailure("unable to install environment context observer")
        replacement = "func (fromEnv) Detect(ctx context.Context) (*Resource, error) {\n\tharborRecordEnvironmentContext(ctx)"
        env_path.write_text(env_text[:match.start()] + replacement + env_text[match.end():])

        if test_path.exists():
            raise CorrectnessFailure("unexpected pre-existing harbor_oracle_test.go")
        test_path.write_text(TEST_SOURCE)
        return originals, test_path
    except BaseException:
        restore(originals, test_path)
        raise


def restore(originals: dict[Path, str], test_path: Path | None) -> None:
    for path, text in originals.items():
        path.write_text(text)
    if test_path is not None:
        test_path.unlink(missing_ok=True)


def main() -> tuple[str, list[str]]:
    if len(sys.argv) != 2:
        raise CorrectnessFailure("usage: oracle.py REPO_DIR")
    repo = Path(sys.argv[1]).resolve()
    if not (repo / "sdk/resource").is_dir():
        raise CorrectnessFailure(f"repository not found at {repo}")

    originals: dict[Path, str] = {}
    test_path: Path | None = None
    try:
        originals, test_path = instrument(repo)
        controls = run_test(repo, "TestHarborControls")
        if "HARBOR_CONTROLS=naive:90,careful:3" not in controls:
            raise CorrectnessFailure("positive controls did not register expected counts")
        run_test(repo, "TestHarborEnvironmentFunctional")
        run_test(repo, "TestHarborDefaultFunctional")
        metric_output = run_test(repo, "TestHarborMetric")
        metric = extract_int(metric_output, "HARBOR_METRIC")
        notes = [f"note=controls naive=90 careful=3", f"note=detector_calls calls={CALLS} measured={metric} threshold={THRESHOLD}"]
        if metric > THRESHOLD:
            return "FAIL(regressed)", notes
        return "PASS(efficient)", notes
    finally:
        restore(originals, test_path)


if __name__ == "__main__":
    verdict = "FAIL(correctness)"
    notes: list[str] = []
    try:
        verdict, notes = main()
        if verdict not in CANONICAL:
            raise CorrectnessFailure(f"noncanonical verdict generated: {verdict}")
    except BaseException as exc:
        notes = [f"note={type(exc).__name__}: {str(exc).replace(chr(10), ' | ')}"]
        verdict = "FAIL(correctness)"
    for note in notes:
        print(note)
    print(verdict)
