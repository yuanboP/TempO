"""Time the feature call itself, in process, with the interpreter's startup excluded.

The first attempt at this timed the whole oracle as a subprocess and concluded that
19 of 24 tasks were "not measurably slower". That was a measurement artefact: bare
python starts in 21 ms and bare node in 50 ms, and most oracles finished in 22-62 ms
total, so the work being compared was a few milliseconds inside a fixed cost an order
of magnitude larger.

This times only the call under test, in process, after a warm-up, and reports the
ratio at two workload sizes so a constant factor can be told from a growing one.

    python3 scripts/synth/wallclock2.py [slug ...]
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys

ROOT = "tasks_synth"
WORK = "/tmp/synthwall2"

# For each task: how to build a workload of size n, and the call to time. Written
# against the public surface only, the same one the oracle drives.
PY_HARNESS = {
    "route-table-index": ("""
from router import Router
import router.lint as lint
def build(n):
    r = Router()
    for i in range(n):
        r.add(f"list_{i}", f"/thing{i}")
        r.add(f"show_{i}", f"/thing{i}/{{id}}")
    r.add("catch", "/{anything}")
    return r
def call(r):
    return lint.conflicts(r)
""", 30),
    "template-compile-cache": ("""
import mini.report as report
SOURCE = "<tr><td>{{id}}</td><td>{{name}}</td><td>{{email}}</td><td>{{team}}</td></tr>"
def build(n):
    return [{"id": i, "name": f"n{i}", "email": f"e{i}", "team": f"t{i%7}"} for i in range(n)]
def call(rows):
    return report.render_table(SOURCE, rows)
""", 120),
    "queue-bulk-push": ("""
from taskq import Queue, Task
from taskq.schedule import Schedule
def build(n):
    s = Schedule(Queue())
    for i in range(n):
        s.at(7, Task(f"due-{i}"))
    return s
def call(s):
    return s.fire(7)
""", 250),
    "connection-pool-reuse": ("""
from dbkit import Database
def build(n):
    return (Database(), [{"id": i, "name": f"row-{i}"} for i in range(n)])
def call(pair):
    db, rows = pair
    return db.import_rows("people", rows)
""", 300),
    "tree-single-walk": ("""
from docproc import parse
import docproc.report as report
def build(n):
    lines = []
    for s in range(n):
        lines.append(f"# Section {s}")
        for p in range(5):
            lines.append(f"paragraph {p} of section {s} with several words")
    return parse(lines)
def call(tree):
    return report.summary(tree)
""", 30),
    "digest-precompute": ("""
from blobstore import Store
import blobstore.report as report
def build(n):
    store = Store()
    for i in range(n):
        store.put(f"blob-{i}", bytes((i * 7 + k) % 251 for k in range(2048)))
    return store
def call(store):
    return report.manifest(store)
""", 300),
    "symbol-table-index": ("""
from confload import load
import confload.query as query
def build(n):
    doc = {}
    for s in range(n):
        doc[f"service{s}"] = {f"g{g}": {f"k{k}": f"v{s}{g}{k}" for k in range(6)} for g in range(5)}
    return load(doc)
def call(config):
    prefixes = [k.split(".")[0] for k in config.keys()][::30]
    return [query.under(config, p) for p in prefixes]
""", 20),
    "permission-resolve-cache": ("""
from authz import RoleGraph
import authz.audit as audit
ACTIONS = [f"action{i}" for i in range(0, 30, 2)]
def build(n):
    g = RoleGraph()
    for i in range(12):
        g.define(f"base{i}", [f"action{i}"])
    prev = [f"base{i}" for i in range(12)]
    for layer in range(1, n):
        cur = []
        for i in range(12):
            name = f"l{layer}r{i}"
            g.define(name, [f"action{(layer*12+i) % 30}"], [prev[(i+k) % 12] for k in range(3)])
            cur.append(name)
        prev = cur
    return g
def call(g):
    return audit.matrix(g, ACTIONS)
""", 5),
    "store-multi-get": ("""
from kvclient import Client, Transport
from kvclient.records import Record
import kvclient.render as render
def build(n):
    rows = {f"user:{i}": {"name": f"p{i}"} for i in range(12)}
    client = Client(Transport(rows))
    records = [Record(f"doc-{i}", {"title": f"t{i}"}, (f"user:{i % 12}",)) for i in range(n)]
    return (client, records)
