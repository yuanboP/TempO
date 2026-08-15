// Price arithmetic.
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
