
export class Index {
  constructor(keys) {
    this.keys = keys.slice();
    this.at = new Map();
    this.keys.forEach((key, i) => {
      if (!this.at.has(key)) this.at.set(key, i);
    });
  }

  has(key) {
    return this.at.has(key);
  }

  position(key) {
    const i = this.at.get(key);
    return i === undefined ? -1 : i;
  }

  get length() {
    return this.keys.length;
  }

  sameAs(other) {
    if (this === other) return true;
    if (this.length !== other.length) return false;
    for (let i = 0; i < this.keys.length; i += 1) {
      if (this.keys[i] !== other.keys[i]) return false;
    }
    return true;
  }
}
