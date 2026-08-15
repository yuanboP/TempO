
// Pointer handling.

import { ROW_HEIGHT } from "./grid.mjs";

export function rowAt(grid, y) {
  if (y < 0 || y >= grid.height()) return null;
  return Math.floor(y / ROW_HEIGHT);
}

export function insideGrid(grid, x, y) {
  return x >= 0 && y >= 0 && x < grid.totalWidth() && y < grid.height();
}
