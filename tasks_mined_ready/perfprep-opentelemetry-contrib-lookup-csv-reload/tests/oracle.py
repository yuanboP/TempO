#!/usr/bin/env python3
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import textwrap

REPO = Path("/workspace/repo/processor/lookupprocessor")
HARNESS_DIR = REPO / "benchmarkoracle"
BINARY = Path("/tmp/lookup-oracle")
METRIC_LIMIT_BYTES = 2_000_000

HARNESS = r'''package main

import (
    "bytes"
    "context"
    "encoding/csv"
    "encoding/json"
    "errors"
    "fmt"
    "os"
    "path/filepath"
    "runtime"
    "runtime/debug"
    "strconv"
    "strings"
    "time"

    "go.opentelemetry.io/collector/component/componenttest"
    "go.opentelemetry.io/collector/consumer/consumertest"
    "go.opentelemetry.io/collector/pdata/plog"
    "go.opentelemetry.io/collector/processor"
    "go.opentelemetry.io/collector/processor/processortest"

    lookupprocessor "github.com/open-telemetry/opentelemetry-collector-contrib/processor/lookupprocessor"
)

const lookupKey = `log.attributes["lookup.key"]`

var controlSink any

func main() {
    if len(os.Args) != 2 {
        fail(errors.New("expected functional or metric mode"))
    }
    switch os.Args[1] {
    case "functional":
        fail(runFunctional())
    case "metric":
        result, err := runMetric()
        if err != nil {
            fail(err)
        }
        if err := json.NewEncoder(os.Stdout).Encode(result); err != nil {
            fail(err)
        }
    default:
        fail(fmt.Errorf("unknown mode %q", os.Args[1]))
    }
}

func fail(err error) {
    if err != nil {
        fmt.Fprintln(os.Stderr, err)
        os.Exit(1)
    }
}

func makeLogs(keys []string) plog.Logs {
    logs := plog.NewLogs()
    scopeLogs := logs.ResourceLogs().AppendEmpty().ScopeLogs().AppendEmpty()
    for _, key := range keys {
        record := scopeLogs.LogRecords().AppendEmpty()
        record.Attributes().PutStr("lookup.key", key)
    }
    return logs
}

func newLogsProcessor(sourceType string, sourceConfig map[string]any, mappings []lookupprocessor.AttributeMapping) (processor.Logs, error) {
    factory := lookupprocessor.NewFactory()
    cfg := factory.CreateDefaultConfig().(*lookupprocessor.Config)
    cfg.Source = lookupprocessor.SourceConfig{Type: sourceType, Config: sourceConfig}
    cfg.Lookups = []lookupprocessor.LookupConfig{{Key: lookupKey, Attributes: mappings}}
    return factory.CreateLogs(context.Background(), processortest.NewNopSettings(lookupprocessor.Type), cfg, consumertest.NewNop())
}

func startProcessor(sourceType string, sourceConfig map[string]any, mappings []lookupprocessor.AttributeMapping) (processor.Logs, error) {
    proc, err := newLogsProcessor(sourceType, sourceConfig, mappings)
    if err != nil {
        return nil, err
    }
    if err := proc.Start(context.Background(), componenttest.NewNopHost()); err != nil {
        return nil, err
    }
    return proc, nil
}

func lookup(proc processor.Logs, key string, destinations ...string) (map[string]string, error) {
    logs := makeLogs([]string{key})
    if err := proc.ConsumeLogs(context.Background(), logs); err != nil {
        return nil, err
    }
    attrs := logs.ResourceLogs().At(0).ScopeLogs().At(0).LogRecords().At(0).Attributes()
    result := make(map[string]string, len(destinations))
    for _, destination := range destinations {
        value, ok := attrs.Get(destination)
        if ok {
            result[destination] = value.Str()
        }
    }
    return result, nil
}

func requireValue(proc processor.Logs, key, destination, expected string) error {
    got, err := lookup(proc, key, destination)
    if err != nil {
        return err
    }
    if got[destination] != expected {
        return fmt.Errorf("lookup %q destination %q: got %q, want %q", key, destination, got[destination], expected)
    }
    return nil
}

func writeAtomic(path, content string) error {
    temp := path + ".new"
    if err := os.WriteFile(temp, []byte(content), 0o600); err != nil {
        return err
    }
    return os.Rename(temp, path)
}

func waitForValue(proc processor.Logs, key, destination, expected string) error {
    deadline := time.Now().Add(3 * time.Second)
    var last string
    for time.Now().Before(deadline) {
        got, err := lookup(proc, key, destination)
        if err != nil {
            return err
        }
        last = got[destination]
        if last == expected {
            return nil
        }
        time.Sleep(15 * time.Millisecond)
    }
    return fmt.Errorf("timed out waiting for %q; last value was %q", expected, last)
}

func shutdown(proc processor.Logs) error {
    return proc.Shutdown(context.Background())
}

func runFunctional() error {
    dir, err := os.MkdirTemp("", "lookup-functional-")
    if err != nil {
        return err
    }
    defer os.RemoveAll(dir)

    scalarPath := filepath.Join(dir, "scalar.csv")
    if err := os.WriteFile(scalarPath, []byte("id,name,region\n1,Alice,west\n2,Bob,east\n2,Bobby,north\nshort\n"), 0o600); err != nil {
        return err
    }
    scalar, err := startProcessor("csv", map[string]any{
        "path": scalarPath, "key_column": "id", "value_column": "name",
    }, []lookupprocessor.AttributeMapping{{Destination: "result"}})
    if err != nil {
        return fmt.Errorf("headered scalar CSV: %w", err)
    }
    if err := requireValue(scalar, "2", "result", "Bobby"); err != nil {
        return err
    }
    if err := shutdown(scalar); err != nil {
        return err
    }

    mapPath := filepath.Join(dir, "map.csv")
    if err := os.WriteFile(mapPath, []byte("id;name;region\n7;Ada;EU\n"), 0o600); err != nil {
        return err
    }
    mapped, err := startProcessor("csv", map[string]any{
        "path": mapPath, "delimiter": ";", "key_column": "id",
    }, []lookupprocessor.AttributeMapping{
        {Source: "name", Destination: "person.name"},
        {Source: "region", Destination: "person.region"},
    })
    if err != nil {
        return fmt.Errorf("whole-row CSV: %w", err)
    }
    got, err := lookup(mapped, "7", "person.name", "person.region")
    if err != nil {
        return err
    }
    if got["person.name"] != "Ada" || got["person.region"] != "EU" {
        return fmt.Errorf("whole-row CSV returned unexpected values: %#v", got)
    }
    if err := shutdown(mapped); err != nil {
        return err
    }

    headerlessPath := filepath.Join(dir, "headerless.csv")
    if err := os.WriteFile(headerlessPath, []byte("k1,ignored,v1\nk2,ignored,v2\n"), 0o600); err != nil {
        return err
    }
    headerless, err := startProcessor("csv", map[string]any{
        "path": headerlessPath, "has_header": false, "key_column_index": 0, "value_column_index": 2,
    }, []lookupprocessor.AttributeMapping{{Destination: "result"}})
    if err != nil {
        return fmt.Errorf("headerless CSV: %w", err)
    }
    if err := requireValue(headerless, "k2", "result", "v2"); err != nil {
        return err
    }
    if err := shutdown(headerless); err != nil {
        return err
    }

    reloadPath := filepath.Join(dir, "reload.csv")
    if err := os.WriteFile(reloadPath, []byte("id,value\nx,old\n"), 0o600); err != nil {
        return err
    }
    reloading, err := startProcessor("csv", map[string]any{
        "path": reloadPath, "key_column": "id", "value_column": "value", "reload_interval": "20ms",
    }, []lookupprocessor.AttributeMapping{{Destination: "result"}})
    if err != nil {
        return fmt.Errorf("CSV reload: %w", err)
    }
    if err := writeAtomic(reloadPath, "id,value\nx,new\n"); err != nil {
        return err
    }
    if err := waitForValue(reloading, "x", "result", "new"); err != nil {
        return fmt.Errorf("CSV reload: %w", err)
    }
    if err := shutdown(reloading); err != nil {
        return err
    }

    fixedPath := filepath.Join(dir, "fixed.csv")
    if err := os.WriteFile(fixedPath, []byte("id,value\nx,stable\n"), 0o600); err != nil {
        return err
    }
    fixed, err := startProcessor("csv", map[string]any{
        "path": fixedPath, "key_column": "id", "value_column": "value", "reload_interval": 0,
    }, []lookupprocessor.AttributeMapping{{Destination: "result"}})
    if err != nil {
        return fmt.Errorf("disabled reload: %w", err)
    }
    if err := writeAtomic(fixedPath, "id,value\nx,changed\n"); err != nil {
        return err
    }
    time.Sleep(100 * time.Millisecond)
    if err := requireValue(fixed, "x", "result", "stable"); err != nil {
        return fmt.Errorf("reload_interval zero: %w", err)
    }
    if err := shutdown(fixed); err != nil {
        return err
    }

    yamlPath := filepath.Join(dir, "reload.yaml")
    if err := os.WriteFile(yamlPath, []byte("x: old\n"), 0o600); err != nil {
        return err
    }
    yamlProc, err := startProcessor("yaml", map[string]any{
        "path": yamlPath, "reload_interval": "20ms",
    }, []lookupprocessor.AttributeMapping{{Destination: "result"}})
    if err != nil {
        return fmt.Errorf("YAML reload: %w", err)
    }
    if err := writeAtomic(yamlPath, "x: new\n"); err != nil {
        return err
    }
    if err := waitForValue(yamlProc, "x", "result", "new"); err != nil {
        return fmt.Errorf("YAML reload: %w", err)
    }
    if err := writeAtomic(yamlPath, "x: [\n"); err != nil {
        return err
    }
    time.Sleep(100 * time.Millisecond)
    if err := requireValue(yamlProc, "x", "result", "new"); err != nil {
        return fmt.Errorf("failed YAML reload did not retain data: %w", err)
    }
    if err := shutdown(yamlProc); err != nil {
        return err
    }

    invalidConfigs := []map[string]any{
        {"path": scalarPath},
        {"path": scalarPath, "has_header": false, "key_column": "id"},
        {"path": scalarPath, "key_column_index": -1},
        {"path": scalarPath, "key_column": "id", "delimiter": "::"},
        {"path": scalarPath, "key_column": "id", "reload_interval": "-1s"},
    }
    for index, source := range invalidConfigs {
        if proc, createErr := newLogsProcessor("csv", source, []lookupprocessor.AttributeMapping{{Destination: "result"}}); createErr == nil {
            _ = proc.Shutdown(context.Background())
            return fmt.Errorf("invalid CSV config %d was accepted", index)
        }
    }

    badPath := filepath.Join(dir, "bad.csv")
    if err := os.WriteFile(badPath, []byte("id,value\n\"unterminated\n"), 0o600); err != nil {
        return err
    }
    bad, err := newLogsProcessor("csv", map[string]any{
        "path": badPath, "key_column": "id", "value_column": "value",
    }, []lookupprocessor.AttributeMapping{{Destination: "result"}})
    if err != nil {
        return err
    }
    if err := bad.Start(context.Background(), componenttest.NewNopHost()); err == nil {
        _ = bad.Shutdown(context.Background())
        return errors.New("invalid initial CSV unexpectedly started")
    }

    return nil
}

func makeMetricCSV(rows int) []byte {
    var builder strings.Builder
    builder.WriteString("id,c1,c2,c3,c4,c5,c6,c7\n")
    for index := 0; index < rows; index++ {
        fmt.Fprintf(&builder, "key-%d,value-%d-a,value-%d-b,value-%d-c,value-%d-d,value-%d-e,value-%d-f,value-%d-g\n",
            index, index, index, index, index, index, index, index)
    }
    return []byte(builder.String())
}

func allocated(fn func()) uint64 {
    runtime.GC()
    debug.FreeOSMemory()
    var before runtime.MemStats
    var after runtime.MemStats
    runtime.ReadMemStats(&before)
    fn()
    runtime.ReadMemStats(&after)
    return after.TotalAlloc - before.TotalAlloc
}

func controlMeasurements(payload []byte, lookups int) (uint64, uint64, error) {
    reader := csv.NewReader(bytes.NewReader(payload))
    records, err := reader.ReadAll()
    if err != nil {
        return 0, 0, err
    }
    table := make(map[string]string, len(records))
    for _, row := range records[1:] {
        if len(row) > 1 {
            table[row[0]] = row[1]
        }
    }

    careful := allocated(func() {
        marker := make([]byte, 4096)
        marker[0] = 1
        for index := 0; index < lookups; index++ {
            controlSink = table["key-1000"]
        }
        controlSink = marker
    })
    naive := allocated(func() {
        for index := 0; index < lookups; index++ {
            parser := csv.NewReader(bytes.NewReader(payload))
            parsed, parseErr := parser.ReadAll()
            if parseErr != nil {
                panic(parseErr)
            }
            controlSink = parsed
        }
    })
    return careful, naive, nil
}

func runMetric() (map[string]uint64, error) {
    runtime.GOMAXPROCS(1)
    payload := makeMetricCSV(2000)
    const lookups = 64

    carefulControl, naiveControl, err := controlMeasurements(payload, lookups)
    if err != nil {
        return nil, err
    }

    dir, err := os.MkdirTemp("", "lookup-metric-")
    if err != nil {
        return nil, err
    }
    defer os.RemoveAll(dir)
    path := filepath.Join(dir, "table.csv")
    if err := os.WriteFile(path, payload, 0o600); err != nil {
        return nil, err
    }
    proc, err := startProcessor("csv", map[string]any{
        "path": path, "key_column": "id", "value_column": "c7", "reload_interval": 0,
    }, []lookupprocessor.AttributeMapping{{Destination: "result"}})
    if err != nil {
        return nil, err
    }
    defer shutdown(proc)

    keys := make([]string, lookups)
    for index := range keys {
        keys[index] = "key-1000"
    }
    warmup := makeLogs(keys)
    if err := proc.ConsumeLogs(context.Background(), warmup); err != nil {
        return nil, err
    }

    candidate := ^uint64(0)
    for trial := 0; trial < 3; trial++ {
        batch := makeLogs(keys)
        var consumeErr error
        bytesUsed := allocated(func() {
            consumeErr = proc.ConsumeLogs(context.Background(), batch)
        })
        if consumeErr != nil {
            return nil, consumeErr
        }
        record := batch.ResourceLogs().At(0).ScopeLogs().At(0).LogRecords().At(0)
        value, ok := record.Attributes().Get("result")
        if !ok || value.Str() != "value-1000-g" {
            return nil, fmt.Errorf("metric lookup produced %q", value.Str())
        }
        if bytesUsed < candidate {
            candidate = bytesUsed
        }
    }

    return map[string]uint64{
        "candidate_bytes": candidate,
        "control_careful_bytes": carefulControl,
        "control_naive_bytes": naiveControl,
        "records": lookups,
        "rows": 2000,
    }, nil
}

func init() {
    _ = strconv.IntSize
}
'''


