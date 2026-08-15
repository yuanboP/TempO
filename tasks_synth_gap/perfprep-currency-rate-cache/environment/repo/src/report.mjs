// End-of-day settlement report.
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
