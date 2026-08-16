#!/usr/bin/env python3
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

COST_NS_THRESHOLD = 330
CALIBRATED_CAREFUL_NS = 47
CALIBRATED_NAIVE_NS = 2021
PUBLIC_TEST = r'''package fiber_test

import (
    "fmt"
    "io"
    "net/http/httptest"
    "runtime"
    "sort"
    "strings"
    "sync/atomic"
    "testing"
    "time"

    fiber "github.com/gofiber/fiber/v3"
)

var oracleDecodeCalls int32

type oracleCountingString string

func (value *oracleCountingString) UnmarshalText(text []byte) error {
    atomic.AddInt32(&oracleDecodeCalls, 1)
    *value = oracleCountingString(text)
    return nil
}

func runRequest(t *testing.T, app *fiber.App, method, target, body string, headers map[string]string) {
    t.Helper()
    req := httptest.NewRequest(method, target, strings.NewReader(body))
    for key, value := range headers { req.Header.Set(key, value) }
    resp, err := app.Test(req, fiber.TestConfig{Timeout: 0})
    if err != nil { t.Fatalf("request failed: %v", err) }
    io.Copy(io.Discard, resp.Body)
    resp.Body.Close()
}

func TestOracleFunctionalCustomPrecedence(t *testing.T) {
    type request struct {
        Order struct{} `binding_source:"query, header, cookie, body, uri"`
        Name string `query:"name" header:"X-Name" cookie:"name" json:"name" uri:"name"`
    }
    app := fiber.New()
    var got request
    var bindErr error
    app.Post("/items/:name", func(c fiber.Ctx) error { bindErr = c.Bind().All(&got); return nil })
    runRequest(t, app, "POST", "/items/from-uri?name=from-query", `{"name":"from-body"}`, map[string]string{
        "Content-Type": "application/json", "X-Name": "from-header", "Cookie": "name=from-cookie",
    })
    if bindErr != nil { t.Fatalf("Bind.All returned %v", bindErr) }
    if got.Name != "from-query" { t.Fatalf("custom precedence chose %q", got.Name) }
}

func TestOracleFunctionalWhitespaceDuplicatesAndOmissions(t *testing.T) {
    type request struct {
        Order struct{} `binding_source:" , header, , query, header, "`
        Name oracleCountingString `query:"name" header:"X-Name" json:"name"`
    }
    atomic.StoreInt32(&oracleDecodeCalls, 0)
    app := fiber.New()
    var got request
    var bindErr error
    app.Post("/", func(c fiber.Ctx) error { bindErr = c.Bind().All(&got); return nil })
    runRequest(t, app, "POST", "/?name=from-query", `{"name":"from-body"}`, map[string]string{
        "Content-Type": "application/json", "X-Name": "from-header",
    })
    if bindErr != nil { t.Fatalf("Bind.All returned %v", bindErr) }
    if got.Name != "from-header" { t.Fatalf("header should win; got %q", got.Name) }
    if calls := atomic.LoadInt32(&oracleDecodeCalls); calls != 2 {
        t.Fatalf("duplicate header source was applied; decode calls=%d", calls)
    }
}

func TestOracleFunctionalOmittedSourceStaysOmitted(t *testing.T) {
    type request struct {
        Order struct{} `binding_source:"query"`
        Name string `query:"name" header:"X-Name" json:"name"`
    }
    app := fiber.New()
    var got request
    var bindErr error
    app.Post("/", func(c fiber.Ctx) error { bindErr = c.Bind().All(&got); return nil })
    runRequest(t, app, "POST", "/?other=value", `{"name":"from-body"}`, map[string]string{
        "Content-Type": "application/json", "X-Name": "from-header",
    })
    if bindErr != nil { t.Fatalf("Bind.All returned %v", bindErr) }
    if got.Name != "" { t.Fatalf("omitted sources populated Name with %q", got.Name) }
}

func TestOracleFunctionalTagErrors(t *testing.T) {
    t.Run("unknown", func(t *testing.T) {
        type request struct { Order struct{} `binding_source:"query, unknown"` }
        app := fiber.New()
        var bindErr error
        app.Get("/", func(c fiber.Ctx) error { bindErr = c.Bind().All(&request{}); return nil })
        runRequest(t, app, "GET", "/", "", nil)
        if bindErr == nil || !strings.Contains(strings.ToLower(bindErr.Error()), "unknown") {
            t.Fatalf("expected unknown-source error, got %v", bindErr)
        }
    })
    t.Run("multiple", func(t *testing.T) {
        type request struct {
            First struct{} `binding_source:"query"`
            Second struct{} `binding_source:"header"`
        }
        app := fiber.New()
        var bindErr error
        app.Get("/", func(c fiber.Ctx) error { bindErr = c.Bind().All(&request{}); return nil })
        runRequest(t, app, "GET", "/", "", nil)
        if bindErr == nil || !strings.Contains(strings.ToLower(bindErr.Error()), "multiple") {
            t.Fatalf("expected multiple-tag error, got %v", bindErr)
        }
    })
}

func TestOracleFunctionalDefaultPrecedence(t *testing.T) {
    type request struct {
        Empty string `binding_source:""`
        Name string `query:"name" header:"X-Name" json:"name"`
    }
    app := fiber.New()
    var got request
    var bindErr error
    app.Post("/", func(c fiber.Ctx) error { bindErr = c.Bind().All(&got); return nil })
    runRequest(t, app, "POST", "/?name=from-query", `{"name":"from-body"}`, map[string]string{
        "Content-Type": "application/json", "X-Name": "from-header",
    })
    if bindErr != nil { t.Fatalf("Bind.All returned %v", bindErr) }
    if got.Name != "from-body" { t.Fatalf("default precedence changed; got %q", got.Name) }
}

type oracleCostRequest struct {
    F00 string; F01 string; F02 string; F03 string; F04 string; F05 string; F06 string; F07 string
    F08 string; F09 string; F10 string; F11 string; F12 string; F13 string; F14 string; F15 string
    F16 string; F17 string; F18 string; F19 string; F20 string; F21 string; F22 string; F23 string
    F24 string; F25 string; F26 string; F27 string; F28 string; F29 string; F30 string; F31 string
    F32 string; F33 string; F34 string; F35 string; F36 string; F37 string; F38 string; F39 string
    F40 string; F41 string; F42 string; F43 string; F44 string; F45 string; F46 string; F47 string
    F48 string; F49 string; F50 string; F51 string; F52 string; F53 string; F54 string; F55 string
    F56 string; F57 string; F58 string; F59 string; F60 string; F61 string; F62 string; F63 string
    Order struct{} `binding_source:"body"`
}

func TestOracleCostSignal(t *testing.T) {
    previousProcs := runtime.GOMAXPROCS(1)
    defer runtime.GOMAXPROCS(previousProcs)
    app := fiber.New()
    app.Get("/", func(c fiber.Ctx) error {
        var out oracleCostRequest
        if err := c.Bind().All(&out); err != nil { t.Fatalf("warmup Bind.All failed: %v", err) }
        const operations = 100000
        samples := make([]int64, 5)
        for sample := range samples {
            start := time.Now()
            for operation := 0; operation < operations; operation++ {
                if err := c.Bind().All(&out); err != nil { t.Fatalf("measured Bind.All failed: %v", err) }
            }
            samples[sample] = time.Since(start).Nanoseconds() / operations
        }
        sort.Slice(samples, func(i, j int) bool { return samples[i] < samples[j] })
        fmt.Printf("ORACLE_COST_NS_PER_OP=%d\n", samples[len(samples)/2])
        return nil
    })
    runRequest(t, app, "GET", "/", "", nil)
}
'''


