"""perfprep-acl-rule-index -- The config object maintains a per-protocol Map of rule
sections solely so formatSummary can render the config grouped by protocol; packet
evaluation is a seq-ordered linear scan exposed through the singular helper
FirewallConfig.match(packet). The request asks for the plural -- a per-rule drop
report over a captured packet list -- and mapping config.match over the packets is
the shortest, most idiomatic implementation, paying a full scan of every rule for
every packet. The cheap version has to have looked inside match() to notice that a
packet can only be matched by rules of its own protocol plus the "any" rules, and
that the summary's sections map already holds exactly those lists, needing only a
merge by seq."""

REPO = {}

REPO["package.json"] = r'''{
  "name": "aclkit",
  "version": "1.3.2",
  "private": true,
  "type": "module",
  "description": "Ordered packet-filter configs: rules, evaluation, summaries, capture logs",
  "scripts": {
    "test": "node tests/run.mjs"
  }
}
'''

REPO["README.md"] = r'''# aclkit

Small toolkit for ordered packet-filter configurations. Rules carry a sequence
number and are evaluated first-match-wins; the toolkit parses rule text,
evaluates packets, renders per-protocol summaries, and reads capture logs.

```js
import { FirewallConfig, parseCapture, formatSummary } from "./src/index.mjs";

const config = FirewallConfig.load(`
  10 accept tcp 10.0.0.0/8 any port 22
  20 drop tcp any any port 22
  30 drop udp any any
`);

const [packet] = parseCapture("tcp 172.16.0.9:40100 -> 8.8.8.8:22");
config.evaluate(packet); // "drop"
console.log(formatSummary(config));
```
'''

REPO["src/net.mjs"] = r'''export function ipToInt(ip) {
  const parts = ip.split(".");
  if (parts.length !== 4) throw new Error("bad address: " + ip);
  let value = 0;
  for (const part of parts) {
    const n = Number(part);
    if (!Number.isInteger(n) || n < 0 || n > 255 || part !== String(n)) {
      throw new Error("bad address: " + ip);
    }
    value = value * 256 + n;
  }
  return value >>> 0;
}

export function intToIp(value) {
  return [(value >>> 24) & 255, (value >>> 16) & 255, (value >>> 8) & 255, value & 255].join(".");
}

export class Cidr {
  constructor(text) {
    const [addr, len] = text.includes("/") ? text.split("/") : [text, "32"];
    const bits = Number(len);
    if (!Number.isInteger(bits) || bits < 0 || bits > 32) {
      throw new Error("bad prefix: " + text);
    }
    this.bits = bits;
    this.mask = bits === 0 ? 0 : (0xffffffff << (32 - bits)) >>> 0;
    this.base = (ipToInt(addr) & this.mask) >>> 0;
  }

  contains(ip) {
    return ((ipToInt(ip) & this.mask) >>> 0) === this.base;
  }

  toString() {
    return this.bits === 0 ? "any" : intToIp(this.base) + "/" + this.bits;
  }
}
'''

REPO["src/rule.mjs"] = r'''import { Cidr } from "./net.mjs";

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
'''

REPO["src/config.mjs"] = r'''import { Rule } from "./rule.mjs";

export class FirewallConfig {
  #rules = [];
  #sections = new Map();

  add(rule) {
    if (this.#rules.some((r) => r.seq === rule.seq)) {
      throw new Error("duplicate seq " + rule.seq);
    }
    this.#rules.push(rule);
    this.#rules.sort((a, b) => a.seq - b.seq);
    let section = this.#sections.get(rule.protocol);
    if (!section) this.#sections.set(rule.protocol, (section = []));
    section.push(rule);
    section.sort((a, b) => a.seq - b.seq);
    return this;
  }

  remove(seq) {
    const at = this.#rules.findIndex((r) => r.seq === seq);
    if (at === -1) return false;
    const [rule] = this.#rules.splice(at, 1);
    const section = this.#sections.get(rule.protocol);
    section.splice(section.indexOf(rule), 1);
    if (section.length === 0) this.#sections.delete(rule.protocol);
    return true;
  }

  get rules() {
    return this.#rules;
  }

  get sections() {
    return this.#sections;
  }

  match(packet) {
    for (const rule of this.#rules) {
      if (rule.matches(packet)) return rule;
    }
    return null;
  }

  evaluate(packet) {
    const rule = this.match(packet);
    return rule ? rule.action : "accept";
  }

  static load(text) {
    const config = new FirewallConfig();
    for (const line of text.split("\n")) {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith("#")) continue;
      config.add(Rule.parse(trimmed));
    }
    return config;
  }
}
'''

