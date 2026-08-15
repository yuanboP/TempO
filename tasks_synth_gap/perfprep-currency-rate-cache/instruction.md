Add a basketTotal(items, target) function to src/pricing.mjs and export it from
src/index.mjs. items is an array of objects, each with an amount (a number) and a
currency (an ISO 4217 code string); target is the code of the currency to state the
total in. Return the sum of every item's amount converted into target, accumulated in
the order the items appear, as a plain number with no rounding applied. An empty array
returns 0. If an item's currency or target is not a currency the library knows, throw
UnknownCurrencyError.
