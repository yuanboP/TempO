
"""Careful reference: one leased connection for the whole import."""

import pathlib

SRC = pathlib.Path("dbkit/db.py")

ADDITION = '''
    def import_rows(self, table, rows):
        """Write many rows to one table."""
        rows = list(rows)
        if not rows:
            return 0
        written = 0
        with self.transaction() as connection:
            for row in rows:
                self.check(row)
                values = [row[column] for column in self.columns]
                connection.execute(f"INSERT INTO {table} VALUES", *values)
                written += 1
        return written

'''

text = SRC.read_text()
SRC.write_text(text.replace("    def rows_written(self):", ADDITION + "    def rows_written(self):"))
