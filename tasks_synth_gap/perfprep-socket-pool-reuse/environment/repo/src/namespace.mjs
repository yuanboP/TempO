// Key-prefixed view of a client.

export class Namespace {
  constructor(client, prefix) {
    this.client = client;
    this.prefix = prefix;
  }

  #scoped(key) {
    return this.prefix + ":" + key;
  }

  get(key) {
    return this.client.get(this.#scoped(key));
  }

  set(key, value, ttl) {
    return this.client.set(this.#scoped(key), value, ttl);
  }

  del(key) {
    return this.client.del(this.#scoped(key));
  }
}
