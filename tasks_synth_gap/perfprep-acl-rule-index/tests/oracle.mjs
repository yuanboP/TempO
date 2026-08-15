import { pathToFileURL } from "node:url";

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
