// Connection pool.

export class SocketPool {
  constructor({ connect, validate, maxIdle = 4 }) {
    this.connect = connect;
    this.validate = validate;
    this.maxIdle = maxIdle;
    this.idle = [];
    this.leased = new Set();
    this.closed = false;
  }

  async lease() {
    if (this.closed) throw new Error("pool is closed");
    while (this.idle.length > 0) {
      const conn = this.idle.pop();
      if (conn.destroyed) continue;
      let live = false;
      try {
        live = await this.validate(conn);
      } catch {
        live = false;
      }
      if (live) {
        this.leased.add(conn);
        return conn;
      }
      conn.destroy();
    }
    const conn = await this.connect();
    this.leased.add(conn);
    return conn;
  }

  release(conn) {
    this.leased.delete(conn);
    if (this.closed || conn.destroyed || this.idle.length >= this.maxIdle) {
      conn.destroy();
      return;
    }
    this.idle.push(conn);
  }

  async close() {
    this.closed = true;
    for (const conn of [...this.idle, ...this.leased]) conn.destroy();
    this.idle = [];
    this.leased.clear();
  }
}
