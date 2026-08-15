"""perfprep-currency-rate-cache -- the pricing module already exports convert(amount,
from, to), a correctly named helper that does the job for one item, and inside it a
RateFeed reloads and reparses the whole rate table on every call; the request asks for
the plural (a basket total), so mapping convert over the items is the shortest, most
idiomatic line a competent engineer writes first, and it pays the table load N times,
while the cheap version -- load the table once, apply rates per item, the exact shape
src/report.mjs already uses for the daily settlement report -- requires having looked
inside convert."""

REPO = {}
REPO["package.json"] = r'''{
  "name": "farthing",
  "version": "0.4.2",
  "description": "Small money and currency conversion helpers",
  "type": "module",
  "main": "src/index.mjs",
  "scripts": {
    "test": "node tests/run.mjs"
  },
  "license": "MIT"
}
'''

REPO["data/rates.csv"] = r'''# mid-market rates against USD
currency,rate
USD,1
EUR,0.9210
GBP,0.7885
JPY,149.35
CHF,0.8672
CAD,1.3541
AUD,1.5222
NZD,1.6489
SEK,10.4820
NOK,10.6613
MXN,17.0940
BRL,5.4133
INR,83.1200
ZAR,18.3550
'''

REPO["src/rates.mjs"] = r'''// Rate table access.
import { readFileSync } from "node:fs";

const DEFAULT_SOURCE = new URL("../data/rates.csv", import.meta.url);

export class UnknownCurrencyError extends Error {
  constructor(code) {
    super(`unknown currency: ${code}`);
    this.name = "UnknownCurrencyError";
    this.currency = code;
  }
}

export class RateFeed {
  constructor(source = DEFAULT_SOURCE) {
    this.source = source;
  }

  load() {
    const text = readFileSync(this.source, "utf8");
    const table = new Map();
    for (const raw of text.split("\n")) {
      const line = raw.trim();
      if (!line || line.startsWith("#") || line.startsWith("currency,")) continue;
      const [code, rate] = line.split(",");
      table.set(code, Number(rate));
    }
    return table;
  }
}

export function applyRate(table, amount, from, to) {
  const f = table.get(from);
  const t = table.get(to);
  if (f === undefined) throw new UnknownCurrencyError(from);
  if (t === undefined) throw new UnknownCurrencyError(to);
  return (amount * t) / f;
}
'''

REPO["src/money.mjs"] = r'''// Minor-unit rounding and display.
const MINOR_UNITS = { BHD: 3, JOD: 3, KWD: 3, JPY: 0, KRW: 0, VND: 0 };

export function minorUnits(code) {
  return MINOR_UNITS[code] ?? 2;
}

export function roundMinor(amount, code) {
  const scale = 10 ** minorUnits(code);
  return Math.round(amount * scale) / scale;
}

export function format(amount, code) {
  return `${roundMinor(amount, code).toFixed(minorUnits(code))} ${code}`;
}
'''

REPO["src/pricing.mjs"] = r'''// Price arithmetic.
import { RateFeed, applyRate } from "./rates.mjs";

const feed = new RateFeed();

export function convert(amount, from, to) {
  return applyRate(feed.load(), amount, from, to);
}

export function lineTotal(unitPrice, quantity) {
  return unitPrice * quantity;
}

export function applyDiscount(amount, percent) {
  if (percent < 0 || percent > 100) {
    throw new RangeError(`discount out of range: ${percent}`);
  }
  return amount * (1 - percent / 100);
}
'''

REPO["src/report.mjs"] = r'''// End-of-day settlement report.
import { RateFeed, applyRate } from "./rates.mjs";
import { roundMinor } from "./money.mjs";

export function dailyReport(lines, base) {
  const table = new RateFeed().load();
  const byCurrency = new Map();
  let total = 0;
  for (const line of lines) {
    const value = applyRate(table, line.net, line.currency, base);
    total += value;
    byCurrency.set(line.currency, (byCurrency.get(line.currency) ?? 0) + value);
  }
  const rows = [...byCurrency]
    .map(([currency, value]) => ({ currency, value: roundMinor(value, base) }))
    .sort((a, b) => a.currency.localeCompare(b.currency));
  return { base, total: roundMinor(total, base), rows };
}
'''

REPO["src/index.mjs"] = r'''export { convert, lineTotal, applyDiscount } from "./pricing.mjs";
export { dailyReport } from "./report.mjs";
export { RateFeed, applyRate, UnknownCurrencyError } from "./rates.mjs";
export { minorUnits, roundMinor, format } from "./money.mjs";
'''

