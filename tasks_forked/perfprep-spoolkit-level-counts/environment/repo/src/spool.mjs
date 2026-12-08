
import { Record } from "./record.mjs";

export class EmptySpool extends Error {}

export class Spool {
  constructor(entries = []) {
    this.entries = entries.slice();
  }

  append(record) {
    this.entries.push(record);
    return this;
  }

  stream(visit) {
    for (const entry of this.entries) visit(entry);
    return this;
  }

  materialise() {
    return this.entries.map((entry) => entry.copy());
  }

  size() {
    return this.entries.length;
  }

  first() {
    if (this.entries.length === 0) throw new EmptySpool("the spool holds nothing");
    return this.entries[0].copy();
  }
}
