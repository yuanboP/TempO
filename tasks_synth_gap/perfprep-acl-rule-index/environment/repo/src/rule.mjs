import { Cidr } from "./net.mjs";

const ACTIONS = new Set(["accept", "drop"]);

export class Rule {
  constructor({ seq, action, protocol, src = "any", dst = "any", ports = null }) {
    if (!Number.isInteger(seq) || seq < 0) throw new Error("bad seq: " + seq);
    if (!ACTIONS.has(action)) throw new Error("bad action: " + action);
    if (typeof protocol !== "string" || protocol.length === 0) {
      throw new Error("bad protocol: " + protocol);
    }
    this.seq = seq;
    this.action = action;
    this.protocol = protocol;
    this.src = src instanceof Cidr ? src : new Cidr(src === "any" ? "0.0.0.0/0" : src);
    this.dst = dst instanceof Cidr ? dst : new Cidr(dst === "any" ? "0.0.0.0/0" : dst);
    if (ports == null) this.ports = null;
    else if (Array.isArray(ports)) this.ports = [ports[0], ports[1]];
    else this.ports = [ports, ports];
  }

  matches(packet) {
    if (this.protocol !== "any" && this.protocol !== packet.protocol) return false;
    if (!this.src.contains(packet.src)) return false;
    if (!this.dst.contains(packet.dst)) return false;
    if (this.ports) {
      if (packet.dstPort == null) return false;
      if (packet.dstPort < this.ports[0] || packet.dstPort > this.ports[1]) return false;
    }
    return true;
  }

  static parse(line) {
    const tokens = line.trim().split(/\s+/);
    if (tokens.length < 5) throw new Error("bad rule: " + line);
    const [seq, action, protocol, src, dst, ...rest] = tokens;
    let ports = null;
    if (rest.length === 2 && rest[0] === "port") {
      const [lo, hi] = rest[1].split("-");
      ports = [Number(lo), Number(hi === undefined ? lo : hi)];
    } else if (rest.length !== 0) {
      throw new Error("bad rule: " + line);
    }
    return new Rule({ seq: Number(seq), action, protocol, src, dst, ports });
  }

  toString() {
    const base = this.seq + " " + this.action + " " + this.protocol + " " + this.src + " " + this.dst;
    if (!this.ports) return base;
    const [lo, hi] = this.ports;
    return base + " port " + (lo === hi ? String(lo) : lo + "-" + hi);
  }
}