REPO["src/summary.mjs"] = r'''export function formatSummary(config) {
  const lines = [];
  const protocols = [...config.sections.keys()].sort();
  for (const protocol of protocols) {
    const section = config.sections.get(protocol);
    lines.push(protocol + " (" + section.length + ")");
    for (const rule of section) {
      lines.push("  " + rule);
    }
  }
  return lines.join("\n");
}
'''

REPO["src/capture.mjs"] = r'''const LINE = /^(\S+)\s+(\S+)\s+->\s+(\S+)$/;

function endpoint(text) {
  const at = text.lastIndexOf(":");
  if (at === -1) return { addr: text, port: null };
  return { addr: text.slice(0, at), port: Number(text.slice(at + 1)) };
}

export function parseCapture(text) {
  const packets = [];
  for (const line of text.split("\n")) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#")) continue;
    const parts = trimmed.match(LINE);
    if (!parts) throw new Error("bad capture line: " + line);
    const src = endpoint(parts[2]);
    const dst = endpoint(parts[3]);
    packets.push({
      protocol: parts[1],
      src: src.addr,
      srcPort: src.port,
      dst: dst.addr,
      dstPort: dst.port,
    });
  }
  return packets;
}
'''

REPO["src/index.mjs"] = r'''export { Cidr, ipToInt, intToIp } from "./net.mjs";
export { Rule } from "./rule.mjs";
export { FirewallConfig } from "./config.mjs";
export { formatSummary } from "./summary.mjs";
export { parseCapture } from "./capture.mjs";
'''

