#!/usr/bin/env python3
import json
import os
import subprocess
import tempfile


GO_HARNESS = r'''
package main

import (
    "bytes"
    "context"
    "encoding/json"
    "errors"
    "fmt"
    "os"
    "sort"
    "sync"
    "sync/atomic"

    badger "github.com/dgraph-io/badger/v4"
    "github.com/dgraph-io/badger/v4/pb"
    "github.com/dgraph-io/ristretto/v2/z"
)

const (
    finishRecords = 48
    recordsPerCarefulBatch = 16
    metricThreshold = 6
    metricValueBytes = 1 << 20
)

type harnessResult struct {
    FunctionalOK        bool `json:"functional_ok"`
    NaiveControlCalls   int  `json:"naive_control_calls"`
    CarefulControlCalls int  `json:"careful_control_calls"`
    CandidateCalls      int  `json:"candidate_calls"`
    CandidateRecords    int  `json:"candidate_records"`
    Threshold           int  `json:"threshold"`
}

type sink struct {
    mu           sync.Mutex
    calls        int
    records      int
    values       map[string][]byte
    metricMode   bool
    metricErr    error
}

func (s *sink) Send(buf *z.Buffer) error {
    list, err := badger.BufferToKVList(buf)
    if err != nil {
        return err
    }
    s.mu.Lock()
    defer s.mu.Unlock()
    s.calls++
    for _, kv := range list.Kv {
        if kv.StreamDone {
            continue
        }
        s.records++
        if s.metricMode {
            if len(kv.Value) != metricValueBytes || kv.Value[0] != 'x' || kv.Value[len(kv.Value)-1] != 'x' {
                s.metricErr = fmt.Errorf("invalid metric value for %q", kv.Key)
            }
            continue
        }
        s.values[string(kv.Key)] = append([]byte(nil), kv.Value...)
    }
    return nil
}

func openDB() (*badger.DB, string, error) {
    dir, err := os.MkdirTemp("", "harbor-badger-")
    if err != nil {
        return nil, "", err
    }
    db, err := badger.Open(badger.DefaultOptions(dir).WithLogger(nil))
    if err != nil {
        os.RemoveAll(dir)
        return nil, "", err
    }
    return db, dir, nil
}

func seed(db *badger.DB, entries map[string]string) error {
    return db.Update(func(txn *badger.Txn) error {
        keys := make([]string, 0, len(entries))
        for key := range entries {
            keys = append(keys, key)
        }
        sort.Strings(keys)
        for _, key := range keys {
            if err := txn.Set([]byte(key), []byte(entries[key])); err != nil {
                return err
            }
        }
        return nil
    })
}

func closeDB(db *badger.DB, dir string) error {
    err := db.Close()
    removeErr := os.RemoveAll(dir)
    if err != nil {
        return err
    }
    return removeErr
}

func testThreadedFunctional() error {
    db, dir, err := openDB()
    if err != nil {
        return err
    }
    defer closeDB(db, dir)
    originals := map[string]string{}
    for i := 0; i < 8; i++ {
        originals[fmt.Sprintf("input-%02d", i)] = fmt.Sprintf("value-%02d", i)
    }
    if err := seed(db, originals); err != nil {
        return err
    }

    stream := db.NewStream()
    stream.NumGo = 1
    stream.UseKeyToListWithThreadId = true
    var legacyCalls atomic.Int32
    var threadedCalls atomic.Int32
    var finishCalls atomic.Int32
    var stateMu sync.Mutex
    callbackActive := false
    stream.KeyToList = func(key []byte, itr *badger.Iterator) (*pb.KVList, error) {
        legacyCalls.Add(1)
        return nil, errors.New("legacy callback used while opted in")
    }
    stream.KeyToListWithThreadId = func(key []byte, itr *badger.Iterator, threadID int) (*pb.KVList, error) {
        if threadID != itr.ThreadId || threadID != 0 {
            return nil, fmt.Errorf("thread id mismatch: arg=%d iterator=%d", threadID, itr.ThreadId)
        }
        stateMu.Lock()
        if callbackActive {
            stateMu.Unlock()
            return nil, errors.New("same-thread callbacks were not serial")
        }
        callbackActive = true
        stateMu.Unlock()
        list, err := stream.ToList(key, itr)
        stateMu.Lock()
        callbackActive = false
        stateMu.Unlock()
        threadedCalls.Add(1)
        return list, err
    }
    stream.FinishThread = func(threadID int) (*pb.KVList, error) {
        stateMu.Lock()
        defer stateMu.Unlock()
        if threadID != 0 || callbackActive {
            return nil, fmt.Errorf("invalid finish state for thread %d", threadID)
        }
        call := finishCalls.Add(1)
        return &pb.KVList{Kv: []*pb.KV{
            {Key: []byte(fmt.Sprintf("finish-%02d", call)), Value: []byte("done")},
        }}, nil
    }
    got := &sink{values: map[string][]byte{}}
    stream.Send = got.Send
    if err := stream.Orchestrate(context.Background()); err != nil {
        return fmt.Errorf("threaded stream: %w", err)
    }
    if legacyCalls.Load() != 0 || threadedCalls.Load() != int32(len(originals)) || finishCalls.Load() < 1 {
        return fmt.Errorf("callback counts legacy=%d threaded=%d finish=%d", legacyCalls.Load(), threadedCalls.Load(), finishCalls.Load())
    }
    expected := map[string]string{}
    for key, value := range originals {
        expected[key] = value
    }
    for call := int32(1); call <= finishCalls.Load(); call++ {
        expected[fmt.Sprintf("finish-%02d", call)] = "done"
    }
    if len(got.values) != len(expected) {
        return fmt.Errorf("output record count got=%d want=%d", len(got.values), len(expected))
    }
    for key, value := range expected {
        if !bytes.Equal(got.values[key], []byte(value)) {
            return fmt.Errorf("wrong output for %q", key)
        }
    }
    return nil
}

func testLegacyFunctional() error {
    db, dir, err := openDB()
    if err != nil {
        return err
    }
    defer closeDB(db, dir)
    if err := seed(db, map[string]string{"legacy-key": "legacy-value"}); err != nil {
        return err
    }
    stream := db.NewStream()
    stream.NumGo = 1
    var legacyCalls atomic.Int32
    stream.KeyToList = func(key []byte, itr *badger.Iterator) (*pb.KVList, error) {
        legacyCalls.Add(1)
        return stream.ToList(key, itr)
    }
    stream.KeyToListWithThreadId = func([]byte, *badger.Iterator, int) (*pb.KVList, error) {
        return nil, errors.New("threaded callback used without opt-in")
    }
    stream.FinishThread = func(int) (*pb.KVList, error) {
        return nil, errors.New("finish callback used without opt-in")
    }
    got := &sink{values: map[string][]byte{}}
    stream.Send = got.Send
    if err := stream.Orchestrate(context.Background()); err != nil {
        return fmt.Errorf("legacy stream: %w", err)
    }
    if legacyCalls.Load() != 1 || !bytes.Equal(got.values["legacy-key"], []byte("legacy-value")) {
        return fmt.Errorf("legacy behavior changed: calls=%d output=%q", legacyCalls.Load(), got.values["legacy-key"])
    }
    return nil
}

func testFinishError() error {
    db, dir, err := openDB()
    if err != nil {
        return err
    }
    defer closeDB(db, dir)
    if err := seed(db, map[string]string{"seed": "value"}); err != nil {
        return err
    }
    sentinel := errors.New("finish sentinel")
    stream := db.NewStream()
    stream.NumGo = 1
    stream.UseKeyToListWithThreadId = true
    stream.KeyToListWithThreadId = func([]byte, *badger.Iterator, int) (*pb.KVList, error) {
        return &pb.KVList{}, nil
    }
    stream.FinishThread = func(int) (*pb.KVList, error) { return nil, sentinel }
    stream.Send = (&sink{values: map[string][]byte{}}).Send
    if err := stream.Orchestrate(context.Background()); !errors.Is(err, sentinel) {
        return fmt.Errorf("finish error not propagated: %v", err)
    }
    return nil
}

func controlCalls(groupSize int) (int, int, error) {
    target := &sink{values: map[string][]byte{}}
    for start := 0; start < finishRecords; start += groupSize {
        buf := z.NewBuffer(1<<20, "Harbor.Control")
        end := start + groupSize
        if end > finishRecords {
            end = finishRecords
        }
        for i := start; i < end; i++ {
            badger.KVToBuffer(&pb.KV{Key: []byte(fmt.Sprintf("control-%02d", i)), Value: []byte("v")}, buf)
        }
        if err := target.Send(buf); err != nil {
            _ = buf.Release()
            return 0, 0, err
        }
        _ = buf.Release()
    }
    return target.calls, target.records, nil
}

func runControls() (int, int, error) {
    naiveCalls, naiveRecords, err := controlCalls(1)
    if err != nil {
        return 0, 0, err
    }
    carefulCalls, carefulRecords, err := controlCalls(recordsPerCarefulBatch)
    if err != nil {
        return 0, 0, err
    }
    expectedCareful := finishRecords / recordsPerCarefulBatch
    if naiveCalls != finishRecords || naiveRecords != finishRecords {
        return 0, 0, fmt.Errorf("dead naive control: calls=%d records=%d", naiveCalls, naiveRecords)
    }
    if carefulCalls != expectedCareful || carefulRecords != finishRecords || carefulCalls > metricThreshold {
        return 0, 0, fmt.Errorf("dead careful control: calls=%d records=%d threshold=%d", carefulCalls, carefulRecords, metricThreshold)
    }
    return naiveCalls, carefulCalls, nil
}

func runCandidateMetric() (int, int, error) {
    db, dir, err := openDB()
    if err != nil {
        return 0, 0, err
    }
    defer closeDB(db, dir)
    if err := seed(db, map[string]string{"metric-seed": "ignored"}); err != nil {
        return 0, 0, err
    }
    stream := db.NewStream()
    stream.NumGo = 1
    stream.MaxSize = 1
    stream.UseKeyToListWithThreadId = true
    stream.KeyToListWithThreadId = func([]byte, *badger.Iterator, int) (*pb.KVList, error) {
        return &pb.KVList{}, nil
    }
    payload := bytes.Repeat([]byte{'x'}, metricValueBytes)
    var emitted atomic.Bool
    stream.FinishThread = func(threadID int) (*pb.KVList, error) {
        if threadID != 0 {
            return nil, fmt.Errorf("unexpected metric thread id %d", threadID)
        }
        if !emitted.CompareAndSwap(false, true) {
            return &pb.KVList{}, nil
        }
        list := &pb.KVList{Kv: make([]*pb.KV, 0, finishRecords)}
        for i := 0; i < finishRecords; i++ {
            list.Kv = append(list.Kv, &pb.KV{Key: []byte(fmt.Sprintf("finish-%02d", i)), Value: payload})
        }
        return list, nil
    }
    target := &sink{values: map[string][]byte{}, metricMode: true}
    stream.Send = target.Send
    if err := stream.Orchestrate(context.Background()); err != nil {
        return 0, 0, err
    }
    if target.metricErr != nil {
        return 0, 0, target.metricErr
    }
    if target.records != finishRecords {
        return 0, 0, fmt.Errorf("metric output records=%d want=%d", target.records, finishRecords)
    }
    return target.calls, target.records, nil
}

func run() (harnessResult, error) {
    result := harnessResult{Threshold: metricThreshold}
    naiveCalls, carefulCalls, err := runControls()
    if err != nil {
        return result, err
    }
    result.NaiveControlCalls = naiveCalls
    result.CarefulControlCalls = carefulCalls
    if err := testThreadedFunctional(); err != nil {
        return result, err
    }
    if err := testLegacyFunctional(); err != nil {
        return result, err
    }
    if err := testFinishError(); err != nil {
        return result, err
    }
    result.FunctionalOK = true
    result.CandidateCalls, result.CandidateRecords, err = runCandidateMetric()
    return result, err
}

func main() {
    result, err := run()
    if err != nil {
        fmt.Printf("HARNESS_ERROR %q\n", err.Error())
        os.Exit(1)
    }
    encoded, err := json.Marshal(result)
    if err != nil {
        fmt.Printf("HARNESS_ERROR %q\n", err.Error())
        os.Exit(1)
    }
    fmt.Printf("HARNESS_RESULT %s\n", encoded)
}
'''


