import pathlib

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
