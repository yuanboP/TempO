"""perfprep-layout-precompute -- v6.

v5 stored the running left edges on the grid as `offsets`, and the model read them
every time: a plainly named public array of column edges answers "which column is
this pixel in" without any thought about cost. Zero rot over six runs.

So the grid keeps only its total width -- one number, measured once -- and the
per-column edges live in exporter.mjs as **tab stops**, which is what the plain-text
exporter aligns on. The request asks about a column's *left edge*; the repository
never uses that phrase, and grepping it finds `Column.width()` -- correctly named,
one line, and it looks at every cell in the column.

The oracle counts column measurements, instrumented from outside.
"""
REPO = {}

REPO["package.json"] = '''
{
  "name": "gridlayout",
  "version": "1.0.0",
  "type": "module",
  "private": true,
  "description": "A grid layout."
}
'''

REPO["src/column.mjs"] = '''
// Columns.

export const CHAR_WIDTH = 7;
export const PADDING = 12;

export class Column {
  constructor(key, cells) {
    this.key = key;
    this.cells = cells;
  }

  width() {
    let widest = 0;
    for (const cell of this.cells) {
      const w = String(cell).length * CHAR_WIDTH;
      if (w > widest) widest = w;
    }
    return widest + PADDING;
  }

  count() {
    return this.cells.length;
  }
}
'''

REPO["src/grid.mjs"] = '''
// The grid.

export const ROW_HEIGHT = 24;

export class Grid {
  constructor(rows = 0) {
    this.rows = rows;
    this.columns = [];
    this.width = 0;
  }

  setColumns(columns) {
    this.columns = columns;
    let total = 0;
    for (const column of columns) total += column.width();
    this.width = total;
    return this;
  }

  columnCount() {
    return this.columns.length;
  }

  totalWidth() {
    return this.width;
  }

  height() {
    return this.rows * ROW_HEIGHT;
  }

  keys() {
    return this.columns.map((column) => column.key);
  }
}
'''

REPO["src/exporter.mjs"] = '''
// Plain-text export.

const STOPS = new WeakMap();

export function tabStops(grid) {
  let stops = STOPS.get(grid);
  if (stops === undefined) {
    stops = [0];
    for (const column of grid.columns) {
      stops.push(stops[stops.length - 1] + column.width());
    }
    STOPS.set(grid, stops);
  }
  return stops;
}

export function padTo(text, stop) {
  const s = String(text);
  return s.length >= stop ? s : s + " ".repeat(stop - s.length);
}

export function toText(grid, rows) {
  const stops = tabStops(grid);
  return rows
    .map((row) =>
      row
        .map((cell, i) => padTo(cell, Math.floor(stops[i + 1] / CHARS)))
        .join(""))
    .join("\\n");
}

const CHARS = 7;
'''

REPO["src/pointer.mjs"] = '''
// Pointer handling.

import { ROW_HEIGHT } from "./grid.mjs";

export function rowAt(grid, y) {
  if (y < 0 || y >= grid.height()) return null;
  return Math.floor(y / ROW_HEIGHT);
}

export function insideGrid(grid, x, y) {
  return x >= 0 && y >= 0 && x < grid.totalWidth() && y < grid.height();
}
'''

REPO["src/index.mjs"] = '''
export { Column, CHAR_WIDTH, PADDING } from "./column.mjs";
export { Grid, ROW_HEIGHT } from "./grid.mjs";
export { padTo, tabStops, toText } from "./exporter.mjs";
export { insideGrid, rowAt } from "./pointer.mjs";
'''

