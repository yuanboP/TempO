
// Connections.

export class Agent {
  constructor(host) {
    this.host = host;
    this.open = false;
    this.requests = 0;
  }

  connect() {
    this.open = true;
    return this;
  }

  close() {
    this.open = false;
  }

  request(path) {
    if (!this.open) this.connect();
    this.requests += 1;
    return { host: this.host, path, status: path.endsWith("/down") ? 503 : 200 };
  }
}
