"""The cabinet holds a catalog and the tables compiled from it."""

from . import tariff
from .catalog import load_catalog


class TariffCabinet:
    """Compiled plans for one catalog."""

    def __init__(self, catalog):
        self._catalog = dict(catalog)
        self._tables = {}

    def plan_ids(self):
        return sorted(self._catalog)

    def plan(self, plan_id):
        return self._catalog[plan_id]

    def compiled(self, plan_id):
        """The RateTable for a plan id."""
        table = self._tables.get(plan_id)
        if table is None:
            table = tariff.compile_plan(self._catalog[plan_id])
            self._tables[plan_id] = table
        return table


def open_cabinet(catalog=None):
    """A cabinet over the published catalog, or over one you supply."""
    return TariffCabinet(load_catalog() if catalog is None else catalog)
