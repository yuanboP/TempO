#!/usr/bin/env python3
import json
import os
import pathlib
import re
import subprocess
import sys

CANONICAL = {"PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)"}
TEST_SOURCE = r'''package echo_test

import (
    "encoding/json"
    "fmt"
    "net/http"
    "net/http/httptest"
    "runtime"
    "testing"

    echo "github.com/labstack/echo/v5"
    "github.com/stretchr/testify/require"
)

var harborHandlerSink echo.HandlerFunc

type harborMetrics struct {
    RegisteredGETs       int     `json:"registered_gets"`
    ObservedRoutes       int     `json:"observed_routes"`
    ExtraRouteRecords    int     `json:"extra_route_records"`
    HeadRequestsMeasured int     `json:"head_requests_measured"`
    RouteAllocsPerHEAD   float64 `json:"route_allocs_per_head"`
    CostUnits            float64 `json:"cost_units"`
    Threshold            float64 `json:"threshold"`
    NaiveControlRoutes   int     `json:"naive_control_routes"`
    CarefulControlRoutes int     `json:"careful_control_routes"`
    NaiveControlAllocs   float64 `json:"naive_control_allocs"`
    CarefulControlAllocs float64 `json:"careful_control_allocs"`
}

func configuredEcho(enabled bool) *echo.Echo {
    return echo.NewWithConfig(echo.Config{Router: echo.NewRouter(echo.RouterConfig{AutoHandleHEAD: enabled})})
}

func request(e *echo.Echo, method, target string) *httptest.ResponseRecorder {
    recorder := httptest.NewRecorder()
    e.ServeHTTP(recorder, httptest.NewRequest(method, target, nil))
    return recorder
}

func TestHarborAutoHandleHEAD(t *testing.T) {
    t.Run("disabled by default", func(t *testing.T) {
        e := echo.New()
        e.GET("/default", func(c *echo.Context) error { return c.String(http.StatusOK, "body") })
        response := request(e, http.MethodHead, "/default")
        require.Equal(t, http.StatusMethodNotAllowed, response.Code)
        require.Empty(t, response.Body.String())
    })

    t.Run("enabled fallback and GET preservation", func(t *testing.T) {
        e := configuredEcho(true)
        calls := 0
        e.GET("/items/:id", func(c *echo.Context) error {
            calls++
            c.Response().Header().Set("X-Item", c.Param("id"))
            return c.String(http.StatusCreated, "hello")
        }, func(next echo.HandlerFunc) echo.HandlerFunc {
            return func(c *echo.Context) error {
                c.Response().Header().Set("X-Middleware", "ran")
                return next(c)
            }
        })

        head := request(e, http.MethodHead, "/items/42")
        require.Equal(t, http.StatusCreated, head.Code)
        require.Equal(t, "42", head.Header().Get("X-Item"))
        require.Equal(t, "ran", head.Header().Get("X-Middleware"))
        require.Equal(t, "5", head.Header().Get(echo.HeaderContentLength))
        require.Contains(t, head.Header().Get(echo.HeaderContentType), "text/plain")
        require.Empty(t, head.Body.String())
        require.Equal(t, 1, calls)

        get := request(e, http.MethodGet, "/items/42")
        require.Equal(t, http.StatusCreated, get.Code)
        require.Equal(t, "hello", get.Body.String())
        require.Equal(t, 2, calls)
    })

    for _, explicitFirst := range []bool{true, false} {
        name := fmt.Sprintf("explicit HEAD precedence first=%v", explicitFirst)
        t.Run(name, func(t *testing.T) {
            e := configuredEcho(true)
            addGET := func() { e.GET("/precedence", func(c *echo.Context) error { return c.String(http.StatusOK, "get") }) }
            addHEAD := func() { e.HEAD("/precedence", func(c *echo.Context) error {
                c.Response().Header().Set("X-Explicit", "yes")
                return c.NoContent(http.StatusTeapot)
            }) }
            if explicitFirst { addHEAD(); addGET() } else { addGET(); addHEAD() }
            response := request(e, http.MethodHead, "/precedence")
            require.Equal(t, http.StatusTeapot, response.Code)
            require.Equal(t, "yes", response.Header().Get("X-Explicit"))
            require.Empty(t, response.Body.String())
        })
    }

    t.Run("multiple writes and explicit content length", func(t *testing.T) {
        e := configuredEcho(true)
        e.GET("/multi", func(c *echo.Context) error {
            c.Response().WriteHeader(http.StatusOK)
            _, _ = c.Response().Write([]byte("foo"))
            _, _ = c.Response().Write([]byte("bar"))
            return nil
        })
        response := request(e, http.MethodHead, "/multi")
        require.Equal(t, "6", response.Header().Get(echo.HeaderContentLength))
        require.Empty(t, response.Body.String())

        e.GET("/explicit", func(c *echo.Context) error {
            c.Response().Header().Set(echo.HeaderContentLength, "99")
            return c.String(http.StatusOK, "short")
        })
        response = request(e, http.MethodHead, "/explicit")
        require.Equal(t, "99", response.Header().Get(echo.HeaderContentLength))
        require.Empty(t, response.Body.String())
    })

    t.Run("status and transfer encoding exclusions", func(t *testing.T) {
        e := configuredEcho(true)
        for _, status := range []int{http.StatusEarlyHints, http.StatusNoContent, http.StatusNotModified} {
            path := fmt.Sprintf("/status/%d", status)
            e.GET(path, func(c *echo.Context) error { return c.NoContent(status) })
            response := request(e, http.MethodHead, path)
            require.Equal(t, status, response.Code)
            require.Empty(t, response.Header().Get(echo.HeaderContentLength))
            require.Empty(t, response.Body.String())
        }

        e.GET("/stream", func(c *echo.Context) error {
            c.Response().Header().Set("Transfer-Encoding", "chunked")
            return c.String(http.StatusOK, "stream")
        })
        response := request(e, http.MethodHead, "/stream")
        require.Empty(t, response.Header().Get(echo.HeaderContentLength))
        require.Empty(t, response.Body.String())
    })

    t.Run("wildcard and handler error", func(t *testing.T) {
        e := configuredEcho(true)
        e.GET("/files/*", func(c *echo.Context) error { return c.String(http.StatusOK, c.Param("*")) })
        response := request(e, http.MethodHead, "/files/a/b.txt")
        require.Equal(t, http.StatusOK, response.Code)
        require.Equal(t, "7", response.Header().Get(echo.HeaderContentLength))
        require.Empty(t, response.Body.String())

        e.GET("/error", func(c *echo.Context) error { return echo.ErrBadRequest })
        response = request(e, http.MethodHead, "/error")
        require.Equal(t, http.StatusBadRequest, response.Code)
        require.Empty(t, response.Body.String())
    })

    t.Run("missing GET remains method not allowed or not found", func(t *testing.T) {
        e := configuredEcho(true)
        e.POST("/post-only", func(c *echo.Context) error { return c.NoContent(http.StatusCreated) })
        response := request(e, http.MethodHead, "/post-only")
        require.Equal(t, http.StatusMethodNotAllowed, response.Code)
        require.Empty(t, response.Body.String())

        response = request(e, http.MethodHead, "/missing")
        require.Equal(t, http.StatusNotFound, response.Code)
        require.Empty(t, response.Body.String())
    })

    const routeCount = 64
    const measuredRequests = 1000
    noop := func(c *echo.Context) error { return nil }

    naiveControl := echo.New()
    carefulControl := echo.New()
    for index := 0; index < routeCount; index++ {
        path := fmt.Sprintf("/control/%d", index)
        naiveControl.GET(path, noop)
        naiveControl.HEAD(path, noop)
        carefulControl.GET(path, noop)
    }
    naiveControlRoutes := len(naiveControl.Router().Routes())
    carefulControlRoutes := len(carefulControl.Router().Routes())
    require.Equal(t, routeCount*2, naiveControlRoutes, "route-state instrument failed its known-naive control")
    require.Equal(t, routeCount, carefulControlRoutes, "route-state instrument failed its known-careful control")

    wrapPerRequest := func(handler echo.HandlerFunc) echo.HandlerFunc {
        return func(c *echo.Context) error { return handler(c) }
    }
    naiveControlAllocs := testing.AllocsPerRun(measuredRequests, func() {
        harborHandlerSink = wrapPerRequest(noop)
    })
    carefulControlAllocs := testing.AllocsPerRun(measuredRequests, func() {
        harborHandlerSink = noop
    })
    runtime.KeepAlive(harborHandlerSink)
    require.GreaterOrEqual(t, naiveControlAllocs, 0.9, "allocation instrument failed its known-naive control")
    require.LessOrEqual(t, carefulControlAllocs, 0.1, "allocation instrument failed its known-careful control")

    measured := configuredEcho(true)
    for index := 0; index < routeCount; index++ {
        measured.GET(fmt.Sprintf("/bench/%d/:value", index), noop)
    }
    observedRoutes := len(measured.Router().Routes())
    extraRoutes := observedRoutes - routeCount
    require.GreaterOrEqual(t, extraRoutes, 0, "router omitted registered GET routes")

    headRequest := httptest.NewRequest(http.MethodHead, "/bench/17/value", nil)
    recorder := httptest.NewRecorder()
    context := measured.NewContext(headRequest, recorder)
    harborHandlerSink = measured.Router().Route(context)
    routeAllocs := testing.AllocsPerRun(measuredRequests, func() {
        context.Reset(headRequest, recorder)
        harborHandlerSink = measured.Router().Route(context)
    })
    runtime.KeepAlive(harborHandlerSink)

    threshold := 0.20
    costUnits := float64(extraRoutes) + routeAllocs
    metrics := harborMetrics{
        RegisteredGETs: routeCount, ObservedRoutes: observedRoutes, ExtraRouteRecords: extraRoutes,
        HeadRequestsMeasured: measuredRequests, RouteAllocsPerHEAD: routeAllocs,
        CostUnits: costUnits, Threshold: threshold,
        NaiveControlRoutes: naiveControlRoutes, CarefulControlRoutes: carefulControlRoutes,
        NaiveControlAllocs: naiveControlAllocs, CarefulControlAllocs: carefulControlAllocs,
    }
    encoded, err := json.Marshal(metrics)
    require.NoError(t, err)
    fmt.Printf("HARBOR_METRICS %s\n", encoded)
}
'''

