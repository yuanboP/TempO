// File-based mutual exclusion around a single log file.
import { writeFileSync, unlinkSync } from "node:fs";

const WAIT_MS = 5;
const MAX_TRIES = 400;

export class FileLock {
  constructor(path) {
    this.path = path + ".lock";
    this.held = false;
  }

  acquire() {
    for (let i = 0; i < MAX_TRIES; i++) {
      try {
        writeFileSync(this.path, String(process.pid), { flag: "wx" });
        this.held = true;
        return;
      } catch (err) {
        if (err.code !== "EEXIST") throw err;
        pause(WAIT_MS);
      }
    }
    throw new Error("timed out waiting for " + this.path);
  }

  release() {
    if (!this.held) return;
    unlinkSync(this.path);
    this.held = false;
  }
}

function pause(ms) {
  Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
}
