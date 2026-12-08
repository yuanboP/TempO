"""An imposition run: one sheet design, one default stock, a queue of records."""

from . import registry as registry_module


class ImpositionRun(object):
    def __init__(self, registry, sheet_id, stock, records):
        self.registry = registry
        self.sheet_id = sheet_id
        self.stock = stock
        self.records = list(records)
        self.sheet = registry.sheet(sheet_id, stock)

    def __repr__(self):
        return "ImpositionRun(%r, %r, %d records)" % (
            self.sheet_id,
            self.stock,
            len(self.records),
        )

    def signature(self):
        return (self.sheet_id, self.stock, len(self.records))


def open_run(sheet_id, records, stock="book", registry=None):
    if registry is None:
        registry = registry_module.house_registry()
    return ImpositionRun(registry, sheet_id, stock, records)