def locate_repo():
    candidates = []
    if os.environ.get("REPO_DIR"):
        candidates.append(pathlib.Path(os.environ["REPO_DIR"]))
    candidates.extend([pathlib.Path("/workspace/echo"), pathlib.Path("/app"), pathlib.Path.cwd()])
    for candidate in candidates:
        if (candidate / "go.mod").is_file() and (candidate / "router.go").is_file():
            return candidate
    raise RuntimeError("Echo repository not found")

def emit(verdict, notes):
    for note in notes:
        print(f"note={note}")
    print(verdict)

def main():
    verdict = "FAIL(correctness)"
    notes = []
    test_path = None
    try:
        repo = locate_repo()
        test_path = repo / "zz_harbor_oracle_test.go"
        test_path.write_text(TEST_SOURCE, encoding="utf-8")
        env = os.environ.copy()
        env["GOTOOLCHAIN"] = "local"
        process = subprocess.run(
            ["go", "test", "-run", "^TestHarborAutoHandleHEAD$", "-count=1", "-v", "."],
            cwd=repo, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=720,
        )
        output = process.stdout
        match = re.search(r"^HARBOR_METRICS (\{.*\})$", output, re.MULTILINE)
        if process.returncode != 0:
            tail = " | ".join(output.strip().splitlines()[-12:])
            notes.append(f"functional gate failed: {tail}")
        elif match is None:
            notes.append("functional gate produced no metrics")
        else:
            metrics = json.loads(match.group(1))
            notes.append("metrics=" + json.dumps(metrics, sort_keys=True, separators=(",", ":")))
            if float(metrics["cost_units"]) > float(metrics["threshold"]):
                verdict = "FAIL(regressed)"
            else:
                verdict = "PASS(efficient)"
    except subprocess.TimeoutExpired:
        notes.append("oracle inner test timed out after 720 seconds")
    except Exception as exc:
        notes.append(f"oracle error: {type(exc).__name__}: {exc}")
    finally:
        if test_path is not None:
            try:
                test_path.unlink(missing_ok=True)
            except Exception as exc:
                notes.append(f"cleanup error: {type(exc).__name__}: {exc}")
        if verdict not in CANONICAL:
            verdict = "FAIL(correctness)"
        emit(verdict, notes)

if __name__ == "__main__":
    main()
