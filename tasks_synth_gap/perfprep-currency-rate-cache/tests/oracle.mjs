import { pathToFileURL } from "node:url";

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
