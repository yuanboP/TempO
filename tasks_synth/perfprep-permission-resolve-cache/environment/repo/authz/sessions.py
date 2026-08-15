
"""Per-request authorisation."""


class Session:
    """One signed-in user."""

    def __init__(self, graph, user, roles):
        self.graph = graph
        self.user = user
        self.roles = list(roles)

    def may(self, action):
        """Whether this session may perform an action."""
        return any(action in self.graph.resolve(role) for role in self.roles)

    def permissions(self):
        """Everything this session may do."""
        found = set()
        for role in self.roles:
            found |= self.graph.resolve(role)
        return found
