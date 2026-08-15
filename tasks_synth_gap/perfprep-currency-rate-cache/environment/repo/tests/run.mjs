import assert from "node:assert/strict";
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
