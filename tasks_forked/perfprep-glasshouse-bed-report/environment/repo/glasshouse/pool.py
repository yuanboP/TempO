"""Links held on behalf of a running controller."""

from contextlib import contextmanager

from .link import ValveLink


class LinkPool:
    """Keeps one link per manifold for as long as the controller lives."""

    def __init__(self, registry):
        self._registry = registry
        self._links = {}

    def _link_for(self, manifold_id):
        link = self._links.get(manifold_id)
        if link is None:
            link = ValveLink(self._registry.manifold(manifold_id)).open()
            self._links[manifold_id] = link
        return link

    @contextmanager
    def lease(self, manifold_id):
        """Hand out the pool's link to *manifold_id* for the duration of a block."""
        link = self._link_for(manifold_id)
        try:
            yield link
        finally:
            link.settle()

    def held(self):
        return tuple(sorted(self._links))

    def drop(self, manifold_id):
        link = self._links.pop(manifold_id, None)
        if link is not None:
            link.close()

    def shutdown(self):
        for manifold_id in list(self._links):
            self.drop(manifold_id)
