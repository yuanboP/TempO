
// The renderer.

export class Renderer {
  constructor(surface) {
    this.surface = surface;
    this.queued = [];
  }

  queue(write) {
    this.queued.push(write);
    return this;
  }

  flush() {
    if (this.queued.length === 0) return 0;
    const writes = this.queued;
    this.queued = [];
    return this.surface.commit(writes);
  }

  setText(id, value) {
    this.queue({ id, kind: "text", value });
    this.flush();
    return this;
  }

  setStyle(id, property, value) {
    this.queue({ id, kind: "style", property, value });
    this.flush();
    return this;
  }

  applyLayout(id, box) {
    for (const [property, value] of Object.entries(box)) {
      this.queue({ id, kind: "style", property, value });
    }
    this.flush();
    return this;
  }

  pending() {
    return this.queued.length;
  }
}