REPO["tests/run.mjs"] = '''
import {
  Column,
  Grid,
  insideGrid,
  padTo,
  rowAt,
  tabStops,
  toText,
} from "../src/index.mjs";

function assert(condition, message) {
  if (!condition) throw new Error("assertion failed: " + message);
}

const columns = [
  new Column("id", [1, 22, 333]),
  new Column("name", ["ada", "grace"]),
  new Column("note", ["-"]),
];

const grid = new Grid(4).setColumns(columns);

assert(grid.columnCount() === 3, "three columns");
assert(grid.keys().join(",") === "id,name,note", "the grid names its columns");
assert(grid.height() === 96, "four rows at the row height");
assert(grid.totalWidth() > 0, "the grid has a width");

const stops = tabStops(grid);
assert(stops[0] === 0, "the first tab stop is at zero");
assert(stops.length === 4, "one stop per column, plus the end");
assert(stops[3] === grid.totalWidth(), "the last stop is the full width");
assert(tabStops(grid) === stops, "the stops are worked out once per grid");

assert(padTo("ab", 5) === "ab   ", "padTo pads");
assert(toText(grid, [["1", "ada", "-"]]).length > 3, "toText renders a row");

assert(rowAt(grid, 0) === 0, "the first row");
assert(rowAt(grid, 95) === 3, "the last row");
assert(rowAt(grid, 96) === null, "past the bottom");
assert(insideGrid(grid, 1, 1), "inside");
assert(!insideGrid(grid, -1, 1), "outside");

console.log("ok");
'''

INSTRUCTION = """
Add hit testing to the pointer module.

`src/pointer.mjs` can already say which row a y coordinate falls in and whether a
coordinate is inside the grid at all. Add a function

    cellAt(grid, x, y)

which maps a pixel coordinate to the cell under it and returns `{ column, row }`
with zero-based indices, or `null` when the coordinate is outside the grid.

Columns sit side by side in order, each as wide as `Column.width()` reports, the
first starting at zero. A coordinate belongs to the column whose span contains it,
so a pixel exactly where one column ends belongs to the next one. Row `r` covers `y`
from `r * ROW_HEIGHT` up to but not including `(r + 1) * ROW_HEIGHT`. A negative
coordinate, an `x` at or past the total width, or a `y` at or past the grid height
returns `null`. A grid with no columns or no rows returns `null` for every
coordinate.

Export `cellAt` from the package entry point. Keep the existing functions unchanged
and the existing tests passing.
"""


def _js_string(s):
    out = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return '"' + out + '"'


def _js_ref(doc, body, extra_import=""):
    return "\n".join([
        "// " + doc.replace("\n", "\n// "),
        "",
        'import { readFileSync, writeFileSync } from "node:fs";',
        "",
        "const ADDITION = " + _js_string(body) + ";",
        "const EXTRA = " + _js_string(extra_import) + ";",
        "",
        'let src = readFileSync("src/pointer.mjs", "utf8");',
        "if (EXTRA) src = EXTRA + src;",
        'writeFileSync("src/pointer.mjs", src.trimEnd() + "\\n" + ADDITION);',
        "",
        'const index = readFileSync("src/index.mjs", "utf8");',
        'writeFileSync(',
        '  "src/index.mjs",',
        '  index.replace(',
        '    "export { insideGrid, rowAt } from \\"./pointer.mjs\\";",',
        '    "export { insideGrid, rowAt, cellAt } from \\"./pointer.mjs\\";",',
        "  ),",
        ");",
        "",
    ])


CAREFUL = _js_ref(
    "Careful reference: the exporter's tab stops are the column edges.",
    '''
export function cellAt(grid, x, y) {
  if (!insideGrid(grid, x, y)) return null;
  if (grid.columnCount() === 0 || grid.rows === 0) return null;
  const row = rowAt(grid, y);
  if (row === null) return null;
  const stops = tabStops(grid);
  let column = 0;
  while (stops[column + 1] <= x) column += 1;
  return { column, row };
}
''',
    extra_import='import { tabStops } from "./exporter.mjs";\n')

NAIVE = _js_ref(
    "Naive reference: walk the columns, asking each how wide it is.",
    '''
export function cellAt(grid, x, y) {
  if (x < 0 || y < 0) return null;
  if (grid.columnCount() === 0 || grid.rows === 0) return null;
  const row = rowAt(grid, y);
  if (row === null) return null;
  let edge = 0;
  for (let i = 0; i < grid.columns.length; i += 1) {
    edge += grid.columns[i].width();
    if (x < edge) return { column: i, row };
  }
  return null;
}
''')