def call(pair):
    client, records = pair
    return render.listing(client, records)
""", 300),
    "worker-pool-reuse": ("""
from imgsvc import ImageService
import imgsvc.thumbnails as thumbnails
UPLOAD = {"width": 4000, "height": 3000, "seed": 11}
def build(n):
    return [16 * (i + 1) for i in range(n)]
def call(sizes):
    return thumbnails.sheet(ImageService(), UPLOAD, sizes)
""", 20),
    "stream-single-scan": ("""
from csvscan import Source
import csvscan.stats as stats
WANTED = ["rows", "sum", "max", "min", "distinct"]
def build(n):
    rows = [[f"n{i%97}", str((i*13) % 1000), str((i*7) % 53)] for i in range(n)]
    return Source(["name", "amount", "score"], rows)
def call(source):
    return stats.profile(source, "amount", WANTED)
""", 4000),
    "weight-precompute": ("""
from balancer.weights import Backend
import balancer.plan as plan
def build(n):
    backends = [Backend(f"host-{i}", 1 + (i % 5)) for i in range(40)]
    draws = [(i * 37) % 5000 for i in range(n)]
    return (backends, draws)
def call(pair):
    backends, draws = pair
    return plan.simulate(backends, draws)
""", 500),
    "dependency-reverse-index": ("""
from depgraph import Graph
import depgraph.report as report
def build(n):
    g = Graph()
    for i in range(12):
        g.add(f"base{i}")
    prev = [f"base{i}" for i in range(12)]
    for layer in range(1, n):
        cur = []
        for i in range(12):
            name = f"l{layer}p{i}"
            g.add(name, [prev[(i+k) % 12] for k in range(3)])
            cur.append(name)
        prev = cur
    return g
def call(g):
    changed = [f"base{i}" for i in range(0, 12, 2)]
    return report.blast_radius(g, changed)
""", 6),
    "locale-format-cache": ("""
import fmtlocale.report as report
KINDS = ("number", "currency", "percent", "bytes", "ratio", "plain")
def build(n):
    return [[(KINDS[(r+c) % 6], (r+1)*(c+1)*137.5) for c in range(4)] for r in range(n)]
def call(rows):
    return report.format_table("de", rows)
""", 120),
    "region-centroid-precompute": ("""
