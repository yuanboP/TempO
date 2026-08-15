"""Mailing groups and membership."""


class Member:
    """A named person with a mail address."""

    def __init__(self, name, address):
        self.name = name
        self.address = address


class Group:
    """An ordered collection of members."""

    def __init__(self, name, members=None):
        self.name = name
        self.members = list(members or [])

    def add(self, member):
        """Append a member to the group."""
        self.members.append(member)

    def __len__(self):
        return len(self.members)
