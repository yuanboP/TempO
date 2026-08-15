
"""Connection pooling."""


class Connection:
    """A leased connection."""

    def __init__(self, pool, index):
        self.pool = pool
        self.index = index
        self.statements = 0

    def execute(self, statement, *args):
        """Run one statement on this connection."""
        self.statements += 1
        self.pool.log.append((statement, args))
        return len(self.pool.log)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.pool.release(self)
        return False


class Pool:
    """A pool of connections."""

    def __init__(self, size=4):
        self.size = size
        self.idle = [Connection(self, i) for i in range(size)]
        self.busy = []
        self.log = []
        self.opened = size

    def lease(self):
        """Take a connection, opening one if none is idle."""
        if self.idle:
            connection = self.idle.pop()
        else:
            self.opened += 1
            connection = Connection(self, self.opened)
        self.busy.append(connection)
        return connection

    def release(self, connection):
        if connection in self.busy:
            self.busy.remove(connection)
        self.idle.append(connection)

    def statements(self):
        return len(self.log)
