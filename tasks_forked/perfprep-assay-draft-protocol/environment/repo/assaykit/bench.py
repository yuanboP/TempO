"""The bench: a named library of protocols and the ways to run them."""

from . import compiler
from . import reagents
from .runs import execute
from .store import PlanStore


class UnknownProtocol(KeyError):
    """Raised when the library has never been told about a name."""


def _with_overrides(source, overrides):
    """Rewrite the dose volumes of *source* according to *overrides*."""
    out = []
    for raw in source.splitlines():
        body = raw.strip()
        parts = body.split()
        if len(parts) == 3 and parts[0].lower() == "dose" and parts[1] in overrides:
            head = raw[: len(raw) - len(raw.lstrip())]
            out.append("%sdose %s %guL" % (head, parts[1], overrides[parts[1]]))
        else:
            out.append(raw)
    return "\n".join(out)


class Bench:
    """A working bench.

    Every entry point below goes through the plan store, which is what keeps a
    protocol's steps stable for as long as its source has not moved.
    """

    def __init__(self, library=None, table=None):
        self._library = dict(library or {})
        self._table = reagents.default_table() if table is None else dict(table)
        self._store = PlanStore()

    # -- library ---------------------------------------------------------

    def install(self, name, source):
        self._library[name] = source
        self._store.drop_matching(("named", name))
        self._store.drop_matching(("variant", name))
        return name

    def uninstall(self, name):
        self._source(name)
        del self._library[name]
        self._store.drop_matching(("named", name))
        self._store.drop_matching(("variant", name))

    def names(self):
        return tuple(sorted(self._library))

    def stocked(self):
        return reagents.stocked(self._table)

    def _source(self, name):
        try:
            return self._library[name]
        except KeyError:
            raise UnknownProtocol("no protocol named %r is installed" % (name,))

    # -- plans -----------------------------------------------------------

    def plan_for(self, name):
        key = ("named", name)
        plan = self._store.fetch(key)
        if plan is None:
            plan = compiler.compile_protocol(self._source(name), self._table)
            self._store.put(key, plan)
        return plan

    def plan_for_variant(self, name, overrides):
        key = ("variant", name, tuple(sorted(overrides.items())))
        plan = self._store.fetch(key)
        if plan is None:
            source = _with_overrides(self._source(name), overrides)
            plan = compiler.compile_protocol(source, self._table)
            self._store.put(key, plan)
        return plan

    # -- reports ---------------------------------------------------------

    def outline(self, name):
        return self.plan_for(name).outline()

    def duration(self, name):
        return self.plan_for(name).duration

    def channels(self, name):
        return self.plan_for(name).channels

    def doses(self, name):
        return self.plan_for(name).doses

    def deck_load(self):
        return {name: self.plan_for(name).duration for name in self.names()}

    # -- running ---------------------------------------------------------

    def run(self, name, sample):
        return execute(self.plan_for(name), sample)

    def run_variant(self, name, overrides, sample):
        return execute(self.plan_for_variant(name, overrides), sample)

    def run_batch(self, name, samples):
        plan = self.plan_for(name)
        return tuple(execute(plan, sample) for sample in samples)
