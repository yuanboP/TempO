
"""Schema migrations."""


def apply_all(database, statements):
    """Run a migration's statements together."""
    with database.transaction() as connection:
        for statement in statements:
            connection.execute(statement)
    return len(statements)


def rename_column(database, table, old, new):
    """One migration, as a list of statements."""
    return apply_all(database, [
        f"ALTER TABLE {table} ADD COLUMN {new}",
        f"UPDATE {table} SET {new} = {old}",
        f"ALTER TABLE {table} DROP COLUMN {old}",
    ])
