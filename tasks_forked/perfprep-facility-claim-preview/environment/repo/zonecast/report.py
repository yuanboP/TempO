"""Read only views over a registry, for operators looking at a site."""


def handler_table(registry):
    """One row per declaration, in the order the sheet listed them."""
    rows = []
    for rule in registry.rules():
        rows.append(
            {
                "pattern": rule.pattern,
                "handler": rule.handler,
                "channel": rule.channel,
                "note": rule.note,
            }
        )
    return rows


def channel_summary(registry):
    """How many declarations sit on each channel."""
    counts = {}
    for rule in registry.rules():
        counts[rule.channel] = counts.get(rule.channel, 0) + 1
    return counts


def resolution_order(registry):
    """The patterns as the registry will try them."""
    return [binding.rule.pattern for binding in registry.bindings()]


def trace(registry, address):
    """Explain what happens to one address."""
    found = registry.resolve(address)
    if found is None:
        return {"address": address, "handler": None, "channel": None, "params": {}}
    return {
        "address": address,
        "handler": found.handler,
        "channel": found.channel,
        "params": found.params,
    }


def shadowed(registry):
    """Rules whose own example is taken by a rule the registry tries first."""
    hidden = []
    for binding in registry.bindings():
        example = binding.rule.example
        if not example:
            continue
        for earlier in registry.bindings():
            if earlier is binding:
                break
            if earlier.matcher.claims(example):
                hidden.append(
                    {
                        "pattern": binding.rule.pattern,
                        "shadowed_by": earlier.rule.pattern,
                        "example": example,
                    }
                )
                break
    return hidden


def orphan_handlers(registry, handlers):
    """Handler names the sheet asks for that the caller does not hold."""
    held = set(handlers)
    return sorted({rule.handler for rule in registry.rules()} - held)
