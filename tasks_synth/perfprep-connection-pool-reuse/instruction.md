Add a bulk row import to the database helper.

`Database` can already run one statement and check that a row fits the table. Add a
method

    import_rows(table, rows)

which writes every row to the named table and returns the number of rows written.

Every row must be checked with `check` before it is written, in order, so the first
row that does not fit the table raises `BadRow` and no row after it is written.
There is no rollback: the rows before the bad one stay written. Each
row is written with the statement

    f"INSERT INTO {table} VALUES"

passed the row's values in the table's column order as arguments. An empty row list
writes nothing and returns zero.

Keep the existing methods unchanged and the existing test suite passing.
