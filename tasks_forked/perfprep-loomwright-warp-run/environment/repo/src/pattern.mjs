
import { Shuttle } from "./shuttle.mjs";

export function pick(threads) {
  const shuttle = new Shuttle(threads.length);
  for (const thread of threads) shuttle.put(thread * 2 + 1);
  return shuttle.taken();
}

export function repeats(row) {
  const seen = new Set();
  for (const thread of row) {
    if (seen.has(thread)) return true;
    seen.add(thread);
  }
  return false;
}

export function mirrored(row) {
  for (let i = 0, j = row.length - 1; i < j; i += 1, j -= 1) {
    if (row[i] !== row[j]) return false;
  }
  return true;
}
