// A connection to a capstand host and the sessions opened on it.

import { encodeFrame, FrameReader } from "./frames.mjs";
import { AuthError, ProtocolError, RemoteError } from "./errors.mjs";
import { tcpTransport } from "./tcp.mjs";

export const PROTOCOL_VERSION = 1;

export class Connection {
  #transport;
  #link = null;
  #reader = null;
  #closed = false;

  constructor(host, { transport = tcpTransport(), user = "root" } = {}) {
    this.host = host;
    this.user = user;
    this.#transport = transport;
  }

  get closed() {
    return this.#closed;
  }

  async open() {
    this.#link = await this.#transport(this.host);
    this.#reader = new FrameReader();
    const hello = await this.request({ t: "hello", v: PROTOCOL_VERSION });
    if (hello.t !== "hello" || hello.v !== PROTOCOL_VERSION) {
      throw new ProtocolError(`peer speaks ${hello.v ?? "nothing"}, wanted ${PROTOCOL_VERSION}`);
    }
    const auth = await this.request({ t: "auth", user: this.user });
    if (auth.t !== "ok") {
      throw new AuthError(auth.message ?? "authentication refused");
    }
    return this;
  }

  async request(msg) {
    if (this.#closed || !this.#link) throw new ProtocolError("link is not open");
    this.#link.write(encodeFrame(msg));
    for (;;) {
      const frame = this.#reader.next();
      if (frame !== null) return frame;
      const chunk = await this.#link.recv();
      if (chunk === null) throw new ProtocolError("peer hung up");
      this.#reader.push(chunk);
    }
  }

  async openSession() {
    const reply = await this.request({ t: "open" });
    if (reply.t !== "ch") throw new ProtocolError(`expected a channel, got ${reply.t}`);
    return new Session(this, reply.id);
  }

  async close() {
    if (this.#closed) return;
    this.#closed = true;
    if (this.#link) this.#link.end();
  }
}

export class Session {
  #conn;
  #id;

  constructor(conn, id) {
    this.#conn = conn;
    this.#id = id;
  }

  get id() {
    return this.#id;
  }

  async exec(command) {
    const reply = await this.#conn.request({ t: "exec", id: this.#id, command });
    if (reply.t === "err") throw new RemoteError(reply.message);
    return { code: reply.code, stdout: reply.stdout, stderr: reply.stderr };
  }

  async close() {
    await this.#conn.request({ t: "close", id: this.#id });
  }
}
