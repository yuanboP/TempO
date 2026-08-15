import assert from "node:assert/strict";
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
