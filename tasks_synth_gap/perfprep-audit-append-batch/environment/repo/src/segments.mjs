// Rotation of the live file into segments, and folding segments back in.
import { appendFileSync, existsSync, readFileSync, renameSync } from "node:fs";
import { formatLine, parseLine } from "./entry.mjs";

export function rotate(log, segmentPath) {
  log.lock.acquire();
  try {
    if (!existsSync(log.path)) return false;
    renameSync(log.path, segmentPath);
    return true;
  } finally {
    log.lock.release();
  }
}

export function absorb(log, segmentPath) {
  const text = readFileSync(segmentPath, "utf8");
  const entries = text
    .split("\n")
    .filter((line) => line.length > 0)
    .map(parseLine);
  if (entries.length === 0) return 0;
  const block = entries.map(formatLine).join("\n") + "\n";
  log.lock.acquire();
  try {
    appendFileSync(log.path, block);
  } finally {
    log.lock.release();
  }
  return entries.length;
}