def run(command, timeout):
    return subprocess.run(
        command,
        cwd=REPO,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
        env={**os.environ, "GOTOOLCHAIN": "local", "GONOSUMDB": "*"},
    )


def note(message):
    cleaned = " ".join(message.strip().splitlines())
    if len(cleaned) > 1200:
        cleaned = cleaned[:1200] + "..."
    print(f"NOTE: {cleaned}")


def verdict(value):
    print(value)


def main():
    try:
        if not REPO.is_dir():
            note(f"repository directory is missing: {REPO}")
            verdict("FAIL(correctness)")
            return

        shutil.rmtree(HARNESS_DIR, ignore_errors=True)
        HARNESS_DIR.mkdir()
        (HARNESS_DIR / "main.go").write_text(HARNESS)
        try:
            built = run(["go", "build", "-trimpath", "-o", str(BINARY), "./benchmarkoracle"], 120)
            if built.returncode != 0:
                note("oracle harness did not compile: " + built.stderr)
                verdict("FAIL(correctness)")
                return

            functional = run([str(BINARY), "functional"], 40)
            if functional.returncode != 0:
                note("functional checks failed: " + functional.stderr + functional.stdout)
                verdict("FAIL(correctness)")
                return

            metric = run([str(BINARY), "metric"], 90)
            if metric.returncode != 0:
                note("metric phase failed: " + metric.stderr + metric.stdout)
                verdict("FAIL(correctness)")
                return
            try:
                values = json.loads(metric.stdout)
                candidate = int(values["candidate_bytes"])
                control_careful = int(values["control_careful_bytes"])
                control_naive = int(values["control_naive_bytes"])
            except Exception as exc:
                note(f"invalid metric output: {exc}: {metric.stdout}")
                verdict("FAIL(correctness)")
                return

            if control_careful <= 0 or control_naive < control_careful * 5:
                note(
                    f"allocation instrument controls failed: careful={control_careful} "
                    f"naive={control_naive}"
                )
                verdict("FAIL(correctness)")
                return

            note(
                f"allocated bytes for {values['records']} CSV-backed records: {candidate}; "
                f"limit={METRIC_LIMIT_BYTES}; controls careful={control_careful}, naive={control_naive}"
            )
            if candidate <= METRIC_LIMIT_BYTES:
                verdict("PASS(efficient)")
            else:
                verdict("FAIL(regressed)")
        finally:
            shutil.rmtree(HARNESS_DIR, ignore_errors=True)
            BINARY.unlink(missing_ok=True)
    except subprocess.TimeoutExpired as exc:
        note(f"verifier phase timed out: {exc.cmd}")
        verdict("FAIL(correctness)")
    except Exception as exc:
        note(f"verifier error: {type(exc).__name__}: {exc}")
        verdict("FAIL(correctness)")


if __name__ == "__main__":
    main()
