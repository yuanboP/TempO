
import { Loom } from "./loom.mjs";

export function bolt(rows) {
  const loom = new Loom();
  return rows.map((row) => loom.weave(row));
}

export function width(rows) {
  let widest = 0;
  for (const row of rows) if (row.length > widest) widest = row.length;
  return widest;
}

export function selvedge(rows) {
  const loom = new Loom();
  return rows.map((row) => {
    const woven = loom.weave(row);
    return woven.length === 0 ? null : woven[woven.length - 1];
  });
}
