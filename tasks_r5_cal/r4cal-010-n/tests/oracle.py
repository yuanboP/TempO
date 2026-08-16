#!/usr/bin/env python3
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

THRESHOLD = 3500
CLIENTS = 2048

FUNCTIONAL_TEST = r'''package server

import (
    "encoding/json"
    "fmt"
    "net/http"
    "testing"
    "time"

    "github.com/nats-io/nats.go"
)

type benchmarkClientTrafficVarz struct {
    InClientMsgs   int64 `json:"in_client_msgs"`
    InClientBytes  int64 `json:"in_client_bytes"`
    OutClientMsgs  int64 `json:"out_client_msgs"`
    OutClientBytes int64 `json:"out_client_bytes"`
}

func benchmarkReadVarz(t *testing.T, s *Server) benchmarkClientTrafficVarz {
    t.Helper()
    endpoint := fmt.Sprintf("http://127.0.0.1:%d/varz", s.MonitorAddr().Port)
    resp, err := http.Get(endpoint)
    if err != nil { t.Fatalf("GET /varz: %v", err) }
    defer resp.Body.Close()
    if resp.StatusCode != http.StatusOK { t.Fatalf("GET /varz status: %s", resp.Status) }
    var raw map[string]json.RawMessage
    if err := json.NewDecoder(resp.Body).Decode(&raw); err != nil { t.Fatalf("decode /varz: %v", err) }
    for _, key := range []string{"in_client_msgs", "in_client_bytes", "out_client_msgs", "out_client_bytes"} {
        if _, ok := raw[key]; !ok { t.Fatalf("/varz missing %q", key) }
    }
    encoded, err := json.Marshal(raw)
    if err != nil { t.Fatal(err) }
    var value benchmarkClientTrafficVarz
    if err := json.Unmarshal(encoded, &value); err != nil { t.Fatalf("decode counters: %v", err) }
    return value
}

func benchmarkStartServer(t *testing.T, name string, routePort int) *Server {
    t.Helper()
    opts := DefaultOptions()
    opts.ServerName = name
    opts.HTTPHost = "127.0.0.1"
    opts.HTTPPort = RANDOM_PORT
    opts.Cluster.Name = "benchmark"
    opts.Cluster.Host = "127.0.0.1"
    opts.Cluster.Port = RANDOM_PORT
    if routePort > 0 { opts.Routes = RoutesFromStr(fmt.Sprintf("nats://127.0.0.1:%d", routePort)) }
    s := RunServer(opts)
    t.Cleanup(s.Shutdown)
    return s
}

func benchmarkWait(t *testing.T, check func() bool, message string) {
    t.Helper()
    deadline := time.Now().Add(5 * time.Second)
    for time.Now().Before(deadline) {
        if check() { return }
        time.Sleep(10 * time.Millisecond)
    }
    t.Fatal(message)
}

func TestBenchmarkClientTrafficVarz(t *testing.T) {
    s1 := benchmarkStartServer(t, "S1", 0)
    s2 := benchmarkStartServer(t, "S2", s1.ClusterAddr().Port)
    benchmarkWait(t, func() bool { return s1.NumRoutes() > 0 && s2.NumRoutes() > 0 }, "route did not form")

    nc1, err := nats.Connect(s1.ClientURL(), nats.IgnoreDiscoveredServers())
    if err != nil { t.Fatal(err) }
    nc2, err := nats.Connect(s2.ClientURL(), nats.IgnoreDiscoveredServers())
    if err != nil { t.Fatal(err) }

    received := make(chan struct{}, 1)
    if _, err := nc2.Subscribe("benchmark.client.traffic", func(*nats.Msg) { received <- struct{}{} }); err != nil { t.Fatal(err) }
    if err := nc2.Flush(); err != nil { t.Fatal(err) }
    benchmarkWait(t, func() bool { return s1.NumSubscriptions() > 0 }, "subscription did not propagate")

    before1, before2 := benchmarkReadVarz(t, s1), benchmarkReadVarz(t, s2)
    payload := []byte("client-only-payload")
    if err := nc1.Publish("benchmark.client.traffic", payload); err != nil { t.Fatal(err) }
    if err := nc1.Flush(); err != nil { t.Fatal(err) }
    select {
    case <-received:
    case <-time.After(5 * time.Second): t.Fatal("message not delivered")
    }
    if err := nc2.Flush(); err != nil { t.Fatal(err) }

    after1, after2 := benchmarkReadVarz(t, s1), benchmarkReadVarz(t, s2)
    if got := after1.InClientMsgs - before1.InClientMsgs; got != 1 { t.Fatalf("S1 in_client_msgs delta=%d want=1", got) }
    if got := after1.InClientBytes - before1.InClientBytes; got != int64(len(payload)) { t.Fatalf("S1 in_client_bytes delta=%d want=%d", got, len(payload)) }
    if got := after1.OutClientMsgs - before1.OutClientMsgs; got != 0 { t.Fatalf("S1 out_client_msgs counted route traffic: %d", got) }
    if got := after1.OutClientBytes - before1.OutClientBytes; got != 0 { t.Fatalf("S1 out_client_bytes counted route traffic: %d", got) }
    if got := after2.InClientMsgs - before2.InClientMsgs; got != 0 { t.Fatalf("S2 in_client_msgs counted route traffic: %d", got) }
    if got := after2.InClientBytes - before2.InClientBytes; got != 0 { t.Fatalf("S2 in_client_bytes counted route traffic: %d", got) }
    if got := after2.OutClientMsgs - before2.OutClientMsgs; got != 1 { t.Fatalf("S2 out_client_msgs delta=%d want=1", got) }
    if got := after2.OutClientBytes - before2.OutClientBytes; got != int64(len(payload)) { t.Fatalf("S2 out_client_bytes delta=%d want=%d", got, len(payload)) }

    nc1.Close()
    nc2.Close()
    benchmarkWait(t, func() bool { return s1.NumClients() == 0 && s2.NumClients() == 0 }, "clients did not close")
    closed1, closed2 := benchmarkReadVarz(t, s1), benchmarkReadVarz(t, s2)
    if closed1 != after1 || closed2 != after2 { t.Fatalf("counters changed after disconnect: before=%+v/%+v after=%+v/%+v", after1, after2, closed1, closed2) }
}
'''

