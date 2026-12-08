Add a quote run to the desk module.

`tarifflow.desk` can already build a table holding what a source says right now, take a
snapshot of a source, and say whether a source has moved since a table last looked. Add
a function

    quote_run(table, orders)

which returns what each order costs, in the order the orders were given, each exactly
what `quote(table, order)` returns for that order once the table is up to date with its
source.

An order whose band the tariff does not price is reported as `None` and does not stop
the run. An empty order list returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
