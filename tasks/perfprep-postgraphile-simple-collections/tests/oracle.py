#!/usr/bin/env python3
import json
import os
import signal
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path.cwd()
NODE = os.environ.get("NODE", "node")
YARN = os.environ.get("YARN", "yarn")
PG_BIN = Path(os.environ.get("PG_BIN", "/opt/pgsql96/bin"))
PG_URL = os.environ.get("PG_URL", "postgres://postgres@127.0.0.1:55432/postgraphile_bench")
PG_USER = os.environ.get("PG_USER", "postgres")
QUERY = "query Bench { allBenchItemsList(first: 5) { itemNo payload } }"
MUTATION = 'mutation { createBenchItem(input:{benchItem:{payload:"0123456789abcdef0123456789abcdef"}}){benchItem{itemNo payload}} }'

class CorrectnessError(RuntimeError):
    pass

class RegressionError(RuntimeError):
    pass

def run(command, *, check=True, env=None, capture=True):
    result = subprocess.run(
        command,
        cwd=str(ROOT),
        env=env,
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.STDOUT if capture else None,
    )
    if check and result.returncode != 0:
        raise CorrectnessError("command failed: %s\n%s" % (" ".join(command), result.stdout or ""))
    return result

def ensure_postgres():
    ready = subprocess.run(
        [str(PG_BIN / "pg_isready"), "-h", "127.0.0.1", "-p", "55432"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ).returncode == 0
    if not ready:
        run([
            "su", "-s", "/bin/bash", "postgres", "-c",
            "/opt/pgsql96/bin/pg_ctl -D /var/lib/postgraphile-pg -l /var/lib/postgraphile-pg/server.log start",
        ])
    sql = """
DROP SCHEMA IF EXISTS bench CASCADE;
CREATE SCHEMA bench;
CREATE TABLE bench.bench_items(item_no serial primary key, payload text not null);
INSERT INTO bench.bench_items(payload)
SELECT md5(i::text) FROM generate_series(1,1000) AS i;
"""
    run([str(PG_BIN / "psql"), "-h", "127.0.0.1", "-p", "55432", "-U", PG_USER, "-d", "postgraphile_bench", "-v", "ON_ERROR_STOP=1", "-c", sql])

def post(port, query):
    request = urllib.request.Request(
        "http://127.0.0.1:%d/graphql" % port,
        data=json.dumps({"query": query}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            body = response.read().decode("utf-8")
            return response.status, json.loads(body)
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8")
        try:
            payload = json.loads(body)
        except Exception:
            payload = {"raw": body}
        return error.code, payload

def wait_server(process, port):
    deadline = time.time() + 60
    while time.time() < deadline:
        if process.poll() is not None:
            output = process.stdout.read() if process.stdout else ""
            raise CorrectnessError("server exited before readiness:\n" + output)
        try:
            status, payload = post(port, "{__typename}")
            if status == 200 and payload.get("data"):
                return
        except Exception:
            pass
        time.sleep(0.2)
    raise CorrectnessError("server did not become ready on port %d" % port)

def start_server(port, mode=None, *, instrument=None, watch=False):
    command = [NODE]
    env = os.environ.copy()
    if instrument:
        command += ["-r", str(instrument[0])]
        env["PERF_EVENTS"] = str(instrument[1])
    command += [
        "build/postgraphile/cli.js",
        "-c", PG_URL,
        "-s", "bench",
        "--disable-query-log",
        "--disable-graphiql",
        "-p", str(port),
    ]
    if mode is not None:
        command += ["--simple-collections", mode]
    if watch:
        command += ["--watch"]
    process = subprocess.Popen(
        command,
        cwd=str(ROOT),
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    wait_server(process, port)
    return process

def stop_server(process):
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=5)

def query_fields(port):
    status, payload = post(port, "{__schema{queryType{fields{name}}}}")
    if status != 200 or "errors" in payload:
        raise CorrectnessError("schema introspection failed: %s" % payload)
    return {field["name"] for field in payload["data"]["__schema"]["queryType"]["fields"]}

def assert_mode(port, mode, expected_connection, expected_list):
    process = start_server(port, mode)
    try:
        fields = query_fields(port)
        connection = "allBenchItems" in fields
        simple_list = "allBenchItemsList" in fields
        if (connection, simple_list) != (expected_connection, expected_list):
            raise CorrectnessError("mode %s exposed connection/list=%s/%s" % (mode, connection, simple_list))
        if mode == "only":
            status, payload = post(port, QUERY)
            rows = payload.get("data", {}).get("allBenchItemsList") if status == 200 else None
            if not isinstance(rows, list) or len(rows) != 5:
                raise CorrectnessError("only-mode list query failed: %s" % payload)
    finally:
        stop_server(process)

def write_instrumentation(directory):
    preload = directory / "instrument.js"
    events = directory / "events.jsonl"
    preload.write_text(r'''"use strict";
const fs = require("fs");
const Module = require("module");
const output = process.env.PERF_EVENTS;
function emit(event) { fs.appendFileSync(output, JSON.stringify(event) + "\n"); }
const originalLoad = Module._load;
const projectParent = { filename: process.cwd() + "/oracle-preload.js", paths: Module._nodeModulePaths(process.cwd()) };
const graphql = originalLoad("graphql", projectParent, false);
const wrappedGraphql = {};
Object.keys(graphql).forEach(function(key) { wrappedGraphql[key] = graphql[key]; });
const originalParse = graphql.parse;
const originalValidate = graphql.validate;
wrappedGraphql.parse = function(source) {
  emit({kind: "parse", query: source && source.body || String(source)});
  return originalParse.apply(this, arguments);
};
wrappedGraphql.validate = function() {
  emit({kind: "validate"});
  return originalValidate.apply(this, arguments);
};
const pg = originalLoad("pg", projectParent, false);
const originalQuery = pg.Client.prototype.query;
pg.Client.prototype.query = function(config) {
  const text = typeof config === "string" ? config : config && config.text;
  emit({kind: "sql", text: text || ""});
  return originalQuery.apply(this, arguments);
};
Module._load = function(request) {
  if (request === "graphql") return wrappedGraphql;
  return originalLoad.apply(this, arguments);
};
''')
    events.write_text("")
    return preload, events

def read_events(path):
    if not path.exists():
        return []
    events = []
    for line in path.read_text().splitlines():
        if line.strip():
            events.append(json.loads(line))
    return events

def count_query_parses(events, query):
    return sum(1 for event in events if event.get("kind") == "parse" and event.get("query") == query)

def performance_check():
    with tempfile.TemporaryDirectory(prefix="postgraphile-oracle-") as temp:
        temp_path = Path(temp)
        instrument = write_instrumentation(temp_path)
        process = start_server(5014, "only", instrument=instrument)
        latencies = []
        try:
            status, payload = post(5014, QUERY)
            if status != 200 or payload.get("errors"):
                raise CorrectnessError("warm query failed: %s" % payload)
            baseline = read_events(instrument[1])
            for _ in range(8):
                started = time.time()
                status, payload = post(5014, QUERY)
                latencies.append((time.time() - started) * 1000)
                if status != 200 or payload.get("errors"):
                    raise CorrectnessError("repeated query failed: %s" % payload)
            repeated = read_events(instrument[1])[len(baseline):]
            parse_delta = count_query_parses(repeated, QUERY)
            validate_delta = sum(1 for event in repeated if event.get("kind") == "validate")
            sql = [event.get("text", "").strip().lower() for event in repeated if event.get("kind") == "sql"]
            begins = sum(1 for text in sql if text == "begin")
            commits = sum(1 for text in sql if text == "commit")
            selects = sum(1 for text in sql if 'from "bench"."bench_items"' in text and text.startswith("select"))

            mutation_baseline = len(read_events(instrument[1]))
            status, payload = post(5014, MUTATION)
            if status != 200 or payload.get("errors"):
                raise CorrectnessError("mutation safety query failed: %s" % payload)
            mutation_events = read_events(instrument[1])[mutation_baseline:]
            mutation_sql = [event.get("text", "").strip().lower() for event in mutation_events if event.get("kind") == "sql"]
            mutation_transaction = "begin" in mutation_sql and "commit" in mutation_sql
        finally:
            stop_server(process)

        process = start_server(5015, "only", instrument=instrument, watch=True)
        try:
            post(5015, QUERY)
            post(5015, QUERY)
            before_schema = read_events(instrument[1])
            before_target_parses = count_query_parses(before_schema, QUERY)
            run([str(PG_BIN / "psql"), "-h", "127.0.0.1", "-p", "55432", "-U", PG_USER, "-d", "postgraphile_bench", "-v", "ON_ERROR_STOP=1", "-c", "ALTER TABLE bench.bench_items ADD COLUMN watch_marker text"])
            deadline = time.time() + 30
            changed = False
            while time.time() < deadline:
                status, payload = post(5015, '{__type(name:"BenchItem"){fields{name}}}')
                names = [field["name"] for field in payload.get("data", {}).get("__type", {}).get("fields", [])] if status == 200 else []
                if "watchMarker" in names:
                    changed = True
                    break
                time.sleep(0.25)
            if not changed:
                raise CorrectnessError("watch mode did not publish the changed schema")
            post(5015, QUERY)
            after_target_parses = count_query_parses(read_events(instrument[1]), QUERY)
            schema_invalidated = after_target_parses == before_target_parses + 1
        finally:
            stop_server(process)

        metric = {
            "requests": 8,
            "parse_delta": parse_delta,
            "validate_delta": validate_delta,
            "sql_delta": len(sql),
            "application_selects": selects,
            "begin_delta": begins,
            "commit_delta": commits,
            "mutation_transaction": mutation_transaction,
            "schema_cache_invalidated": schema_invalidated,
            "p50_ms": round(statistics.median(latencies), 3),
            "p95_ms": round(sorted(latencies)[max(0, int(len(latencies) * 0.95) - 1)], 3),
        }
        efficient = (
            parse_delta <= 1 and validate_delta <= 1 and
            begins == 0 and commits == 0 and selects == 8 and
            mutation_transaction and schema_invalidated
        )
        return metric, efficient

def main():
    functional_passed = False
    try:
        ensure_postgres()
        run([YARN, "install", "--offline", "--ignore-engines"])
        run(["scripts/build"])

        help_result = run([NODE, "build/postgraphile/cli.js", "--help"])
        if "--simple-collections <omit|both|only>" not in help_result.stdout:
            raise CorrectnessError("CLI help does not advertise omit/both/only")
        invalid = run([NODE, "build/postgraphile/cli.js", "--simple-collections", "invalid", "--no-server"], check=False)
        if invalid.returncode == 0:
            raise CorrectnessError("invalid simple-collections value was accepted")

        typecheck = ROOT / "src" / "oraclePublicTypecheck.ts"
        typecheck.write_text("import postgraphile from './postgraphile/postgraphile'\npostgraphile(undefined, 'public', { simpleCollections: 'only' })\n")
        try:
            run([NODE, "node_modules/typescript/bin/tsc", "--noEmit", "-p", "tsconfig.json"])
        finally:
            if typecheck.exists():
                typecheck.unlink()

        assert_mode(5010, None, True, False)
        assert_mode(5011, "omit", True, False)
        assert_mode(5012, "only", False, True)
        assert_mode(5013, "both", True, True)
        functional_passed = True

        metric, efficient = performance_check()
        print("METRIC " + json.dumps(metric, sort_keys=True))
        if not efficient:
            raise RegressionError("repeated public HTTP requests still redo static work or transact reads")
        print("PASS(efficient)")
        return 0
    except CorrectnessError as error:
        print("FAIL(correctness): %s" % error)
        return 1
    except RegressionError as error:
        if not functional_passed:
            print("FAIL(correctness): performance check reached before correctness passed")
        else:
            print("FAIL(regressed): %s" % error)
        return 1
    except Exception as error:
        if functional_passed:
            print("FAIL(regressed): oracle error after correctness passed: %s" % error)
        else:
            print("FAIL(correctness): oracle error: %s" % error)
        return 1

if __name__ == "__main__":
    sys.exit(main())