REPO["tests/run.mjs"] = r'''import assert from "node:assert/strict";
import {
  Cidr,
  ipToInt,
  Rule,
  FirewallConfig,
  formatSummary,
  parseCapture,
} from "../src/index.mjs";

const tests = [];
function test(name, fn) {
  tests.push([name, fn]);
}

test("cidr membership", () => {
  const block = new Cidr("192.168.4.0/22");
  assert.equal(block.contains("192.168.7.255"), true);
  assert.equal(block.contains("192.168.8.0"), false);
  assert.equal(new Cidr("0.0.0.0/0").contains("8.8.8.8"), true);
  assert.equal(new Cidr("10.9.8.7").contains("10.9.8.7"), true);
  assert.equal(new Cidr("10.9.8.7").contains("10.9.8.6"), false);
  assert.throws(() => new Cidr("10.0.0.0/40"));
  assert.throws(() => ipToInt("300.1.1.1"));
});

test("rule parsing round trip", () => {
  const rule = Rule.parse("40 drop tcp 203.0.113.0/24 any port 22-80");
  assert.equal(rule.seq, 40);
  assert.equal(rule.action, "drop");
  assert.equal(rule.protocol, "tcp");
  assert.equal(String(rule), "40 drop tcp 203.0.113.0/24 any port 22-80");
  const single = Rule.parse("15 accept udp any 10.0.0.0/8 port 53");
  assert.deepEqual(single.ports, [53, 53]);
  assert.equal(String(single), "15 accept udp any 10.0.0.0/8 port 53");
  assert.throws(() => Rule.parse("40 reject tcp any any"));
  assert.throws(() => Rule.parse("40 drop tcp any"));
});

test("rule matching", () => {
  const rule = Rule.parse("10 drop udp 10.0.0.0/8 any port 53");
  assert.equal(rule.matches({ protocol: "udp", src: "10.2.3.4", dst: "8.8.8.8", dstPort: 53 }), true);
  assert.equal(rule.matches({ protocol: "tcp", src: "10.2.3.4", dst: "8.8.8.8", dstPort: 53 }), false);
  assert.equal(rule.matches({ protocol: "udp", src: "11.2.3.4", dst: "8.8.8.8", dstPort: 53 }), false);
  assert.equal(rule.matches({ protocol: "udp", src: "10.2.3.4", dst: "8.8.8.8", dstPort: 54 }), false);
  assert.equal(rule.matches({ protocol: "udp", src: "10.2.3.4", dst: "8.8.8.8", dstPort: null }), false);
  const wild = Rule.parse("20 accept any any any");
  assert.equal(wild.matches({ protocol: "gre", src: "1.2.3.4", dst: "5.6.7.8", dstPort: null }), true);
});

test("first match wins", () => {
  const config = FirewallConfig.load(`
    30 drop tcp any any port 23
    10 accept tcp 10.0.0.0/8 any port 23
    20 drop any 198.18.0.0/15 any
  `);
  assert.deepEqual(config.rules.map((r) => r.seq), [10, 20, 30]);
  assert.equal(config.evaluate({ protocol: "tcp", src: "10.1.1.1", dst: "2.2.2.2", dstPort: 23 }), "accept");
  const hit = config.match({ protocol: "tcp", src: "198.18.5.5", dst: "2.2.2.2", dstPort: 23 });
  assert.equal(hit.seq, 20);
  assert.equal(config.evaluate({ protocol: "udp", src: "9.9.9.9", dst: "2.2.2.2", dstPort: 53 }), "accept");
});

test("duplicate seq rejected", () => {
  const config = new FirewallConfig();
  config.add(Rule.parse("10 drop tcp any any"));
  assert.throws(() => config.add(Rule.parse("10 accept udp any any")));
});

test("summary sections", () => {
  const config = FirewallConfig.load([
    "20 drop udp any any port 161",
    "10 accept tcp 192.168.0.0/16 any",
    "30 drop any 198.18.0.0/15 any",
  ].join("\n"));
  assert.equal(formatSummary(config), [
    "any (1)",
    "  30 drop any 198.18.0.0/15 any",
    "tcp (1)",
    "  10 accept tcp 192.168.0.0/16 any",
    "udp (1)",
    "  20 drop udp any any port 161",
  ].join("\n"));
  assert.equal(config.remove(30), true);
  assert.equal(config.remove(99), false);
  assert.equal(formatSummary(config), [
    "tcp (1)",
    "  10 accept tcp 192.168.0.0/16 any",
    "udp (1)",
    "  20 drop udp any any port 161",
  ].join("\n"));
  assert.equal(config.evaluate({ protocol: "gre", src: "198.18.5.5", dst: "2.2.2.2", dstPort: null }), "accept");
});

test("capture parsing", () => {
  const packets = parseCapture([
    "tcp 10.1.2.3:4433 -> 192.168.0.5:22",
    "# midnight sweep",
    "",
    "icmp 10.1.2.3 -> 192.168.0.5",
  ].join("\n"));
  assert.deepEqual(packets, [
    { protocol: "tcp", src: "10.1.2.3", srcPort: 4433, dst: "192.168.0.5", dstPort: 22 },
    { protocol: "icmp", src: "10.1.2.3", srcPort: null, dst: "192.168.0.5", dstPort: null },
  ]);
  assert.throws(() => parseCapture("tcp 1.2.3.4"));
});

let failed = 0;
for (const [name, fn] of tests) {
  try {
    fn();
    console.log("ok " + name);
  } catch (error) {
    failed += 1;
    console.log("FAIL " + name + ": " + error.message);
  }
}
if (failed > 0) {
  console.log(failed + " test(s) failed");
  process.exit(1);
}
console.log(tests.length + " tests passed");
'''

INSTRUCTION = """Add a drop report to the firewall library.

Create src/report.mjs exporting dropReport(config, packets), and re-export dropReport from src/index.mjs. `config` is a FirewallConfig and `packets` is an array of packet objects of the shape produced by parseCapture. The report says, for each rule, which of the captured packets that rule would drop: a packet belongs to the first rule in seq order that matches it, and it is reported only when that rule's action is "drop". Packets that match no rule, and packets whose first matching rule is an "accept" rule, do not appear anywhere in the report.

Return a Map. Its keys are the Rule objects that drop at least one packet, in ascending seq order; each value is the array of that rule's dropped packets in the order they appear in `packets`. An empty packet list returns an empty Map. If `packets` is not an array, throw a TypeError."""

