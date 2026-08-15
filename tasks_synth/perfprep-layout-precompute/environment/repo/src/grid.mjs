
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
