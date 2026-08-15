// Rate table access.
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
