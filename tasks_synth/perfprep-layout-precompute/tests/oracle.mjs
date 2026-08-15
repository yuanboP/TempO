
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