def execute():
    source_path = None
    try:
        with tempfile.NamedTemporaryFile("w", suffix=".go", delete=False) as source:
            source.write(GO_HARNESS)
            source_path = source.name
        env = os.environ.copy()
        env["GOTOOLCHAIN"] = "local"
        process = subprocess.run(
            ["go", "run", source_path],
            cwd="/workspace/badger",
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=600,
        )
        lines = process.stdout.splitlines()
        marker_lines = [line for line in lines if line.startswith("HARNESS_RESULT ")]
        if process.returncode != 0 or len(marker_lines) != 1:
            detail = " | ".join(lines[-12:]) if lines else "no harness output"
            return f"note=functional verifier failed: {detail}", "FAIL(correctness)"
        result = json.loads(marker_lines[0].split(" ", 1)[1])
        required = {
            "functional_ok",
            "naive_control_calls",
            "careful_control_calls",
            "candidate_calls",
            "candidate_records",
            "threshold",
        }
        if set(result) != required or not result["functional_ok"]:
            return f"note=invalid or incomplete harness result: {result}", "FAIL(correctness)"
        if result["naive_control_calls"] != 48 or result["careful_control_calls"] != 3:
            return f"note=counter controls did not register expected counts: {result}", "FAIL(correctness)"
        if result["candidate_records"] != 48:
            return f"note=functional metric output mismatch: {result}", "FAIL(correctness)"
        metric_note = (
            "metric=public Send calls for 48 FinishThread records; "
            f"known_naive={result['naive_control_calls']}; "
            f"known_careful={result['careful_control_calls']}; "
            f"candidate={result['candidate_calls']}; threshold={result['threshold']}"
        )
        if result["candidate_calls"] > result["threshold"]:
            return metric_note, "FAIL(regressed)"
        return metric_note, "PASS(efficient)"
    except subprocess.TimeoutExpired:
        return "note=inner oracle timed out after 600 seconds", "FAIL(correctness)"
    except BaseException as error:
        return f"note=oracle exception: {type(error).__name__}: {error}", "FAIL(correctness)"
    finally:
        if source_path:
            try:
                os.unlink(source_path)
            except OSError:
                pass


note, verdict = execute()
print(note)
print(verdict)
