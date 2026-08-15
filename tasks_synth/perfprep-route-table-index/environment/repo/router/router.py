
"""Path routing."""


class NoMatch(Exception):
    """Raised when no registered route matches a path."""


def split_path(path):
    """Split a URL path into its non-empty segments."""
    return [s for s in path.strip("/").split("/") if s]


def is_parameter(segment):
    """Whether a pattern segment captures a value."""
    return segment.startswith("{") and segment.endswith("}")


WILDCARD = "*"


def head_of(segments):
    """The bucket a pattern belongs to: its first literal segment, or WILDCARD."""
    if not segments:
        return ""
    return WILDCARD if is_parameter(segments[0]) else segments[0]


class Route:
    """One registered route pattern."""

    def __init__(self, name, pattern, handler=None):
        self.name = name
        self.pattern = pattern
        self.handler = handler
        self.segments = split_path(pattern)

    def match(self, segments):
        """Return captured parameters if this route matches, else None."""
        if len(segments) != len(self.segments):
            return None
        params = {}
        for want, got in zip(self.segments, segments):
            if is_parameter(want):
                params[want[1:-1]] = got
            elif want != got:
                return None
        return params

    def __repr__(self):
        return f"Route({self.name!r}, {self.pattern!r})"


class Router:
    """Registers routes and dispatches paths to handlers."""

    def __init__(self):
        self.routes = []
        self.by_head = {}

    def add(self, name, pattern, handler=None):
        route = Route(name, pattern, handler)
        self.routes.append(route)
        self.by_head.setdefault(head_of(route.segments), []).append(route)
        return route

    def dispatch(self, path):
        """Find the matching route and call its handler."""
        segments = split_path(path)
        head = segments[0] if segments else ""
        for route in self.by_head.get(head, []) + self.by_head.get(WILDCARD, []):
            params = route.match(segments)
            if params is not None:
                if route.handler is None:
                    return route.name, params
                return route.handler(**params)
        raise NoMatch(path)