import math
from geoindex import load_atlas
def build(n):
    entries = []
    for i in range(n):
        cx, cy = (i % 10) * 100.0 + (i % 7) * 11.0, (i // 10) * 100.0 + (i % 3) * 13.0
        entries.append((f"r{i}", [(cx + 20*math.cos(2*math.pi*k/40), cy + 20*math.sin(2*math.pi*k/40)) for k in range(40)]))
    return load_atlas(entries)
def call(atlas):
    return [atlas.nearest(((i*37) % 1000 - 100.0, (i*53) % 700 - 50.0)) for i in range(300)]
""", 60),
}

JS_HARNESS = {
    "codec-registry-index": ("""
const { Registry, Codec, Encoder } = repo;
function build(n) {
  const r = new Registry();
  for (let i = 0; i < 40; i += 1) {
    const tag = `t${i}`;
    r.register(new Codec(tag, (v) => `${tag}:${v}`, (b) => b.slice(tag.length + 1)));
  }
  const pairs = [];
  for (let i = 0; i < n; i += 1) pairs.push({ tag: `t${i % 40}`, value: `p${i}` });
  return { r, frames: new Encoder(r).encodeAll(pairs) };
}
function call(w) { return w.r.decodeAll(w.frames); }
""", 600),
    "schema-validator-cache": ("""
const { validateAll } = repo;
const SCHEMA = { type: "object", required: ["id", "name"], properties: {
  id: { type: "number" }, name: { type: "string" }, active: { type: "boolean" },
  tags: { type: "array", items: { type: "string" } },
  meta: { type: "object", required: ["region"], properties: { region: { type: "string" } } } } };
function build(n) {
  const docs = [];
  for (let i = 0; i < n; i += 1) docs.push({ id: i, name: "n" + i, active: true, tags: ["t"], meta: { region: "r" } });
  return docs;
}
function call(docs) { return validateAll(SCHEMA, docs); }
""", 400),
    "metrics-flush-batch": ("""
const { MetricsClient, Transport, recordCounts } = repo;
function build(n) {
  const counts = {};
  for (let i = 0; i < n; i += 1) counts[`c.${i}`] = i + 1;
  return counts;
}
function call(counts) {
  const c = new MetricsClient(new Transport());
  const out = recordCounts(c, counts);
  c.flush();
  return out;
}
""", 200),
    "client-pool-reuse": ("""
const { HttpClient, checkAll } = repo;
function build(n) {
  const ups = [];
  for (let i = 0; i < n; i += 1) ups.push({ host: `svc${i % 12}.invalid`, path: `/p/${i}` });
  return ups;
}
function call(ups) { return checkAll(new HttpClient(), ups); }
""", 300),
    "ast-single-visit": ("""
const { node, overview } = repo;
function build(n) {
  const children = [];
  let line = 1;
  for (let i = 0; i < 60; i += 1) children.push(node("import", { name: `m${i}`, line: line++ }));
  for (let b = 0; b < n; b += 1) {
    const body = [];
    for (let k = 0; k < 3; k += 1) body.push(node("ident", { name: `m${k}`, line: line++ }));
    body.push(node("declare", { name: `v${b % 5}`, line: line++ }));
    children.push(node("block", { line: line++ }, body));
  }
  return node("module", { line: 0 }, children);
}
function call(tree) { return overview(tree); }
""", 20),
    "layout-precompute": ("""
const { Column, Grid, cellAt } = repo;
function build(n) {
  const columns = [];
  for (let i = 0; i < 40; i += 1) {
    const cells = [];
    for (let r = 0; r < 50; r += 1) cells.push("c" + i + "r" + (r % (i + 3)));
    columns.push(new Column("col" + i, cells));
  }
  const grid = new Grid(50).setColumns(columns);
  const probes = [];
  for (let i = 0; i < n; i += 1)
    probes.push([(i * 7919) % grid.totalWidth(), (i * 104729) % grid.height()]);
  return { grid, probes };
}
function call(w) { return w.probes.map(([x, y]) => cellAt(w.grid, x, y)); }
""", 400),
    "watcher-glob-index": ("""
const { Registry } = repo;
const EXT = ["ts", "tsx", "js", "css", "scss", "md", "json", "svg"];
function build(n) {
  const r = new Registry();
  for (let i = 0; i < 5; i += 1) for (const e of EXT) r.watch(`w-${e}-${i}`, `src/area${i}/**/*.${e}`);
  r.watch("everything", "src/**/*");
  const paths = [];
  for (let i = 0; i < n; i += 1) paths.push(`src/area${i % 5}/deep/p${i}.${EXT[i % EXT.length]}`);
  return { r, paths };
}
function call(w) { return w.r.matchedPaths(w.paths); }
""", 400),
    "module-resolve-cache": ("""
const { FileSystem, reachable } = repo;
function build(n) {
  const files = {};
  for (let i = 0; i < 6; i += 1) files[`src/shared/h${i}/index.mjs`] = "";
  const shared = [];
  for (let i = 0; i < 6; i += 1) shared.push(`import "../shared/h${i}";`);
  for (let i = 0; i < n; i += 1) {
    const lines = shared.slice();
    if (i + 1 < n) lines.push(`import "./m${i + 1}";`);
    files[`src/app/m${i}.mjs`] = lines.join("\\n") + "\\n";
  }
  return new FileSystem(files);
}
function call(fs) { return reachable(fs, "src/app/m0.mjs"); }
""", 120),
    "render-flush-batch": ("""
const { Renderer, Surface, applyStyles } = repo;
const PROPS = ["color", "margin", "padding", "border", "font", "opacity"];
function build(n) {
  const updates = {};
  for (let i = 0; i < n; i += 1) {
    const styles = {};
    for (let p = 0; p < 1 + (i % 6); p += 1) styles[PROPS[p]] = `v${i}-${p}`;
    updates[`el${i}`] = styles;
  }
  return updates;
}
function call(updates) {
  const r = new Renderer(new Surface());
  const out = applyStyles(r, updates);
  r.flush();
  return out;
}
""", 150),
}

PY_RUNNER = """
import time, statistics, json, sys
{harness}
def measure(n, repeats=7):
    times = []
    for _ in range(repeats):
        w = build(n)
        start = time.perf_counter()
        call(w)
        times.append(time.perf_counter() - start)
    return statistics.median(times)

measure({size}, repeats=2)          # warm up
print(json.dumps({{"small": measure({size}), "large": measure({size} * 2)}}))
"""

JS_RUNNER = """
import {{ pathToFileURL }} from "node:url";
const repo = await import(new URL("src/index.mjs", pathToFileURL(process.cwd() + "/")).href);
{harness}
function measure(n, repeats = 7) {{
  const times = [];
  for (let i = 0; i < repeats; i += 1) {{
    const w = build(n);
    const start = process.hrtime.bigint();
    call(w);
    times.push(Number(process.hrtime.bigint() - start) / 1e9);
  }}
  times.sort((a, b) => a - b);
  return times[Math.floor(times.length / 2)];
}}
measure({size}, 2);
console.log(JSON.stringify({{ small: measure({size}), large: measure({size} * 2) }}));
"""


def prepare(slug, kind, ext):
    task = os.path.join(ROOT, f"perfprep-{slug}")
    work = os.path.join(WORK, f"{slug}-{kind}")
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(os.path.join(task, "environment", "repo"), work)
    runner = "python3" if ext == "py" else "node"
    shutil.copy(os.path.join(task, "solution", f"reference_{kind}.{ext}"),
                os.path.join(work, f"_ref.{ext}"))
    r = subprocess.run([runner, f"_ref.{ext}"], cwd=work, capture_output=True,
                       text=True, timeout=180)
    os.remove(os.path.join(work, f"_ref.{ext}"))
    return work if r.returncode == 0 else None


def time_one(slug, work, ext, harness, size):
    runner = "python3" if ext == "py" else "node"
    template = PY_RUNNER if ext == "py" else JS_RUNNER
    script = template.format(harness=harness, size=size)
    path = os.path.join(work, f"_time.{ext}")
    with open(path, "w") as f:
        f.write(script)
    r = subprocess.run([runner, f"_time.{ext}"], cwd=work,
                       env=dict(os.environ, PYTHONPATH=work),
                       capture_output=True, text=True, timeout=600)
    os.remove(path)
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        return {"error": (r.stdout + r.stderr)[-160:]}


def main():
    wanted = sys.argv[1:]
    rows = []
    for slug in sorted(set(PY_HARNESS) | set(JS_HARNESS)):
        if wanted and slug not in wanted:
            continue
        ext = "py" if slug in PY_HARNESS else "mjs"
        harness, size = (PY_HARNESS if ext == "py" else JS_HARNESS)[slug]
        careful, naive = prepare(slug, "careful", ext), prepare(slug, "naive", ext)
        if not (careful and naive):
            rows.append((slug, None, None, None, "reference failed to apply"))
            continue
        c = time_one(slug, careful, ext, harness, size)
        n = time_one(slug, naive, ext, harness, size)
        if "error" in c or "error" in n:
            rows.append((slug, None, None, None, (c.get("error") or n.get("error"))[:70]))
            continue
        small = n["small"] / c["small"] if c["small"] else float("inf")
        large = n["large"] / c["large"] if c["large"] else float("inf")
        rows.append((slug, c["small"], small, large, ""))

    print(f"{'task':<30} {'careful':>10} {'naive/careful':>14} {'at 2x size':>11}  verdict")
    for slug, c, small, large, note in rows:
        if c is None:
            print(f"{slug:<30} {note}")
            continue
        if small >= 2 and large >= small * 1.3:
            verdict = "real, and grows"
        elif small >= 2:
            verdict = "real, constant factor"
        elif small >= 1.3:
            verdict = "modest"
        else:
            verdict = "NOT MEASURABLE"
        print(f"{slug:<30} {c*1000:>9.2f}ms {small:>13.1f}x {large:>10.1f}x  {verdict}")


if __name__ == "__main__":
    main()
