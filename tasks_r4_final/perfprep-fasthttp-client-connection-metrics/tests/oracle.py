#!/usr/bin/env python3
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

REPO = Path(os.environ.get("FASTHTTP_REPO", "/workspace/fasthttp"))
THRESHOLD = 64
INNER_TIMEOUT = 90

FUNCTIONAL_TEST = r'''package fasthttp

import (
    "fmt"
    "sync"
    "testing"
)

func oracleFixture(httpHosts, httpsHosts, total, idle int) *Client {
    c := &Client{m: make(map[string]*HostClient, httpHosts), ms: make(map[string]*HostClient, httpsHosts)}
    for i := 0; i < httpHosts; i++ {
        c.m[fmt.Sprintf("http-%d", i)] = &HostClient{connsCount: total, conns: make([]*clientConn, idle)}
    }
    for i := 0; i < httpsHosts; i++ {
        c.ms[fmt.Sprintf("https-%d", i)] = &HostClient{connsCount: total, conns: make([]*clientConn, idle)}
    }
    return c
}

func TestOracleFunctional(t *testing.T) {
    var empty Client
    if got := empty.ConnsCount(); got != 0 { t.Fatalf("empty ConnsCount=%d, want 0", got) }
    if got := empty.IdleConnsCount(); got != 0 { t.Fatalf("empty IdleConnsCount=%d, want 0", got) }

    c := oracleFixture(3, 2, 7, 3)
    if got := c.ConnsCount(); got != 35 { t.Fatalf("ConnsCount=%d, want 35", got) }
    if got := c.IdleConnsCount(); got != 15 { t.Fatalf("IdleConnsCount=%d, want 15", got) }

    start := make(chan struct{})
    var workers sync.WaitGroup
    workers.Add(2)
    go func() {
        defer workers.Done()
        <-start
        for i := 0; i < 200; i++ {
            c.mLock.Lock()
            c.m[fmt.Sprintf("changing-%d", i)] = &HostClient{connsCount: 1}
            delete(c.m, fmt.Sprintf("changing-%d", i-1))
            c.mLock.Unlock()
        }
    }()
    go func() {
        defer workers.Done()
        <-start
        hc := c.ms["https-0"]
        for i := 0; i < 200; i++ {
            hc.connsLock.Lock()
            hc.connsCount = 7 + i%2
            hc.conns = make([]*clientConn, 3+i%2)
            hc.connsLock.Unlock()
        }
    }()
    close(start)
    for i := 0; i < 200; i++ {
        _ = c.ConnsCount()
        _ = c.IdleConnsCount()
    }
    workers.Wait()
}
'''

COST_TEST = r'''
func TestOracleCost(t *testing.T) {
    oracleResetConnectionVisits()
    oracleKnownNaiveControl(257)
    if got := oracleReadConnectionVisits(); got != 257 {
        t.Fatalf("dead instrument: known-naive visits=%d, want 257", got)
    }
    oracleResetConnectionVisits()
    oracleKnownCarefulControl(257)
    if got := oracleReadConnectionVisits(); got > 0 {
        t.Fatalf("bad instrument: known-careful visits=%d, want 0", got)
    }

    c := oracleFixture(8, 8, 32, 32)
    oracleResetConnectionVisits()
    if got := c.ConnsCount(); got != 512 { t.Fatalf("cost fixture ConnsCount=%d, want 512", got) }
    if got := c.IdleConnsCount(); got != 512 { t.Fatalf("cost fixture IdleConnsCount=%d, want 512", got) }
    fmt.Printf("ORACLE_CONNECTION_VISITS=%d\n", oracleReadConnectionVisits())
}
'''

HOOK_SOURCE = r'''package fasthttp

import "sync/atomic"

var oracleConnectionVisits atomic.Int64

func oracleConnectionVisit() { oracleConnectionVisits.Add(1) }
func oracleResetConnectionVisits() { oracleConnectionVisits.Store(0) }
func oracleReadConnectionVisits() int64 { return oracleConnectionVisits.Load() }

type oracleControlPool struct { conns []*clientConn }

func oracleKnownNaiveControl(size int) {
    pool := oracleControlPool{conns: make([]*clientConn, size)}
    for range pool.conns {}
}

func oracleKnownCarefulControl(hosts int) {
    for i := 0; i < hosts; i++ { _ = i }
}
'''

