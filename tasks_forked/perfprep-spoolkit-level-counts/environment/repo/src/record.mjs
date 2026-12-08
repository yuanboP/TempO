
export class Record {
  constructor(at, level, source, message, tags = {}) {
    this.at = at;
    this.level = level;
    this.source = source;
    this.message = message;
    this.tags = tags;
  }

  copy() {
    const tags = {};
    for (const key of Object.keys(this.tags).sort()) tags[key] = this.tags[key];
    return new Record(this.at, this.level, this.source, this.message, tags);
  }

  tagged(name) {
    return Object.prototype.hasOwnProperty.call(this.tags, name);
  }
}
