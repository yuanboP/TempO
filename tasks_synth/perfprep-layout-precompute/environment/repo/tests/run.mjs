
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