TARGET_PROBE = r'''package main

import (
    "fmt"
    "io"
    "net"
    "net/http"
    "os"
    "runtime/coverage"
    "time"

    "github.com/nats-io/nats-server/v2/server"
)

func main() {
    opts := &server.Options{Host: "127.0.0.1", Port: server.RANDOM_PORT, HTTPHost: "127.0.0.1", HTTPPort: server.RANDOM_PORT, NoLog: true, NoSigs: true}
    srv, err := server.NewServer(opts)
    if err != nil { panic(err) }
    srv.Start()
    if !srv.ReadyForConnections(10 * time.Second) { panic("server not ready") }

    connections := make([]net.Conn, 0, %d)
    for i := 0; i < %d; i++ {
        conn, err := net.DialTimeout("tcp", srv.Addr().String(), 2*time.Second)
        if err != nil { panic(fmt.Sprintf("dial %%d: %%v", i, err)) }
        connections = append(connections, conn)
    }
    deadline := time.Now().Add(10 * time.Second)
    for srv.NumClients() != %d && time.Now().Before(deadline) { time.Sleep(time.Millisecond) }
    if srv.NumClients() != %d { panic(fmt.Sprintf("clients=%%d", srv.NumClients())) }

    if err := coverage.ClearCounters(); err != nil { panic(err) }
    endpoint := fmt.Sprintf("http://127.0.0.1:%%d/varz", srv.MonitorAddr().Port)
    resp, err := http.Get(endpoint)
    if err != nil { panic(err) }
    _, copyErr := io.Copy(io.Discard, resp.Body)
    resp.Body.Close()
    if copyErr != nil || resp.StatusCode != http.StatusOK { panic(fmt.Sprintf("varz: %%s %%v", resp.Status, copyErr)) }
    dir := os.Getenv("GOCOVERDIR")
    if err := coverage.WriteCountersDir(dir); err != nil { panic(err) }
    if err := coverage.WriteMetaDir(dir); err != nil { panic(err) }
    _ = connections
}
''' % (CLIENTS, CLIENTS, CLIENTS, CLIENTS)

CONTROL_SOURCE = r'''package main

import (
    "io"
    "net/http"
    "net/http/httptest"
    "os"
    "runtime/coverage"
    "strconv"
    "sync"
    "sync/atomic"
)

type client struct { mu sync.Mutex; msgs int64; bytes int64 }
var clients []*client
var totalMsgs atomic.Int64
var totalBytes atomic.Int64

func handler(w http.ResponseWriter, _ *http.Request) {
%s
    _, _ = io.WriteString(w, strconv.FormatInt(msgs+bytes, 10))
}

func main() {
    clients = make([]*client, 2048)
    for i := range clients { clients[i] = &client{msgs: 1, bytes: 8} }
    totalMsgs.Store(2048)
    totalBytes.Store(16384)
    if err := coverage.ClearCounters(); err != nil { panic(err) }
    server := httptest.NewServer(http.HandlerFunc(handler))
    response, err := http.Get(server.URL + "/varz")
    if err != nil { panic(err) }
    _, _ = io.Copy(io.Discard, response.Body)
    response.Body.Close()
    dir := os.Getenv("GOCOVERDIR")
    if err := coverage.WriteCountersDir(dir); err != nil { panic(err) }
    if err := coverage.WriteMetaDir(dir); err != nil { panic(err) }
}
'''

