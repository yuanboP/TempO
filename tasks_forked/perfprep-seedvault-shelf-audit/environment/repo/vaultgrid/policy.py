"""Policy documents.

A policy is an ordered set of rules; each rule names a vault and the accession
pattern that belongs in it.
"""


class PolicyError(ValueError):
    """Raised when a policy document is malformed."""


class Rule(object):
    __slots__ = ("label", "pattern", "vault", "capacity")

    def __init__(self, label, pattern, vault, capacity):
        if not label:
            raise PolicyError("rule label is required")
        if not vault:
            raise PolicyError("rule %s has no vault" % label)
        capacity = int(capacity)
        if capacity <= 0:
            raise PolicyError("rule %s has a non positive capacity" % label)
        self.label = label
        self.pattern = pattern
        self.vault = vault
        self.capacity = capacity

    def as_dict(self):
        return {
            "label": self.label,
            "pattern": self.pattern,
            "vault": self.vault,
            "capacity": self.capacity,
        }

    def __repr__(self):
        return "Rule(%r -> %r)" % (self.pattern, self.vault)


class Policy(object):
    __slots__ = ("name", "fallback_vault", "_rules")

    def __init__(self, name, rules, fallback_vault=None):
        if not name:
            raise PolicyError("policy name is required")
        rules = tuple(rules)
        if not rules:
            raise PolicyError("policy %s carries no rules" % name)
        seen = set()
        for rule in rules:
            if rule.label in seen:
                raise PolicyError("duplicate rule label %s" % rule.label)
            seen.add(rule.label)
        self.name = name
        self._rules = rules
        self.fallback_vault = fallback_vault

    @classmethod
    def from_mapping(cls, data):
        try:
            name = data["name"]
            raw_rules = data["rules"]
        except (KeyError, TypeError):
            raise PolicyError("policy document needs 'name' and 'rules'")
        rules = []
        for entry in raw_rules:
            rules.append(
                Rule(
                    entry.get("label"),
                    entry.get("pattern"),
                    entry.get("vault"),
                    entry.get("capacity", 100),
                )
            )
        return cls(name, rules, data.get("fallback_vault"))

    def rules(self):
        return self._rules

    def vaults(self):
        names = sorted({rule.vault for rule in self._rules})
        if self.fallback_vault and self.fallback_vault not in names:
            names.append(self.fallback_vault)
        return names

    def as_dict(self):
        return {
            "name": self.name,
            "fallback_vault": self.fallback_vault,
            "rules": [rule.as_dict() for rule in self._rules],
        }

    def __repr__(self):
        return "Policy(%r, %d rules)" % (self.name, len(self._rules))
