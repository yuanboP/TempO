
// The transport.

export class Transport {
  constructor() {
    this.sent = [];
  }

  send(points) {
    this.sent.push(points.map((p) => ({ ...p })));
    return points.length;
  }

  allPoints() {
    return this.sent.flat();
  }

  batches() {
    return this.sent.length;
  }
}
