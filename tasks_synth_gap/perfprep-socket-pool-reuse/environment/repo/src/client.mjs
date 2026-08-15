// Cache client entry points.
import { SocketPool } from "./pool.mjs";
import { dial } from "./conn.mjs";
import { packCommand, parseReply } from "./frames.mjs";

export class CacheClient {
  constructor({ host = "127.0.0.1", port, maxIdle = 4 } = {}) {
    this.pool = new SocketPool({
      connect: () => dial(host, port),
      validate: (conn) => this.#ping(conn),
      maxIdle,
    });
  }

  async #ping(conn) {
    conn.write(packCommand("ping", []));
    return (await conn.readLine()) === "+pong";
  }

  async #send(conn, name, args) {
    conn.write(packCommand(name, args));
    return parseReply(await conn.readLine());
  }

  async command(name, args = []) {
    const conn = await this.pool.lease();
    try {
      return await this.#send(conn, name, args);
    } finally {
      this.pool.release(conn);
    }
  }

  get(key) {
    return this.command("get", [key]);
  }

  set(key, value, ttl) {
    const args = ttl === undefined ? [key, value] : [key, value, String(ttl)];
    return this.command("set", args);
  }

  del(key) {
    return this.command("del", [key]);
  }

  async session(fn) {
    const conn = await this.pool.lease();
    try {
      return await fn({
        command: (name, args = []) => this.#send(conn, name, args),
      });
    } finally {
      this.pool.release(conn);
    }
  }

  async close() {
    await this.pool.close();
  }
}
