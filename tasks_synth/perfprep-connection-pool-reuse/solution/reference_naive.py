
"""Naive reference: check it, write it, next row."""

import pathlib

SRC = pathlib.Path("dbkit/db.py")

ADDITION = '''
    def import_rows(self, table, rows):
        """Write many rows to one table."""
        written = 0
        for row in rows:
            self.check(row)
            values = [row[column] for column in self.columns]
            self.query(f"INSERT INTO {table} VALUES", *values)
            written += 1
        return written

'''

text = SRC.read_text()
SRC.write_text(text.replace("    def rows_written(self):", ADDITION + "    def rows_written(self):"))
