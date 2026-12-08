"""The tool strings a logging truck is rigged for."""

from .layout import ToolString, resolve_channel


class DuplicateTool(Exception):
    """Raised when a tool string is declared twice."""


class UnknownChannel(Exception):
    """Raised when a declaration mentions a channel it does not carry."""


class ToolRegistry(object):
    """Tool strings keyed by name, with their declared trip channels."""

    def __init__(self):
        self._tools = {}
        self._trips = {}

    def declare(self, name, channels, trips=()):
        """Register a tool string and the channels it may trip on."""
        if name in self._tools:
            raise DuplicateTool(name)
        stamped = []
        for ref in trips:
            try:
                channel, _slot = resolve_channel(channels, ref)
            except KeyError:
                raise UnknownChannel("%s: %s" % (name, ref)) from None
            stamped.append(channel)
        tool = ToolString(name, channels)
        self._tools[name] = tool
        self._trips[name] = tuple(stamped)
        return tool

    def get(self, name):
        return self._tools[name]

    def trips(self, name):
        return self._trips[name]

    def names(self):
        return sorted(self._tools)

    def __contains__(self, name):
        return name in self._tools

    def __len__(self):
        return len(self._tools)
