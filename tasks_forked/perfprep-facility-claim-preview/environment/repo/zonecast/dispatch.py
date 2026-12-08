"""Handing site events to the handler their address names."""


class Unrouted(LookupError):
    """Raised when no rule claims an address."""


class MissingHandler(LookupError):
    """Raised when a rule names a handler the dispatcher does not hold."""


class Dispatcher(object):
    """Sends payloads to handlers, choosing them with a registry."""

    def __init__(self, registry, handlers=None):
        self.registry = registry
        self.handlers = dict(handlers or {})
        self.dropped = []

    def bind(self, name, fn):
        self.handlers[name] = fn
        return self

    def send(self, address, payload):
        """Deliver one payload and return whatever the handler returned."""
        found = self.registry.resolve(address)
        if found is None:
            raise Unrouted(address)
        handler = self.handlers.get(found.handler)
        if handler is None:
            raise MissingHandler(found.handler)
        return handler(address, payload, found.params)

    def send_many(self, events):
        """Deliver a run of ``(address, payload)`` pairs.

        Addresses nothing claims are collected on ``dropped`` instead of raising.
        """
        results = []
        for address, payload in events:
            found = self.registry.resolve(address)
            if found is None:
                self.dropped.append(address)
                continue
            handler = self.handlers.get(found.handler)
            if handler is None:
                raise MissingHandler(found.handler)
            results.append(handler(address, payload, found.params))
        return results

    def __repr__(self):
        return "Dispatcher(%r, %d handlers)" % (self.registry, len(self.handlers))
