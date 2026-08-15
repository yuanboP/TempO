
// The client.

export class MetricsClient {
  constructor(transport) {
    this.transport = transport;
    this.buffer = [];
  }

  record(name, value, kind = "count") {
    this.buffer.push({ name, value, kind });
    return this;
  }

  flush() {
    if (this.buffer.length === 0) return 0;
    const points = this.buffer;
    this.buffer = [];
    return this.transport.send(points);
  }

  increment(name, by = 1) {
    this.record(name, by, "count");
    this.flush();
    return this;
  }

  timing(name, durations) {
    for (const d of durations) this.record(name, d, "timing");
    this.flush();
    return this;
  }

  pending() {
    return this.buffer.length;
  }
}
