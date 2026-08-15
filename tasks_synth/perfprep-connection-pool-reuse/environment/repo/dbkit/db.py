
"""The helper's public surface."""

from .pool import Pool


class BadRow(ValueError):
    """Raised when a row does not fit the table."""


class Database:
    """Runs statements against a pool."""

    def __init__(self, pool=None, columns=("id", "name")):
        self.pool = pool or Pool()
        self.columns = tuple(columns)

    def query(self, statement, *args):
        """Run one statement on its own leased connection."""
        connection = self.pool.lease()
        try:
            return connection.execute(statement, *args)
        finally:
            self.pool.release(connection)

    def transaction(self):
        """Lease one connection for a block of statements."""
        return self.pool.lease()

    def check(self, row):
        """Raise unless a row has exactly this table's columns."""
        if tuple(row) != self.columns:
            raise BadRow(f"expected {self.columns}, got {tuple(row)}")
        return True

    def rows_written(self):
        return self.pool.statements()