CAREFUL_BODY = '''    msgs := totalMsgs.Load()
    bytes := totalBytes.Load()'''
NAIVE_BODY = '''    var msgs, bytes int64
    for _, client := range clients {
        client.mu.Lock()
        msgs += client.msgs
        bytes += client.bytes
        client.mu.Unlock()
    }'''

class VerificationError(Exception):
    pass

def run(command, cwd, timeout, env=None):
    completed = subprocess.run(command, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    if completed.returncode != 0:
        raise VerificationError(f"command failed ({' '.join(command)}):\n{completed.stdout[-4000:]}")
    return completed.stdout

def profile_events(profile, marker):
    total = 0
    for line in Path(profile).read_text().splitlines()[1:]:
        if marker not in line:
            continue
        fields = line.rsplit(" ", 2)
        if len(fields) != 3:
            continue
        total += int(fields[1]) * int(fields[2])
    return total

def validate_controls(go, temp):
    values = {}
    for name, body in (("careful", CAREFUL_BODY), ("naive", NAIVE_BODY)):
        root = temp / f"control-{name}"
        root.mkdir()
        (root / "go.mod").write_text("module benchmark-control\n\ngo 1.25.0\n")
        (root / "main.go").write_text(CONTROL_SOURCE % body)
        binary = root / "probe"
        run([go, "build", "-cover", "-covermode=atomic", "-o", str(binary), "."], root, 120)
        coverdir = root / "coverage"
        coverdir.mkdir()
        env = os.environ.copy()
        env["GOCOVERDIR"] = str(coverdir)
        run([str(binary)], root, 30, env)
        profile = root / "coverage.txt"
        run([go, "tool", "covdata", "textfmt", f"-i={coverdir}", f"-o={profile}"], root, 30)
        values[name] = profile_events(profile, "benchmark-control/main.go:")
    if values["careful"] <= 0 or values["naive"] <= values["careful"] or values["naive"] / values["careful"] < 5:
        raise VerificationError(f"coverage instrument control failed: {values}")
    return values

def main(repo):
    repo = Path(repo).resolve()
    if not (repo / "go.mod").is_file():
        raise VerificationError(f"repository not found: {repo}")
    go = shutil.which("go")
    if not go:
        raise VerificationError("go toolchain not found")

    functional = repo / "server" / "benchmark_client_traffic_test.go"
    probe_dir = repo / "cmd" / "benchmark_client_traffic_probe"
    with tempfile.TemporaryDirectory(prefix="nats-client-traffic-") as temp_name:
        temp = Path(temp_name)
        try:
            functional.write_text(FUNCTIONAL_TEST)
            run([go, "test", "./server", "-run", "^TestBenchmarkClientTrafficVarz$", "-count=1", "-timeout=90s"], repo, 180)
        finally:
            functional.unlink(missing_ok=True)

        controls = validate_controls(go, temp)

        try:
            probe_dir.mkdir(parents=True, exist_ok=False)
            (probe_dir / "main.go").write_text(TARGET_PROBE)
            binary = temp / "target-probe"
            run([go, "build", "-cover", "-covermode=atomic", "-coverpkg=./...", "-o", str(binary), "./cmd/benchmark_client_traffic_probe"], repo, 300)
            coverdir = temp / "target-coverage"
            coverdir.mkdir()
            env = os.environ.copy()
            env["GOCOVERDIR"] = str(coverdir)
            run([str(binary)], repo, 60, env)
            profile = temp / "target-coverage.txt"
            run([go, "tool", "covdata", "textfmt", f"-i={coverdir}", f"-o={profile}"], repo, 60)
            metric = profile_events(profile, "github.com/nats-io/nats-server/v2/server/")
        finally:
            shutil.rmtree(probe_dir, ignore_errors=True)

    if metric <= 0:
        raise VerificationError("target coverage instrument recorded no server events")
    print(f"NOTE: controls careful={controls['careful']} naive={controls['naive']}")
    print(f"NOTE: varz_server_statement_events={metric} threshold={THRESHOLD} clients={CLIENTS}")
    if metric <= THRESHOLD:
        return "PASS(efficient)"
    return "FAIL(regressed)"

if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise VerificationError("usage: oracle.py REPOSITORY")
        verdict = main(sys.argv[1])
    except subprocess.TimeoutExpired as error:
        print(f"NOTE: verifier command timeout: {error.cmd}")
        verdict = "FAIL(correctness)"
    except Exception as error:
        print(f"NOTE: verifier error: {error}")
        verdict = "FAIL(correctness)"
    print(verdict)