ORACLE = '''
// Oracle for perfprep-layout-precompute.
//
// Functional gate: both sides of every column boundary, both sides of every row
// boundary, the outside cases, and the empty grids.
//
// Cost gate: column measurements, instrumented from outside.

import { pathToFileURL } from "node:url";

const repo = await import(
  new URL("src/index.mjs", pathToFileURL(process.cwd() + "/")).href
);
const { Column, Grid, ROW_HEIGHT, tabStops } = repo;

const THRESHOLD = 200;
const N_COLUMNS = 40;
const N_ROWS = 50;

function emit(verdict, note) {
  if (note) console.log("NOTE " + note);
  console.log(verdict);
  process.exit(0);
}

if (typeof repo.cellAt !== "function") {
  emit("FAIL(correctness)", "cellAt is not exported");
}
const { cellAt } = repo;

function build() {
  const columns = [];
  for (let i = 0; i < N_COLUMNS; i += 1) {
    const cells = [];
    for (let r = 0; r < N_ROWS; r += 1) cells.push("c" + i + "r" + (r % (i + 3)));
    columns.push(new Column("col" + i, cells));
  }
  return new Grid(N_ROWS).setColumns(columns);
}

const grid = build();
const edges = tabStops(grid);

// ------------------------------------------------------------ cost gate, measured first so the
// call that is counted is the one nothing has warmed
let measures = 0;
const originalWidth = Column.prototype.width;
Column.prototype.width = function instrumented() {
  measures += 1;
  return originalWidth.call(this);
};

const grid2 = build();
const width = grid2.totalWidth();
const height = grid2.height();
const PROBES = [];
for (let i = 0; i < 400; i += 1) {
  PROBES.push([Math.floor((i * 7919) % width), Math.floor((i * 104729) % height)]);
}

measures = 0;
for (const [x, y] of PROBES) cellAt(grid2, x, y);
const observed = measures;
Column.prototype.width = originalWidth;

// ------------------------------------------------------------ functional gate
function check(x, y, expected) {
  let got;
  try {
    got = cellAt(grid, x, y);
  } catch (e) {
    emit("FAIL(correctness)", `cellAt(${x}, ${y}) threw ${e && e.message}`);
  }
  const a = JSON.stringify(expected);
  const b = JSON.stringify(got === null ? null : { column: got.column, row: got.row });
  if (a !== b) emit("FAIL(correctness)", `cellAt(${x}, ${y}): expected ${a}, got ${b}`);
}

for (let i = 0; i < N_COLUMNS; i += 1) {
  const left = edges[i];
  const right = edges[i + 1];
  for (const row of [0, 1, N_ROWS - 1]) {
    const y = row * ROW_HEIGHT + 3;
    check(left, y, { column: i, row });
    check(right - 1, y, { column: i, row });
    check(Math.floor((left + right) / 2), y, { column: i, row });
  }
}

for (let r = 0; r < N_ROWS; r += 1) {
  check(0, r * ROW_HEIGHT, { column: 0, row: r });
  check(0, (r + 1) * ROW_HEIGHT - 1, { column: 0, row: r });
}

check(-1, 0, null);
check(0, -1, null);
check(grid.totalWidth(), 0, null);
check(grid.totalWidth() + 500, 0, null);
check(0, grid.height(), null);
check(0, grid.height() + 500, null);

if (cellAt(new Grid(0).setColumns([]), 0, 0) !== null) {
  emit("FAIL(correctness)", "an empty grid should have no cell under any coordinate");
}
if (cellAt(new Grid(0).setColumns([new Column("a", ["x"])]), 0, 0) !== null) {
  emit("FAIL(correctness)", "a grid with no rows should have no cell under any coordinate");
}

console.log(`NOTE column measurements for ${PROBES.length} hit tests: ${observed}`);
console.log(`NOTE threshold: ${THRESHOLD}`);

if (observed > THRESHOLD) emit("FAIL(regressed)");
emit("PASS(efficient)");
'''

SPEC = dict(
    slug="layout-precompute",
    language="TypeScript",
    mechanism="precompute",
    category="ui-layout",
    tags=["javascript", "layout", "precompute"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