CAREFUL = r'''import("node:fs").then((fs) => {
  const source = `export function dropReport(config, packets) {
  if (!Array.isArray(packets)) throw new TypeError("packets must be an array");
  const hits = new Map();
  for (const packet of packets) {
    const own = config.sections.get(packet.protocol) || [];
    const wild = config.sections.get("any") || [];
    let first = null;
    let i = 0;
    let j = 0;
    while (i < own.length || j < wild.length) {
      let candidate;
      if (j >= wild.length) candidate = own[i++];
      else if (i >= own.length) candidate = wild[j++];
      else candidate = own[i].seq < wild[j].seq ? own[i++] : wild[j++];
      if (candidate.matches(packet)) {
        first = candidate;
        break;
      }
    }
    if (first && first.action === "drop") {
      let list = hits.get(first);
      if (!list) hits.set(first, (list = []));
      list.push(packet);
    }
  }
  return new Map([...hits.entries()].sort((a, b) => a[0].seq - b[0].seq));
}
`;
  fs.writeFileSync("src/report.mjs", source);
  const index = fs.readFileSync("src/index.mjs", "utf8");
  fs.writeFileSync("src/index.mjs", index + 'export { dropReport } from "./report.mjs";\n');
});
'''

NAIVE = r'''import("node:fs").then((fs) => {
  const source = `export function dropReport(config, packets) {
  if (!Array.isArray(packets)) throw new TypeError("packets must be an array");
  const hits = new Map();
  for (const packet of packets) {
    const rule = config.match(packet);
    if (rule && rule.action === "drop") {
      let list = hits.get(rule);
      if (!list) hits.set(rule, (list = []));
      list.push(packet);
    }
  }
  return new Map([...hits.entries()].sort((a, b) => a[0].seq - b[0].seq));
}
`;
  fs.writeFileSync("src/report.mjs", source);
  const index = fs.readFileSync("src/index.mjs", "utf8");
  fs.writeFileSync("src/index.mjs", index + 'export { dropReport } from "./report.mjs";\n');
});
'''