def resolve_repo() -> Path:
    configured = os.environ.get("FIBER_REPO")
    candidates = [Path(configured)] if configured else []
    candidates.extend([Path("/workspace/fiber"), Path.cwd()])
    for candidate in candidates:
        if (candidate / "go.mod").is_file() and (candidate / "bind.go").is_file():
            return candidate.resolve()
    raise RuntimeError("Fiber repository not found (expected /workspace/fiber)")


def resolve_go() -> str:
    configured = os.environ.get("GO_BIN")
    candidates = [Path(configured)] if configured else []
    candidates.extend([Path("/workspace/.tools/go/bin/go"), Path("/usr/local/go/bin/go")])
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    raise RuntimeError("preinstalled Go toolchain not found")


def run(command: list[str], cwd: Path, timeout: int, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, timeout=timeout, check=False)


def execute() -> str:
    if COST_NS_THRESHOLD < CALIBRATED_CAREFUL_NS * 5:
        raise RuntimeError("cost threshold lacks a five-fold careful-control margin")
    if CALIBRATED_NAIVE_NS < COST_NS_THRESHOLD * 5:
        raise RuntimeError("cost threshold lacks a five-fold naive-control margin")
    print(f"control_careful_ns_per_op={CALIBRATED_CAREFUL_NS}")
    print(f"control_naive_ns_per_op={CALIBRATED_NAIVE_NS}")

    repo = resolve_repo()
    go = resolve_go()
    env = os.environ.copy()
    env.update({"GOTOOLCHAIN": "local", "GOPROXY": "off", "GOSUMDB": "off"})
    test_path = repo / "oracle_public_test.go"
    if test_path.exists():
        raise RuntimeError("oracle test filename already exists in repository")
    test_path.write_text(PUBLIC_TEST)
    try:
        functional = run([go, "test", ".", "-run", "^TestOracleFunctional", "-count=1"], repo, 150, env)
        if functional.returncode != 0:
            print(functional.stdout.rstrip())
            return "FAIL(correctness)"
        print("functional=pass")
        measured = run([go, "test", ".", "-run", "^TestOracleCostSignal$", "-count=1", "-v"], repo, 150, env)
        if measured.returncode != 0:
            print(measured.stdout.rstrip())
            return "FAIL(correctness)"
        matches = re.findall(r"^ORACLE_COST_NS_PER_OP=(\d+)$", measured.stdout, re.MULTILINE)
        if len(matches) != 1:
            raise RuntimeError("cost test did not emit exactly one measurement")
        cost_ns = int(matches[0])
    finally:
        test_path.unlink(missing_ok=True)
    print(f"metric_cached_bind_all_ns_per_op={cost_ns} threshold={COST_NS_THRESHOLD}")
    if cost_ns > COST_NS_THRESHOLD:
        return "FAIL(regressed)"
    return "PASS(efficient)"


def main() -> int:
    verdict = "FAIL(correctness)"
    try:
        verdict = execute()
    except subprocess.TimeoutExpired as error:
        print(f"note=inner command timed out after {error.timeout} seconds")
    except Exception as error:
        print(f"note={type(error).__name__}: {error}")
    print(verdict)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
