// Line-oriented TCP connection wrapper.
import net from "node:net";

export class Conn {
  constructor(socket) {
    this.socket = socket;
    this.buffer = "";
    this.lines = [];
    this.waiters = [];
    this.fault = null;
    socket.setNoDelay(true);
    socket.on("data", (chunk) => {
      this.buffer += chunk.toString("utf8");
      let cut;
      while ((cut = this.buffer.indexOf("\n")) >= 0) {
        const line = this.buffer.slice(0, cut);
        this.buffer = this.buffer.slice(cut + 1);
        const waiter = this.waiters.shift();
        if (waiter) waiter.resolve(line);
        else this.lines.push(line);
      }
    });
    const fail = (err) => {
      if (!this.fault) this.fault = err;
      while (this.waiters.length) this.waiters.shift().reject(this.fault);
    };
    socket.on("error", fail);
    socket.on("close", () => fail(new Error("connection closed")));
  }

  get destroyed() {
    return this.fault !== null || this.socket.destroyed;
  }

  write(text) {
    if (this.fault) throw this.fault;
    this.socket.write(text);
  }

  readLine() {
    if (this.lines.length > 0) return Promise.resolve(this.lines.shift());
    if (this.fault) return Promise.reject(this.fault);
    return new Promise((resolve, reject) => this.waiters.push({ resolve, reject }));
  }

  destroy() {
    this.socket.destroy();
  }
}

export function dial(host, port) {
  return new Promise((resolve, reject) => {
    const socket = net.connect({ host, port }, () => resolve(new Conn(socket)));
    socket.once("error", reject);
  });
}