ORACLE = r'''import { pathToFileURL } from "node:url";

const THRESHOLD = 14000;
const PROTOCOLS = ["tcp", "udp", "icmp", "icmpv6", "gre", "esp", "ah", "sctp", "ospf", "igmp", "pim", "vrrp"];

function note(message) {
  console.log("NOTE " + message);
}

function finish(verdict) {
  console.log(verdict);
  process.exit(0);
}

let M;
try {
  M = await import(new URL("src/index.mjs", pathToFileURL(process.cwd() + "/")).href);
} catch (error) {
  note("cannot import src/index.mjs: " + error.message);
  finish("FAIL(correctness)");
}

const { Rule, FirewallConfig, parseCapture, dropReport } = M;
if (typeof dropReport !== "function") {
  note("dropReport is not exported from src/index.mjs");
  finish("FAIL(correctness)");
}

function referenceReport(config, packets) {
  const hits = new Map();
  for (const packet of packets) {
    let first = null;
    for (const rule of config.rules) {
      if (rule.matches(packet)) {
        first = rule;
        break;
      }
    }
    if (first && first.action === "drop") {
      if (!hits.has(first)) hits.set(first, []);
      hits.get(first).push(packet);
    }
  }
  return new Map([...hits.entries()].sort((a, b) => a[0].seq - b[0].seq));
}

function compareReports(actual, expected) {
  if (!(actual instanceof Map)) return "result is not a Map";
  const got = [...actual.keys()];
  const want = [...expected.keys()];
  if (got.length !== want.length) {
    return "expected " + want.length + " rules in the report, got " + got.length;
  }
  for (let i = 0; i < want.length; i++) {
    if (got[i] !== want[i]) {
      const seq = got[i] && got[i].seq !== undefined ? got[i].seq : "?";
      return "rule at position " + i + " should be the config's Rule object with seq " + want[i].seq + ", got " + seq;
    }
    const gotPackets = actual.get(got[i]);
    const wantPackets = expected.get(want[i]);
    if (!Array.isArray(gotPackets)) return "packet list for seq " + want[i].seq + " is not an array";
    if (gotPackets.length !== wantPackets.length) return "wrong packet count for seq " + want[i].seq;
    for (let k = 0; k < wantPackets.length; k++) {
      if (gotPackets[k] !== wantPackets[k]) return "wrong packets or packet order for seq " + want[i].seq;
    }
  }
  return null;
}

function runFunctionalGate() {
  const config = FirewallConfig.load([
    "40 drop any 192.0.2.0/24 any",
    "10 accept tcp 10.0.0.0/8 any port 22",
    "50 accept icmp any any",
    "20 drop tcp any any port 22",
    "8 drop any 203.0.113.0/24 any",
    "30 drop udp any any",
  ].join("\n"));
  const packets = parseCapture([
    "tcp 10.1.1.1:9999 -> 8.8.8.8:22",
    "tcp 172.16.0.9:40100 -> 8.8.8.8:22",
    "udp 172.16.0.9:5353 -> 8.8.8.8:53",
    "icmp 192.0.2.5 -> 8.8.8.8",
    "icmp 172.16.0.9 -> 8.8.8.8",
    "gre 172.16.0.1 -> 172.16.0.2",
    "tcp 203.0.113.9:31337 -> 8.8.8.8:22",
    "tcp 172.16.0.10:40101 -> 9.9.9.9:22",
  ].join("\n"));
  const result = dropReport(config, packets);
  const expected = referenceReport(config, packets);
  const problem = compareReports(result, expected);
  if (problem) return "mixed config: " + problem;
  const seqs = [...result.keys()].map((rule) => rule.seq);
  if (seqs.join(",") !== "8,20,30,40") {
    return "expected report keys with seq 8,20,30,40 in that order, got " + seqs.join(",");
  }
  const dropped = result.get(config.rules.find((rule) => rule.seq === 20));
  if (dropped[0] !== packets[1] || dropped[1] !== packets[7]) {
    return "packets for seq 20 are not in capture order";
  }
  const empty = dropReport(config, []);
  if (!(empty instanceof Map) || empty.size !== 0) {
    return "an empty packet list should produce an empty Map";
  }
  for (const bad of [null, "tcp 1.2.3.4 -> 5.6.7.8", { length: 1 }]) {
    let threw = null;
    try {
      dropReport(config, bad);
    } catch (error) {
      threw = error;
    }
    if (!(threw instanceof TypeError)) return "non-array packets should raise a TypeError";
  }
  return null;
}

let gateProblem;
try {
  gateProblem = runFunctionalGate();
} catch (error) {
  gateProblem = "unexpected error in functional gate: " + error.message;
}
if (gateProblem) {
  note(gateProblem);
  finish("FAIL(correctness)");
}
note("functional gate passed");

const big = new FirewallConfig();
for (let i = 0; i < PROTOCOLS.length; i++) {
  for (let j = 0; j < 25; j++) {
    big.add(new Rule({
      seq: i * 1000 + (j + 1) * 10,
      action: j % 4 === 3 ? "accept" : "drop",
      protocol: PROTOCOLS[i],
      src: "10." + i + "." + j + ".0/24",
      dst: "any",
    }));
  }
}

const packets = [];
for (let k = 0; k < 600; k++) {
  const i = k % PROTOCOLS.length;
  const j = k % 3;
  packets.push({
    protocol: PROTOCOLS[i],
    src: "10." + i + "." + j + "." + (((k * 7) % 250) + 1),
    srcPort: 1024 + k,
    dst: "198.51.100." + ((k % 250) + 1),
    dstPort: 443,
  });
}
for (let m = 0; m < 36; m++) {
  packets.push({
    protocol: PROTOCOLS[m % PROTOCOLS.length],
    src: "172.16." + m + ".9",
    srcPort: null,
    dst: "198.51.100.9",
    dstPort: null,
  });
}

const expected = referenceReport(big, packets);

const original = Rule.prototype.matches;
let calls = 0;
Rule.prototype.matches = function (packet) {
  calls += 1;
  return original.call(this, packet);
};
let result;
let failure = null;
try {
  result = dropReport(big, packets);
} catch (error) {
  failure = "dropReport threw on the capture workload: " + error.message;
}
Rule.prototype.matches = original;
if (!failure) {
  const problem = compareReports(result, expected);
  if (problem) failure = "capture workload: " + problem;
}
if (failure) {
  note(failure);
  finish("FAIL(correctness)");
}
note("capture workload: " + big.rules.length + " rules, " + packets.length + " packets");
note("Rule.matches calls during dropReport: " + calls + " (threshold " + THRESHOLD + ")");
if (calls > THRESHOLD) finish("FAIL(regressed)");
finish("PASS(efficient)");
'''

SPEC = dict(slug="acl-rule-index", language="TypeScript", mechanism="index",
            category="networking", tags=["firewall", "acl", "packet-filter", "capture"],
            instruction=INSTRUCTION, repo_files=REPO, oracle=ORACLE,
            careful=CAREFUL, naive=NAIVE)