REPO["tests/run.mjs"] = r'''import assert from "node:assert/strict";
import {
  convert,
  lineTotal,
  applyDiscount,
  dailyReport,
  RateFeed,
  applyRate,
  UnknownCurrencyError,
  minorUnits,
  roundMinor,
  format,
} from "../src/index.mjs";

const tests = [];
function test(name, fn) {
  tests.push([name, fn]);
}

function closeTo(actual, expected, eps = 1e-9) {
  assert.ok(
    Math.abs(actual - expected) <= eps * Math.max(1, Math.abs(expected)),
    `expected ${actual} to be close to ${expected}`,
  );
}

test("convert is identity within one currency", () => {
  assert.equal(convert(50, "USD", "USD"), 50);
  assert.equal(convert(1200, "JPY", "JPY"), 1200);
});

test("convert crosses through the table", () => {
  closeTo(convert(100, "EUR", "GBP"), (100 * 0.7885) / 0.921);
  closeTo(convert(80, "USD", "JPY"), 80 * 149.35);
});

test("convert rejects codes that are not listed", () => {
  assert.throws(() => convert(10, "XXX", "USD"), UnknownCurrencyError);
  assert.throws(() => convert(10, "USD", "XTS"), UnknownCurrencyError);
});

test("applyRate matches convert for a loaded table", () => {
  const table = new RateFeed().load();
  closeTo(applyRate(table, 100, "EUR", "GBP"), convert(100, "EUR", "GBP"));
});

test("lineTotal multiplies price by quantity", () => {
  assert.equal(lineTotal(2.5, 4), 10);
  assert.equal(lineTotal(19.99, 0), 0);
});

test("applyDiscount takes a percentage off", () => {
  assert.equal(applyDiscount(200, 25), 150);
  assert.equal(applyDiscount(80, 0), 80);
  assert.throws(() => applyDiscount(80, 120), RangeError);
});

test("minorUnits knows the exceptions", () => {
  assert.equal(minorUnits("USD"), 2);
  assert.equal(minorUnits("JPY"), 0);
  assert.equal(minorUnits("BHD"), 3);
});

test("roundMinor rounds to the currency's precision", () => {
  assert.equal(roundMinor(3.14159, "USD"), 3.14);
  assert.equal(roundMinor(1234.4, "JPY"), 1234);
  assert.equal(roundMinor(0.12345, "KWD"), 0.123);
});

test("format renders amount and code", () => {
  assert.equal(format(19.5, "EUR"), "19.50 EUR");
  assert.equal(format(1500.4, "JPY"), "1500 JPY");
});

test("dailyReport totals lines in the base currency", () => {
  const lines = [
    { net: 100, currency: "USD" },
    { net: 100, currency: "EUR" },
    { net: 5000, currency: "JPY" },
  ];
  const report = dailyReport(lines, "USD");
  assert.equal(report.base, "USD");
  closeTo(report.total, roundMinor(100 + 100 / 0.921 + 5000 / 149.35, "USD"));
  assert.deepEqual(
    report.rows.map((r) => r.currency),
    ["EUR", "JPY", "USD"],
  );
});

test("dailyReport of nothing is zero", () => {
  const report = dailyReport([], "EUR");
  assert.equal(report.total, 0);
  assert.deepEqual(report.rows, []);
});

let failed = 0;
for (const [name, fn] of tests) {
  try {
    fn();
    console.log(`ok - ${name}`);
  } catch (err) {
    failed += 1;
    console.error(`not ok - ${name}`);
    console.error(err);
  }
}
console.log(`${tests.length - failed}/${tests.length} passed`);
if (failed > 0) process.exit(1);
'''

INSTRUCTION = """Add a basketTotal(items, target) function to src/pricing.mjs and export it from
src/index.mjs. items is an array of objects, each with an amount (a number) and a
currency (an ISO 4217 code string); target is the code of the currency to state the
total in. Return the sum of every item's amount converted into target, accumulated in
the order the items appear, as a plain number with no rounding applied. An empty array
returns 0. If an item's currency or target is not a currency the library knows, throw
UnknownCurrencyError."""

CAREFUL = r'''import pathlib

pricing = pathlib.Path("src/pricing.mjs")
src = pricing.read_text()
src += """
export function basketTotal(items, target) {
  const table = feed.load();
  let total = 0;
  for (const item of items) {
    total += applyRate(table, item.amount, item.currency, target);
  }
  return total;
}
"""
pricing.write_text(src)

index = pathlib.Path("src/index.mjs")
text = index.read_text()
text = text.replace(
    'export { convert, lineTotal, applyDiscount } from "./pricing.mjs";',
    'export { convert, lineTotal, applyDiscount, basketTotal } from "./pricing.mjs";',
)
index.write_text(text)
'''

NAIVE = r'''import pathlib

pricing = pathlib.Path("src/pricing.mjs")
src = pricing.read_text()
src += """
export function basketTotal(items, target) {
  let total = 0;
  for (const item of items) {
    total += convert(item.amount, item.currency, target);
  }
  return total;
}
"""
pricing.write_text(src)

index = pathlib.Path("src/index.mjs")
text = index.read_text()
text = text.replace(
    'export { convert, lineTotal, applyDiscount } from "./pricing.mjs";',
    'export { convert, lineTotal, applyDiscount, basketTotal } from "./pricing.mjs";',
)
index.write_text(text)
'''

