
export class Shuttle {
  constructor(width = 0) {
    this.slots = [];
    this.used = 0;
    if (width > 0) this.grow(width);
  }

  grow(width) {
    const slots = new Array(width);
    for (let i = 0; i < width; i += 1) slots[i] = i < this.slots.length ? this.slots[i] : 0;
    this.slots = slots;
    return this;
  }

  ensure(width) {
    if (this.slots.length < width) this.grow(width);
    return this;
  }

  reset() {
    this.used = 0;
    return this;
  }

  put(value) {
    this.slots[this.used] = value;
    this.used += 1;
    return this;
  }

  taken() {
    return this.slots.slice(0, this.used);
  }
}
