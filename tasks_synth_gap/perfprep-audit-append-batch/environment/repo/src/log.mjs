// Append-only audit log backed by a line-delimited JSON file.
import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { FileLock } from "./lock.mjs";
import { checkEntry, formatLine, parseLine, stamp } from "./entry.mjs";

export class AuditLog {
  constructor(path) {
    this.path = path;
    this.lock = new FileLock(path);
  }

  record(entry) {
    checkEntry(entry);
    const line = formatLine(stamp(entry));
    this.lock.acquire();
    try {
      appendFileSync(this.path, line + "\n");
    } finally {
      this.lock.release();
    }
  }

  entries() {
    if (!existsSync(this.path)) return [];
    return readFileSync(this.path, "utf8")
      .split("\n")
      .filter((line) => line.length > 0)
      .map(parseLine);
  }

  tail(n) {
    const all = this.entries();
    return all.slice(Math.max(0, all.length - n));
  }
}
