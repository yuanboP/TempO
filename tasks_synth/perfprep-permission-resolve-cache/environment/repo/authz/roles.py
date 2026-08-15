
"""Roles and inheritance."""


class UnknownRole(KeyError):
    """Raised when a role has not been defined."""


class Role:
    """One role: what it grants directly, and what it extends."""

    def __init__(self, name, grants=(), extends=()):
        self.name = name
        self.grants = tuple(grants)
        self.extends = tuple(extends)

    def __repr__(self):
        return f"Role({self.name!r})"


def permissions_of(graph, name):
    """Every permission a role has, directly or by inheritance."""
    role = graph.role(name)
    found = set(role.grants)
    for parent in role.extends:
        found |= permissions_of(graph, parent)
    return found


class RoleGraph:
    """The defined roles, and the resolutions worked out so far."""

    def __init__(self):
        self.roles = {}
        self.resolved = {}

    def define(self, name, grants=(), extends=()):
        self.roles[name] = Role(name, grants, extends)
        self.resolved.clear()
        return self.roles[name]

    def role(self, name):
        try:
            return self.roles[name]
        except KeyError:
            raise UnknownRole(name) from None

    def names(self):
        return list(self.roles)

    def resolve(self, name):
        """The permission set of a role, remembered once worked out."""
        if name not in self.resolved:
            role = self.role(name)
            found = set(role.grants)
            for parent in role.extends:
                found |= self.resolve(parent)
            self.resolved[name] = frozenset(found)
        return self.resolved[name]