INSTRUMENTER = r'''package main

import (
    "fmt"
    "go/ast"
    "go/format"
    "go/parser"
    "go/token"
    "os"
    "path/filepath"
    "strings"
)

func mentionsConns(expr ast.Expr) bool {
    found := false
    ast.Inspect(expr, func(node ast.Node) bool {
        selector, ok := node.(*ast.SelectorExpr)
        if ok && selector.Sel.Name == "conns" {
            found = true
            return false
        }
        return !found
    })
    return found
}

func main() {
    if len(os.Args) != 2 { panic("usage: instrument <directory>") }
    directory := os.Args[1]
    entries, err := os.ReadDir(directory)
    if err != nil { panic(err) }
    for _, entry := range entries {
        name := entry.Name()
        if entry.IsDir() || !strings.HasSuffix(name, ".go") || strings.HasSuffix(name, "_test.go") { continue }
        path := filepath.Join(directory, name)
        set := token.NewFileSet()
        file, err := parser.ParseFile(set, path, nil, parser.ParseComments)
        if err != nil { panic(err) }
        changed := false
        ast.Inspect(file, func(node ast.Node) bool {
            loop, ok := node.(*ast.RangeStmt)
            if !ok || !mentionsConns(loop.X) { return true }
            call := &ast.ExprStmt{X: &ast.CallExpr{Fun: ast.NewIdent("oracleConnectionVisit")}}
            loop.Body.List = append([]ast.Stmt{call}, loop.Body.List...)
            changed = true
            return true
        })
        if changed {
            output, err := os.Create(path)
            if err != nil { panic(err) }
            if err := format.Node(output, set, file); err != nil { output.Close(); panic(err) }
            if err := output.Close(); err != nil { panic(err) }
        }
    }
    fmt.Println("instrumented")
}
'''


def run(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=INNER_TIMEOUT,
        env={**os.environ, "GOTOOLCHAIN": "local"},
    )


def concise(output: str) -> str:
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    return " | ".join(lines[-8:])[:1600]


def evaluate() -> tuple[str, list[str]]:
    notes: list[str] = []
    if not REPO.is_dir() or not (REPO / "go.mod").is_file():
        return "FAIL(correctness)", [f"note=repository missing at {REPO}"]

    functional_path = REPO / "zz_metrics_oracle_test.go"
    try:
        functional_path.write_text(FUNCTIONAL_TEST)
        functional = run(["go", "test", "-race", "-count=1", "-run", "^TestOracleFunctional$", "."], REPO)
        if functional.returncode != 0:
            notes.append(f"note=functional gate failed: {concise(functional.stdout)}")
            return "FAIL(correctness)", notes
    except subprocess.TimeoutExpired:
        return "FAIL(correctness)", ["note=functional gate timed out"]
    except Exception as error:
        return "FAIL(correctness)", [f"note=functional verifier error: {error}"]
    finally:
        functional_path.unlink(missing_ok=True)

    try:
        with tempfile.TemporaryDirectory(prefix="fasthttp-oracle-") as temp:
            measured = Path(temp) / "repo"
            shutil.copytree(REPO, measured)
            (measured / "zz_metrics_oracle_test.go").write_text(FUNCTIONAL_TEST + COST_TEST)
            (measured / "zz_oracle_cost_hook.go").write_text(HOOK_SOURCE)
            instrumenter = Path(temp) / "instrument.go"
            instrumenter.write_text(INSTRUMENTER)

            instrument = run(["go", "run", str(instrumenter), str(measured)], measured)
            if instrument.returncode != 0:
                notes.append(f"note=instrumentation failed: {concise(instrument.stdout)}")
                return "FAIL(correctness)", notes

            cost = run(["go", "test", "-count=1", "-run", "^TestOracleCost$", "-v", "."], measured)
            if cost.returncode != 0:
                notes.append(f"note=cost controls or fixture failed: {concise(cost.stdout)}")
                return "FAIL(correctness)", notes
            matches = re.findall(r"^ORACLE_CONNECTION_VISITS=(\d+)$", cost.stdout, re.MULTILINE)
            if len(matches) != 1:
                notes.append("note=cost signal missing or ambiguous")
                return "FAIL(correctness)", notes
            visits = int(matches[0])
    except subprocess.TimeoutExpired:
        return "FAIL(correctness)", ["note=cost verifier timed out"]
    except Exception as error:
        return "FAIL(correctness)", [f"note=cost verifier error: {error}"]

    notes.append(f"metric=connection_objects_visited value={visits} threshold={THRESHOLD}")
    if visits > THRESHOLD:
        return "FAIL(regressed)", notes
    return "PASS(efficient)", notes


def main() -> int:
    try:
        verdict, notes = evaluate()
    except BaseException as error:
        verdict = "FAIL(correctness)"
        notes = [f"note=uncaught verifier error: {type(error).__name__}: {error}"]
    for note in notes:
        print(note)
    print(verdict)
    return 0 if verdict == "PASS(efficient)" else 1


if __name__ == "__main__":
    raise SystemExit(main())
