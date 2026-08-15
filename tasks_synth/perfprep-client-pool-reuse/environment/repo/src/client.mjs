
// The wrapper.

import { Agent } from "./agent.mjs";

export class Session {
  constructor(host) {
    this.agent = new Agent(host).connect();
  }

  request(path) {
    return this.agent.request(path);
  }

  close() {
    this.agent.close();
  }
}

export class HttpClient {
  constructor() {
    this.hostsSeen = [];
  }

  get(host, path) {
    if (!this.hostsSeen.includes(host)) this.hostsSeen.push(host);
    const agent = new Agent(host).connect();
    try {
      return agent.request(path);
    } finally {
      agent.close();
    }
  }

  session(host) {
    if (!this.hostsSeen.includes(host)) this.hostsSeen.push(host);
    return new Session(host);
  }

  hosts() {
    return [...this.hostsSeen];
  }
}
