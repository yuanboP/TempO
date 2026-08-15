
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
