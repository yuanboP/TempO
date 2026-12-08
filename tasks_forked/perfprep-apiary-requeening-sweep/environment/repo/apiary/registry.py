"""The link out to the district bee registry."""


class RegistryLink:
    """Carries journal lines out to the district registry."""

    def __init__(self, endpoint="district-registry"):
        self.endpoint = endpoint
        self.delivered = []

    def submit(self, entries):
        """Hand a set of journal lines to the registry and return how many landed."""
        lines = [dict(entry) for entry in entries]
        if not lines:
            raise ValueError("the registry will not accept an empty submission")
        for line in lines:
            if not line.get("hive_id"):
                raise ValueError("journal line without a hive")
        self.delivered.extend(lines)
        return len(lines)

    def delivered_for(self, hive_id):
        return [line for line in self.delivered if line["hive_id"] == hive_id]