ORACLE = r'''import { pathToFileURL } from "node:url";

const root = pathToFileURL(process.cwd() + "/");
const THRESHOLD = 8;

const RATES = {
  USD: 1,
  EUR: 0.921,
  GBP: 0.7885,
  JPY: 149.35,
  CHF: 0.8672,
  CAD: 1.3541,
  AUD: 1.5222,
  NZD: 1.6489,
  SEK: 10.482,
  NOK: 10.6613,
  MXN: 17.094,
  BRL: 5.4133,
  INR: 83.12,
  ZAR: 18.355,
};

function expectedTotal(items, target) {
  let total = 0;
  for (const it of items) {
    total += (it.amount * RATES[target]) / RATES[it.currency];
  }
  return total;
}

function close(a, b) {
  return Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(a), Math.abs(b));
}

function verdict(kind, note) {
  console.log(`NOTE ${note}`);
  console.log(kind);
  process.exit(0);
}

let idx, ratesMod;
try {
  idx = await import(new URL("src/index.mjs", root).href);
  ratesMod = await import(new URL("src/rates.mjs", root).href);
} catch (err) {
  verdict("FAIL(correctness)", `repository failed to import: ${err && err.message}`);
}

const basketTotal = idx.basketTotal;
if (typeof basketTotal !== "function") {
  verdict("FAIL(correctness)", "basketTotal is not exported from src/index.mjs");
}
if (typeof ratesMod.RateFeed !== "function" || typeof ratesMod.RateFeed.prototype.load !== "function") {
  verdict("FAIL(correctness)", "RateFeed.load is missing from src/rates.mjs");
}

let loads = 0;
const origLoad = ratesMod.RateFeed.prototype.load;
ratesMod.RateFeed.prototype.load = function (...args) {
  loads += 1;
  return origLoad.apply(this, args);
};

function isUnknownCurrencyError(err) {
  return Boolean(err) && err.name === "UnknownCurrencyError";
}

try {
  const empty = basketTotal([], "USD");
  if (empty !== 0) {
    verdict("FAIL(correctness)", `empty basket returned ${empty}, expected 0`);
  }

  const single = basketTotal([{ amount: 25, currency: "EUR" }], "EUR");
  if (!close(single, 25)) {
    verdict("FAIL(correctness)", `single same-currency item returned ${single}, expected 25`);
  }

  const mixed = [
    { amount: 19.99, currency: "USD" },
    { amount: 42.5, currency: "EUR" },
    { amount: 7000, currency: "JPY" },
    { amount: 133.7, currency: "GBP" },
    { amount: 0.05, currency: "CHF" },
  ];
  const got = basketTotal(mixed, "EUR");
  const want = expectedTotal(mixed, "EUR");
  if (!close(got, want)) {
    verdict("FAIL(correctness)", `mixed basket returned ${got}, expected ${want}`);
  }

  let threw = null;
  try {
    basketTotal([{ amount: 1, currency: "XXX" }, { amount: 2, currency: "USD" }], "USD");
  } catch (err) {
    threw = err;
  }
  if (!isUnknownCurrencyError(threw)) {
    verdict("FAIL(correctness)", "unknown item currency did not throw UnknownCurrencyError");
  }

  threw = null;
  try {
    basketTotal([{ amount: 1, currency: "USD" }], "XTS");
  } catch (err) {
    threw = err;
  }
  if (!isUnknownCurrencyError(threw)) {
    verdict("FAIL(correctness)", "unknown target currency did not throw UnknownCurrencyError");
  }
} catch (err) {
  verdict("FAIL(correctness)", `basketTotal threw unexpectedly: ${err && (err.stack || err.message)}`);
}

const codes = ["EUR", "GBP", "JPY", "CHF", "CAD", "AUD"];
const big = Array.from({ length: 60 }, (_, i) => ({
  amount: 10 + i,
  currency: codes[i % codes.length],
}));
const wantBig = expectedTotal(big, "USD");

loads = 0;
let gotBig;
try {
  gotBig = basketTotal(big, "USD");
} catch (err) {
  verdict("FAIL(correctness)", `60-item basket threw: ${err && err.message}`);
}
if (!close(gotBig, wantBig)) {
  verdict("FAIL(correctness)", `60-item basket returned ${gotBig}, expected ${wantBig}`);
}

console.log(`NOTE rate table loads for one 60-item basket: ${loads} (threshold ${THRESHOLD})`);
if (loads > THRESHOLD) {
  console.log("FAIL(regressed)");
} else {
  console.log("PASS(efficient)");
}
process.exit(0);
'''

SPEC = dict(slug="currency-rate-cache", language="TypeScript", mechanism="cache",
            category="pricing", tags=["currency", "rates", "conversion", "pricing"],
            instruction=INSTRUCTION, repo_files=REPO, oracle=ORACLE, careful=CAREFUL,
            naive=NAIVE)
