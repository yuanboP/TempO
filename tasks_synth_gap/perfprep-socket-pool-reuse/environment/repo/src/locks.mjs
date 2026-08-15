// Cooperative locks backed by the cache server.
import { randomBytes } from "node:crypto";

export class Lock {
  constructor(client, name, { ttl = 30000 } = {}) {
    this.client = client;
    this.name = name;
    this.ttl = ttl;
    this.token = randomBytes(8).toString("hex");
  }

  acquire() {
    return this.client.session(async (run) => {
      const reply = await run.command("reserve", [this.name, this.token, String(this.ttl)]);
      if (reply !== "reserved") return false;
      await run.command("confirm", [this.name]);
      return true;
    });
  }

  async renew() {
    return (await this.client.command("extend", [this.name, this.token, String(this.ttl)])) === 1;
  }

  async release() {
    return (await this.client.command("unhold", [this.name, this.token])) === 1;
  }
}
