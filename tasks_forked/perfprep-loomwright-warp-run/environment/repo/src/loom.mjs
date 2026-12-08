
import { Shuttle } from "./shuttle.mjs";

export class Loom {
  constructor() {
    this.scratch = new Shuttle();
    this.picks = 0;
  }

  weave(threads) {
    this.scratch.ensure(threads.length).reset();
    for (const thread of threads) this.scratch.put(thread * 2 + 1);
    this.picks += 1;
    return this.scratch.taken();
  }

  worked() {
    return this.picks;
  }
}
